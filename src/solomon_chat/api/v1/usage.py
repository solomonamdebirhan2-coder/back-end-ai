from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from solomon_chat.api.dependencies import get_current_user
from solomon_chat.config.settings import get_settings
from solomon_chat.data.database import get_db
from solomon_chat.data.repositories.usage import UsageRepository
from solomon_chat.schemas.usage import UsageSummaryResponse

router = APIRouter(prefix="/usage", tags=["usage"])


@router.get("", response_model=UsageSummaryResponse)
def get_usage_summary(
    db: Session = Depends(get_db),
    user=Depends(get_current_user),
) -> UsageSummaryResponse:
    settings = get_settings()
    repository = UsageRepository(db)
    now = datetime.now(timezone.utc)

    requests_last_minute = repository.count_since(
        user.id, now - timedelta(minutes=1)
    )
    requests_last_24_hours = repository.count_since(
        user.id, now - timedelta(hours=24)
    )
    input_chars_last_24_hours = repository.input_chars_since(
        user.id, now - timedelta(hours=24)
    )
    input_tokens, output_tokens, unavailable_token_usage = (
        repository.token_usage_since(user.id, now - timedelta(hours=24))
    )
    estimated_cost, unavailable_cost = repository.cost_summary_since(
        user.id, now - timedelta(hours=24)
    )

    return UsageSummaryResponse(
        requests_last_minute=requests_last_minute,
        requests_per_minute_limit=settings.max_requests_per_minute,
        requests_remaining_this_minute=max(
            0, settings.max_requests_per_minute - requests_last_minute
        ),
        requests_last_24_hours=requests_last_24_hours,
        daily_request_limit=settings.max_daily_requests,
        daily_requests_remaining=max(
            0, settings.max_daily_requests - requests_last_24_hours
        ),
        input_chars_last_24_hours=input_chars_last_24_hours,
        daily_input_char_limit=settings.max_daily_input_chars,
        daily_input_chars_remaining=max(
            0, settings.max_daily_input_chars - input_chars_last_24_hours
        ),
        input_tokens_reported_last_24_hours=input_tokens,
        output_tokens_reported_last_24_hours=output_tokens,
        successful_requests_without_token_usage_last_24_hours=unavailable_token_usage,
        estimated_cost_usd_reported_last_24_hours=estimated_cost,
        successful_requests_without_cost_estimate_last_24_hours=unavailable_cost,
    )
