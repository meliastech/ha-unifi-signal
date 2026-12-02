"""UniFi Signal: per-device Wi-Fi signal and access point stats from UniFi."""

from __future__ import annotations

from homeassistant.const import CONF_API_KEY, CONF_HOST, CONF_VERIFY_SSL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import UnifiApi
from .const import CONF_SITE, DEFAULT_SITE
from .coordinator import SignalConfigEntry, SignalCoordinator

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: SignalConfigEntry) -> bool:
    """Start polling UniFi."""
    session = async_get_clientsession(hass, verify_ssl=entry.data.get(CONF_VERIFY_SSL, False))
    api = UnifiApi(session, entry.data[CONF_HOST], entry.data[CONF_API_KEY], entry.data.get(CONF_SITE, DEFAULT_SITE))
    coordinator = SignalCoordinator(hass, entry, api)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: SignalConfigEntry) -> bool:
    """Stop polling."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
