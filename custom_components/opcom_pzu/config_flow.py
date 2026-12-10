"""Config flow for OPCOM PZU."""

from __future__ import annotations

from typing import Any

import probatio

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_CHARGER_POWER,
    CONF_CONTRACT_PRICE,
    CONF_DURATION,
    DEFAULT_DURATION,
    DEFAULT_POWER,
    DOMAIN,
)


_DURATION_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=1,
        max=12,
        step=1,
        mode=selector.NumberSelectorMode.SLIDER,
    )
)
_POWER_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=0.1,
        max=50,
        step=0.1,
        mode=selector.NumberSelectorMode.BOX,
    )
)
_CONTRACT_PRICE_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=0.01,
        max=10,
        step=0.00001,
        mode=selector.NumberSelectorMode.BOX,
    )
)


def _schema(defaults: dict[str, Any] | None = None) -> probatio.Schema:
    """Build the setup/options form with Home Assistant selectors."""
    defaults = defaults or {}
    schema: dict[Any, Any] = {
        probatio.Required(
            CONF_DURATION,
            default=defaults.get(CONF_DURATION, DEFAULT_DURATION),
        ): _DURATION_SELECTOR,
        probatio.Required(
            CONF_CHARGER_POWER,
            default=defaults.get(CONF_CHARGER_POWER, DEFAULT_POWER),
        ): _POWER_SELECTOR,
        probatio.Optional(CONF_CONTRACT_PRICE): _CONTRACT_PRICE_SELECTOR,
    }
    return probatio.Schema(schema)


class OpcomPzuConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for OPCOM PZU."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Set up the integration."""
        if user_input is not None:
            # Set the singleton ID only on submit, so an abandoned form does
            # not block future attempts to configure the integration.
            await self.async_set_unique_id(DOMAIN, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="OPCOM PZU", data=user_input)

        return self.async_show_form(step_id="user", data_schema=_schema())

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OpcomPzuOptionsFlow:
        """Create the options flow."""
        return OpcomPzuOptionsFlow()


class OpcomPzuOptionsFlow(OptionsFlowWithReload):
    """Manage integration options."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Update integration options and reload the entry."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        current = {**self.config_entry.data, **self.config_entry.options}
        defaults: dict[str, Any] = {
            CONF_DURATION: int(current.get(CONF_DURATION, DEFAULT_DURATION)),
            CONF_CHARGER_POWER: float(current.get(CONF_CHARGER_POWER, DEFAULT_POWER)),
        }
        if current.get(CONF_CONTRACT_PRICE) not in (None, ""):
            defaults[CONF_CONTRACT_PRICE] = float(current[CONF_CONTRACT_PRICE])

        schema = self.add_suggested_values_to_schema(_schema(defaults), defaults)
        return self.async_show_form(step_id="init", data_schema=schema)
