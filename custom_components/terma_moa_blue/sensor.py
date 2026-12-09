"""Sensor platform for the Terma KTX 4 Blue: temperatures, mode and raw diagnostics."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import RAW_ELEMENT, RAW_MODE, RAW_ROOM, TermaMoaBlueDevice
from .const import DOMAIN
from .coordinator import TermaMoaBlueCoordinator
from .entity import TermaEntity


@dataclass(frozen=True, kw_only=True)
class TermaSensorDescription(SensorEntityDescription):
    """Sensor description with a value getter on the device."""

    value_fn: Callable[[TermaMoaBlueDevice], float | str | None]


def _mode_value(device: TermaMoaBlueDevice) -> str | None:
    if device.mode is not None:
        return device.mode.name.lower()
    raw = device.raw.get(RAW_MODE)
    return f"unknown_{raw[0]}" if raw else None


def _raw_value(key: str) -> Callable[[TermaMoaBlueDevice], str | None]:
    def get(device: TermaMoaBlueDevice) -> str | None:
        raw = device.raw.get(key)
        return raw.hex(" ") if raw is not None else None

    return get


def _temperature(key: str, name: str, fn: Callable[[TermaMoaBlueDevice], float | None]):
    return TermaSensorDescription(
        key=key,
        name=name,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=fn,
    )


SENSORS: tuple[TermaSensorDescription, ...] = (
    _temperature(
        "current_room_temperature", "Current Room Temperature", lambda d: d.current_room_temp
    ),
    _temperature(
        "target_room_temperature", "Target Room Temperature", lambda d: d.target_room_temp
    ),
    _temperature(
        "current_element_temperature",
        "Current Element Temperature",
        lambda d: d.current_element_temp,
    ),
    _temperature(
        "target_element_temperature", "Target Element Temperature", lambda d: d.target_element_temp
    ),
    TermaSensorDescription(
        key="operating_mode", name="Operating Mode", icon="mdi:cog", value_fn=_mode_value
    ),
    # Raw payloads for captures (docs/protocol/captures/), hex with spaces.
    TermaSensorDescription(
        key="raw_room",
        name="Raw Room Payload",
        icon="mdi:hexadecimal",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_raw_value(RAW_ROOM),
    ),
    TermaSensorDescription(
        key="raw_element",
        name="Raw Element Payload",
        icon="mdi:hexadecimal",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_raw_value(RAW_ELEMENT),
    ),
    TermaSensorDescription(
        key="raw_mode",
        name="Raw Mode Payload",
        icon="mdi:hexadecimal",
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=_raw_value(RAW_MODE),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensor entities."""
    coordinator: TermaMoaBlueCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(TermaMoaBlueSensor(coordinator, description) for description in SENSORS)


class TermaMoaBlueSensor(TermaEntity, SensorEntity):
    """Sensor reading one value from the device."""

    def __init__(
        self, coordinator: TermaMoaBlueCoordinator, description: TermaSensorDescription
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description
        self._value_fn = description.value_fn
        self._update_attrs()

    def _update_attrs(self) -> None:
        self._attr_native_value = self._value_fn(self.coordinator.device)
