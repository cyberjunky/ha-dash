"""Shared base for the Dash entities."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import DashCoordinator


def device_info(entry: ConfigEntry) -> DeviceInfo:
    """One device per Dash app, so all its entities are grouped together."""
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="Dash",
        manufacturer="Dash",
        model="Android kiosk app for photo frames",
        configuration_url=f"http://{entry.data[CONF_HOST]}:{entry.data[CONF_PORT]}/",
    )


class DashEntity(CoordinatorEntity[DashCoordinator]):
    """An entity that reads its state from the coordinator."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: DashCoordinator, entry: ConfigEntry, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = device_info(entry)

    @property
    def status(self) -> dict[str, Any]:
        """The latest status, or an empty dict before the first update."""
        return self.coordinator.data or {}
