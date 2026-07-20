from fastapi import APIRouter, Depends, HTTPException

from app.api.dependencies import agent_service
from app.schemas.message import HistoryMessage, MessageCreate, MessageResponse

router = APIRouter(prefix="/sessions/{session_id}", tags=["messages"])


@router.get("/messages", response_model=list[HistoryMessage])
async def history(session_id: int, service=Depends(agent_service)):
    try:
        return await service.history(session_id)
    except ValueError as error:
        if str(error) == "SESSION_NOT_FOUND":
            raise HTTPException(status_code=404, detail={"code": "SESSION_NOT_FOUND", "message": "会话不存在。"})
        raise


@router.post("/messages", response_model=MessageResponse)
async def send_message(session_id: int, payload: MessageCreate, service=Depends(agent_service)):
    try:
        return await service.send_message(session_id, payload.content.strip())
    except ValueError as error:
        if str(error) == "SESSION_NOT_FOUND":
            raise HTTPException(status_code=404, detail={"code": "SESSION_NOT_FOUND", "message": "会话不存在。"})
        raise
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail={"code": "AGENT_ERROR", "message": f"Agent 暂时无法完成请求：{error}"},
        ) from error
