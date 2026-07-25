"""
Per-request LLM token / estimated-cost logging to a rotating JSONL file,
plus a durable summary JSON with running request counts.

Independent of AGENT_LOGGING (verbose debug). Enable with AGENT_USAGE_LOGGING
(default on). One JSON object per successful agent turn.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any, Optional

from ai.config import (
    AGENT_USAGE_LOG_FILE,
    AGENT_USAGE_LOGGING_ENABLED,
    AGENT_USAGE_SUMMARY_FILE,
    LLM_CACHED_INPUT_USD_PER_1M,
    LLM_INPUT_USD_PER_1M,
    LLM_OUTPUT_USD_PER_1M,
)

_usage_logger = logging.getLogger("shahrgpt.agent.usage")
_handler_lock = threading.Lock()
_process_lock = threading.Lock()
_summary_lock = threading.Lock()
_process_success_count = 0
_process_total_usd = 0.0


@dataclass(frozen=True)
class UsageSnapshot:
    input_tokens: int = 0
    output_tokens: int = 0
    cached_tokens: int = 0


@dataclass
class TokenCallRecord:
    role: str
    model: str
    input: int
    output: int
    cached: int
    usd: float


@dataclass
class UsageTracker:
    """Accumulates LLM call usage for one HTTP agent turn."""

    calls: list[TokenCallRecord] = field(default_factory=list)

    def add_call(self, role: str, model: str, snapshot: UsageSnapshot) -> None:
        usd = estimate_usd(snapshot)
        self.calls.append(
            TokenCallRecord(
                role=role,
                model=model,
                input=snapshot.input_tokens,
                output=snapshot.output_tokens,
                cached=snapshot.cached_tokens,
                usd=round(usd, 8),
            )
        )

    def add_from_openai_usage(
        self, role: str, model: str, usage: dict | None
    ) -> None:
        self.add_call(role, model, snapshot_from_openai_usage(usage))

    def add_from_pydantic_usage(self, role: str, model: str, usage: Any) -> None:
        self.add_call(role, model, snapshot_from_pydantic_usage(usage))

    def totals(self) -> dict[str, float | int]:
        input_t = sum(c.input for c in self.calls)
        output_t = sum(c.output for c in self.calls)
        cached_t = sum(c.cached for c in self.calls)
        usd_t = sum(c.usd for c in self.calls)
        return {
            "input": input_t,
            "output": output_t,
            "cached": cached_t,
            "usd": round(usd_t, 8),
        }


def is_usage_logging_enabled() -> bool:
    return AGENT_USAGE_LOGGING_ENABLED


def estimate_usd(snapshot: UsageSnapshot) -> float:
    """Estimate cost; cached tokens priced cheaper and excluded from full input rate."""
    cached = min(max(snapshot.cached_tokens, 0), max(snapshot.input_tokens, 0))
    billable_input = max(snapshot.input_tokens - cached, 0)
    return (
        billable_input * LLM_INPUT_USD_PER_1M
        + cached * LLM_CACHED_INPUT_USD_PER_1M
        + max(snapshot.output_tokens, 0) * LLM_OUTPUT_USD_PER_1M
    ) / 1_000_000


def snapshot_from_openai_usage(usage: dict | None) -> UsageSnapshot:
    if not usage or not isinstance(usage, dict):
        return UsageSnapshot()
    input_tokens = int(
        usage.get("prompt_tokens")
        or usage.get("input_tokens")
        or 0
    )
    output_tokens = int(
        usage.get("completion_tokens")
        or usage.get("output_tokens")
        or 0
    )
    cached = 0
    details = usage.get("prompt_tokens_details") or usage.get("input_tokens_details")
    if isinstance(details, dict):
        cached = int(details.get("cached_tokens") or 0)
    if not cached:
        cached = int(usage.get("cache_read_tokens") or usage.get("cached_tokens") or 0)
    return UsageSnapshot(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached,
    )


def snapshot_from_pydantic_usage(usage: Any) -> UsageSnapshot:
    if usage is None:
        return UsageSnapshot()
    input_tokens = int(
        getattr(usage, "input_tokens", None)
        or getattr(usage, "request_tokens", None)
        or 0
    )
    output_tokens = int(
        getattr(usage, "output_tokens", None)
        or getattr(usage, "response_tokens", None)
        or 0
    )
    cached = int(getattr(usage, "cache_read_tokens", None) or 0)
    if not cached:
        details = getattr(usage, "details", None) or {}
        if isinstance(details, dict):
            cached = int(
                details.get("cache_read_tokens")
                or details.get("cached_tokens")
                or 0
            )
    return UsageSnapshot(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cached_tokens=cached,
    )


def _ensure_usage_logger() -> None:
    if _usage_logger.handlers:
        return
    with _handler_lock:
        if _usage_logger.handlers:
            return
        log_path = Path(AGENT_USAGE_LOG_FILE)
        log_path.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            log_path,
            maxBytes=10 * 1024 * 1024,
            backupCount=20,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(message)s"))
        _usage_logger.addHandler(handler)
        _usage_logger.setLevel(logging.INFO)
        _usage_logger.propagate = False


def _bump_process_totals(request_usd: float) -> dict[str, float | int]:
    global _process_success_count, _process_total_usd
    with _process_lock:
        _process_success_count += 1
        _process_total_usd += request_usd
        count = _process_success_count
        total = _process_total_usd
    requests_per_usd = (count / total) if total > 0 else 0.0
    return {
        "success_count": count,
        "total_usd": round(total, 8),
        "requests_per_usd": round(requests_per_usd, 2),
    }


def _empty_summary() -> dict[str, Any]:
    return {
        "success_count": 0,
        "by_path": {"search": 0, "faq": 0, "text": 0},
        "total_usd": 0.0,
        "requests_per_usd": 0.0,
        "updated_at": None,
    }


def _load_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return _empty_summary()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return _empty_summary()
    if not isinstance(data, dict):
        return _empty_summary()
    by_path = data.get("by_path")
    if not isinstance(by_path, dict):
        by_path = {}
    merged = _empty_summary()
    merged["success_count"] = int(data.get("success_count") or 0)
    merged["total_usd"] = float(data.get("total_usd") or 0)
    for key in ("search", "faq", "text"):
        merged["by_path"][key] = int(by_path.get(key) or 0)
    for key, value in by_path.items():
        if key not in merged["by_path"]:
            merged["by_path"][key] = int(value or 0)
    return merged


def _atomic_write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent),
        prefix=f".{path.name}.",
        suffix=".tmp",
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as tmp:
            tmp.write(payload)
            tmp.flush()
            os.fsync(tmp.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _update_durable_summary(path: str, request_usd: float) -> dict[str, Any]:
    """Bump lifetime counters in agent_usage_summary.json (survives restarts)."""
    summary_path = Path(AGENT_USAGE_SUMMARY_FILE)
    lock_path = summary_path.with_suffix(summary_path.suffix + ".lock")

    with _summary_lock:
        lock_path.parent.mkdir(parents=True, exist_ok=True)
        lock_f = open(lock_path, "a+", encoding="utf-8")
        try:
            try:
                import fcntl

                fcntl.flock(lock_f.fileno(), fcntl.LOCK_EX)
            except ImportError:
                pass

            data = _load_summary(summary_path)
            data["success_count"] = int(data["success_count"]) + 1
            by_path = data["by_path"]
            by_path[path] = int(by_path.get(path, 0)) + 1
            total_usd = float(data["total_usd"]) + float(request_usd)
            data["total_usd"] = round(total_usd, 8)
            count = int(data["success_count"])
            data["requests_per_usd"] = (
                round(count / total_usd, 2) if total_usd > 0 else 0.0
            )
            data["updated_at"] = datetime.now(timezone.utc).isoformat()
            _atomic_write_json(summary_path, data)
            return data
        finally:
            try:
                import fcntl

                fcntl.flock(lock_f.fileno(), fcntl.LOCK_UN)
            except ImportError:
                pass
            lock_f.close()


def flush_usage_record(
    tracker: UsageTracker,
    *,
    path: str,
) -> Optional[dict]:
    """Append one JSONL line and update durable summary. Returns the record or None."""
    if not is_usage_logging_enabled():
        return None

    totals = tracker.totals()
    request_usd = float(totals["usd"])
    process = _bump_process_totals(request_usd)
    lifetime = _update_durable_summary(path, request_usd)
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "path": path,
        "calls": [asdict(c) for c in tracker.calls],
        "totals": totals,
        "process": process,
        "lifetime": {
            "success_count": lifetime["success_count"],
            "by_path": lifetime["by_path"],
            "total_usd": lifetime["total_usd"],
            "requests_per_usd": lifetime["requests_per_usd"],
        },
    }

    _ensure_usage_logger()
    _usage_logger.info(json.dumps(record, ensure_ascii=False, separators=(",", ":")))
    return record


def log_usage_summary_to_agent_log(record: dict | None) -> None:
    """Optional short line in the verbose agent logger when debug logging is on."""
    if not record:
        return
    from ai.agent_factory.agent_logging import log_agent_step

    totals = record.get("totals") or {}
    process = record.get("process") or {}
    lifetime = record.get("lifetime") or {}
    calls = record.get("calls") or []
    call_summary = " ".join(
        f"{c.get('role')}={c.get('model')}" for c in calls if isinstance(c, dict)
    ) or "none"
    by_path = lifetime.get("by_path") or {}
    log_agent_step(
        "usage",
        0.0,
        detail=(
            f"path={record.get('path')} calls=[{call_summary}] "
            f"input={totals.get('input')} output={totals.get('output')} "
            f"cached={totals.get('cached')} usd={totals.get('usd')} "
            f"answered={lifetime.get('success_count')} "
            f"by_path={by_path.get('search', 0)}s/{by_path.get('faq', 0)}f/"
            f"{by_path.get('text', 0)}t "
            f"req_per_usd={lifetime.get('requests_per_usd', process.get('requests_per_usd'))}"
        ),
    )
