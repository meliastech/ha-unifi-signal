"""Fixtures for UniFi Signal tests."""

from __future__ import annotations

import pytest

from homeassistant.const import CONF_API_KEY, CONF_HOST, CONF_VERIFY_SSL
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.unifi_signal.const import CONF_SITE, DOMAIN

HOST = "https://192.168.1.1"
BASE = f"{HOST}/proxy/network/api/s/default"

AP_MAC = "70:a7:41:b1:83:e9"
DEVICES = {
    "data": [
        {
            "type": "uap",
            "mac": AP_MAC.upper(),
            "name": "Upstairs WiFi",
            "model": "U7PRO",
            "version": "8.0.1",
            "num_sta": 9,
            "satisfaction": 98,
            "radio_table_stats": [
                {"radio": "ng", "channel": 1, "tx_power": 23, "cu_total": 40, "num_sta": 6},
                {"radio": "na", "channel": 48, "tx_power": 17, "cu_total": 12, "num_sta": 3},
            ],
        },
        {"type": "usw", "mac": "aa:bb:cc:00:00:01", "name": "Switch"},
    ]
}
CLIENTS = {
    "data": [
        {
            "mac": "11:22:33:44:55:66",
            "name": "Samsung TV",
            "is_wired": False,
            "ap_mac": AP_MAC,
            "essid": "Nacho WiFi",
            "radio": "na",
            "channel": 48,
            "signal": -76,
            "rssi": 19,
            "noise": -95,
            "satisfaction": 80,
            "tx_rate": 433000,
            "rx_rate": 390000,
        },
        {"mac": "22:22:33:44:55:66", "hostname": "desktop", "is_wired": True},
    ]
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Load custom integrations in every test."""
    return


@pytest.fixture
def entry() -> MockConfigEntry:
    """A configured console."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="UniFi Signal",
        unique_id=f"{HOST}/default",
        data={CONF_HOST: HOST, CONF_API_KEY: "key", CONF_SITE: "default", CONF_VERIFY_SSL: False},
    )


@pytest.fixture
def mock_unifi(aioclient_mock):
    """UniFi answering with one AP, one wired and one wireless client."""
    aioclient_mock.get(f"{BASE}/stat/device", json=DEVICES)
    aioclient_mock.get(f"{BASE}/stat/sta", json=CLIENTS)
    return aioclient_mock
