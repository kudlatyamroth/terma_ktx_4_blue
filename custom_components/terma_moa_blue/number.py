"""Number platform for the Terma KTX 4 Blue: options as config entities on the device page."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.number import NumberEntity, NumberEntityDescription, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory, UnitOfPower, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_RATED_POWER,
    CONF_SCHEDULE_INTERVAL,
    DEFAULT_RATED_POWER,
    DEFAULT_SCHEDULE_INTERVAL,
    DOMAIN,
    MAX_RATED_POWER,
    MAX_SCHEDULE_INTERVAL,
    MIN_RATED_POWER,
    MIN_SCHEDULE_INTERVAL,
)
from .coordinator import TermaMoaBlueCoordinator
from .entity import TermaEntity


@dataclass(frozen=True, kw_only=True)
class TermaOptionDescription(NumberEntityDescription):
    """A config entry option shown as a number; `apply` updates the running coordinator."""

    default: int
    apply: Callable[[TermaMoaBlueCoordinator, int], None]


def _apply_rated_power(coordinator: TermaMoaBlueCoordinator, value: int) -> None:
    coordinator.device.rated_power_w = value


def _apply_schedule_interval(coordinator: TermaMoaBlueCoordinator, value: int) -> None:
    coordinator.set_schedule_interval(value)


OPTIONS: tuple[TermaOptionDescription, ...] = (
    TermaOptionDescription(
        key=CONF_RATED_POWER,
        name="Rated Power",
        icon="mdi:flash",
        native_min_value=MIN_RATED_POWER,
        native_max_value=MAX_RATED_POWER,
        native_step=1,
        native_unit_of_measurement=UnitOfPower.WATT,
        default=DEFAULT_RATED_POWER,
        apply=_apply_rated_power,
    ),
    TermaOptionDescription(
        key=CONF_SCHEDULE_INTERVAL,
        name="Schedule Refresh Interval",
        icon="mdi:calendar-refresh",
        native_min_value=MIN_SCHEDULE_INTERVAL,
        native_max_value=MAX_SCHEDULE_INTERVAL,
        native_step=1,
        native_unit_of_measurement=UnitOfTime.HOURS,
        default=DEFAULT_SCHEDULE_INTERVAL,
        apply=_apply_schedule_interval,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the option numbers."""
    coordinator: TermaMoaBlueCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(TermaOptionNumber(coordinator, entry, d) for d in OPTIONS)


class TermaOptionNumber(TermaEntity, NumberEntity):
    """Edits one option of the config entry; the options form shows the same value."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_mode = NumberMode.BOX

    def __init__(
        self,
        coordinator: TermaMoaBlueCoordinator,
        entry: ConfigEntry,
        description: TermaOptionDescription,
    ) -> None:
        """Initialize the number."""
        super().__init__(coordinator, description.key)
        self.entity_description = description
        self._entry = entry
        self._option = description
        self._update_attrs()

    def _update_attrs(self) -> None:
        self._attr_native_value = self._entry.options.get(self._option.key, self._option.default)

    async def async_set_native_value(self, value: float) -> None:
        """Store the option and apply it at once (no reload)."""
        number = int(value)
        self.hass.config_entries.async_update_entry(
            self._entry, options={**self._entry.options, self._option.key: number}
        )
        self._option.apply(self.coordinator, number)
        self.coordinator.async_update_listeners()
