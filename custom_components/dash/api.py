"""HTTP client for the Dash control API on the Android device."""

from __future__ import annotations

import asyncio
import json
from typing import Any

from aiohttp import ClientError

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

REQUEST_TIMEOUT = 15


class DashError(Exception):
    """A request to the Dash app failed.

    The code is one of: invalid_auth, no_password, cannot_connect, request_failed.
    """

    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(message or code)
        self.code = code


class DashApi:
    """Talks to the control server of one Dash app (port 8080 by default)."""

    def __init__(self, hass: HomeAssistant, host: str, port: int, password: str) -> None:
        self._session = async_get_clientsession(hass)
        self._base_url = f"http://{host}:{port}"
        self.address = (host, port)
        self._password = password

    async def _request(self, method: str, path: str, form: dict[str, str] | None = None) -> bytes:
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                async with self._session.request(
                    method,
                    self._base_url + path,
                    headers={"X-Token": self._password},
                    data=form,
                ) as response:
                    body = await response.read()
                    if response.status == 401:
                        raise DashError("invalid_auth", "Wrong control password")
                    if response.status == 503:
                        raise DashError("no_password", "No control password is set in the Dash app")
                    if response.status >= 400:
                        raise DashError("request_failed", _error_text(body, response.status))
                    return body
        except (ClientError, TimeoutError) as err:
            raise DashError("cannot_connect", str(err) or "Cannot reach the Dash app") from err

    async def get_status(self) -> dict[str, Any]:
        """Return the sensor values as the app reports them."""
        body = await self._request("GET", "/api/status")
        try:
            data = json.loads(body)
        except ValueError as err:
            raise DashError("request_failed", "Unreadable status response") from err
        if not isinstance(data, dict):
            raise DashError("request_failed", "Unexpected status response")
        return data

    async def get_screenshot(self) -> bytes:
        """Return a PNG of the screen as it is now."""
        return await self._request("GET", "/api/screenshot")

    async def request(self, method: str, path: str, form: dict[str, str] | None = None) -> bytes:
        """Any request to the control API, like curl. Returns the response body."""
        return await self._request(method, path, form)

    async def post(self, path: str, form: dict[str, str] | None = None) -> None:
        """Send a command. Text values go as form fields, so any characters are safe."""
        await self._request("POST", path, form)


def _error_text(body: bytes, status: int) -> str:
    """Use the error message from the app when it sent one."""
    try:
        return str(json.loads(body)["error"])
    except (ValueError, KeyError, TypeError):
        return f"HTTP {status}"
