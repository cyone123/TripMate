from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.agent.checkpointer import checkpointer_context
from app.agent.graph import build_agent
from app.agent.travel_provider import load_travel_tools
from app.agent.rag import KnowledgeRetriever
from app.api import health, messages, sessions
from app.core.config import ensure_runtime_dirs, settings
from app.core.logging import configure_logging, get_logger, log_event
from app.db.database import init_db
from app.services.agent_service import AgentService


logger = get_logger(__name__)
configure_logging()


@asynccontextmanager
async def lifespan(app: FastAPI):
    log_event(logger, "APP_STARTUP", app_env=settings.app_env, log_level=settings.log_level)
    ensure_runtime_dirs()
    init_db()
    retriever = KnowledgeRetriever(settings.chroma_path, settings.knowledge_path)
    travel_provider = await load_travel_tools(settings)
    async with checkpointer_context(settings.checkpoint_db_path) as checkpointer:
        agent = build_agent(settings, checkpointer, retriever, travel_provider.tools)
        app.state.settings = settings
        app.state.checkpointer = checkpointer
        app.state.agent = agent
        app.state.travel_tool_provider = travel_provider
        app.state.agent_service = AgentService(agent, checkpointer, settings.max_history_messages)
        log_event(
            logger,
            "APP_READY",
            agent_type=type(agent).__name__,
            checkpointer_type=type(checkpointer).__name__,
            chroma_path=settings.chroma_path,
        )
        yield
    log_event(logger, "APP_SHUTDOWN")


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(health.router, prefix="/api")
app.include_router(sessions.router, prefix="/api")
app.include_router(messages.router, prefix="/api")


@app.get("/")
def root():
    return {"name": settings.app_name, "docs": "/docs"}
