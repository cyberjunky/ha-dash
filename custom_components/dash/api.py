"""HTTP client for the Dash control API on the Android device."""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import secrets
from typing import Any

from aiohttp import ClientError

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

REQUEST_TIMEOUT = 15

# Digest authentication (RFC 7616, SHA-256). The app sends the challenge; the password never travels.
DIGEST_USERNAME = "dash"
DIGEST_REALM = "dash"
_CHALLENGE_PARAM = re.compile(r'(\w+)=(?:"([^"]*)"|([^,\s]+))')


class DashError(Exception):
    """A request to the Dash app failed.

    The code is one of: invalid_auth, no_password, cannot_connect, request_failed.
    """

    def __init__(self, code: str, message: str = "") -> None:
        super().__init__(message or code)
        self.code = code


class DigestAuth:
    """Answers the Digest challenge of the app (RFC 7616, SHA-256). The password itself is never sent."""

    def __init__(self, password: str) -> None:
        self._password = password
        self._challenge: dict[str, str] | None = None
        self._nc = 0

    def set_challenge(self, challenge: dict[str, str]) -> None:
        self._challenge = challenge
        self._nc = 0

    def clear(self) -> None:
        self._challenge = None

    def headers(self, method: str, uri: str) -> dict[str, str]:
        """The Authorization header for this request, or nothing before the first challenge."""
        if self._challenge is None:
            return {}
        return {"Authorization": self._answer(method, uri)}

    def _answer(self, method: str, uri: str) -> str:
        challenge = self._challenge or {}
        realm = challenge.get("realm", DIGEST_REALM)
        nonce = challenge.get("nonce", "")
        self._nc += 1
        nc = f"{self._nc:08x}"
        cnonce = secrets.token_hex(8)
        ha1 = _sha256(f"{DIGEST_USERNAME}:{realm}:{self._password}")
        ha2 = _sha256(f"{method}:{uri}")
        response = _sha256(f"{ha1}:{nonce}:{nc}:{cnonce}:auth:{ha2}")
        parts = [
            f'username="{DIGEST_USERNAME}"',
            f'realm="{realm}"',
            f'nonce="{nonce}"',
            f'uri="{uri}"',
            "algorithm=SHA-256",
            "qop=auth",
            f"nc={nc}",
            f'cnonce="{cnonce}"',
            f'response="{response}"',
        ]
        if "opaque" in challenge:
            parts.append(f'opaque="{challenge["opaque"]}"')
        return "Digest " + ", ".join(parts)


class DashApi:
    """Talks to the control server of one Dash app (port 8080 by default)."""

    def __init__(self, hass: HomeAssistant, host: str, port: int, password: str) -> None:
        self._session = async_get_clientsession(hass)
        self._base_url = f"http://{host}:{port}"
        self.address = (host, port)
        self._auth = DigestAuth(password)

    async def _request(self, method: str, path: str, form: dict[str, str] | None = None) -> bytes:
        try:
            async with asyncio.timeout(REQUEST_TIMEOUT):
                status, body, challenge = await self._send(method, path, form)
                if status == 401 and challenge is not None:
                    # No challenge yet, or the nonce went stale: answer the new challenge once
                    self._auth.set_challenge(challenge)
                    status, body, challenge = await self._send(method, path, form)
                if status == 401:
                    self._auth.clear()
                    raise DashError("invalid_auth", "Wrong control password")
                if status == 503:
                    raise DashError("no_password", "No control password is set in the Dash app")
                if status >= 400:
                    raise DashError("request_failed", _error_text(body, status))
                return body
        except (ClientError, TimeoutError) as err:
            raise DashError("cannot_connect", str(err) or "Cannot reach the Dash app") from err

    async def _send(
        self, method: str, path: str, form: dict[str, str] | None
    ) -> tuple[int, bytes, dict[str, str] | None]:
        """One request. Returns the status, the body and the new challenge when the app sent one."""
        async with self._session.request(
            method, self._base_url + path, headers=self._auth.headers(method, path), data=form
        ) as response:
            body = await response.read()
            challenge = None
            if response.status == 401:
                challenge = parse_challenge(response.headers.get("WWW-Authenticate", ""))
            return response.status, body, challenge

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

    async def get_camera_snapshot(self) -> bytes:
        """Return the latest camera frame as JPEG. The app answers with an error while the camera is off."""
        return await self._request("GET", "/api/camera/snapshot")

    async def request(self, method: str, path: str, form: dict[str, str] | None = None) -> bytes:
        """Any request to the control API, like curl. Returns the response body."""
        return await self._request(method, path, form)

    async def post(self, path: str, form: dict[str, str] | None = None) -> None:
        """Send a command. Text values go as form fields, so any characters are safe."""
        await self._request("POST", path, form)


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def parse_challenge(header: str) -> dict[str, str] | None:
    """Reads a `WWW-Authenticate: Digest ...` header. Returns None when it is not a Digest challenge."""
    if not header.lower().startswith("digest "):
        return None
    params = {
        match.group(1).lower(): match.group(2) if match.group(2) is not None else match.group(3)
        for match in _CHALLENGE_PARAM.finditer(header[len("digest "):])
    }
    return params if "nonce" in params else None


def _error_text(body: bytes, status: int) -> str:
    """Use the error message from the app when it sent one."""
    try:
        return str(json.loads(body)["error"])
    except (ValueError, KeyError, TypeError):
        return f"HTTP {status}"
