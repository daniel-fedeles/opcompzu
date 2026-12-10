"""Sensors for OPCOM PZU prices and charging advice."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .data import PricePoint, cheapest_window, wholesale_cost_lei


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator = data["coordinator"]
    async_add_entities(
        [
            OpcomSensor(coordinator, entry, "current", "current"),
            OpcomSensor(coordinator, entry, "next", "next"),
            OpcomSensor(coordinator, entry, "recommendation", "recommendation"),
            OpcomSensor(coordinator, entry, "wholesale_cost", "wholesale_cost"),
            OpcomSensor(coordinator, entry, "contract_cost", "contract_cost"),
            OpcomSensor(coordinator, entry, "updated", "updated"),
        ]
    )


class OpcomSensor(CoordinatorEntity, SensorEntity):
    """Represent one OPCOM price or recommendation value."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, kind: str, translation_key: str) -> None:
        super().__init__(coordinator)
        self.entry = entry
        self.kind = kind
        self._attr_unique_id = f"{entry.entry_id}_{kind}"
        self._attr_translation_key = translation_key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="OPCOM PZU",
            manufacturer="OPCOM (public market data)",
            model="PZU day-ahead prices",
        )
        if kind in ("current", "next"):
            self._attr_native_unit_of_measurement = "lei/MWh"
            self._attr_suggested_display_precision = 2
            self._attr_state_class = SensorStateClass.MEASUREMENT
        elif kind in ("wholesale_cost", "contract_cost"):
            self._attr_native_unit_of_measurement = "lei"
            self._attr_suggested_display_precision = 4
            self._attr_state_class = SensorStateClass.MEASUREMENT
        elif kind == "updated":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        elif kind == "recommendation":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        now = dt_util.utcnow()
        points_today = data.get("today") or []
        points_tomorrow = data.get("tomorrow") or []
        if self.kind == "current":
            point = _current_point(points_today, now)
            return point.price_lei_mwh if point else None
        if self.kind == "next":
            point = _next_point(points_today + points_tomorrow, now)
            return point.price_lei_mwh if point else None
        duration = int(self.entry.options.get("charging_duration", self.entry.data.get("charging_duration", 1)))
        power = float(self.entry.options.get("charger_power_kw", self.entry.data.get("charger_power_kw", 2.2)))
        window = cheapest_window(points_tomorrow, duration) if points_tomorrow else None
        if self.kind == "recommendation":
            return dt_util.as_local(window[0].start) if window else None
        if self.kind == "wholesale_cost":
            return round(wholesale_cost_lei(window, power), 4) if window else None
        if self.kind == "contract_cost":
            rate = self.entry.options.get("contract_price", self.entry.data.get("contract_price"))
            return round(duration * power * float(rate), 4) if rate and window else None
        if self.kind == "updated":
            fetched = data.get("fetched_at")
            return fetched if isinstance(fetched, datetime) else None
        return None

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        if self.kind == "recommendation":
            duration = int(self.entry.options.get("charging_duration", self.entry.data.get("charging_duration", 1)))
            window = cheapest_window(data.get("tomorrow") or [], duration) if data.get("tomorrow") else None
            if not window:
                return {"status": "Prețurile pentru ziua următoare nu sunt încă disponibile"}
            return {
                "delivery_date_opcom": window[0].start.date().isoformat(),
                "duration_hours": duration,
                "average_pzu_lei_mwh": round(sum(p.price_lei_mwh for p in window) / len(window), 2),
                "intervals": [
                    {"start": dt_util.as_local(point.start).isoformat(), "price_lei_mwh": point.price_lei_mwh}
                    for point in window
                ],
                "timezone": "Home Assistant local time",
            }
        if self.kind in ("wholesale_cost", "contract_cost"):
            return {
                "charger_power_kw": float(self.entry.options.get("charger_power_kw", self.entry.data.get("charger_power_kw", 2.2))),
                "cost_basis": "PZU wholesale only; excludes supplier price, regulated charges, taxes and VAT"
                if self.kind == "wholesale_cost"
                else "User-entered flat final lei/kWh price; not dynamically indexed to PZU",
            }
        if self.kind in ("current", "next"):
            finder = _current_point if self.kind == "current" else _next_point
            point = finder((data.get("today") or []) + (data.get("tomorrow") or []), dt_util.utcnow())
            return {"interval_start": dt_util.as_local(point.start).isoformat()} if point else {}
        return {"source": data.get("source"), "last_success": data.get("fetched_at").isoformat() if data.get("fetched_at") else None}


def _current_point(points: list[PricePoint], now: datetime) -> PricePoint | None:
    now_utc = now.astimezone(dt_util.UTC)
    for point in points:
        start = point.start.astimezone(dt_util.UTC)
        if start <= now_utc < start + timedelta(hours=1):
            return point
    return None


def _next_point(points: list[PricePoint], now: datetime) -> PricePoint | None:
    now_utc = now.astimezone(dt_util.UTC)
    for point in points:
        start = point.start.astimezone(dt_util.UTC)
        if start > now_utc:
            return point
    return None
