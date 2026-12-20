import json
import random
import uuid
from collections.abc import AsyncGenerator
from pathlib import Path
from typing import Any

from openai import AsyncOpenAI
from sqlmodel import Session, select

from app.config import settings
from app.db.models import Attempt, ChatMessage, PendingQuestion, PracticeSession, utc_now
from app.generators import get_distractor_label, get_generator
from app.schemas.api import ChatRequest
from app.schemas.question import Question

AGENTS_DIR = Path(__file__).resolve().parent


def _sse_event(event: str, payload: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def load_persona_prompt(subject: str) -> str:
    filename = f"{subject}.skills.md" if subject in ("maths", "english", "vr", "nvr") else "maths.skills.md"
    path = AGENTS_DIR / filename
    return path.read_text(encoding="utf-8")


def _compact_question_context(q: Question, wrong_attempt: Attempt | None = None) -> dict[str, Any]:
    distractor_map = {
        opt.id: opt.distractor_tag for opt in q.options if opt.distractor_tag is not None
    }
    ctx: dict[str, Any] = {
        "question_id": q.id,
        "skill_id": q.skill_id,
        "subject": q.subject,
        "year_band": q.year_band,
        "difficulty": q.difficulty,
        "correct_answer": q.answer,
        "rule_summary": q.rule_summary,
        "hints": q.hints,
        "explanation": q.explanation,
        "distractors": distractor_map,
    }
    if wrong_attempt is not None:
        ctx["learner_wrong_response"] = wrong_attempt.learner_response
        ctx["learner_distractor_tag"] = wrong_attempt.distractor_tag
        ctx["learner_distractor_label"] = get_distractor_label(wrong_attempt.distractor_tag)
    return ctx


def _build_deterministic_fallback_text(
    req: ChatRequest, question: Question | None, wrong_attempt: Attempt | None
) -> str:
    if question is None:
        return "Tap 'Next Question' to start a new Year 4 puzzle, and click 'Need a hint?' whenever you'd like a nudge!"

    if req.action == "hint":
        idx = min(max(req.hint_level, 1) - 1, len(question.hints) - 1)
        prefix = f"Hint {req.hint_level}: "
        return prefix + question.hints[idx]

    if req.action == "explain_mistake":
        parts = []
        if wrong_attempt and wrong_attempt.distractor_tag:
            label = get_distractor_label(wrong_attempt.distractor_tag)
            if label:
                parts.append(f"Watch out for this common slip: {label}.")
        parts.append(question.explanation)
        return " ".join(parts)

    # freeform fallback without API key
    return (
        f"Here is the key rule to remember: {question.rule_summary} "
        f"(Add an LLM_API_KEY in .env to unlock open-ended AI tutoring chat.)"
    )


def _chunk_text(text: str, words_per_chunk: int = 4) -> list[str]:
    words = text.split(" ")
    chunks: list[str] = []
    for i in range(0, len(words), words_per_chunk):
        piece = " ".join(words[i : i + words_per_chunk])
        if i + words_per_chunk < len(words):
            piece += " "
        chunks.append(piece)
    return chunks


def _persist_chat_turn(
    db: Session,
    session_id: str,
    question_id: str | None,
    user_text: str,
    assistant_text: str,
) -> None:
    db.add(
        ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session_id,
            question_id=question_id,
            role="user",
            content=user_text,
            created_at=utc_now(),
        )
    )
    db.add(
        ChatMessage(
            id=str(uuid.uuid4()),
            session_id=session_id,
            question_id=question_id,
            role="assistant",
            content=assistant_text,
            created_at=utc_now(),
        )
    )
    db.commit()


def create_openai_client() -> AsyncOpenAI:
    return AsyncOpenAI(
        api_key=settings.llm_api_key,
        base_url=settings.llm_base_url,
        timeout=20.0,
    )


