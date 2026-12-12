import asyncio
import json
import logging
from dataclasses import dataclass
from decimal import Decimal
from datetime import datetime, timedelta, timezone
from typing import Any, Callable
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from solomon_chat.ai.factory import get_ai_provider
from solomon_chat.api.dependencies import get_current_user
from solomon_chat.application.services.chat import (
    AIProviderTimeoutError,
    ChatService,
)
from solomon_chat.config.settings import Settings, get_settings
from solomon_chat.data.database import get_db
from solomon_chat.data.models import MessageRecord, UsageRecord
from solomon_chat.data.repositories.conversations import ConversationRepository
from solomon_chat.data.repositories.messages import MessageRepository
from solomon_chat.data.repositories.usage import UsageRepository
from solomon_chat.schemas.chat import ChatResponse, MessageCreate, MessageResponse

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/conversations", tags=["messages"])


def _provider_error_metadata(exc: Exception) -> tuple[int | None, str | int | None]:
    """Return safe upstream error identifiers without logging exception text."""
    status_code = getattr(exc, "status_code", None)
    if not isinstance(status_code, int):
        response = getattr(exc, "response", None)
        candidate = getattr(response, "status_code", None)
        status_code = candidate if isinstance(candidate, int) else None

    provider_code = getattr(exc, "code", None)
    if not isinstance(provider_code, (str, int)):
        provider_code = None
    elif isinstance(provider_code, str):
        provider_code = provider_code[:64]
    return status_code, provider_code


def _provider_stream_error_message(status_code: int | None) -> str:
    """Translate upstream failures into safe, actionable chat messages."""
    if status_code == 429:
        return (
            "The AI provider is rate-limiting requests or its API quota is exhausted. "
            "Wait a little and try again. If this continues, check your provider API quota and billing."
        )
    if status_code == 503:
        return "The AI provider is temporarily unavailable. Please try again shortly."
    if status_code in {401, 403}:
        return "The AI provider rejected its API credentials or permissions. Please check the provider configuration."
    if status_code in {500, 502, 504}:
        return "The AI provider had a temporary server problem. Please try again shortly."
    return "AI response interrupted. Please try again."


def estimate_cost_usd(
    input_tokens: int | None,
    output_tokens: int | None,
    settings: Settings,
) -> Decimal | None:
    if (
        input_tokens is None
        or output_tokens is None
        or settings.input_cost_per_million_usd is None
        or settings.output_cost_per_million_usd is None
    ):
        return None

    total = (
        Decimal(input_tokens) * settings.input_cost_per_million_usd
        + Decimal(output_tokens) * settings.output_cost_per_million_usd
    )
    return total / Decimal(1_000_000)


def build_context(conversation, new_content: str) -> list[dict[str, str]]:
    context = [
        {"role": message.role, "content": message.content}
        for message in conversation.messages[-20:]
    ]
    context.append({"role": "user", "content": new_content})
    return context


def enforce_usage_limits(
    repository: UsageRepository,
    user_id: str,
    input_chars: int,
    settings: Settings,
) -> None:
    now = datetime.now(timezone.utc)
    minute_ago = now - timedelta(minutes=1)
    day_ago = now - timedelta(days=1)

    if repository.count_since(user_id, minute_ago) >= settings.max_requests_per_minute:
        raise HTTPException(status_code=429, detail="Request limit reached. Try again in one minute.")

    if repository.count_since(user_id, day_ago) >= settings.max_daily_requests:
        raise HTTPException(status_code=429, detail="Daily request limit reached.")

    used_chars = repository.input_chars_since(user_id, day_ago)
    if used_chars + input_chars > settings.max_daily_input_chars:
        raise HTTPException(status_code=429, detail="Daily input limit reached.")

    if settings.max_daily_estimated_cost_usd is not None:
        spent, unavailable_cost = repository.cost_summary_since(
            user_id, day_ago
        )
        if unavailable_cost:
            raise HTTPException(
                status_code=503,
                detail="Daily cost limit cannot be enforced because prior usage has no cost estimate.",
            )
        if spent >= settings.max_daily_estimated_cost_usd:
            raise HTTPException(
                status_code=429, detail="Daily estimated cost limit reached."
            )


