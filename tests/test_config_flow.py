"""Config flow tests."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY, CONF_HOST, CONF_VERIFY_SSL
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.unifi_signal.const import CONF_SITE, DOMAIN

from .conftest import BASE, HOST

INPUT = {CONF_HOST: HOST, CONF_API_KEY: "key", CONF_SITE: "default", CONF_VERIFY_SSL: False}


async def test_flow_success(hass: HomeAssistant, mock_unifi) -> None:
    """A working key creates the entry."""
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == INPUT


async def test_flow_bad_key(hass: HomeAssistant, aioclient_mock) -> None:
    """A rejected key shows an error."""
    aioclient_mock.get(f"{BASE}/stat/device", status=401)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_flow_unreachable(hass: HomeAssistant, aioclient_mock) -> None:
    """A console that can't be reached shows an error."""
    aioclient_mock.get(f"{BASE}/stat/device", status=500)
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["errors"] == {"base": "cannot_connect"}
