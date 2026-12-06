from decimal import Decimal

from pydantic import BaseModel


class UsageSummaryResponse(BaseModel):
    requests_last_minute: int
    requests_per_minute_limit: int
    requests_remaining_this_minute: int
    requests_last_24_hours: int
    daily_request_limit: int
    daily_requests_remaining: int
    input_chars_last_24_hours: int
    daily_input_char_limit: int
    daily_input_chars_remaining: int
    input_tokens_reported_last_24_hours: int
    output_tokens_reported_last_24_hours: int
    successful_requests_without_token_usage_last_24_hours: int
    estimated_cost_usd_reported_last_24_hours: Decimal
    successful_requests_without_cost_estimate_last_24_hours: int
