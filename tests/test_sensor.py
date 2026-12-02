"""Sensor tests."""

from __future__ import annotations

from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .conftest import AP_MAC


async def test_sensors(hass: HomeAssistant, entry, mock_unifi) -> None:
    """Wireless clients get a signal sensor, APs get stats, wired clients are skipped."""
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    signal = hass.states.get("sensor.samsung_tv_wi_fi_signal")
    assert signal is not None
    assert signal.state == "-76"
    assert signal.attributes["access_point"] == "Upstairs WiFi"
    assert signal.attributes["band"] == "5 GHz"
    assert signal.attributes["tx_rate_mbps"] == 433

    assert hass.states.get("sensor.upstairs_wifi_clients").state == "9"
    assert hass.states.get("sensor.upstairs_wifi_2_4_ghz_channel_utilisation").state == "40"
    assert hass.states.get("sensor.upstairs_wifi_5_ghz_clients").state == "3"
    # No 6 GHz radio on this AP, so no 6 GHz sensors
    assert not [s for s in hass.states.async_entity_ids("sensor") if "6_ghz" in s]
    assert not [s for s in hass.states.async_entity_ids("sensor") if "desktop" in s]

    device = dr.async_get(hass).async_get_device(connections={(dr.CONNECTION_NETWORK_MAC, AP_MAC)})
    assert device is not None and device.name == "Upstairs WiFi"


async def test_client_leaves(hass: HomeAssistant, entry, mock_unifi) -> None:
    """A client that disconnects becomes unavailable."""
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    coordinator = entry.runtime_data
    coordinator.async_set_updated_data(type(coordinator.data)(aps=coordinator.data.aps, clients={}))
    await hass.async_block_till_done()
    assert hass.states.get("sensor.samsung_tv_wi_fi_signal").state == "unavailable"
