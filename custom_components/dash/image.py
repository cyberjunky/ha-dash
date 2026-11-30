"""The screen of the frame as an image, taken through the control API at a fixed interval."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.image import ImageEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.event import async_track_time_interval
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


# How often the screen is captured. The screenshot is taken in the background, never when
# someone opens the entity, so the frame is not overloaded by many requests.
SCREENSHOT_INTERVAL = timedelta(minutes=5)


class DashScreenshot(ImageEntity):
    """A PNG of the current screen, refreshed every SCREENSHOT_INTERVAL in the background."""

    _attr_has_entity_name = True
    _attr_translation_key = "screenshot"
    _attr_content_type = "image/png"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: DashApi) -> None:
        super().__init__(hass)
        self._api = api
        self._attr_unique_id = f"{entry.entry_id}_screenshot"
        self._attr_device_info = device_info(entry)
        self._image: bytes | None = None

    async def async_added_to_hass(self) -> None:
        """Takes a first screenshot, then one every SCREENSHOT_INTERVAL."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_interval(self.hass, self._async_refresh, SCREENSHOT_INTERVAL)
        )
        self.hass.async_create_task(self._async_refresh(None))

    async def _async_refresh(self, _now: datetime | None) -> None:
        """Takes a new screenshot. A failed attempt keeps the previous picture."""
        try:
            image = await self._api.get_screenshot()
        except DashError as err:
            LOGGER.debug("Dash screenshot failed, keeping the last picture: %s", err)
            return
        self._image = image
        self._attr_image_last_updated = dt_util.utcnow()
        self.async_write_ha_state()

    async def async_image(self) -> bytes | None:
        """Returns the last picture. No request is sent to the frame here."""
        return self._image
