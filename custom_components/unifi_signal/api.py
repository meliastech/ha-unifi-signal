"""Minimal read-only client for the UniFi Network API on a UniFi OS console."""

from __future__ import annotations

from typing import Any

import aiohttp


class UnifiError(Exception):
    """Could not talk to the UniFi console."""


class UnifiAuthError(UnifiError):
    """The API key was rejected."""


class UnifiApi:
    """Reads devices and clients with an API key (UniFi OS: Settings > Control Plane > Integrations)."""

    def __init__(self, session: aiohttp.ClientSession, host: str, api_key: str, site: str) -> None:
        host = host.strip().rstrip("/")
        if not host.startswith(("http://", "https://")):
            host = f"https://{host}"
        self._base = f"{host}/proxy/network/api/s/{site}"
        self._session = session
        self._headers = {"X-API-KEY": api_key, "Accept": "application/json"}

    async def _get(self, path: str) -> list[dict[str, Any]]:
        try:
            async with self._session.get(
                f"{self._base}/{path}", headers=self._headers, timeout=aiohttp.ClientTimeout(total=20)
            ) as resp:
                if resp.status in (401, 403):
                    raise UnifiAuthError(f"HTTP {resp.status}")
                if resp.status != 200:
                    raise UnifiError(f"HTTP {resp.status} for {path}")
                body = await resp.json(content_type=None)
        except (aiohttp.ClientError, TimeoutError) as err:
            raise UnifiError(str(err)) from err
        if not isinstance(body, dict) or not isinstance(body.get("data"), list):
            raise UnifiError(f"Unexpected response for {path}")
        return body["data"]

    async def get_devices(self) -> list[dict[str, Any]]:
        """Access points, switches and gateways."""
        return await self._get("stat/device")

    async def get_clients(self) -> list[dict[str, Any]]:
        """Currently connected clients."""
        return await self._get("stat/sta")
