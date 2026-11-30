"""Shared base for the Dash entities."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .coordinator import DashCoordinator
from .device import device_info


class DashEntity(CoordinatorEntity[DashCoordinator]):
    """An entity that reads its state from the coordinator."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: DashCoordinator, entry: ConfigEntry, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = device_info(entry, coordinator.data)

    @property
    def status(self) -> dict[str, Any]:
        """The latest status, or an empty dict before the first update."""
        return self.coordinator.data or {}
