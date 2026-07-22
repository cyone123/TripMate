# AGENTS.md

## What this is

TripMate is a travel planning application powered by an AI Agent: a FastAPI + LangGraph backend serving both a Vue 3 and a PyQt5 frontend. The application uses configured LLM, embedding, travel (Amap), and Chroma services. The repo is structured as a student course project with `STUDENT TODO N` markers embedded in the code (see `app/agent/graph.py`, `app/agent/tools/__init__.py`).

## Commands

Backend (run from `backend/`):
```powershell
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000   # health check at /api/health
pytest -q                                    # all deterministic unit tests
pytest tests/test_tools.py -q                # single file
pytest tests/test_agent_flow.py::test_name -q # single test
```
Frontend (run from `frontend/`):
```powershell
npm install
npm run dev      # http://localhost:5173, proxies to :8000/api
npm run build
```
Qt desktop frontend (run from `qt-frontend/`):
```powershell
pip install -r requirements.txt
python -m tripmate_qt
$env:QT_QPA_PLATFORM = "offscreen"; pytest -q
```
Config: copy `backend/.env.example` to `backend/.env`. Configure `OPENAI_API_KEY` (and optional `OPENAI_BASE_URL`), embedding credentials, travel service URLs, and Chroma before starting the application.

## Architecture

**App startup (`app/main.py::lifespan`)** — The FastAPI lifespan context wires everything and is the only place the agent is built: ensure runtime dirs → `init_db()` → build `KnowledgeRetriever` → `load_travel_tools(settings)` → open `checkpointer_context` → `build_agent(...)` → construct `AgentService`. The resulting objects live on `app.state` (`agent`, `checkpointer`, `agent_service`, `travel_tool_provider`). The agent and checkpointer only exist *inside* the `async with checkpointer_context(...)` block; closing the app tears them down.

**Agent (`app/agent/graph.py`)** — `build_agent` constructs a `langchain.agents.create_agent` with `ChatOpenAI`, `response_format=AgentResponse`, the travel and RAG tools, and a SQLite checkpointer. Provider credentials and dependencies are required; initialization errors are surfaced to the application.

**Travel tool provider (`app/agent/travel_provider.py`)** — `TRAVEL_TOOL_PROVIDER` selects the travel tool backend: `mcp` (Amap MCP, the default via `AMAP_MCP_URL`) or `api` (Amap Web REST APIs). `load_travel_tools(settings)` resolves this at startup and returns the concrete tool list handed to `build_agent`. Keep `travel_provider`'s credential-redaction (`_redact` / `_SENSITIVE_FIELDS`) intact — it scrubs Amap keys before they reach logs.

**Thread = session_id** — The API layer (`app/services/agent_service.py::_config`) passes `configurable.thread_id = str(session_id)` into every `invoke`, and LangGraph keys checkpoints the same way. Never hardcode thread_id. `delete_thread` cleans LangGraph checkpoints when a session is removed.

**Per-session locking** — `AgentService.send_message` / `stream_message` hold an `asyncio.Lock` keyed by `session_id` for the whole turn. This serializes turns within a session so checkpoints and `session_messages` writes don't interleave; it is *not* a global lock, so concurrent sessions still run in parallel.

**Streaming lifecycle (`AgentService._stream_message_locked`)** — Streamed turns emit `status` events for `on_tool_start`/`on_tool_end` (LangGraph v2 event schema, deliberately chosen so provider-specific message chunk shapes never reach either frontend) plus a final `message` event. Tool labels come from `_tool_label`. A test double without `astream_events` falls back to `ainvoke`.

**Three persistence stores, distinct purposes** (the part that needs multiple files to grasp):
- `data/tripmate.db` — app DB: `session_messages` table is the source of truth for the UI chat history and itinerary cards. The frontend does **not** rely on LangGraph's `AIMessage.content` shape.
- `data/checkpoints.db` — LangGraph `SqliteSaver` for multi-turn Agent memory.
- `data/chroma/` — Chroma vector store for RAG using the configured embedding service.

`AgentService._ensure_projection` / `_reconstruct_legacy_history` backfill `session_messages` from old LangGraph checkpoints when a session predates the projection table — this migration path exists, so don't assume history always comes from the table.

**Turn integrity** — `_require_fresh_response` compares the `structured_response` channel version before/after a turn to reject stale/empty structured outputs (raises `AgentOutputError`); `_rollback_failed_turn` removes the user message and any new Agent messages (`RemoveMessage`) on cancel/error so a failed turn doesn't pollute history. Edits to persistence or streaming must preserve both.

**Response normalization (`app/agent/output_parser.py`)** — `parse_agent_response` turns LangGraph structured output and model messages into an `AgentResponse` before persistence and API response.

**RAG (`app/agent/rag/`)** — `KnowledgeRetriever` wraps Chroma with the configured OpenAI-compatible embeddings. The `retrieve_travel_knowledge` tool is registered on the agent and its result reaches the model as a tool message. `load_markdown_documents` (`rag/documents.py`) ingests `*.md` from `data/knowledge`. Keep the collection and embedding model configuration consistent when changing RAG.

**Structured output contract (`app/schemas/itinerary.py`)** — `AgentResponse.type` is `Literal["text", "question", "itinerary"]`; `plan: TravelPlan | None` carries the `ItineraryDay`/`ItineraryItem` tree the frontend renders. The Vue `ItineraryDayCard` binds to these fields, so any new field must complete the whole chain: backend generation → API response → Vue rendering.

**Frontend layout (`frontend/src/`)** — `views/TravelWorkspace.vue` composes the workspace; `components/` (ChatPanel, MessageBubble, MessageComposer, SessionSidebar, ItineraryPanel, ItineraryDayCard) are reusable; `composables/useTravelSession.js` owns session/message/loading/error state; `api/` wraps fetch. API base is `VITE_API_BASE_URL` (default `http://localhost:8000/api`). Composition API + `<script setup>` throughout. Frontend renders assistant content with `markdown-it` + `dompurify`.

**Qt desktop (`qt-frontend/tripmate_qt/`)** — `ApiClient` uses asynchronous `QNetworkAccessManager`; `TravelSessionController` owns session/message/plan state and request generations; views render controller signals only. It uses the same public `/api` contract as Vue, never imports backend modules or reads the databases directly. Configure `TRIPMATE_API_BASE_URL`, `TRIPMATE_REQUEST_TIMEOUT_MS`, and `TRIPMATE_THEME` via `qt-frontend/.env` or environment variables.

## Conventions

- Python: 4-space indent, type hints on public functions, `snake_case` modules/functions, `PascalCase` Pydantic models. Keep route handlers thin; orchestration lives in `services/`.
- Vue: `<script setup>`, PascalCase component files, camelCase JS vars.
- Qt: keep widgets free of HTTP/JSON logic; add deterministic tests in `qt-frontend/tests/`. Use `QMainWindow` as the workspace host; apply Fluent theming through `qfluentwidgets` rather than inheriting `FluentWindow`.
- Log via `log_event(...)` for Agent/tool/RAG/checkpointer events; never log API keys, raw credentials, or unbounded document contents.
- Tests in `backend/tests/test_*.py` must be deterministic — isolate external providers with test doubles, never call live LLM, embedding, or travel APIs.
- Don't commit `data/` DBs or Chroma files (the `data/` paths are relative to `backend/`).
- Conventional Commits: `feat:`/`fix:`/`refactor:`/`docs:` + imperative summary.
