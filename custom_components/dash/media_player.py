"""The screen of the device as a media player: plays a web address, stops, and turns on and off."""

from __future__ import annotations

from typing import Any

from homeassistant.components.media_player import (
    BrowseMedia,
    MediaClass,
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import DashError
from .const import COMMANDS, DOMAIN
from .coordinator import DashCoordinator
from .entity import DashEntity

SUPPORTED_FEATURES = (
    MediaPlayerEntityFeature.TURN_ON
    | MediaPlayerEntityFeature.TURN_OFF
    | MediaPlayerEntityFeature.PLAY_MEDIA
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.BROWSE_MEDIA
)

START_ID = "start"


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: DashCoordinator = hass.data[DOMAIN][entry.entry_id].coordinator
    async_add_entities([DashMediaPlayer(coordinator, entry)])


class DashMediaPlayer(DashEntity, MediaPlayerEntity):
    """Shows a web address on the screen, like a media player. Playing only accepts web addresses."""

    _attr_translation_key = "player"
    _attr_supported_features = SUPPORTED_FEATURES

    def __init__(self, coordinator: DashCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry, "media_player")
        self._playing_url: str | None = None

    @property
    def state(self) -> MediaPlayerState | None:
        if not self.status:
            return None
        if self.status.get("screenOn") is False:
            return MediaPlayerState.OFF
        if self._playing_url:
            return MediaPlayerState.PLAYING
        return MediaPlayerState.ON

    async def async_browse_media(
        self,
        media_content_type: str | None = None,
        media_content_id: str | None = None,
    ) -> BrowseMedia:
        """Lists the start address of the screen, which can be played again."""
        start_url = self.status.get("url") or None
        children = []
        if start_url:
            children.append(
                BrowseMedia(
                    media_class=MediaClass.URL,
                    media_content_type="url",
                    media_content_id=start_url,
                    title="Start address",
                    can_play=True,
                    can_expand=False,
                )
            )
        return BrowseMedia(
            media_class=MediaClass.APP,
            media_content_type="app",
            media_content_id=START_ID,
            title=self.name or "DASH",
            can_play=False,
            can_expand=True,
            children=children,
            children_media_class=MediaClass.URL,
        )

    @property
    def media_content_id(self) -> str | None:
        return self._playing_url

    async def async_turn_on(self) -> None:
        await self._command("screen_on")

    async def async_turn_off(self) -> None:
        await self._command("screen_off")

    async def async_play_media(self, media_type: str, media_id: str, **kwargs: Any) -> None:
        """Shows the web address on the screen. The saved start address does not change."""
        if not media_id.startswith(("http://", "https://")):
            raise ServiceValidationError("Only web addresses (http:// or https://) can be shown")
        try:
            await self.coordinator.api.post("/api/load", {"url": media_id})
        except DashError as err:
            raise HomeAssistantError(f"DASH could not load the address: {err}") from err
        self._playing_url = media_id
        await self.coordinator.async_request_refresh()

    async def async_media_stop(self) -> None:
        """Goes back to the start address."""
        try:
            await self.coordinator.api.post(COMMANDS["load_start"])
        except DashError as err:
            raise HomeAssistantError(f"DASH could not load the start address: {err}") from err
        self._playing_url = None
        await self.coordinator.async_request_refresh()

    async def _command(self, name: str) -> None:
        try:
            await self.coordinator.api.post(COMMANDS[name])
        except DashError as err:
            raise HomeAssistantError(f"DASH command {name} failed: {err}") from err
        await self.coordinator.async_request_refresh()
