"""Config flow for Epson Printer Maintenance."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback

from .const import CONF_HOST, CONF_PORT, DEFAULT_PORT, DOMAIN
from .printer import async_is_online

CONF_NAME = "name"
DEFAULT_NAME = "Epson printer"


def _schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(CONF_HOST, default=defaults.get(CONF_HOST, "")): str,
            vol.Required(CONF_PORT, default=defaults.get(CONF_PORT, DEFAULT_PORT)): vol.All(
                vol.Coerce(int), vol.Range(min=1, max=65535)
            ),
        }
    )


class EpsonMaintenanceConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add a printer by IP address or hostname."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input[CONF_PORT]
            await self.async_set_unique_id(f"{host}:{port}")
            self._abort_if_unique_id_configured()
            if not await async_is_online(host, port):
                errors["base"] = "cannot_connect"
            else:
                name = user_input.get(CONF_NAME) or DEFAULT_NAME
                return self.async_create_entry(title=name, data={CONF_HOST: host, CONF_PORT: port})
        schema = _schema(user_input or {}).extend(
            {vol.Optional(CONF_NAME, default=(user_input or {}).get(CONF_NAME, DEFAULT_NAME)): str}
        )
        return self.async_show_form(step_id="user", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return EpsonMaintenanceOptionsFlow()


class EpsonMaintenanceOptionsFlow(OptionsFlow):
    """Change the printer's address."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input[CONF_PORT]
            if not await async_is_online(host, port):
                errors["base"] = "cannot_connect"
            else:
                self.hass.config_entries.async_update_entry(
                    self.config_entry, data={CONF_HOST: host, CONF_PORT: port}
                )
                return self.async_create_entry(data={})
        return self.async_show_form(
            step_id="init", data_schema=_schema(user_input or dict(self.config_entry.data)), errors=errors
        )
