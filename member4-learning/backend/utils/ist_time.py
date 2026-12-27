"""UTC storage and IST (UTC+05:30) rollover helpers."""

from datetime import date, datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))


def utc_now() -> datetime:
    """Return current timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO 8601 format."""
    return utc_now().isoformat()


def ist_today(now_utc: datetime | None = None) -> date:
    """Return current calendar date in Indian Standard Time (IST, UTC+05:30)."""
    ref = now_utc or utc_now()
    if ref.tzinfo is None:
        ref = ref.replace(tzinfo=timezone.utc)
    return ref.astimezone(IST).date()


def to_ist_iso(dt: datetime | None) -> str | None:
    """Format a UTC datetime in IST ISO 8601 format for display."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(IST).isoformat()
