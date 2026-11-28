"""The start URL as a text field: type a new address and the app loads it."""

from __future__ import annotations

from homeassistant.components.text import TextEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import DashCoordinator
from .entity import DashEntity

# Home Assistant keeps a state value to 255 characters.
MAX_URL_LENGTH = 255


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: DashCoordinator = hass.data[DOMAIN][entry.entry_id].coordinator
    async_add_entities([DashStartUrl(coordinator, entry)])


class DashStartUrl(DashEntity, TextEntity):
    """The start URL that the app loads."""

    _attr_translation_key = "start_url"
    _attr_native_max = MAX_URL_LENGTH

    def __init__(self, coordinator: DashCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "start_url")

    @property
    def native_value(self) -> str | None:
        value = self.status.get("url")
        return value[:MAX_URL_LENGTH] if isinstance(value, str) else None

    async def async_set_value(self, value: str) -> None:
        url = value.strip()
        if not url.startswith(("http://", "https://")):
            raise ServiceValidationError("The start URL must begin with http:// or https://")
        await self.coordinator.api.post("/api/url", {"url": url})
        await self.coordinator.async_request_refresh()
