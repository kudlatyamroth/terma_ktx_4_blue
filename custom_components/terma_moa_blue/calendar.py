"""Calendar platform for the Terma KTX 4 Blue: the weekly schedule read from the heater."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import TermaMoaBlueCoordinator
from .entity import TermaEntity
from .schedule import Occurrence, current_or_next, occurrences, slot_label


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the calendar."""
    coordinator: TermaMoaBlueCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([TermaScheduleCalendar(coordinator)])


def _event(occurrence: Occurrence) -> CalendarEvent:
    return CalendarEvent(
        start=occurrence.start, end=occurrence.end, summary=slot_label(occurrence.slot)
    )


class TermaScheduleCalendar(TermaEntity, CalendarEntity):
    """Read-only calendar: one event per heating block of the weekly program."""

    _attr_name = "Heating Schedule"
    _attr_icon = "mdi:calendar-clock"

    def __init__(self, coordinator: TermaMoaBlueCoordinator) -> None:
        """Initialize the calendar."""
        super().__init__(coordinator, "heating_schedule")

    def _update_attrs(self) -> None:
        """Nothing to copy: events are computed from the device schedule on demand."""

    @property
    def event(self) -> CalendarEvent | None:
        """The running block, or the next one."""
        week = self.coordinator.device.schedule
        if week is None:
            return None
        occurrence = current_or_next(week, dt_util.now())
        return _event(occurrence) if occurrence else None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Blocks of the program between two dates."""
        week = self.coordinator.device.schedule
        if week is None:
            return []
        start = dt_util.as_local(start_date)
        return [_event(o) for o in occurrences(week, start, dt_util.as_local(end_date))]
