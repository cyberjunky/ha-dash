"""The device registry entry of one Dash app: the static facts about the device."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo

from .const import DOMAIN

DEFAULT_MODEL = "Android kiosk app"
NO_MAC = "02:00:00:00:00:00"


def device_info(entry: ConfigEntry, status: dict[str, Any] | None = None) -> DeviceInfo:
    """One device per Dash app. The static facts come from the status when the app has sent them."""
    status = status or {}
    ios = _text(status, "platform") == "ios"
    info = DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name=_text(status, "screenName") or entry.title or "Dash",
        manufacturer=_text(status, "manufacturer") or "Dash",
        model=_text(status, "model") or DEFAULT_MODEL,
        sw_version=_software(status, ios) or None,
        hw_version=(_ios_hardware(status) if ios else _hardware(status)) or None,
        serial_number=_text(status, "deviceId") or None,
        configuration_url=f"http://{entry.data[CONF_HOST]}:{entry.data[CONF_PORT]}/",
    )
    mac = _text(status, "macAddress").lower()
    if mac and mac != NO_MAC.lower():
        info.connections = {(CONNECTION_NETWORK_MAC, mac)}
    return info


def _software(status: dict[str, Any], ios: bool) -> str:
    """The app version. On iOS it reads 'DASH App: iOS <version>', as shown in the device info."""
    version = _text(status, "appVersion")
    if ios and version:
        return f"DASH App: iOS {version}"
    return version


def _ios_hardware(status: dict[str, Any]) -> str:
    """The iOS version of the device, for example 'iOS 18.2'."""
    os_version = _text(status, "osVersion")
    return f"iOS {os_version}" if os_version else ""


def _hardware(status: dict[str, Any]) -> str:
    """Processor, core count, ABI and Android version, for example 'mt6735, 4 cores, armeabi-v7a, Android 6.0.1 (API 23)'."""
    cores = status.get("cpuCores")
    parts = [
        _text(status, "processor"),
        f"{cores} cores" if isinstance(cores, int) and cores > 0 else "",
        _text(status, "cpuAbi"),
        _text(status, "androidVersion"),
    ]
    return ", ".join(part for part in parts if part)


def _text(status: dict[str, Any], key: str) -> str:
    value = status.get(key)
    return value.strip() if isinstance(value, str) else ""
