"""Climate platform for the Terma KTX 4 Blue (read-only until writes are verified)."""

from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, MAX_ELEMENT_TEMP, MAX_ROOM_TEMP, MIN_ELEMENT_TEMP, MIN_ROOM_TEMP
from .coordinator import TermaMoaBlueCoordinator
from .entity import TermaEntity
from .protocol import ELEMENT_MODES, ROOM_MODES


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the room and element climate entities."""
    coordinator: TermaMoaBlueCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            TermaMoaBlueClimate(coordinator, use_room_temp=True),
            TermaMoaBlueClimate(coordinator, use_room_temp=False),
        ]
    )


class TermaMoaBlueClimate(TermaEntity, ClimateEntity):
    """Room or element thermostat. HEAT when the heater runs in a mode of this kind."""

    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_OFF
        | ClimateEntityFeature.TURN_ON
    )
    _attr_target_temperature_step = 0.1

    def __init__(self, coordinator: TermaMoaBlueCoordinator, use_room_temp: bool) -> None:
        """Initialize the climate entity."""
        super().__init__(coordinator, "room_climate" if use_room_temp else "element_climate")
        self._use_room_temp = use_room_temp
        self._attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
        if use_room_temp:
            self._attr_name = "Room Temperature"
            self._attr_min_temp, self._attr_max_temp = MIN_ROOM_TEMP, MAX_ROOM_TEMP
        else:
            self._attr_name = "Element Temperature"
            self._attr_min_temp, self._attr_max_temp = MIN_ELEMENT_TEMP, MAX_ELEMENT_TEMP
        self._update_attrs()

    def _update_attrs(self) -> None:
        device = self.coordinator.device
        if self._use_room_temp:
            current, target, own_modes = (
                device.current_room_temp,
                device.target_room_temp,
                ROOM_MODES,
            )
        else:
            current, target, own_modes = (
                device.current_element_temp,
                device.target_element_temp,
                ELEMENT_MODES,
            )
        mode = device.mode
        self._attr_native_current_temperature = current
        self._attr_native_target_temperature = target
        self._attr_hvac_mode = HVACMode.HEAT if mode in own_modes else HVACMode.OFF

        if self._attr_hvac_mode is HVACMode.OFF:
            self._attr_hvac_action = HVACAction.OFF
        elif current is not None and target is not None and current < target - 0.5:
            self._attr_hvac_action = HVACAction.HEATING
        else:
            self._attr_hvac_action = HVACAction.IDLE

        self._attr_extra_state_attributes = {
            "ktx_mode": mode.name.lower() if mode is not None else None
        }

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set target temperature (blocked in api.py, raises HomeAssistantError)."""
        temperature = kwargs.get(ATTR_TEMPERATURE)
        if temperature is None:
            return
        if self._use_room_temp:
            await self.coordinator.device.set_room_temperature(temperature)
        else:
            await self.coordinator.device.set_element_temperature(temperature)

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Turn on / off (blocked in api.py, raises HomeAssistantError)."""
        if hvac_mode == HVACMode.OFF:
            await self.coordinator.device.turn_off()
        else:
            await self.coordinator.device.turn_on(use_room_temp=self._use_room_temp)
