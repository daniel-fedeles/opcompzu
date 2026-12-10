"""OPCOM public CSV client."""

from __future__ import annotations

from datetime import date, timedelta
import logging
from zoneinfo import ZoneInfo

from aiohttp import ClientSession, ClientError
from homeassistant.util import dt as dt_util

from .const import OPCOM_CSV_URL
from .data import parse_csv_prices

_LOGGER = logging.getLogger(__name__)
OPCOM_TZ = ZoneInfo("Europe/Berlin")


class OpcomApi:
    """Client for OPCOM's published PIP CSV report."""

    def __init__(self, session: ClientSession) -> None:
        self._session = session

    async def async_fetch(self) -> dict:
        """Fetch today's and tomorrow's PZU series when published."""
        now = dt_util.now()
        opcom_today = now.astimezone(OPCOM_TZ).date()
        today = await self._async_fetch_day(opcom_today)
        tomorrow = await self._async_fetch_day(opcom_today + timedelta(days=1), allow_missing=True)
        return {
            "today": today,
            "tomorrow": tomorrow,
            "fetched_at": now,
            "source": "OPCOM public PIP CSV",
        }

    async def _async_fetch_day(self, delivery_date: date, allow_missing: bool = False):
        url = OPCOM_CSV_URL.format(day=delivery_date.day, month=delivery_date.month, year=delivery_date.year)
        try:
            async with self._session.get(
                url,
                params={"resolution": "60"},
                timeout=20,
                headers={"User-Agent": "Home Assistant OPCOM PZU integration"},
            ) as response:
                if response.status == 404 and allow_missing:
                    return None
                response.raise_for_status()
                text = await response.text()
                return parse_csv_prices(text, delivery_date, 60)
        except (ClientError, TimeoutError, ValueError) as err:
            if allow_missing:
                _LOGGER.debug("OPCOM prices for %s are not available: %s", delivery_date, err)
                return None
            raise
