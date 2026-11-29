"""Calendar platform for LigeHer.nu Events."""

from __future__ import annotations

from datetime import datetime

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import LigeHerNuConfigEntry, LigeHerNuCoordinator
from .entity import LigeHerNuEntity
from .parser import Event

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LigeHerNuConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the calendar entity."""
    async_add_entities([LigeHerNuCalendar(entry.runtime_data)])


def _to_calendar_event(event: Event) -> CalendarEvent:
    lines = [event.when_text]
    if event.genre:
        lines.append(event.genre)
    if event.description:
        lines.append("")
        lines.append(event.description)
    lines.append("")
    lines.append(event.url)
    return CalendarEvent(
        start=event.start,
        end=event.end,
        summary=event.title,
        description="\n".join(lines),
        location=event.location,
        uid=event.uid,
    )


class LigeHerNuCalendar(LigeHerNuEntity, CalendarEntity):
    """Upcoming events from the LigeHer.nu calendar."""

    def __init__(self, coordinator: LigeHerNuCoordinator) -> None:
        """Initialise the calendar."""
        super().__init__(coordinator, "events")

    @property
    def event(self) -> CalendarEvent | None:
        """Return the current or next upcoming event."""
        now = dt_util.now()
        for event in self.coordinator.data.events:
            if self.coordinator.as_datetime(event.end) > now:
                return _to_calendar_event(event)
        return None

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        """Return events overlapping the requested window."""
        as_dt = self.coordinator.as_datetime
        return [
            _to_calendar_event(event)
            for event in self.coordinator.data.events
            if as_dt(event.start) < end_date and as_dt(event.end) > start_date
        ]
