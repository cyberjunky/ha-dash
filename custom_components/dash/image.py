"""The screen of the frame as an image, taken through the control API when it is needed."""

from __future__ import annotations

import asyncio
from datetime import timedelta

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


# A new screenshot is taken at most this often, and only when someone asks for the image.
# Nothing is captured in the background, so an unused entity costs the frame nothing.
SCREENSHOT_MAX_AGE = timedelta(minutes=5)


class DashScreenshot(ImageEntity):
    """A PNG of the current screen. Taken on request, at most once per SCREENSHOT_MAX_AGE."""

    _attr_has_entity_name = True
    _attr_translation_key = "screenshot"
    _attr_content_type = "image/png"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: DashApi) -> None:
        super().__init__(hass)
        self._api = api
        self._attr_unique_id = f"{entry.entry_id}_screenshot"
        self._attr_device_info = device_info(entry)
        self._image: bytes | None = None
        self._lock = asyncio.Lock()

    async def async_image(self) -> bytes | None:
        """Returns the last picture, and takes a new one only when it is older than SCREENSHOT_MAX_AGE."""
        async with self._lock:
            last = self._attr_image_last_updated
            if self._image is not None and last is not None and dt_util.utcnow() - last < SCREENSHOT_MAX_AGE:
                return self._image
            try:
                image = await self._api.get_screenshot()
            except DashError as err:
                LOGGER.warning("Dash screenshot failed: %s", err)
                return self._image
            self._image = image
            self._attr_image_last_updated = dt_util.utcnow()
            return image
