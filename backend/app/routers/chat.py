from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlmodel import Session

from app.agents.orchestrator import stream_tutor_response
from app.db.database import get_session
from app.db.models import PracticeSession
from app.schemas.api import ChatRequest

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
async def tutor_chat(req: ChatRequest, db: Session = Depends(get_session)) -> StreamingResponse:
    ps = db.get(PracticeSession, req.session_id)
    if ps is None:
        raise HTTPException(status_code=404, detail="Session not found")

    generator = stream_tutor_response(db=db, req=req, practice_session=ps)
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )

