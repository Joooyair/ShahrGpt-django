# AI layer (ShahrGPT)

Gooya’s real-estate chat assistant. This folder is the brain; Django’s `Web/agent` app is the HTTP shell.

Persian version: [`README.fa.md`](./README.fa.md)

Start here if you are new: **[Plain language](#plain-language)** → **[Try one request](#try-one-request)** → **[Request cycle](#request-cycle)** → **[Three reply paths](#three-reply-paths)** → **[Key files](#key-files)**.

---

## Plain language

These terms show up a lot in this folder. Plain meaning first:

| Term | Plain meaning |
|------|----------------|
| **Router** | The first LLM call. It only chooses: search listings, fetch FAQ, or answer briefly with no tool. |
| **Tool** | A Python function the router can call (`search_properties` or `retrieve_context`). |
| **AgentDeps** | A small object for *this one request*. Tools put results here; the service reads them. Not a database. |
| **Graph step** | One tick of the agent loop (ask the model → maybe run a tool → ask again). We often stop early after a tool. |
| **Light reply / second-pass** | A separate LLM call with **no tools**. It only writes the final Persian sentence from tool results. |
| **Early exit** | After a tool fills `AgentDeps`, we stop the router and build the user-facing reply ourselves. |

---

## Try one request

Endpoint: `POST /agent/response/` with body `{"user_input": "..."}` (optional `history`).  
With `AGENT_LOGGING=true`, the log line `final response type: …` tells you which path ran.

### 1) FAQ — `گویا چیه`

| | |
|--|--|
| **Path** | FAQ |
| **Log** | `FAQ light reply` + `faq_reply_llm … model=gpt-4o` |
| **What happens** | Router calls `retrieve_context` → Qdrant FAQ snippets → second LLM writes the answer |
| **Open these files** | 1. `Web/agent/services/agent_service.py` (`_run_router_then_reply`, `_faq_explanation`) · 2. `ai/agent_factory/tools.py` (`retrieve_context`) · 3. `ai/agent_factory/light_reply.py` (`write_faq_reply`) · 4. `ai/config.py` (`FAQ_REPLY_MODEL`) |

### 2) Property search — `آپارتمان اجاره‌ای در دماوند`

| | |
|--|--|
| **Path** | Search |
| **Log** | `property search` + `search_reply_llm … model=gpt-4o-mini` |
| **What happens** | Router calls `search_properties` → Gooya API listings → second LLM writes a short explanation next to the cards |
| **Open these files** | 1. `agent_service.py` (`_search_explanation`) · 2. `tools.py` (`search_properties`) · 3. `light_reply.py` (`write_search_reply`) · 4. `ai/agent_factory/search_params.py` (filters the router fills) |

### 3) No tool — `سلام`

| | |
|--|--|
| **Path** | Text only |
| **Log** | `text only` (no `call_tools[…]`) |
| **What happens** | Router answers directly; no search, no FAQ, no second LLM |
| **Open these files** | 1. `agent_service.py` (end of `_run_router_then_reply`, no-tool branch) · 2. `ai/agent_factory/system_prompts/router_system.txt` |

After one successful turn, skim `logs/agent.log` and one line in `logs/agent_usage.jsonl` (`path`, `calls[].model`).

---

## Request cycle

One user message becomes one JSON response. Nothing streams to the client until the whole pipeline finishes.

```text
Client POST { user_input, history? }
        │
        ▼
Web/agent/api/views.py          parse JSON, timeout wrapper
        │
        ▼
agent_service.get_agent_response
        │
        ├─ build message history (last N turns)
        ├─ open shared httpx client
        └─ AgentDeps (empty bag for this request’s tool results)
                │
                ▼
        ┌───────────────────────────────────────┐
        │  Router LLM (pydantic-ai)             │
        │  model = AGENT_MODEL                  │
        │  tools = search_properties |          │
        │          retrieve_context             │
        │  May call at most one tool.           │
        └───────────────────────────────────────┘
                │
                │  tool runs → writes into AgentDeps
                ▼
        Service checks deps after each router step
                │
        ┌───────┼───────────────────────────────┐
        │       │                               │
        ▼       ▼                               ▼
   search     FAQ snippets                 no tool
   filled     filled                       ran
        │       │                               │
        ▼       ▼                               ▼
   write_search_reply   write_faq_reply              use router’s
   (LIGHT_REPLY_MODEL)  (FAQ_REPLY_MODEL)            NormalResponse
        │       │                               │
        └───────┴───────────────────────────────┘
                        │
                        ▼
              build_agent_payload → JSON
```

### Step by step

| Step | Where | What happens |
|------|--------|----------------|
| 1 | `views.GetAgentResponseView` | Read `user_input` + optional `history`. Enforce timeout. |
| 2 | `history.build_message_history` | Turn prior turns into pydantic-ai messages. |
| 3 | `get_agent_response` | Create `AgentDeps`, run `_run_router_then_reply`. |
| 4 | Router (`factory.create_agent`) | LLM reads prompts + tools. Chooses search, FAQ, or plain text. |
| 5 | Tool (if any) | Fetches data and **stores it on `AgentDeps`**. Does not craft the final user sentence. |
| 6 | Early exit | Service sees `search_was_called` or `faq_contexts` and **stops** the agent loop. |
| 7 | Reply builder (light reply) | Second LLM writes the final sentence from search titles / FAQ snippets, or we use the router’s text when no tool ran. |
| 8 | `build_agent_payload` | Attach listing cards when search ran; return JSON. |

**Important:** After a tool runs, the router is *not* trusted to write the long user-facing answer. That is intentional (faster + more consistent). Prompts tell the model: pick the tool and fill params accurately.

---

## Three reply paths

### A) Property search

1. Router calls `search_properties` with `PropertySearchRequestParams`.
2. Tool hits Gooya `api/search/properties/`, maps results into listing cards.
3. Sets `deps.search_was_called = True` and `deps.properties = [...]`.
4. Service calls `light_reply.write_search_reply` (cheap model; titles + user input + history).
5. On LLM failure, falls back to a short Persian template.
6. Payload:

```json
{
  "properties": [ { "title", "image_url", "price", ... } ],
  "explanation": "..."
}
```

### B) FAQ / company knowledge

1. Router calls `retrieve_context`.
2. Tool embeds the question → Qdrant FAQ search → stores Q/A blocks on `deps.faq_contexts`.
3. Service calls `light_reply.write_faq_reply` (`FAQ_REPLY_MODEL`, no tools).
4. On LLM failure, falls back to the first snippet’s `A:` line.
5. Payload:

```json
{
  "explanation": "..."
}
```

### C) No tool (greeting, off-topic decline, etc.)

1. Router finishes with `NormalResponse(explanation=...)`.
2. Service returns that text as-is.

---

## Why `AgentDeps` exists

`AgentDeps` is shared state for **one HTTP request**: tools write results into it; the service reads those results and decides what to do next.

| Field | Set by | Meaning |
|--------|--------|---------|
| `http_client` | service | Shared async HTTP client |
| `search_was_called` | `search_properties` | Search path; stop router |
| `properties` | `search_properties` | Listing cards for the API |
| `faq_contexts` | `retrieve_context` | Q/A snippets for the FAQ reply LLM |

After every router step, the service checks these flags. If a tool filled them, we **early-exit** (stop the loop) and call the light-reply helper. That pattern is the main “clever” bit juniors should learn first — see `_run_router_then_reply` in `Web/agent/services/agent_service.py`.

---

## Folders

```text
ai/
  README.md                 ← you are here (English)
  README.fa.md              Persian version
  config.py                 models, URLs, logging flags
  http_client.py            shared async httpx client
  agent_factory/
    factory.py              builds the router Agent
    system_prompts/
      router_system.txt     tool-routing instructions
      business_context.txt  short business framing
      faq_reply_system.txt  FAQ second-pass instructions
      search_reply_system.txt  search second-pass instructions
    tools.py                search_properties, retrieve_context
    deps.py                 AgentDeps
    light_reply.py          FAQ / search second-pass LLM
    usage_logging.py        Token / cost JSONL logger
    search_params.py        Gooya filter schema (LLM-filled)
    response_types.py       NormalResponse, listing cards, …
    param_types.py          re-exports (backward compatible)
    agent_logging.py        step timings when AGENT_LOGGING=true
  embedding/                text → vector
  RAG/                      Qdrant search + lexical score (logs)
  melk_agent_script.py      dev smoke script (not production path)
```

Django side (not under `ai/`, but part of the cycle):

```text
Web/agent/
  api/views.py              HTTP POST
  services/agent_service.py orchestration + reply builders
  services/history.py       history parse / pydantic-ai messages
```

---

## Key files

| File | Role |
|------|------|
| `Web/agent/services/agent_service.py` | **Orchestrator** — read this first |
| `ai/agent_factory/factory.py` | Creates router agent |
| `ai/agent_factory/tools.py` | Tools: Gooya search + FAQ RAG |
| `ai/agent_factory/deps.py` | Per-request bag for tool results (`AgentDeps`) |
| `ai/agent_factory/light_reply.py` | Second-pass LLM: FAQ + search final sentences |
| `ai/agent_factory/usage_logging.py` | Token / cost JSONL logger |
| `ai/agent_factory/system_prompts/` | Router / FAQ / search system prompts + business context |
| `ai/config.py` | `AGENT_MODEL`, `LIGHT_REPLY_MODEL`, `FAQ_REPLY_MODEL`, URLs |

---

## Config / env

| Name | Purpose |
|------|---------|
| `GAP_GPT_API_KEY` | LLM API key (GapGPT OpenAI-compatible) |
| `AGENT_MODEL` | Router / tool-picker model (default `gpt-4o-mini`) |
| `LIGHT_REPLY_MODEL` | Property-search reply model (default `gpt-4o-mini`) |
| `FAQ_REPLY_MODEL` | FAQ reply model (default `gpt-4o`) |
| `EMBEDDING_URL` | Embedding service for FAQ |
| `QDRANT_URL` | Vector DB for FAQ |
| `AGENT_LOGGING` | `true` → step timings to console + log file |
| `AGENT_LOG_FILE` | Override log path (default `logs/agent.log`) |
| `AGENT_USAGE_LOGGING` | Token/cost JSONL (default `true`) |
| `AGENT_USAGE_LOG_FILE` | Override path (default `logs/agent_usage.jsonl`) |
| `AGENT_USAGE_SUMMARY_FILE` | Durable counters JSON (default `logs/agent_usage_summary.json`) |
| `LLM_INPUT_USD_PER_1M` | Estimated $/1M input tokens (default `0.15`) |
| `LLM_OUTPUT_USD_PER_1M` | Estimated $/1M output tokens (default `0.60`) |
| `LLM_CACHED_INPUT_USD_PER_1M` | Estimated $/1M cached input (default `0.075`) |

Docker Compose bind-mounts `./logs` into the container so usage files survive rebuilds.

---

## Token / cost usage log

Each successful agent turn appends one JSON line to `logs/agent_usage.jsonl` (router + optional second-pass / light-reply calls, estimated USD, process counters since worker start). Costs are **estimates** from the env rates above — align them with GapGPT pricing when you have it.

Also updates `logs/agent_usage_summary.json` with durable totals — in prod just open/cat that file:

```json
{
  "success_count": 42,
  "by_path": { "search": 20, "faq": 10, "text": 12 },
  "total_usd": 0.0123,
  "requests_per_usd": 3414.63,
  "updated_at": "…"
}
```

Example JSONL fields: `path` (`search`/`faq`/`text`), `calls[]`, `totals`, `process`, `lifetime`.

Sum across the whole JSONL (optional):

```bash
python -c "import json; p='logs/agent_usage.jsonl'; rows=[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]; n=len(rows); u=sum(r['totals']['usd'] for r in rows); print(f'{n} requests, ${u:.6f} total, {n/u:.1f} req per $1' if u else f'{n} requests, $0')"
```

---

## Debugging a slow or wrong reply

1. Set `AGENT_LOGGING=true` and re-run one request.
2. In the log, check the timing summary:
   - `llm_model_request` → router wait
   - `call_tools[search_properties]` / `retrieve_context` → tool / network / embed
   - `faq_reply_llm` / `search_reply_llm` → final text builder
3. Confirm which path ran (`property search` vs `FAQ light reply` vs `text only` at run end).
4. Check `logs/agent_usage.jsonl` for tokens / estimated cost on that turn (and `calls[].model` for which model each call used).

---

## Mental model (one sentence)

**Router picks a tool and fills params; tools fetch data and put it on `AgentDeps`; the service stops the router and a second LLM (or the router’s short text) writes the final sentence.**
