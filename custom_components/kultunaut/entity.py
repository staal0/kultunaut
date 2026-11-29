"""Base entity for KultuNaut Events."""

from __future__ import annotations

from urllib.parse import urlencode

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import AREAS, DOMAIN, EVENT_LIST_URL
from .coordinator import KultuNautCoordinator


class KultuNautEntity(CoordinatorEntity[KultuNautCoordinator]):
    """Common device info and naming."""

    _attr_has_entity_name = True
    _attr_attribution = "Data from KultuNaut"

    def __init__(self, coordinator: KultuNautCoordinator, key: str) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        area_param = coordinator.client.area_param if coordinator.client else ""
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="KultuNaut",
            model="Events · "
            + (
                ", ".join(t.strip() for t in coordinator.locations)
                if coordinator.locations
                else AREAS.get(coordinator.area, coordinator.area)
            ),
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=(
                f"{EVENT_LIST_URL}?{urlencode({'Area': area_param})}"
                if area_param
                else EVENT_LIST_URL
            ),
        )
