"""Buttons that send a remote command to the Dash app."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import COMMANDS, DOMAIN
from .coordinator import DashCoordinator
from .entity import DashEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: DashCoordinator = hass.data[DOMAIN][entry.entry_id].coordinator
    async_add_entities(DashButton(coordinator, entry, command) for command in COMMANDS)


class DashButton(DashEntity, ButtonEntity):
    """Runs one remote command when pressed."""

    def __init__(self, coordinator: DashCoordinator, entry: ConfigEntry, command: str) -> None:
        super().__init__(coordinator, entry, f"button_{command}")
        self._command = command
        self._attr_translation_key = command
        if command in ("screen_on", "screen_off"):
            self._attr_entity_registry_enabled_default = False

    async def async_press(self) -> None:
        await self.coordinator.api.post(COMMANDS[self._command])
        await self.coordinator.async_request_refresh()
