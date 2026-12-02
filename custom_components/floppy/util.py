"""Small, Home Assistant-independent helpers for Floppy data."""

from __future__ import annotations

from datetime import datetime
from typing import Any

_DATE_ONLY_TIMES = {(0, 0), (7, 59), (11, 59), (23, 59)}


def parse_datetime(value: Any) -> datetime | None:
    """Parse a Floppy datetime, tolerating date-only ISO strings."""
    if value in (None, ""):
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=datetime.now().astimezone().tzinfo)
    return parsed


def is_all_day(value: datetime) -> bool:
    """Floppy represents date-only releases with end-of-day or midnight times."""
    # Keep the wall-clock time exactly as Floppy supplied it. Converting to
    # the host timezone would turn midnight -05:00 into 05:00 UTC and lose the
    # date-only signal on CI or an HA host in another timezone.
    if value.minute == 59 and value.second == 59:
        return True
    return (value.hour, value.minute) in _DATE_ONLY_TIMES and value.second == 0
