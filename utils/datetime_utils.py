from datetime import UTC, datetime


def utc_now() -> datetime:
    """Naive UTC, for timestamp-without-time-zone columns."""
    return datetime.now(UTC).replace(tzinfo=None)
