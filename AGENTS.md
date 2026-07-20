# AGENTS.md

## What this is

TripMate is the starter template for an AI Agent course project: a FastAPI + LangGraph backend serving a Vue 3 frontend. The application uses configured LLM, embedding, travel, and Chroma services; code is littered with `STUDENT TODO N` markers that point to pieces students must fill in. When editing such a file, preserve the TODO comment unless explicitly asked to remove it.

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

**Agent (`app/agent/graph.py`)** — `build_agent` constructs a `langchain.agents.create_agent` with `ChatOpenAI`, `response_format=AgentResponse`, the travel and RAG tools, and a SQLite checkpointer. Provider credentials and dependencies are required; initialization errors are surfaced to the application.

**Thread = session_id** — The API layer (`app/services/agent_service.py::_config`) passes `configurable.thread_id = str(session_id)` into every `invoke`, and LangGraph keys checkpoints the same way. Never hardcode thread_id. `delete_thread` cleans LangGraph checkpoints when a session is removed.

**Three persistence stores, distinct purposes** (the part that needs multiple files to grasp):
- `data/tripmate.db` — app DB: `session_messages` table is the source of truth for the UI chat history and itinerary cards. The frontend does **not** rely on LangGraph's `AIMessage.content` shape.
- `data/checkpoints.db` — LangGraph `SqliteSaver` for multi-turn Agent memory.
- `data/chroma/` — Chroma vector store for RAG using the configured embedding service.

`AgentService._ensure_projection` / `_reconstruct_legacy_history` backfill `session_messages` from old LangGraph checkpoints when a session predates the projection table — this migration path exists, so don't assume history always comes from the table.

**Response normalization (`app/agent/output_parser.py`)** — `parse_agent_response` turns LangGraph structured output and model messages into an `AgentResponse` before persistence and API response.

**RAG (`app/agent/rag/`)** — `KnowledgeRetriever` wraps Chroma with the configured OpenAI-compatible embeddings. The `retrieve_travel_knowledge` tool is registered on the agent and its result reaches the model as a tool message. Keep the collection and embedding model configuration consistent when changing RAG.

**Structured output contract (`app/schemas/itinerary.py`)** — `AgentResponse.type` is `Literal["text", "question", "itinerary"]`; `plan: TravelPlan | None` carries the `ItineraryDay`/`ItineraryItem` tree the frontend renders. The Vue `ItineraryDayCard` binds to these fields, so any new field must complete the whole chain: backend generation → API response → Vue rendering (per TODO 4).

**Frontend layout (`frontend/src/`)** — `views/TravelWorkspace.vue` composes the workspace; `components/` (ChatPanel, MessageBubble, MessageComposer, SessionSidebar, ItineraryPanel, ItineraryDayCard) are reusable; `composables/useTravelSession.js` owns session/message/loading/error state; `api/` wraps fetch. API base is `VITE_API_BASE_URL` (default `http://localhost:8000/api`). Composition API + `<script setup>` throughout.

**Qt desktop (`qt-frontend/tripmate_qt/`)** — `ApiClient` uses asynchronous `QNetworkAccessManager`; `TravelSessionController` owns session/message/plan state and request generations; views render controller signals only. It uses the same public `/api` contract as Vue, never imports backend modules or reads the databases directly. Configure `TRIPMATE_API_BASE_URL`, `TRIPMATE_REQUEST_TIMEOUT_MS`, and `TRIPMATE_THEME` via `qt-frontend/.env` or environment variables.

## Conventions

- Python: 4-space indent, type hints on public functions, `snake_case` modules/functions, `PascalCase` Pydantic models. Keep route handlers thin; orchestration lives in `services/`.
- Vue: `<script setup>`, PascalCase component files, camelCase JS vars.
- Qt: keep widgets free of HTTP/JSON logic; add deterministic tests in `qt-frontend/tests/`. Use `QMainWindow` as the workspace host; apply Fluent theming through `qfluentwidgets` rather than inheriting `FluentWindow`.
- Log via `log_event(...)` for Agent/tool/RAG/checkpointer events; never log API keys, raw credentials, or unbounded document contents.
- Tests in `backend/tests/test_*.py` must be deterministic — isolate external providers with test doubles, never call live LLM, embedding, or travel APIs.
- Don't commit `data/` DBs or Chroma files.
- Conventional Commits: `feat:`/`fix:`/`refactor:`/`docs:` + imperative summary.
