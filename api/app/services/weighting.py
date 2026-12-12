"""Weighted hours for time entries.

Rules (spec §6.2), applied minute by minute in local time; the highest coefficient wins:
  08:00-18:00 x1 · 18:00-21:00 x1.2 · 21:00-08:00 x1.5 · Sundays and French public holidays x2.
"""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from app.services.holidays import is_holiday

EVENING_START = 18
NIGHT_START = 21
DAY_START = 8

RATE_DAY = Decimal("1")
RATE_EVENING = Decimal("1.2")
RATE_NIGHT = Decimal("1.5")
RATE_SUNDAY_HOLIDAY = Decimal("2")

MAX_ENTRY = timedelta(hours=24)


def rate_at(local: datetime) -> Decimal:
    if local.weekday() == 6 or is_holiday(local.date()):
        return RATE_SUNDAY_HOLIDAY
    if local.hour >= NIGHT_START or local.hour < DAY_START:
        return RATE_NIGHT
    if local.hour >= EVENING_START:
        return RATE_EVENING
    return RATE_DAY


@dataclass(frozen=True)
class Weighted:
    raw_minutes: int
    weighted_hours: Decimal
    # Minutes per coefficient, e.g. {"1": 120, "1.5": 60}
    breakdown: dict[str, int]


def weigh(started_at: datetime, ended_at: datetime, tz: ZoneInfo) -> Weighted:
    if started_at.tzinfo is None or ended_at.tzinfo is None:
        raise ValueError("timestamps must be timezone-aware")
    # Work in UTC: subtracting aware datetimes that share a tzinfo ignores DST changes.
    started_at = started_at.astimezone(UTC)
    ended_at = ended_at.astimezone(UTC)
    if ended_at <= started_at:
        raise ValueError("the end must be after the start")
    if ended_at - started_at > MAX_ENTRY:
        raise ValueError("an entry cannot exceed 24 hours")

    minute = timedelta(minutes=1)
    cursor = started_at
    breakdown: dict[Decimal, int] = {}
    while cursor < ended_at:
        rate = rate_at(cursor.astimezone(tz))
        breakdown[rate] = breakdown.get(rate, 0) + 1
        cursor += minute

    raw = sum(breakdown.values())
    weighted_minutes = sum(rate * count for rate, count in breakdown.items())
    hours = (Decimal(weighted_minutes) / 60).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return Weighted(
        raw_minutes=raw,
        weighted_hours=hours,
        breakdown={str(rate.normalize()): count for rate, count in sorted(breakdown.items())},
    )
