"""Websocket connection to the app on the device: the app pushes its state, so nothing is polled."""

from __future__ import annotations

import asyncio
import json
from typing import Any

import aiohttp
from aiohttp import ClientError

from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import DigestAuth, parse_challenge
from .const import LOGGER
from .coordinator import DashCoordinator

MIN_BACKOFF = 5
MAX_BACKOFF = 60
HEARTBEAT = 30


class DashSocket:
    """Keeps one websocket open to the app and merges what it pushes into the coordinator data."""

    def __init__(self, hass, coordinator: DashCoordinator, host: str, port: int, password: str) -> None:
        self._hass = hass
        self._coordinator = coordinator
        self._session = async_get_clientsession(hass)
        self._url = f"ws://{host}:{port}/ws"
        self._auth = DigestAuth(password)

    async def run(self) -> None:
        """Connects, reads, and reconnects with a growing pause. Stops only when the entry unloads."""
        backoff = MIN_BACKOFF
        answered = False
        while True:
            try:
                async with self._session.ws_connect(
                    self._url,
                    headers=self._auth.headers("GET", "/ws"),
                    heartbeat=HEARTBEAT,
                    timeout=10,
                ) as ws:
                    backoff = MIN_BACKOFF
                    answered = False
                    async for msg in ws:
                        if msg.type == aiohttp.WSMsgType.TEXT:
                            self._handle(msg.data)
                        elif msg.type in (aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                            break
            except aiohttp.WSServerHandshakeError as err:
                if err.status == 401:
                    challenge = parse_challenge((err.headers or {}).get("WWW-Authenticate", ""))
                    if challenge is not None and not answered:
                        # The app sent a challenge: answer it right away, once per attempt
                        self._auth.set_challenge(challenge)
                        answered = True
                        continue
                    LOGGER.warning("DASH websocket refused the control password")
                    self._auth.clear()
                    self._coordinator.config_entry.async_start_reauth(self._hass)
                    self._set_connected(False)
                    return
                LOGGER.debug("DASH websocket handshake failed: %s", err)
            except (ClientError, OSError, TimeoutError) as err:
                LOGGER.debug("DASH websocket not reachable: %s", err)
            self._set_connected(False)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, MAX_BACKOFF)

    def _handle(self, text: str) -> None:
        try:
            data: Any = json.loads(text)
        except ValueError:
            return
        if not isinstance(data, dict):
            return
        merged = dict(self._coordinator.data or {})
        merged.update(data)
        self._coordinator.async_set_updated_data(merged)

    def _set_connected(self, connected: bool) -> None:
        """When the connection is gone, the entities become unavailable until the app reports again."""
        if not connected and self._coordinator.last_update_success:
            self._coordinator.last_update_success = False
            self._coordinator.async_update_listeners()
