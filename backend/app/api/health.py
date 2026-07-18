from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get("/health")
def health(request: Request):
    settings = request.app.state.settings
    return {
        "status": "ok",
        "service": settings.app_name,
        "mock_mode": settings.mock_mode,
        "checkpointer": type(request.app.state.checkpointer).__name__,
    }
