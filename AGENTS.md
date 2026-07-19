# AGENTS.md

## What this is

TripMate is the starter template for an AI Agent course project: a FastAPI + LangGraph backend serving a Vue 3 frontend, with a mix of real-LLM and deterministic Mock paths so the app runs offline in a classroom. The repo ships both a student task spec (`学生项目说明文档.md`) and an answer key (`学生项目任务参考答案.md`); code is littered with `STUDENT TODO N` markers that point to pieces students must fill in. When editing such a file, preserve the TODO comment unless explicitly asked to remove it.

## Commands

Backend (run from `backend/`):
```powershell
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000   # health check at /api/health
pytest -q                                    # all tests; MOCK_MODE-backed, no live LLM/keys needed
pytest tests/test_tools.py -q                # single file
pytest tests/test_agent_flow.py::test_name -q # single test
```
Frontend (run from `frontend/`):
```powershell
npm install
npm run dev      # http://localhost:5173, proxies to :8000/api
npm run build
```
Config: copy `backend/.env.example` to `backend/.env`. Defaults use `MOCK_MODE=true` (offline). Real LLM requires `OPENAI_API_KEY` (+ optional `OPENAI_BASE_URL`); absent key falls back to Mock automatically.

## Architecture

**Two-agent strategy (`app/agent/graph.py`)** — `build_agent` chooses at startup: if `mock_mode`/`llm_mock_mode`/no API key, it returns `MockTravelAgent` (regex-based profile extraction via `_extract_profile` + `KNOWN_DESTINATIONS`, deterministic plan assembly); otherwise it builds a real `langchain.agents.create_agent` with `response_format=AgentResponse` and a SQLite `checkpointer`. If the real `ChatOpenAI` init throws (missing package/creds) it silently falls back to Mock so the class demo still runs. Both agents implement `invoke(payload, config)` returning something `parse_agent_response` can normalize.

**Thread = session_id** — The API layer (`app/services/agent_service.py::_config`) passes `configurable.thread_id = str(session_id)` into every `invoke`. Mock stores state keyed by thread_id; real LangGraph keys checkpoints the same way. Never hardcode thread_id. `delete_thread` cleans LangGraph checkpoints when a session is removed.

**Three persistence stores, distinct purposes** (the part that needs multiple files to grasp):
- `data/tripmate.db` — app DB: `session_messages` table is the source of truth for the UI chat history and itinerary cards. The frontend does **not** rely on LangGraph's `AIMessage.content` shape.
- `data/checkpoints.db` — LangGraph `SqliteSaver` (or `FallbackSqliteCheckpointer` when `langgraph-checkpoint-sqlite` is missing) for multi-turn Agent memory.
- `data/chroma/` — vector store for RAG, separate collections for real vs mock embeddings.

`AgentService._ensure_projection` / `_reconstruct_legacy_history` backfill `session_messages` from old LangGraph checkpoints when a session predates the projection table — this migration path exists, so don't assume history always comes from the table.

**Response normalization (`app/agent/output_parser.py`)** — `parse_agent_response` must turn any of {`AgentResponse` instance, dict with `structured_response`, dict with `type`/`content`, dict with `messages`, raw string} into an `AgentResponse`. Both real (structured output) and Mock (returns `AgentResponse` directly) flow through here before persistence and API response.

**RAG (`app/agent/rag/`)** — `KnowledgeRetriever` wraps Chroma. The RAG tool is `retrieve_travel_knowledge`, built by `build_knowledge_tool(retriever)` and added only to the **real** agent's tools (`build_real_agent_tools`); `MockTravelAgent` calls `retriever.retrieve` directly inside `_build_plan`. When changing RAG, verify the real agent still has the tool registered and its result reaches the model as a tool message — Mock path won't catch a broken registration. Real and mock embeddings must use separate Chroma collections; never reuse vectors across embedding modes.

**Structured output contract (`app/schemas/itinerary.py`)** — `AgentResponse.type` is `Literal["text", "question", "itinerary"]`; `plan: TravelPlan | None` carries the `ItineraryDay`/`ItineraryItem` tree the frontend renders. The Vue `ItineraryDayCard` binds to these fields, so any new field must complete the whole chain: backend generation → API response → Vue rendering (per TODO 4).

**Frontend layout (`frontend/src/`)** — `views/TravelWorkspace.vue` composes the workspace; `components/` (ChatPanel, MessageBubble, MessageComposer, SessionSidebar, ItineraryPanel, ItineraryDayCard) are reusable; `composables/useTravelSession.js` owns session/message/loading/error state; `api/` wraps fetch. API base is `VITE_API_BASE_URL` (default `http://localhost:8000/api`). Composition API + `<script setup>` throughout.

## Conventions

- Python: 4-space indent, type hints on public functions, `snake_case` modules/functions, `PascalCase` Pydantic models. Keep route handlers thin; orchestration lives in `services/`.
- Vue: `<script setup>`, PascalCase component files, camelCase JS vars.
- Log via `log_event(...)` for Agent/tool/RAG/checkpointer events; never log API keys, raw credentials, or unbounded document contents.
- Tests in `backend/tests/test_*.py` must be deterministic — use `MOCK_MODE`/stubs, never real LLM/embedding/travel API calls.
- Don't commit `data/` DBs or Chroma files.
- Conventional Commits: `feat:`/`fix:`/`refactor:`/`docs:` + imperative summary.
