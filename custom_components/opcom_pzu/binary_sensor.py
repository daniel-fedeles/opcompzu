"""Binary sensors for OPCOM PZU charging advice."""

from __future__ import annotations

from datetime import timedelta

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import CONF_DURATION, DEFAULT_DURATION, DOMAIN
from .data import PricePoint, cheapest_window, window_contains


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    """Set up the charging recommendation binary sensor."""
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities([OpcomChargeNowBinarySensor(coordinator, entry)])


class OpcomChargeNowBinarySensor(CoordinatorEntity, BinarySensorEntity):
    """Indicate when the current hour belongs to today's cheapest window."""

    _attr_has_entity_name = True
    _attr_icon = "mdi:ev-station"
    _attr_translation_key = "charge_now"

    def __init__(self, coordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self.entry = entry
        self._attr_unique_id = f"{entry.entry_id}_charge_now"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="OPCOM PZU",
            manufacturer="OPCOM (public market data)",
            model="PZU day-ahead prices",
        )

    @property
    def available(self) -> bool:
        """Unavailable means today's prices are missing, not simply expensive."""
        points = (self.coordinator.data or {}).get("today")
        return super().available and bool(points) and self._window(points) is not None

    @property
    def is_on(self) -> bool:
        """True only during the cheapest contiguous window for today."""
        points = (self.coordinator.data or {}).get("today") or []
        return window_contains(self._window(points), dt_util.utcnow())

    @property
    def extra_state_attributes(self) -> dict:
        """Expose the window and price that determine the binary state."""
        points = (self.coordinator.data or {}).get("today") or []
        window = self._window(points)
        attrs = {"charging_duration_hours": self._duration, "basis": "cheapest PZU window for current delivery day"}
        if window:
            attrs.update(
                {
                    "window_start": dt_util.as_local(window[0].start).isoformat(),
                    "window_end": dt_util.as_local(window[-1].start + timedelta(hours=1)).isoformat(),
                    "average_pzu_price_lei_mwh": round(sum(p.price_lei_mwh for p in window) / len(window), 2),
                    "intervals": [
                        {"start": dt_util.as_local(point.start).isoformat(), "price_lei_mwh": point.price_lei_mwh}
                        for point in window
                    ],
                }
            )
        return attrs

    @property
    def _duration(self) -> int:
        return int(self.entry.options.get(CONF_DURATION, self.entry.data.get(CONF_DURATION, DEFAULT_DURATION)))

    def _window(self, points: list[PricePoint]) -> list[PricePoint] | None:
        return cheapest_window(points, self._duration) if points else None

    async def async_added_to_hass(self) -> None:
        """Refresh around hour boundaries, independently of OPCOM polling."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(self.hass, self._refresh_state, timedelta(minutes=1))
        )

    @callback
    def _refresh_state(self, _now) -> None:
        self.async_write_ha_state()
