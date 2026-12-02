"""Polls UniFi for access points and wireless clients."""

from __future__ import annotations

from dataclasses import dataclass, field
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import UnifiApi, UnifiAuthError, UnifiError
from .const import DEFAULT_SCAN_INTERVAL, DOMAIN

_LOGGER = logging.getLogger(__name__)


@dataclass
class SignalData:
    """One poll: access points and wireless clients, keyed by lower-case MAC."""

    aps: dict[str, dict[str, Any]] = field(default_factory=dict)
    clients: dict[str, dict[str, Any]] = field(default_factory=dict)

    def ap_name(self, mac: str | None) -> str | None:
        """Name of the access point with this MAC, if known."""
        if not mac:
            return None
        ap = self.aps.get(mac.lower())
        return (ap.get("name") or ap.get("model") or mac) if ap else mac


type SignalConfigEntry = ConfigEntry[SignalCoordinator]


class SignalCoordinator(DataUpdateCoordinator[SignalData]):
    """Fetches devices and clients every minute."""

    config_entry: SignalConfigEntry

    def __init__(self, hass: HomeAssistant, entry: SignalConfigEntry, api: UnifiApi) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=DEFAULT_SCAN_INTERVAL
        )
        self.api = api

    async def _async_update_data(self) -> SignalData:
        try:
            devices = await self.api.get_devices()
            clients = await self.api.get_clients()
        except UnifiAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except UnifiError as err:
            raise UpdateFailed(str(err)) from err
        return parse(devices, clients)


def parse(devices: list[dict[str, Any]], clients: list[dict[str, Any]]) -> SignalData:
    """Keep access points and wireless clients that report a signal."""
    data = SignalData()
    for dev in devices:
        if dev.get("type") == "uap" and dev.get("mac"):
            data.aps[dev["mac"].lower()] = dev
    for client in clients:
        if client.get("is_wired", True) or not client.get("mac"):
            continue
        if client.get("signal") is None and client.get("rssi") is None:
            continue
        data.clients[client["mac"].lower()] = client
    return data