async def stream_tutor_response(
    db: Session,
    req: ChatRequest,
    practice_session: PracticeSession,
    client_factory=None,
) -> AsyncGenerator[str, None]:
    """Orchestrate Socratic tutoring with deterministic side-channel tool execution and offline fallback."""
    question: Question | None = None
    wrong_attempt: Attempt | None = None

    if req.question_id:
        pending = db.get(PendingQuestion, req.question_id)
        if pending is not None:
            question = Question.model_validate_json(pending.question_json)
        latest_attempt = db.exec(
            select(Attempt)
            .where(Attempt.session_id == req.session_id, Attempt.question_id == req.question_id)
            .order_by(Attempt.created_at.desc())
        ).first()
        if latest_attempt is not None:
            if question is None:
                question = Question.model_validate_json(latest_attempt.question_snapshot_json)
            if not latest_attempt.is_correct:
                wrong_attempt = latest_attempt

    subject = (
        question.subject
        if question is not None
        else (practice_session.subject_filter if practice_session.subject_filter != "all" else "maths")
    )

    user_prompt = req.message or (
        f"Please give me Hint {req.hint_level} for this question."
        if req.action == "hint"
        else (
            "Please explain my mistake gently and help me understand the rule."
            if req.action == "explain_mistake"
            else "Can you help me with this question?"
        )
    )

    # Deterministic offline fallback when LLM is not configured
    if not settings.llm_configured:
        fallback = _build_deterministic_fallback_text(req, question, wrong_attempt)
        for chunk in _chunk_text(fallback):
            yield _sse_event("tutor_token", {"delta": chunk})
        _persist_chat_turn(db, req.session_id, req.question_id, user_prompt, fallback)
        yield _sse_event("done", {"source": "deterministic_fallback"})
        return

    # Build LLM messages with persona + compact server-side context + recent history
    persona = load_persona_prompt(subject)
    system_parts = [persona, f"\nSession Year Band: {practice_session.year_band}."]
    if question is not None:
        ctx = _compact_question_context(question, wrong_attempt)
        system_parts.append(
            "\nActive Question Context (internal coaching metadata; NEVER dump raw JSON or reveal answer on Hint 1/2):\n"
            + json.dumps(ctx, ensure_ascii=False)
        )

    messages: list[dict[str, Any]] = [{"role": "system", "content": "\n".join(system_parts)}]

    history_rows = list(
        db.exec(
            select(ChatMessage)
            .where(
                ChatMessage.session_id == req.session_id,
                ChatMessage.question_id == req.question_id,
            )
            .order_by(ChatMessage.created_at.asc())
        ).all()
    )
    for row in history_rows[-6:]:
        messages.append({"role": row.role, "content": row.content})
    messages.append({"role": "user", "content": user_prompt})

    from app.agents.tool_schemas import get_tutor_tools

    try:
        client = (client_factory or create_openai_client)()
        use_tools = req.action in ("freeform", "generate_english")
        create_kwargs: dict[str, Any] = {
            "model": settings.llm_model,
            "messages": messages,
            "temperature": 0.4,
            # Generous cap so reasoning/thinking models (e.g. Gemini 2.5 / o-series via LiteLLM)
            # never exhaust the token budget on internal thoughts and truncate the visible reply.
            "max_tokens": 1024,
        }
        if use_tools:
            create_kwargs["tools"] = get_tutor_tools()
            create_kwargs["tool_choice"] = "auto"

        # First pass: handle tool call (if enabled) or direct coaching response
        completion = await client.chat.completions.create(**create_kwargs)
        choice = completion.choices[0]
        msg = choice.message
        finish_reason = getattr(choice, "finish_reason", None)

        if use_tools and getattr(msg, "tool_calls", None):
            messages.append(
                {
                    "role": "assistant",
                    "content": msg.content or "",
                    "tool_calls": [tc.model_dump() for tc in msg.tool_calls],
                }
            )
            for tc in msg.tool_calls:
                if tc.function.name == "generate_question":
                    args = json.loads(tc.function.arguments or "{}")
                    skill_id = args["skill_id"]
                    diff = int(args.get("difficulty", 1))
                    seed = random.randint(1, 10_000_000)
                    gen_fn = get_generator(skill_id)
                    new_q = gen_fn(diff, seed, None)
                    # Override ID with unique per-delivery UUID so pending_questions never collides
                    new_q = new_q.model_copy(update={"id": str(uuid.uuid4())})
                    db.add(
                        PendingQuestion(
                            question_id=new_q.id,
                            session_id=req.session_id,
                            skill_id=new_q.skill_id,
                            question_json=new_q.model_dump_json(),
                            created_at=utc_now(),
                        )
                    )
                    db.commit()
                    # Side-channel: emit sanitized Question immediately to UI
                    yield _sse_event("question", new_q.sanitize_for_client())
                    summary = _compact_question_context(new_q)
                    messages.append(
                        {
                            "role": "tool",
                            "tool_call_id": tc.id,
                            "content": json.dumps(summary, ensure_ascii=False),
                        }
                    )

            # Second pass: stream brief coaching text
            stream = await client.chat.completions.create(
                model=settings.llm_model,
                messages=messages,
                temperature=0.4,
                max_tokens=1024,
                stream=True,
            )
            collected: list[str] = []
            async for chunk in stream:
                if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                    delta = chunk.choices[0].delta.content
                    collected.append(delta)
                    yield _sse_event("tutor_token", {"delta": delta})
            full_reply = "".join(collected).strip() or "Give this new puzzle a go—ask for a hint anytime!"
            _persist_chat_turn(db, req.session_id, req.question_id, user_prompt, full_reply)
            yield _sse_event("done", {"source": "llm"})
            return

        # No tool call: guard against reasoning-model length truncation before streaming
        text_reply = (msg.content or "").strip()
        is_truncated = finish_reason == "length" or len(text_reply) < 12
        source = "llm"
        if not text_reply or is_truncated:
            text_reply = _build_deterministic_fallback_text(req, question, wrong_attempt)
            source = "deterministic_fallback"
        for piece in _chunk_text(text_reply):
            yield _sse_event("tutor_token", {"delta": piece})
        _persist_chat_turn(db, req.session_id, req.question_id, user_prompt, text_reply)
        yield _sse_event("done", {"source": source})
    except Exception as exc:
        # Graceful fallback on any upstream LLM network/auth/timeout error
        fallback = _build_deterministic_fallback_text(req, question, wrong_attempt)
        yield _sse_event("error", {"message": str(exc), "fallback_used": True})
        for piece in _chunk_text(fallback):
            yield _sse_event("tutor_token", {"delta": piece})
        _persist_chat_turn(db, req.session_id, req.question_id, user_prompt, fallback)
        yield _sse_event("done", {"source": "deterministic_fallback"})

