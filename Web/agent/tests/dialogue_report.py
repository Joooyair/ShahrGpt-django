"""Human-readable report writer for agent dialogue integration tests.

All dialogue results are written to logs/agent_dialogue_test.log (not the terminal).
Each test invocation is a clearly numbered RUN block so iterations are easy to spot.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_RUN_HEADER_RE = re.compile(r"^# RUN #(\d+)\b", re.MULTILINE)
_LEGACY_START_RE = re.compile(
    r"^(?:#{10,}|={10,})\s*\nAGENT DIALOGUE INTEGRATION TEST\b",
    re.MULTILINE,
)


def default_report_path() -> Path:
    # Project root / logs / … (same folder as agent.log)
    project_root = Path(__file__).resolve().parents[3]
    return project_root / "logs" / "agent_dialogue_test.log"


def _next_run_number(path: Path) -> int:
    if not path.is_file():
        return 1
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return 1
    nums = [int(m.group(1)) for m in _RUN_HEADER_RE.finditer(text)]
    if nums:
        return max(nums) + 1
    # Older reports before numbered RUN headers.
    legacy = len(_LEGACY_START_RE.findall(text))
    return legacy + 1


class DialogueTestReport:
    """Writes dialogue results to a file as the test runs (appendable across runs)."""

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else default_report_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.turns: list[dict[str, Any]] = []
        self._started = datetime.now(timezone.utc)
        self.run_number = _next_run_number(self.path)
        self._fh = self.path.open("a", encoding="utf-8")

    def _write(self, line: str = "") -> None:
        self._fh.write(line + "\n")
        self._fh.flush()

    def start(self, *, models: dict[str, str], dialogue_name: str) -> None:
        # Big visual gap so consecutive runs are obvious when scrolling the file.
        self._write()
        self._write()
        self._write("#" * 72)
        self._write(f"# RUN #{self.run_number} — AGENT DIALOGUE INTEGRATION TEST")
        self._write(f"# started_at_utc: {self._started.isoformat()}")
        self._write(f"# dialogue: {dialogue_name}")
        self._write(f"# report_file: {self.path}")
        for key, value in models.items():
            self._write(f"# model.{key}: {value}")
        self._write("#" * 72)
        self._write()

    def record_turn(
        self,
        *,
        turn_index: int,
        user_input: str,
        history_turns: int,
        response_time_s: float,
        status_code: int | None,
        payload: dict | None,
        expected_kind: str,
        checks: list[tuple[str, bool, str]],
        error: str | None = None,
        tool_params: dict | None = None,
        faq_snippets: list[dict] | None = None,
    ) -> None:
        explanation = ""
        property_count = 0
        path = "unknown"
        if payload:
            explanation = str(payload.get("explanation") or "").strip()
            props = payload.get("properties")
            if isinstance(props, list):
                property_count = len(props)
                path = "search"
            elif explanation:
                path = "text_or_faq"

        turn = {
            "turn": turn_index,
            "user_input": user_input,
            "history_turns": history_turns,
            "response_time_s": round(response_time_s, 3),
            "status_code": status_code,
            "path": path,
            "property_count": property_count,
            "explanation": explanation,
            "expected_kind": expected_kind,
            "tool_params": tool_params,
            "faq_snippets": faq_snippets,
            "checks": [
                {"name": name, "ok": ok, "detail": detail}
                for name, ok, detail in checks
            ],
            "error": error,
        }
        self.turns.append(turn)

        self._write(f"--- RUN #{self.run_number} · TURN {turn_index} ---")
        self._write(f"user_input: {user_input}")
        self._write(f"history_turns: {history_turns}")
        self._write(f"expected_kind: {expected_kind}")
        self._write(f"response_time_s: {response_time_s:7.2f}")
        if status_code is not None:
            self._write(f"http_status: {status_code}")
        if error:
            self._write(f"ERROR: {error}")
        self._write(f"inferred_path: {path}")
        self._write(f"property_count: {property_count}")
        if tool_params is not None:
            self._write("search_properties tool params (exact):")
            self._write(json.dumps(tool_params, ensure_ascii=False, indent=2))
        if faq_snippets is not None:
            self._write("FAQ snippets returned by Qdrant (exact):")
            self._write(json.dumps(faq_snippets, ensure_ascii=False, indent=2))
        preview = explanation if len(explanation) <= 500 else explanation[:500] + "..."
        self._write(f"explanation: {preview}")
        self._write("checks:")
        for name, ok, detail in checks:
            mark = "PASS" if ok else "FAIL"
            self._write(f"  [{mark}] {name}: {detail}")
        self._write()

    def finish(self) -> Path:
        total_s = sum(t["response_time_s"] for t in self.turns)
        check_rows = [c for t in self.turns for c in t["checks"]]
        passed = sum(1 for c in check_rows if c["ok"])
        failed = sum(1 for c in check_rows if not c["ok"])
        ended = datetime.now(timezone.utc)

        self._write("-" * 72)
        self._write(f"SUMMARY — RUN #{self.run_number}")
        self._write(f"ended_at_utc: {ended.isoformat()}")
        self._write(f"turns: {len(self.turns)}")
        self._write(f"checks_passed: {passed}")
        self._write(f"checks_failed: {failed}")
        self._write(f"total_response_time_s: {total_s:7.2f}")
        self._write("per_turn_response_time_s:")
        for t in self.turns:
            self._write(
                f"  turn {t['turn']}: {t['response_time_s']:7.2f} s  "
                f"({t['expected_kind']})"
            )
        self._write("-" * 72)
        self._write("#" * 72)
        self._write(f"# END OF RUN #{self.run_number}")
        self._write("#" * 72)
        self._write()
        self._write()
        self._fh.close()
        return self.path
