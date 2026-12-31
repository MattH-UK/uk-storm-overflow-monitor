"""National summary and data-health sensors."""
from __future__ import annotations

from datetime import datetime, timezone

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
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
HEALTH_SENSORS = {
    "healthy_providers": ("Healthy providers", "mdi:check-network", "providers"),
    "unavailable_providers": ("Unavailable providers", "mdi:alert-network", "providers"),
    "oldest_data_age": ("Oldest provider data age", "mdi:clock-alert-outline", "minutes"),
    "last_national_update": ("Last national update", "mdi:clock-check-outline", "timestamp"),
}


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: StormOverflowCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        *(OverflowSummarySensor(coordinator, key, label, icon)
          for key, (label, icon) in SENSORS.items()),
        *(OverflowHealthSensor(coordinator, key, label, icon, kind)
          for key, (label, icon, kind) in HEALTH_SENSORS.items()),
        RegionalWeatherSensor(coordinator),
    ])


class _BaseOverflowSensor(CoordinatorEntity[StormOverflowCoordinator], SensorEntity):
    """Shared entity identity and availability."""

    _attr_has_entity_name = True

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
        """Wait for at least one provider to return real data."""
        return any(p.get("has_data", False)
                   for p in self.coordinator.data.get("providers", {}).values())

    @property
    def extra_state_attributes(self) -> dict:
        data = self.coordinator.data
        return {"last_update": data.get("last_update"),
                "providers": data.get("providers", {})}


class OverflowSummarySensor(_BaseOverflowSensor):
    """One aggregate site-count sensor."""

    _attr_native_unit_of_measurement = "sites"
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int:
        return int(self.coordinator.data.get(self._key, 0))


class OverflowHealthSensor(_BaseOverflowSensor):
    """Expose provider freshness and national refresh health."""

    def __init__(self, coordinator, key: str, label: str, icon: str, kind: str) -> None:
        super().__init__(coordinator, key, label, icon)
        self._kind = kind
        if kind == "timestamp":
            self._attr_device_class = SensorDeviceClass.TIMESTAMP
        else:
            self._attr_native_unit_of_measurement = kind
            self._attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self):
        providers = self.coordinator.data.get("providers", {})
        if self._key == "healthy_providers":
            return sum(p.get("available", False) for p in providers.values())
        if self._key == "unavailable_providers":
            return sum(not p.get("available", False) for p in providers.values())
        if self._key == "oldest_data_age":
            dates = [_parse_timestamp(p.get("last_success")) for p in providers.values()]
            valid = [date for date in dates if date is not None]
            if not valid:
                return None
            return round((datetime.now(timezone.utc) - min(valid)).total_seconds() / 60, 1)
        if self._key == "last_national_update":
            return _parse_timestamp(self.coordinator.data.get("last_update"))
        return None


def _parse_timestamp(value: str | None) -> datetime | None:
    """Parse an ISO timestamp into an aware UTC datetime."""
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)



class RegionalWeatherSensor(CoordinatorEntity[StormOverflowCoordinator], SensorEntity):
    """Current Open-Meteo conditions for the selected water company region."""

    _attr_has_entity_name = True
    _attr_name = "Regional weather"
    _attr_icon = "mdi:weather-partly-cloudy"
    _attr_unique_id = "uk_storm_overflow_regional_weather"
    _attr_native_unit_of_measurement = "°C"
    _attr_suggested_display_precision = 1

    def __init__(self, coordinator: StormOverflowCoordinator) -> None:
        super().__init__(coordinator)
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, "national_summary")},
            name=NAME,
            manufacturer=NAME,
        )

    @property
    def available(self) -> bool:
        """Weather is available only after a successful regional response."""
        weather = self.coordinator.data.get("weather", {})
        return weather.get("temperature") is not None and not weather.get("error")

    @property
    def native_value(self) -> float | None:
        """Return current regional air temperature."""
        return self.coordinator.data.get("weather", {}).get("temperature")

    @property
    def extra_state_attributes(self) -> dict:
        """Expose compact current conditions and rainfall context."""
        weather = self.coordinator.data.get("weather", {})
        return {
            key: value
            for key, value in weather.items()
            if key not in {"temperature", "latitude", "longitude"}
        }
