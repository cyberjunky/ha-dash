"""The screen of the device as a light: on and off, with brightness. Works with Adaptive Lighting."""

from __future__ import annotations

from typing import Any

from homeassistant.components.light import (
    ATTR_BRIGHTNESS,
    ColorMode,
    LightEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import DashError
from .const import COMMANDS, DOMAIN
from .coordinator import DashCoordinator
from .entity import DashEntity

MAX_BRIGHTNESS = 255


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: DashCoordinator = hass.data[DOMAIN][entry.entry_id].coordinator
    async_add_entities([DashScreenLight(coordinator, entry)])


class DashScreenLight(DashEntity, LightEntity):
    """The screen of the device. Off puts the screen off and keeps the brightness."""

    _attr_translation_key = "screen"
    _attr_icon = "mdi:tablet"
    _attr_color_mode = ColorMode.BRIGHTNESS
    _attr_supported_color_modes = {ColorMode.BRIGHTNESS}

    def __init__(self, coordinator: DashCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "screen_light")

    @property
    def is_on(self) -> bool | None:
        value = self.status.get("screenOn")
        return value if isinstance(value, bool) else None

    @property
    def brightness(self) -> int | None:
        value = self.status.get("screenBrightness")
        if isinstance(value, (int, float)) and value >= 0:
            return min(int(value), MAX_BRIGHTNESS)
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Wakes the screen and sets the brightness when one is given."""
        try:
            await self.coordinator.api.post(COMMANDS["screen_on"])
            if ATTR_BRIGHTNESS in kwargs:
                level = kwargs[ATTR_BRIGHTNESS]
            elif not self.brightness:
                # Nothing set before, so use full brightness instead of a black screen.
                level = MAX_BRIGHTNESS
            else:
                level = None
            if level is not None:
                await self.coordinator.api.post("/api/brightness", {"value": str(int(level))})
        except DashError as err:
            raise HomeAssistantError(f"DASH screen did not turn on: {err}") from err
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turns the screen off. The brightness setting stays as it was."""
        try:
            await self.coordinator.api.post(COMMANDS["screen_off"])
        except DashError as err:
            raise HomeAssistantError(f"DASH screen did not turn off: {err}") from err
        await self.coordinator.async_request_refresh()