def create_usage_attempt(
    repository: UsageRepository,
    user_id: str,
    provider,
    context: list[dict[str, str]],
) -> UsageRecord:
    return repository.add(UsageRecord(
        id=str(uuid4()),
        user_id=user_id,
        provider=provider.name,
        model=provider.model,
        input_chars=sum(len(item["content"]) for item in context),
        output_chars=0,
        status="started",
    ))


@dataclass(frozen=True)
class _PreparedTurn:
    """Everything a send/stream request needs after validation and bookkeeping."""

    conversation_id: str
    content: str
    context: list[dict[str, str]]
    provider: Any
    usage_attempt: UsageRecord
    usage_repository: UsageRepository


def _prepare_turn(
    db: Session,
    user_id: str,
    conversation_id: str,
    raw_content: str,
    settings: Settings,
    provider_factory: Callable[[], Any],
    *,
    save_user_message: bool,
) -> _PreparedTurn:
    """Validate a chat turn and record the usage attempt.

    This function is synchronous on purpose: it only talks to the database, so
    routes run it with ``run_in_threadpool``. Calling it directly inside an
    ``async def`` route would block the event loop (and every other request)
    while each query runs.
    """
    content = raw_content.strip()
    if len(content) > settings.max_message_chars:
        raise HTTPException(status_code=413, detail="Message is too long")

    conversation = ConversationRepository(db).get_for_user(conversation_id, user_id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if len(conversation.messages) + 2 > settings.max_messages_per_conversation:
        raise HTTPException(status_code=409, detail="Conversation message limit reached")

    context = build_context(conversation, content)
    usage_repository = UsageRepository(db)
    input_chars = sum(len(item["content"]) for item in context)
    enforce_usage_limits(usage_repository, user_id, input_chars, settings)

    try:
        provider = provider_factory()
    except Exception as exc:
        logger.warning(
            "AI provider initialization failed: provider=%s error_type=%s",
            settings.ai_provider, type(exc).__name__,
        )
        raise HTTPException(status_code=503, detail="AI provider is not configured") from exc

    usage_attempt = create_usage_attempt(usage_repository, user_id, provider, context)
    if save_user_message:
        MessageRepository(db).add_one(MessageRecord(
            id=str(uuid4()), conversation_id=conversation.id, role="user", content=content
        ))
    return _PreparedTurn(
        conversation_id=conversation.id,
        content=content,
        context=context,
        provider=provider,
        usage_attempt=usage_attempt,
        usage_repository=usage_repository,
    )


def _save_exchange(
    db: Session,
    turn: _PreparedTurn,
    answer: str,
    input_tokens: int | None,
    output_tokens: int | None,
    settings: Settings,
) -> tuple[MessageRecord, MessageRecord]:
    """Persist a finished non-streaming exchange and close its usage record."""
    user_message = MessageRecord(
        id=str(uuid4()), conversation_id=turn.conversation_id, role="user", content=turn.content
    )
    assistant_message = MessageRecord(
        id=str(uuid4()), conversation_id=turn.conversation_id, role="assistant", content=answer
    )
    MessageRepository(db).add_pair(user_message, assistant_message)
    turn.usage_repository.finish(
        turn.usage_attempt,
        status="success",
        output_chars=len(answer),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=estimate_cost_usd(input_tokens, output_tokens, settings),
    )
    return user_message, assistant_message


def _save_stream_result(
    db: Session,
    turn: _PreparedTurn,
    answer: str,
    input_tokens: int | None,
    output_tokens: int | None,
    settings: Settings,
) -> MessageRecord:
    """Persist the assistant half of a finished stream and close its usage record."""
    assistant_message = MessageRecord(
        id=str(uuid4()), conversation_id=turn.conversation_id,
        role="assistant", content=answer,
    )
    MessageRepository(db).add_one(assistant_message)
    turn.usage_repository.finish(
        turn.usage_attempt,
        status="success",
        output_chars=len(answer),
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=estimate_cost_usd(input_tokens, output_tokens, settings),
    )
    return assistant_message


@router.get("/{conversation_id}/messages", response_model=list[MessageResponse])
def list_messages(
    conversation_id: str,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    conversation = ConversationRepository(db).get_for_user(conversation_id, user.id)
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return conversation.messages


@router.post("/{conversation_id}/messages", response_model=ChatResponse)
async def send_message(
    conversation_id: str,
    payload: MessageCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    settings = get_settings()
    turn = await run_in_threadpool(
        _prepare_turn, db, user.id, conversation_id, payload.content, settings,
        get_ai_provider, save_user_message=False,
    )

    try:
        generation = await ChatService(
            turn.provider, timeout_seconds=settings.provider_timeout_seconds
        ).reply(turn.context)
        answer = generation.text
    except AIProviderTimeoutError as exc:
        logger.warning("AI provider timed out: provider=%s", turn.provider.name)
        await run_in_threadpool(
            turn.usage_repository.finish,
            turn.usage_attempt, status="failed", error_code="ProviderTimeout",
        )
        raise HTTPException(
            status_code=504, detail="AI provider timed out. Please try again."
        ) from exc
    except Exception as exc:
        status_code, provider_code = _provider_error_metadata(exc)
        logger.warning(
            "AI provider request failed: provider=%s error_type=%s status_code=%s provider_code=%s",
            turn.provider.name, type(exc).__name__, status_code, provider_code,
        )
        await run_in_threadpool(
            turn.usage_repository.finish,
            turn.usage_attempt, status="failed", error_code=type(exc).__name__,
        )
        raise HTTPException(status_code=502, detail="AI provider request failed") from exc

    user_message, assistant_message = await run_in_threadpool(
        _save_exchange, db, turn, answer,
        generation.input_tokens, generation.output_tokens, settings,
    )
    return ChatResponse(
        conversation_id=turn.conversation_id,
        user_message=user_message,
        assistant_message=assistant_message,
        provider=turn.provider.name,
        model=turn.provider.model,
    )


@router.post("/{conversation_id}/messages/stream")
async def stream_message(
    conversation_id: str,
    payload: MessageCreate,
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
):
    settings = get_settings()
    turn = await run_in_threadpool(
        _prepare_turn, db, user.id, conversation_id, payload.content, settings,
        get_ai_provider, save_user_message=True,
    )

    async def event_stream():
        chunks: list[str] = []
        input_tokens = None
        output_tokens = None
        saved = False
        try:
            async for event in ChatService(
                turn.provider, timeout_seconds=settings.provider_timeout_seconds
            ).stream_reply(turn.context):
                if event.text is not None:
                    chunks.append(event.text)
                    yield f"data: {json.dumps({'delta': event.text})}\n\n"
                if event.input_tokens is not None:
                    input_tokens = event.input_tokens
                if event.output_tokens is not None:
                    output_tokens = event.output_tokens

            assistant_message = await run_in_threadpool(
                _save_stream_result, db, turn, "".join(chunks),
                input_tokens, output_tokens, settings,
            )
            saved = True
            yield f"data: {json.dumps({'done': True, 'message_id': assistant_message.id})}\n\n"
        except asyncio.CancelledError:
            logger.info("AI provider stream cancelled: provider=%s", turn.provider.name)
            if not saved:
                # Deliberately synchronous: once this task is cancelled, any further
                # `await` would be cancelled again before the query could run. It is a
                # single short UPDATE, so blocking briefly here is the safer trade-off.
                turn.usage_repository.finish(
                    turn.usage_attempt, status="failed", error_code="StreamCancelled"
                )
            raise
        except AIProviderTimeoutError:
            logger.warning("AI provider stream timed out: provider=%s", turn.provider.name)
            await run_in_threadpool(
                turn.usage_repository.finish,
                turn.usage_attempt, status="failed", error_code="ProviderTimeout",
            )
            yield f"data: {json.dumps({'error': 'AI provider timed out. Please try again.'})}\n\n"
        except Exception as exc:
            status_code, provider_code = _provider_error_metadata(exc)
            logger.warning(
                "AI provider stream failed: provider=%s error_type=%s status_code=%s provider_code=%s",
                turn.provider.name, type(exc).__name__, status_code, provider_code,
            )
            await run_in_threadpool(
                turn.usage_repository.finish,
                turn.usage_attempt, status="failed", error_code=type(exc).__name__,
            )
            yield f"data: {json.dumps({'error': _provider_stream_error_message(status_code)})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
