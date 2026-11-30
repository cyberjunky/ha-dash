"""The device registry entry of one Dash app: the static facts about the frame."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo

from .const import DOMAIN

DEFAULT_MODEL = "Android kiosk app for photo frames"
NO_MAC = "02:00:00:00:00:00"


def device_info(entry: ConfigEntry, status: dict[str, Any] | None = None) -> DeviceInfo:
    """One device per Dash app. The static facts come from the status when the app has sent them."""
    status = status or {}
    info = DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="Dash",
        manufacturer=_text(status, "manufacturer") or "Dash",
        model=_text(status, "model") or DEFAULT_MODEL,
        sw_version=_text(status, "appVersion") or None,
        hw_version=_text(status, "androidVersion") or None,
        serial_number=_text(status, "deviceId") or None,
        configuration_url=f"http://{entry.data[CONF_HOST]}:{entry.data[CONF_PORT]}/",
    )
    mac = _text(status, "macAddress").lower()
    if mac and mac != NO_MAC.lower():
        info["connections"] = {(CONNECTION_NETWORK_MAC, mac)}
    return info


def _text(status: dict[str, Any], key: str) -> str:
    value = status.get(key)
    return value.strip() if isinstance(value, str) else ""
