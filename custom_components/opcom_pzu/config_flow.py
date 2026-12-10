"""Config flow for OPCOM PZU."""

from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import CONF_CHARGER_POWER, CONF_CONTRACT_PRICE, CONF_DURATION, DEFAULT_DURATION, DEFAULT_POWER, DOMAIN


class OpcomPzuConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for OPCOM PZU."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        """Set up the integration."""
        if user_input is not None:
            # Reserve the singleton ID only after the user submits the form.
            # Reserving it while showing the form makes an abandoned flow block
            # every subsequent attempt with an "already being configured" error.
            await self.async_set_unique_id(DOMAIN, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(title="OPCOM PZU", data=user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DURATION, default=DEFAULT_DURATION): vol.All(vol.Coerce(int), vol.Range(min=1, max=12)),
                    vol.Required(CONF_CHARGER_POWER, default=DEFAULT_POWER): vol.All(vol.Coerce(float), vol.Range(min=0.1, max=50)),
                    _contract_price_key(): selector.NumberSelector(
                        selector.NumberSelectorConfig(min=0.01, max=10, step=0.00001, mode=selector.NumberSelectorMode.BOX)
                    ),
                }
            ),
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return OpcomPzuOptionsFlow()


class OpcomPzuOptionsFlow(config_entries.OptionsFlowWithReload):
    """Manage integration options."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        current = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DURATION, default=current.get(CONF_DURATION, DEFAULT_DURATION)): vol.All(vol.Coerce(int), vol.Range(min=1, max=12)),
                    vol.Required(CONF_CHARGER_POWER, default=current.get(CONF_CHARGER_POWER, DEFAULT_POWER)): vol.All(vol.Coerce(float), vol.Range(min=0.1, max=50)),
                    _contract_price_key(current.get(CONF_CONTRACT_PRICE)): selector.NumberSelector(
                        selector.NumberSelectorConfig(min=0.01, max=10, step=0.00001, mode=selector.NumberSelectorMode.BOX)
                    ),
                }
            ),
        )


def _contract_price_key(value=None):
    """Build an optional field while suggesting an existing price if set."""
    if value is None:
        return vol.Optional(CONF_CONTRACT_PRICE)
    return vol.Optional(CONF_CONTRACT_PRICE, description={"suggested_value": value})
