"""Pure parsing and recommendation logic, independent of Home Assistant."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from io import StringIO
import re
from zoneinfo import ZoneInfo

OPCOM_TZ = ZoneInfo("Europe/Berlin")
UTC = timezone.utc


@dataclass(frozen=True, slots=True)
class PricePoint:
    """A wholesale price for one delivery interval."""

    start: datetime
    price_lei_mwh: float


def parse_price(value: str) -> float | None:
    """Parse OPCOM numeric formats such as 1.234,56 or 1234.56."""
    cleaned = value.strip().replace("\u00a0", "").replace(" ", "")
    if not cleaned or not re.search(r"\d", cleaned):
        return None
    if "," in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def parse_csv_prices(content: str, delivery_date: date, interval_minutes: int = 60) -> list[PricePoint]:
    """Parse public OPCOM PIP CSV rows and assign delivery timestamps.

    Rows are indexed by their sequence number. Date boundaries are built in
    OPCOM's CET/CEST calendar and advanced in UTC so DST days can be 23/25h.
    """
    if interval_minutes <= 0:
        raise ValueError("interval_minutes must be positive")
    sample = content[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
    except csv.Error:
        dialect = csv.excel
        dialect.delimiter = ";" if ";" in sample else ","
    rows = list(csv.reader(StringIO(content.lstrip("\ufeff")), dialect))
    header = next((row for row in rows if any("interval" in cell.lower() or "pret" in cell.lower() or "price" in cell.lower() for cell in row)), [])
    interval_col = next((i for i, cell in enumerate(header) if "interval" in cell.lower()), 0)
    price_col = next((i for i, cell in enumerate(header) if any(term in cell.lower() for term in ("pret", "price", "pip"))), 1)

    values: dict[int, float] = {}
    for row in rows:
        if len(row) <= max(interval_col, price_col):
            continue
        idx_match = re.fullmatch(r"\s*(\d+)\s*", row[interval_col])
        if not idx_match:
            continue
        price = parse_price(row[price_col])
        if price is not None:
            values[int(idx_match.group(1))] = price
    if not values:
        raise ValueError("No interval/price rows found in OPCOM CSV")
    if sorted(values) != list(range(1, max(values) + 1)):
        raise ValueError("OPCOM CSV has missing or non-sequential intervals")

    start_local = datetime.combine(delivery_date, time.min, OPCOM_TZ)
    end_local = datetime.combine(delivery_date + timedelta(days=1), time.min, OPCOM_TZ)
    start_utc = start_local.astimezone(UTC)
    hours_in_day = int((end_local.astimezone(UTC) - start_utc).total_seconds() // (interval_minutes * 60))
    if len(values) != hours_in_day * 60 // interval_minutes:
        raise ValueError(f"Expected {hours_in_day * 60 // interval_minutes} intervals for {delivery_date}, received {len(values)}")

    return [
        PricePoint(
            start=(start_utc + timedelta(minutes=(index - 1) * interval_minutes)).astimezone(OPCOM_TZ),
            price_lei_mwh=values[index],
        )
        for index in range(1, len(values) + 1)
    ]


def cheapest_window(points: list[PricePoint], duration_hours: int) -> list[PricePoint] | None:
    """Return the lowest-average contiguous elapsed-time window."""
    if duration_hours <= 0:
        raise ValueError("duration_hours must be positive")
    if len(points) < duration_hours:
        return None
    ordered = sorted(points, key=lambda point: point.start.astimezone(UTC))
    candidates: list[list[PricePoint]] = []
    for start in range(0, len(ordered) - duration_hours + 1):
        window = ordered[start : start + duration_hours]
        if all(
            (right.start.astimezone(UTC) - left.start.astimezone(UTC)).total_seconds() == 3600
            for left, right in zip(window, window[1:])
        ):
            candidates.append(window)
    return min(candidates, key=lambda window: sum(point.price_lei_mwh for point in window) / len(window), default=None)


def window_contains(window: list[PricePoint] | None, now: datetime) -> bool:
    """Return whether now is inside any delivery interval in a window."""
    if not window:
        return False
    now_utc = now.astimezone(UTC)
    return any(
        point.start.astimezone(UTC) <= now_utc < point.start.astimezone(UTC) + timedelta(hours=1)
        for point in window
    )


def wholesale_cost_lei(points: list[PricePoint], power_kw: float) -> float:
    """Estimate wholesale energy value for 60-minute intervals only."""
    return sum(point.price_lei_mwh / 1000 * power_kw for point in points)
