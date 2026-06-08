import re
from datetime import date, datetime, timedelta, timezone
from typing import Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

try:
    VN_TZ = ZoneInfo("Asia/Ho_Chi_Minh")
except ZoneInfoNotFoundError:
    VN_TZ = timezone(timedelta(hours=7))

_DATE_PATTERN = re.compile(r"\b(\d{1,2})[\/\-](\d{1,2})(?:[\/\-](\d{2,4}))?\b")


def parse_deadline_to_date(text: str, reference: Optional[date] = None) -> Optional[date]:
    """Parse dd/mm/yyyy (or partial) from deadline strings."""
    ref = reference or date.today()
    match = _DATE_PATTERN.search(text or "")
    if not match:
        return None

    day = int(match.group(1))
    month = int(match.group(2))
    year_raw = match.group(3)
    if year_raw:
        year = int(year_raw)
        if year < 100:
            year += 2000
    else:
        year = ref.year
        try:
            candidate = date(year, month, day)
        except ValueError:
            return None
        if candidate < ref - timedelta(days=30):
            year += 1

    try:
        return date(year, month, day)
    except ValueError:
        return None


def deadline_sync_key(subject: str, deadline_text: str) -> str:
    clean_subject = re.sub(r"\s+", " ", (subject or "").strip().lower())
    clean_deadline = re.sub(r"\s+", " ", (deadline_text or "").strip().lower())
    return f"{clean_subject}|{clean_deadline}"


def default_event_window(
    days_past: int = 7,
    days_future: int = 90,
    reference: Optional[datetime] = None,
) -> Tuple[datetime, datetime]:
    ref = reference or datetime.now(VN_TZ)
    start = (ref - timedelta(days=days_past)).replace(hour=0, minute=0, second=0, microsecond=0)
    end = (ref + timedelta(days=days_future)).replace(hour=23, minute=59, second=59, microsecond=0)
    return start, end


def to_rfc3339(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=VN_TZ)
    return value.isoformat()
