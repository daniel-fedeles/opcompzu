"""OPCOM PZU integration."""

from __future__ import annotations

from datetime import timedelta
import logging
from zoneinfo import ZoneInfo

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import OpcomApi
from .const import CONF_CHARGER_POWER, CONF_CONTRACT_PRICE, CONF_DURATION, DEFAULT_POWER, DEFAULT_DURATION, DOMAIN, SCAN_INTERVAL

PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.BINARY_SENSOR]
_LOGGER = logging.getLogger(__name__)
OPCOM_TZ = ZoneInfo("Europe/Berlin")


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up OPCOM PZU from a config entry."""
    api = OpcomApi(async_get_clientsession(hass))

    async def async_update_data():
        try:
            fresh_data = await api.async_fetch()
            previous_data = coordinator.data
            if previous_data and fresh_data["tomorrow"] is None:
                previous_tomorrow = previous_data.get("tomorrow") or []
                target_date = fresh_data["fetched_at"].astimezone(OPCOM_TZ).date() + timedelta(days=1)
                if previous_tomorrow and previous_tomorrow[0].start.date() == target_date:
                    fresh_data["tomorrow"] = previous_tomorrow
            return fresh_data
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(f"Unable to update OPCOM PZU prices: {err}") from err

    coordinator = DataUpdateCoordinator(
        hass,
        _LOGGER,
        name=DOMAIN,
        update_method=async_update_data,
        update_interval=timedelta(minutes=SCAN_INTERVAL),
    )
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "coordinator": coordinator,
        "duration": int(entry.options.get(CONF_DURATION, entry.data.get(CONF_DURATION, DEFAULT_DURATION))),
        "power": float(entry.options.get(CONF_CHARGER_POWER, entry.data.get(CONF_CHARGER_POWER, DEFAULT_POWER))),
        "contract_price": _optional_float(entry.options.get(CONF_CONTRACT_PRICE, entry.data.get(CONF_CONTRACT_PRICE))),
    }
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


def _optional_float(value):
    if value in (None, ""):
        return None
    return float(value)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload an entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload after options change."""
    await hass.config_entries.async_reload(entry.entry_id)
