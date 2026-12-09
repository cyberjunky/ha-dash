"""Diagnostics for a DASH config entry. Passwords, tokens and addresses are redacted."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import CONF_PASSWORD, DOMAIN

# Status fields that identify the device or hold secrets; they never leave Home Assistant.
TO_REDACT = {
    CONF_PASSWORD,
    "defaultPassword",
    "deviceId",
    "ipAddress",
    "currentURL",
    "startUrl",
}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    runtime = hass.data[DOMAIN][entry.entry_id]
    status = runtime.coordinator.data or {}
    return {
        "entry": async_redact_data(dict(entry.data), TO_REDACT),
        "app": {
            "platform": status.get("platform", "android"),
            "appVersion": status.get("appVersion"),
            "build": status.get("build"),
            "osVersion": status.get("osVersion"),
            "model": status.get("model"),
        },
        "capabilities": status.get("capabilities", []),
        "status": async_redact_data(status, TO_REDACT),
    }
