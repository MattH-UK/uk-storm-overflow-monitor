"""National summary sensors."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, NAME
from .coordinator import StormOverflowCoordinator

SENSORS = {
    "total_sites": ("Monitored sites", "mdi:map-marker-multiple"),
    "active": ("Active overflows", "mdi:waves"),
    "recent": ("Recent overflows", "mdi:history"),
    "offline": ("Offline monitors", "mdi:access-point-off"),
    "under_investigation": ("Sites under investigation", "mdi:magnify"),
    "no_data": ("Sites with no data", "mdi:database-off"),
    "unknown": ("Sites with unknown status", "mdi:help-circle-outline"),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: StormOverflowCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        OverflowSummarySensor(coordinator, key, label, icon)
        for key, (label, icon) in SENSORS.items()
    )


class OverflowSummarySensor(CoordinatorEntity[StormOverflowCoordinator], SensorEntity):
    """One aggregate sensor."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = "sites"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, key: str, label: str, icon: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_name = label
        self._attr_icon = icon
        self._attr_unique_id = f"uk_storm_overflow_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, "national_summary")},
            name=NAME,
            manufacturer=NAME,
        )

    @property
    def available(self) -> bool:
        """Do not report zero counts until at least one provider has supplied data."""
        return any(
            provider.get("has_data", False)
            for provider in self.coordinator.data.get("providers", {}).values()
        )

    @property
    def native_value(self) -> int:
        return int(self.coordinator.data.get(self._key, 0))

    @property
    def extra_state_attributes(self) -> dict:
        """Expose source health without creating one entity per provider."""
        data = self.coordinator.data
        return {
            "last_update": data.get("last_update"),
            "providers": data.get("providers", {}),
        }
