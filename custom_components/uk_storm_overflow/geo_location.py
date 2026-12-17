"""Geolocation events for active and recent storm overflow sites."""
from __future__ import annotations

from homeassistant.components.geo_location import GeolocationEvent
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfLength
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_registry import async_get as async_get_entity_registry

from .const import DOMAIN, STATUS_ACTIVE, STATUS_RECENT
from .coordinator import StormOverflowCoordinator
from .models import OverflowSite


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities,
) -> None:
    """Set up live geolocation events for active and recent sites."""
    coordinator: StormOverflowCoordinator = hass.data[DOMAIN][entry.entry_id]
    manager = OverflowGeolocationManager(hass, coordinator, async_add_entities)
    entry.async_on_unload(manager.async_unload)


class OverflowGeolocationEvent(GeolocationEvent):
    """A storm overflow site currently active or recently active."""

    _attr_has_entity_name = True
    _attr_source = DOMAIN
    _attr_icon = "mdi:waves"
    _attr_should_poll = False

    def __init__(self, hass: HomeAssistant, site: OverflowSite) -> None:
        """Initialise a geolocation event."""
        self.hass = hass
        self._attr_unique_id = site.site_id
        self._attr_unit_of_measurement = hass.config.units.length_unit
        self.update_from_site(site)

    def update_from_site(self, site: OverflowSite) -> None:
        """Refresh marker position and details from the latest provider record."""
        self._attr_name = f"{site.provider} · {site.name or site.site_id.rsplit(':', 1)[-1]}"
        self._attr_latitude = site.latitude
        self._attr_longitude = site.longitude
        self._attr_distance = self.hass.config.distance(site.latitude, site.longitude)
        self._site_attributes = {
            "provider": site.provider,
            "status": site.status,
            "status_raw": site.status_raw,
            "receiving_water": site.receiving_water,
            "status_updated_at": (
                site.status_updated_at.isoformat() if site.status_updated_at else None
            ),
            "latest_event_start": (
                site.latest_event_start.isoformat() if site.latest_event_start else None
            ),
            "latest_event_end": (
                site.latest_event_end.isoformat() if site.latest_event_end else None
            ),
        }

    @property
    def extra_state_attributes(self) -> dict:
        """Return useful site details for the map more-info panel."""
        return self._site_attributes


class OverflowGeolocationManager:
    """Keep map entities in sync with active/recent sites."""

    def __init__(self, hass, coordinator, async_add_entities) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self.async_add_entities = async_add_entities
        self.entities: dict[str, OverflowGeolocationEvent] = {}
        self._unsub = coordinator.async_add_listener(self._handle_update)
        self._sync()

    @callback
    def _handle_update(self) -> None:
        self._sync()

    @callback
    def _sync(self) -> None:
        sites = {
            site.site_id: site
            for site in self.coordinator.data.get("sites", [])
            if site.status in (STATUS_ACTIVE, STATUS_RECENT)
            and site.latitude is not None
            and site.longitude is not None
        }

        removed = set(self.entities) - set(sites)
        for site_id in removed:
            entity = self.entities.pop(site_id)
            self.hass.async_create_task(self._remove_entity(entity))

        new_entities = []
        for site_id, site in sites.items():
            if site_id in self.entities:
                entity = self.entities[site_id]
                entity.update_from_site(site)
                entity.async_write_ha_state()
            else:
                entity = OverflowGeolocationEvent(self.hass, site)
                self.entities[site_id] = entity
                new_entities.append(entity)

        if new_entities:
            self.async_add_entities(new_entities)

    async def _remove_entity(self, entity: OverflowGeolocationEvent) -> None:
        registry = async_get_entity_registry(self.hass)
        if entity.entity_id:
            registry.async_remove(entity.entity_id)
        await entity.async_remove(force_remove=True)

    @callback
    def async_unload(self) -> None:
        """Stop listening for coordinator updates."""
        self._unsub()
