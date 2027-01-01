""""Tests for storm overflow geolocation entities."""
from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from custom_components.uk_storm_overflow.geo_location import (
    _async_assign_overflow_map_label,
)


def test_assign_overflow_map_label_preserves_existing_labels(hass):
    """The integration adds its label without removing user labels."""
    label_registry = MagicMock()
    label_registry.async_get_label_by_name.return_value = SimpleNamespace(
        label_id="overflow_map"
    )
    entity_registry = MagicMock()
    entity_registry.async_get.return_value = SimpleNamespace(
        labels={"existing_label"}
    )

    with (
        patch(
            "custom_components.uk_storm_overflow.geo_location.lr.async_get",
            return_value=label_registry,
        ),
        patch(
            "custom_components.uk_storm_overflow.geo_location.er.async_get",
            return_value=entity_registry,
        ),
    ):
        _async_assign_overflow_map_label(
            hass, "geo_location.severn_trent_water_svt00558"
        )

    entity_registry.async_update_entity.assert_called_once_with(
        "geo_location.severn_trent_water_svt00558",
        labels={"existing_label", "overflow_map"},
    )


def test_assign_overflow_map_label_does_nothing_when_label_missing(hass):
    """The integration does not create the label on the user's behalf."""
    label_registry = MagicMock()
    label_registry.async_get_label_by_name.return_value = None
    entity_registry = MagicMock()

    with (
        patch(
            "custom_components.uk_storm_overflow.geo_location.lr.async_get",
            return_value=label_registry,
        ),
        patch(
            "custom_components.uk_storm_overflow.geo_location.er.async_get",
            return_value=entity_registry,
        ),
    ):
        _async_assign_overflow_map_label(
            hass, "geo_location.severn_trent_water_svt00558"
        )

    entity_registry.async_get.assert_not_called()
    entity_registry.async_update_entity.assert_not_called()


def test_geolocation_entity_uses_site_reference_as_name():
    """The stable provider reference is used as the marker name."""
    from custom_components.uk_storm_overflow.geo_location import (
        OverflowGeolocationEvent,
    )
    from custom_components.uk_storm_overflow.models import OverflowSite

    site = OverflowSite(
        site_id="severn_trent:SVT00304",
        provider="Severn Trent Water",
        status="active",
        name=None,
        latitude=52.5,
        longitude=-2.7,
    )

    entity = OverflowGeolocationEvent(MagicMock(), site)

    assert entity._attr_name == "SVT00304"
    assert entity.extra_state_attributes["site_reference"] == "SVT00304"


def test_geolocation_entity_uses_valid_provider_name_for_marker_label():
    """A meaningful provider site name is used as the marker label."""
    from custom_components.uk_storm_overflow.geo_location import (
        OverflowGeolocationEvent,
    )
    from custom_components.uk_storm_overflow.models import OverflowSite

    site = OverflowSite(
        site_id="yorkshire_water:YWS00893",
        provider="Yorkshire Water",
        status="active",
        name="BURLEY/MENSTON (SHEFFIELD) STW",
        latitude=53.8,
        longitude=-1.5,
    )

    entity = OverflowGeolocationEvent(MagicMock(), site)

    assert entity._attr_name == "BURLEY/MENSTON (SHEFFIELD) STW"
    assert entity.extra_state_attributes["site_name"] == "BURLEY/MENSTON (SHEFFIELD) STW"
    assert entity.extra_state_attributes["site_reference"] == "YWS00893"


def test_geolocation_entity_replaces_unknown_name_with_site_reference():
    """A provider placeholder must not become the marker's displayed name."""
    from custom_components.uk_storm_overflow.geo_location import (
        OverflowGeolocationEvent,
    )
    from custom_components.uk_storm_overflow.models import OverflowSite

    site = OverflowSite(
        site_id="severn_trent:SVT00304",
        provider="Severn Trent Water",
        status="active",
        name=" Unknown ",
        latitude=52.5,
        longitude=-2.7,
    )

    entity = OverflowGeolocationEvent(MagicMock(), site)

    assert entity._attr_name == "SVT00304"
    assert entity.extra_state_attributes["site_name"] is None
    assert entity.extra_state_attributes["site_reference"] == "SVT00304"


def test_manager_only_writes_geolocation_state_when_site_changes(hass):
    """Unchanged sites do not generate redundant Home Assistant state writes."""
    from custom_components.uk_storm_overflow.geo_location import (
        OverflowGeolocationManager,
    )
    from custom_components.uk_storm_overflow.models import OverflowSite

    def make_site(*, name="Works", latitude=52.5):
        return OverflowSite(
            site_id="severn_trent:SVT00304",
            provider="Severn Trent Water",
            status="active",
            name=name,
            latitude=latitude,
            longitude=-2.7,
        )

    coordinator = MagicMock()
    coordinator.data = {"sites": [make_site()]}
    coordinator.async_add_listener.return_value = MagicMock()
    added_entities = []

    manager = OverflowGeolocationManager(
        hass, coordinator, added_entities.extend
    )
    assert len(added_entities) == 1
    entity = added_entities[0]
    entity.async_write_ha_state = MagicMock()

    # A fresh provider object with identical data must not trigger a state write.
    coordinator.data = {"sites": [make_site()]}
    manager._sync()
    entity.async_write_ha_state.assert_not_called()

    # A meaningful change must still be published.
    coordinator.data = {"sites": [make_site(name="Updated Works")]}
    manager._sync()
    entity.async_write_ha_state.assert_called_once()
