"""Polls the status of one Dash device."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import DashApi, DashError
from .const import AUTH_ERRORS, DOMAIN, LOGGER, SCAN_INTERVAL


class DashCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetches /api/status every SCAN_INTERVAL."""

    def __init__(self, hass: HomeAssistant, api: DashApi, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_HOST]}",
            update_interval=SCAN_INTERVAL,
        )
        self.api = api

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            return await self.api.get_status()
        except DashError as err:
            if err.code in AUTH_ERRORS:
                raise ConfigEntryAuthFailed(str(err)) from err
            raise UpdateFailed(str(err)) from err
