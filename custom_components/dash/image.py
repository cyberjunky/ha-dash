"""The screen of the frame as an image, taken through the control API."""

from __future__ import annotations

from homeassistant.components.image import ImageEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .api import DashApi, DashError
from .const import DOMAIN, LOGGER
from .entity import device_info


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([DashScreenshot(hass, entry, runtime.api)])


class DashScreenshot(ImageEntity):
    """A PNG of the current screen. The image is taken when Home Assistant asks for it."""

    _attr_has_entity_name = True
    _attr_translation_key = "screenshot"
    _attr_content_type = "image/png"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: DashApi) -> None:
        super().__init__(hass)
        self._api = api
        self._attr_unique_id = f"{entry.entry_id}_screenshot"
        self._attr_device_info = device_info(entry)

    async def async_image(self) -> bytes | None:
        try:
            image = await self._api.get_screenshot()
        except DashError as err:
            LOGGER.warning("Dash screenshot failed: %s", err)
            return None
        self._attr_image_last_updated = dt_util.utcnow()
        return image
