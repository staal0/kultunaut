"""Sensor platform for LigeHer.nu Events."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import LigeHerNuConfigEntry, LigeHerNuCoordinator
from .entity import LigeHerNuEntity
from .parser import Article, Event

PARALLEL_UPDATES = 0
MAX_LISTED = 20


def _upcoming(coordinator: LigeHerNuCoordinator) -> list[Event]:
    now = dt_util.now()
    return [e for e in coordinator.data.events if coordinator.as_datetime(e.end) > now]


def _next_event(coordinator: LigeHerNuCoordinator) -> Event | None:
    now = dt_util.now()
    for event in coordinator.data.events:
        if coordinator.as_datetime(event.start) >= now:
            return event
    return None


def _latest_article(coordinator: LigeHerNuCoordinator) -> Article | None:
    return coordinator.data.articles[0] if coordinator.data.articles else None


@dataclass(frozen=True, kw_only=True)
class LigeHerNuSensorDescription(SensorEntityDescription):
    """Describes a LigeHer.nu sensor."""

    value_fn: Callable[[LigeHerNuCoordinator], Any]
    attrs_fn: Callable[[LigeHerNuCoordinator], dict[str, Any]]


def _next_value(c: LigeHerNuCoordinator) -> datetime | None:
    event = _next_event(c)
    return c.as_datetime(event.start) if event else None


def _next_attrs(c: LigeHerNuCoordinator) -> dict[str, Any]:
    event = _next_event(c)
    return event.as_dict() if event else {}


def _latest_attrs(c: LigeHerNuCoordinator) -> dict[str, Any]:
    article = _latest_article(c)
    attrs = article.as_dict() if article else {}
    attrs["articles"] = [a.as_dict() for a in c.data.articles[:MAX_LISTED]]
    return attrs


SENSORS: tuple[LigeHerNuSensorDescription, ...] = (
    LigeHerNuSensorDescription(
        key="upcoming_events",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="events",
        value_fn=lambda c: len(_upcoming(c)),
        attrs_fn=lambda c: {
            "events": [e.as_dict() for e in _upcoming(c)[:MAX_LISTED]],
        },
    ),
    LigeHerNuSensorDescription(
        key="next_event",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_next_value,
        attrs_fn=_next_attrs,
    ),
    LigeHerNuSensorDescription(
        key="latest_article",
        value_fn=lambda c: a.title[:255] if (a := _latest_article(c)) else None,
        attrs_fn=_latest_attrs,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: LigeHerNuConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors."""
    coordinator = entry.runtime_data
    async_add_entities(LigeHerNuSensor(coordinator, d) for d in SENSORS)


class LigeHerNuSensor(LigeHerNuEntity, SensorEntity):
    """A LigeHer.nu sensor."""

    entity_description: LigeHerNuSensorDescription
    # Lists can be large; keep them out of the recorder database.
    _unrecorded_attributes = frozenset({"events", "articles", "description", "image", "summary"})

    def __init__(
        self,
        coordinator: LigeHerNuCoordinator,
        description: LigeHerNuSensorDescription,
    ) -> None:
        """Initialise the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        """Return the sensor value."""
        return self.entity_description.value_fn(self.coordinator)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra attributes."""
        return self.entity_description.attrs_fn(self.coordinator)
