from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import agent_service
from app.schemas.session import SessionCreate, SessionDetail, SessionResponse
from app.services import session_service

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(payload: SessionCreate):
    return session_service.create_session(payload)


@router.get("", response_model=list[SessionResponse])
def list_sessions():
    return session_service.list_sessions()


@router.get("/{session_id}", response_model=SessionDetail)
async def get_session(session_id: int, service=Depends(agent_service)):
    session = session_service.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail={"code": "SESSION_NOT_FOUND", "message": "会话不存在。"})
    session.message_count = len(await service.history(session_id))
    return session


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(session_id: int, service=Depends(agent_service)):
    if session_service.get_session(session_id) is None:
        raise HTTPException(status_code=404, detail={"code": "SESSION_NOT_FOUND", "message": "会话不存在。"})
    await service.delete_thread(session_id)
    session_service.delete_session(session_id)
