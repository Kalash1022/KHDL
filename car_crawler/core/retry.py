from datetime import datetime, timezone
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
import random


RETRY_STATUSES = {429, 500, 502, 503, 504}


@dataclass(frozen=True)
class RetryHint:
    """A source adapter can identify a temporary error inside HTTP 200."""
    reason: str
    wait: float = 0


def retry_delay(attempt, backoff, retry_after=None):
    delay = backoff * (2 ** attempt) + random.uniform(0, backoff * 0.25)
    if retry_after:
        try:
            seconds = float(retry_after)
        except ValueError:
            try:
                date = parsedate_to_datetime(retry_after)
                if date.tzinfo is None:
                    date = date.replace(tzinfo=timezone.utc)
                seconds = (date - datetime.now(timezone.utc)).total_seconds()
            except (TypeError, ValueError, OverflowError):
                seconds = 0
        import math
        if math.isfinite(seconds):
            delay = max(delay, seconds)
    return max(0, delay)
