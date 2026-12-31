from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlmodel import Session

from app.agents.orchestrator import TutorAccess, stream_tutor_response
from app.db.database import get_session
from app.db.models import PendingQuestion
from app.deps import AuthContext, get_owned_session_or_404, require_auth_context
from app.routers.sessions import question_attempts
from app.schemas.api import ChatRequest
from app.security import client_key, raise_too_many
from app.services.reveal import answer_revealed

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
def tutor_chat(
    req: ChatRequest,
    request: Request,
    ctx: AuthContext = Depends(require_auth_context),
    db: Session = Depends(get_session),
) -> StreamingResponse:
    rate_key = f"{ctx.account.id}:{client_key(request)}"
    wait = request.app.state.chat_limiter.check(rate_key)
    if wait is not None:
        raise_too_many(wait, "The tutor needs a short break. Try again in a minute.")

    ps = get_owned_session_or_404(db, req.session_id, ctx.account.id)
    if ps.ended_at is None and ps.mode in ("sprint", "mock"):
        raise HTTPException(status_code=403, detail="The tutor is not available during timed sessions.")

    pending: PendingQuestion | None = None
    attempts = []
    if req.question_id:
        pending = db.get(PendingQuestion, req.question_id)
        if pending is None or pending.session_id != ps.id:
            raise HTTPException(status_code=404, detail="Question not found for this session")
        attempts = question_attempts(db, ps.id, req.question_id)

    revealed = answer_revealed(ps, attempts)

    has_wrong_attempt = any(not a.is_correct for a in attempts)
    if req.action == "explain_mistake" and not (pending and has_wrong_attempt and revealed):
        raise HTTPException(
            status_code=409,
            detail="Mistakes can be explained once the answer has been revealed.",
        )

    hints_unlocked = pending.hints_given if pending is not None else 0
    if req.action == "hint" and pending is not None:
        # Hints unlock one step at a time; asking for Hint 3 first returns Hint 1.
        level = min(req.hint_level, pending.hints_given + 1, 3)
        if level > pending.hints_given:
            pending.hints_given = level
            db.commit()
        hints_unlocked = max(hints_unlocked, level)
        req = req.model_copy(update={"hint_level": level})

    access = TutorAccess(answer_revealed=revealed, hints_unlocked=hints_unlocked)
    generator = stream_tutor_response(db=db, req=req, practice_session=ps, access=access)
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
