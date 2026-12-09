"""The camera of an iOS Dash app: a live picture, and on/off for the camera on the device."""

from __future__ import annotations

from homeassistant.components.camera import Camera, CameraEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import DashApi, DashError
from .const import DOMAIN, LOGGER
from .coordinator import DashCoordinator
from .entity import DashEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    runtime = hass.data[DOMAIN][entry.entry_id]
    capabilities = (runtime.coordinator.data or {}).get("capabilities") or []
    # Only devices that report the camera capability get a camera entity (iOS today).
    if "camera" not in capabilities:
        return
    async_add_entities([DashCamera(runtime.coordinator, entry, runtime.api)])


class DashCamera(DashEntity, Camera):
    """The live picture of the device camera. On and off start and stop the camera on the device."""

    _attr_translation_key = "camera"
    _attr_supported_features = CameraEntityFeature.ON_OFF

    def __init__(self, coordinator: DashCoordinator, entry: ConfigEntry, api: DashApi) -> None:
        super().__init__(coordinator, entry, "camera")
        # The base classes do not chain to Camera.__init__, which sets up the stream and WebRTC state.
        Camera.__init__(self)
        self._api = api

    @property
    def is_on(self) -> bool:
        return bool(self.status.get("cameraRunning"))

    async def async_camera_image(self, width: int | None = None, height: int | None = None) -> bytes | None:
        """The latest frame. None while the camera is off or the device does not answer."""
        if not self.is_on:
            return None
        try:
            return await self._api.get_camera_snapshot()
        except DashError as err:
            LOGGER.debug("Camera snapshot failed: %s", err)
            return None

    async def async_turn_on(self) -> None:
        await self._api.post("/api/camera/start", {"position": "back"})
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self) -> None:
        await self._api.post("/api/camera/stop")
        await self.coordinator.async_request_refresh()
