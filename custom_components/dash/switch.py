"""The web interface of the app as a switch: on and off, to turn the control page on the device off."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import DashError
from .const import DOMAIN
from .coordinator import DashCoordinator
from .entity import DashEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: DashCoordinator = hass.data[DOMAIN][entry.entry_id].coordinator
    # Only apps that report the setting get the switch.
    if "webuiEnabled" in (coordinator.data or {}):
        async_add_entities([DashWebUiSwitch(coordinator, entry)])


class DashWebUiSwitch(DashEntity, SwitchEntity):
    """The control page in the browser. Off means the app does not serve it; the API keeps working."""

    _attr_translation_key = "webui"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: DashCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "webui")

    @property
    def is_on(self) -> bool | None:
        value = self.status.get("webuiEnabled")
        return value if isinstance(value, bool) else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)

    async def _set(self, enabled: bool) -> None:
        try:
            await self.coordinator.api.post("/api/webui", {"enabled": "true" if enabled else "false"})
        except DashError as err:
            raise HomeAssistantError(f"DASH web interface did not change: {err}") from err
        await self.coordinator.async_request_refresh()
