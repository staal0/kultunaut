"""Sensor platform for KultuNaut Events."""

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

from .coordinator import KultuNautConfigEntry, KultuNautCoordinator
from .entity import KultuNautEntity
from .parser import Event

PARALLEL_UPDATES = 0
MAX_LISTED = 20


def _upcoming(coordinator: KultuNautCoordinator) -> list[Event]:
    now = dt_util.now()
    return [e for e in coordinator.data if coordinator.as_datetime(e.end) > now]


def _next_event(coordinator: KultuNautCoordinator) -> Event | None:
    now = dt_util.now()
    for event in coordinator.data:
        if coordinator.as_datetime(event.start) >= now:
            return event
    return None


@dataclass(frozen=True, kw_only=True)
class KultuNautSensorDescription(SensorEntityDescription):
    """Describes a KultuNaut sensor."""

    value_fn: Callable[[KultuNautCoordinator], Any]
    attrs_fn: Callable[[KultuNautCoordinator], dict[str, Any]]


def _next_value(c: KultuNautCoordinator) -> datetime | None:
    event = _next_event(c)
    return c.as_datetime(event.start) if event else None


def _next_attrs(c: KultuNautCoordinator) -> dict[str, Any]:
    event = _next_event(c)
    return event.as_dict() if event else {}


SENSORS: tuple[KultuNautSensorDescription, ...] = (
    KultuNautSensorDescription(
        key="upcoming_events",
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement="events",
        value_fn=lambda c: len(_upcoming(c)),
        attrs_fn=lambda c: {
            "events": [e.as_dict() for e in _upcoming(c)[:MAX_LISTED]],
        },
    ),
    KultuNautSensorDescription(
        key="next_event",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=_next_value,
        attrs_fn=_next_attrs,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: KultuNautConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors."""
    coordinator = entry.runtime_data
    async_add_entities(KultuNautSensor(coordinator, d) for d in SENSORS)


class KultuNautSensor(KultuNautEntity, SensorEntity):
    """A KultuNaut sensor."""

    entity_description: KultuNautSensorDescription
    # Lists can be large; keep them out of the recorder database.
    _unrecorded_attributes = frozenset({"events", "description", "image"})

    def __init__(
        self,
        coordinator: KultuNautCoordinator,
        description: KultuNautSensorDescription,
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
