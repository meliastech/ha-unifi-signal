"""Signal sensors for wireless clients and stats for access points."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, RADIO_BANDS
from .coordinator import SignalConfigEntry, SignalCoordinator


def _client_name(client: dict[str, Any]) -> str:
    return client.get("name") or client.get("hostname") or client["mac"]


def _signal(client: dict[str, Any]) -> int | None:
    value = client.get("signal")
    if value is None and client.get("rssi") is not None:
        # Older firmware reports rssi as dB above noise floor (-95 dBm)
        value = int(client["rssi"]) - 95
    return int(value) if value is not None else None


def _radio(ap: dict[str, Any], radio: str) -> dict[str, Any]:
    for stats in ap.get("radio_table_stats") or []:
        if stats.get("radio") == radio:
            return stats
    return {}


def _radio_value(radio: str, key: str) -> Callable[[dict[str, Any]], Any]:
    return lambda ap: _radio(ap, radio).get(key)


@dataclass(frozen=True, kw_only=True)
class ApSensorDescription(SensorEntityDescription):
    """An access point stat."""

    value_fn: Callable[[dict[str, Any]], Any]
    radio: str | None = None


AP_SENSORS: tuple[ApSensorDescription, ...] = (
    ApSensorDescription(
        key="clients",
        translation_key="clients",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda ap: ap.get("num_sta"),
    ),
    ApSensorDescription(
        key="satisfaction",
        translation_key="satisfaction",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda ap: ap.get("satisfaction") if (ap.get("satisfaction") or -1) >= 0 else None,
    ),
    *(
        desc
        for radio in RADIO_BANDS
        for desc in (
            ApSensorDescription(
                key=f"{radio}_clients",
                translation_key=f"{radio}_clients",
                state_class=SensorStateClass.MEASUREMENT,
                radio=radio,
                value_fn=_radio_value(radio, "num_sta"),
            ),
            ApSensorDescription(
                key=f"{radio}_channel",
                translation_key=f"{radio}_channel",
                entity_category=EntityCategory.DIAGNOSTIC,
                radio=radio,
                value_fn=_radio_value(radio, "channel"),
            ),
            ApSensorDescription(
                key=f"{radio}_utilization",
                translation_key=f"{radio}_utilization",
                native_unit_of_measurement=PERCENTAGE,
                state_class=SensorStateClass.MEASUREMENT,
                radio=radio,
                value_fn=_radio_value(radio, "cu_total"),
            ),
            ApSensorDescription(
                key=f"{radio}_tx_power",
                translation_key=f"{radio}_tx_power",
                native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
                device_class=SensorDeviceClass.SIGNAL_STRENGTH,
                entity_category=EntityCategory.DIAGNOSTIC,
                radio=radio,
                value_fn=_radio_value(radio, "tx_power"),
            ),
        )
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: SignalConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    """Add AP sensors now and a signal sensor for each wireless client as it appears."""
    coordinator = entry.runtime_data
    known_aps: set[str] = set()
    known_clients: set[str] = set()

    @callback
    def _add_new() -> None:
        new: list[SensorEntity] = []
        for mac, ap in coordinator.data.aps.items():
            if mac in known_aps:
                continue
            known_aps.add(mac)
            radios = {r.get("radio") for r in ap.get("radio_table_stats") or []}
            new.extend(
                ApSensor(coordinator, mac, desc)
                for desc in AP_SENSORS
                if desc.radio is None or desc.radio in radios
            )
        for mac in coordinator.data.clients:
            if mac not in known_clients:
                known_clients.add(mac)
                new.append(ClientSignalSensor(coordinator, mac))
        if new:
            async_add_entities(new)

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


class ApSensor(CoordinatorEntity[SignalCoordinator], SensorEntity):
    """A stat of one access point."""

    _attr_has_entity_name = True
    entity_description: ApSensorDescription

    def __init__(self, coordinator: SignalCoordinator, mac: str, description: ApSensorDescription) -> None:
        super().__init__(coordinator)
        self._mac = mac
        self.entity_description = description
        self._attr_unique_id = f"{mac}_{description.key}"
        ap = coordinator.data.aps[mac]
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_NETWORK_MAC, mac)},
            identifiers={(DOMAIN, mac)},
            name=ap.get("name") or ap.get("model") or mac,
            manufacturer="Ubiquiti Networks",
            model=ap.get("model"),
            sw_version=ap.get("version"),
        )

    @property
    def available(self) -> bool:
        return super().available and self._mac in self.coordinator.data.aps

    @property
    def native_value(self) -> Any:
        return self.entity_description.value_fn(self.coordinator.data.aps[self._mac])


class ClientSignalSensor(CoordinatorEntity[SignalCoordinator], SensorEntity):
    """Wi-Fi signal of one client, as seen by its access point."""

    _attr_has_entity_name = True
    _attr_translation_key = "signal"
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: SignalCoordinator, mac: str) -> None:
        super().__init__(coordinator)
        self._mac = mac
        self._attr_unique_id = f"{mac}_signal"
        client = coordinator.data.clients[mac]
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_NETWORK_MAC, mac)},
            identifiers={(DOMAIN, mac)},
            name=_client_name(client),
            manufacturer=client.get("oui") or None,
        )

    @property
    def available(self) -> bool:
        return super().available and self._mac in self.coordinator.data.clients

    @property
    def native_value(self) -> int | None:
        return _signal(self.coordinator.data.clients[self._mac])

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        client = data.clients[self._mac]
        return {
            "access_point": data.ap_name(client.get("ap_mac")),
            "ap_mac": client.get("ap_mac"),
            "ssid": client.get("essid"),
            "band": RADIO_BANDS.get(client.get("radio"), client.get("radio")),
            "channel": client.get("channel"),
            "noise": client.get("noise"),
            "satisfaction": client.get("satisfaction"),
            "tx_rate_mbps": round(client["tx_rate"] / 1000) if client.get("tx_rate") else None,
            "rx_rate_mbps": round(client["rx_rate"] / 1000) if client.get("rx_rate") else None,
            "ip": client.get("ip"),
        }
