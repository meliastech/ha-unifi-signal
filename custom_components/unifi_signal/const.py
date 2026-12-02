"""Constants for UniFi Signal."""

from __future__ import annotations

from datetime import timedelta

DOMAIN = "unifi_signal"

CONF_SITE = "site"
DEFAULT_SITE = "default"
DEFAULT_SCAN_INTERVAL = timedelta(seconds=60)

# UniFi radio codes -> band label
RADIO_BANDS = {"ng": "2.4 GHz", "na": "5 GHz", "6e": "6 GHz"}
