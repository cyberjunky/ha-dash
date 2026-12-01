"""Config flow: finds Dash apps on the network, or takes an address typed in by hand."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .api import DashApi, DashError
from .const import CONF_PASSWORD, DEFAULT_PORT, DOMAIN

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
        vol.Required(CONF_PASSWORD): str,
    }
)
STEP_PASSWORD_SCHEMA = vol.Schema({vol.Required(CONF_PASSWORD): str})

KNOWN_ERRORS = {"cannot_connect", "invalid_auth", "no_password"}


class DashConfigFlow(ConfigFlow, domain=DOMAIN):
    """Sets up one Dash app, found by mDNS or entered by hand."""

    VERSION = 1

    def __init__(self) -> None:
        self._host = ""
        self._port = DEFAULT_PORT

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = user_input[CONF_PORT]
            try:
                status = await _validate(self.hass, host, port, user_input[CONF_PASSWORD])
            except DashError as err:
                errors["base"] = err.code if err.code in KNOWN_ERRORS else "cannot_connect"
            else:
                return await self._create(status, host, port, user_input[CONF_PASSWORD])

        return self.async_show_form(step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors)

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        """A Dash app announced itself on the network."""
        self._host = discovery_info.host
        self._port = discovery_info.port or DEFAULT_PORT
        device_id = _text(discovery_info.properties.get("id"))

        if device_id:
            await self.async_set_unique_id(device_id)
            # Already set up: if the device got a new address, store it and stop.
            self._abort_if_unique_id_configured(updates={CONF_HOST: self._host, CONF_PORT: self._port})

        self.context["title_placeholders"] = {"host": self._host}
        return await self.async_step_zeroconf_confirm()

    async def async_step_zeroconf_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Asks for the control password of a device found on the network."""
        errors: dict[str, str] = {}

        if user_input is not None:
            try:
                status = await _validate(self.hass, self._host, self._port, user_input[CONF_PASSWORD])
            except DashError as err:
                errors["base"] = err.code if err.code in KNOWN_ERRORS else "cannot_connect"
            else:
                return await self._create(status, self._host, self._port, user_input[CONF_PASSWORD])

        return self.async_show_form(
            step_id="zeroconf_confirm",
            data_schema=STEP_PASSWORD_SCHEMA,
            errors=errors,
            description_placeholders={"host": self._host},
        )

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        """The app refused the password, usually because it was changed on the device."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self.hass.config_entries.async_get_entry(self.context["entry_id"])
        if entry is None:
            return self.async_abort(reason="cannot_connect")
        errors: dict[str, str] = {}

        if user_input is not None:
            password = user_input[CONF_PASSWORD]
            try:
                await _validate(self.hass, entry.data[CONF_HOST], entry.data[CONF_PORT], password)
            except DashError as err:
                errors["base"] = err.code if err.code in KNOWN_ERRORS else "cannot_connect"
            else:
                self.hass.config_entries.async_update_entry(
                    entry, data={**entry.data, CONF_PASSWORD: password}
                )
                await self.hass.config_entries.async_reload(entry.entry_id)
                return self.async_abort(reason="reauth_successful")

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=STEP_PASSWORD_SCHEMA,
            errors=errors,
            description_placeholders={"host": entry.data[CONF_HOST]},
        )

    async def _create(
        self, status: dict[str, Any], host: str, port: int, password: str
    ) -> ConfigFlowResult:
        """Creates the entry. The device id from the app is the unique id, so an address change is not a new device."""
        device_id = _text(status.get("deviceId")) or f"{host}:{port}"
        await self.async_set_unique_id(device_id)
        self._abort_if_unique_id_configured(updates={CONF_HOST: host, CONF_PORT: port})
        data = {CONF_HOST: host, CONF_PORT: port, CONF_PASSWORD: password}
        return self.async_create_entry(title=f"Dash {host}", data=data)


async def _validate(hass: HomeAssistant, host: str, port: int, password: str) -> dict[str, Any]:
    """Returns the status; raises DashError when the app cannot be reached or the password is wrong."""
    api = DashApi(hass, host, port, password)
    return await api.get_status()


def _text(value: Any) -> str:
    """Zeroconf values can arrive as bytes; this returns them as text."""
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return value if isinstance(value, str) else ""
