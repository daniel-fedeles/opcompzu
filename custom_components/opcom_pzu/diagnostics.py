"""Diagnostics support."""

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN

TO_REDACT: set[str] = set()


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict:
    """Return diagnostics without credentials or personal data."""
    data = hass.data[DOMAIN][entry.entry_id]["coordinator"].data or {}
    return async_redact_data(
        {
            "options": {key: value for key, value in entry.options.items() if key != "contract_price"},
            "source": data.get("source"),
            "fetched_at": data.get("fetched_at").isoformat() if data.get("fetched_at") else None,
            "today_count": len(data.get("today") or []),
            "tomorrow_count": len(data.get("tomorrow") or []),
        },
        TO_REDACT,
    )
