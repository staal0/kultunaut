"""Base entity for LigeHer.nu Events."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import AREAS, CALENDAR_URL, DOMAIN
from .coordinator import LigeHerNuCoordinator


class LigeHerNuEntity(CoordinatorEntity[LigeHerNuCoordinator]):
    """Common device info and naming."""

    _attr_has_entity_name = True
    _attr_attribution = "Data from LigeHer.nu and KultuNaut"

    def __init__(self, coordinator: LigeHerNuCoordinator, key: str) -> None:
        """Initialise the entity."""
        super().__init__(coordinator)
        entry = coordinator.config_entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="LigeHer.nu",
            model="Events · "
            + (
                ", ".join(t.strip() for t in coordinator.locations)
                if coordinator.locations
                else AREAS.get(coordinator.area, coordinator.area)
            ),
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=CALENDAR_URL.format(region=coordinator.region),
        )
