from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

import pytest

from app.services.holidays import french_holidays
from app.services.weighting import weigh

PARIS = ZoneInfo("Europe/Paris")


def at(day: str, hour: int, minute: int = 0) -> datetime:
    year, month, dom = (int(part) for part in day.split("-"))
    return datetime(year, month, dom, hour, minute, tzinfo=PARIS)


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (at("2026-12-09", 9), at("2026-12-09", 17), "8.00"),  # Wednesday office hours
        (at("2026-12-09", 17), at("2026-12-09", 19), "2.20"),  # 1h x1 + 1h x1.2
        (at("2026-12-09", 20), at("2026-12-09", 22), "2.70"),  # 1h x1.2 + 1h x1.5
        (at("2026-12-09", 23), at("2026-12-10", 9), "14.50"),  # 9h x1.5 + 1h x1
        (at("2026-12-12", 10), at("2026-12-12", 12), "2.00"),  # Saturday daytime: x1
        (at("2026-12-13", 10), at("2026-12-13", 12), "4.00"),  # Sunday: x2
        (at("2026-12-25", 22), at("2026-12-25", 23), "2.00"),  # holiday night: x2 wins over x1.5
        (at("2026-12-13", 23), at("2026-12-14", 1), "3.50"),  # Sunday 23h x2 then Monday night x1.5
    ],
)
def test_weighting(start, end, expected):
    assert weigh(start, end, PARIS).weighted_hours == Decimal(expected)


def test_raw_minutes():
    assert weigh(at("2026-12-09", 9), at("2026-12-09", 10, 30), PARIS).raw_minutes == 90


def test_dst_night_counts_real_minutes():
    # 25 Oct 2026: clocks go back, the night lasts one hour longer.
    result = weigh(at("2026-10-24", 22), at("2026-10-25", 6), PARIS)
    assert result.raw_minutes == 9 * 60


@pytest.mark.parametrize(
    ("start", "end"),
    [
        (at("2026-12-09", 10), at("2026-12-09", 10)),
        (at("2026-12-09", 10), at("2026-12-09", 9)),
        (at("2026-12-09", 10), at("2026-12-10", 11)),
        (datetime(2026, 12, 9, 9), datetime(2026, 12, 9, 10)),
    ],
)
def test_invalid_ranges(start, end):
    with pytest.raises(ValueError):
        weigh(start, end, PARIS)


def test_french_holidays_2027():
    holidays = french_holidays(2027)
    assert len(holidays) == 11
    assert {d.isoformat() for d in holidays} >= {"2027-03-29", "2027-05-06", "2027-05-17", "2027-07-14"}
