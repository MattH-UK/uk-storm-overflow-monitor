"""Tests for storm overflow geolocation entities."""
from __future__ import annotations

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from custom_components.uk_storm_overflow.geo_location import (
    OverflowGeolocationEvent,
    _async_assign_overflow_map_label,
)
from custom_components.uk_storm_overflow.models import OverflowSite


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


def test_geolocation_entity_ignores_provider_name_for_marker_label():
    """Provider shorthand names are replaced by the stable site reference."""
    site = OverflowSite(
        site_id="yorkshire_water:YWS00893",
        provider="Yorkshire Water",
        status="active",
        name="Y",
        latitude=53.8,
        longitude=-1.5,
    )

    entity = OverflowGeolocationEvent(MagicMock(), site)

    assert entity._attr_name == "YWS00893"
    assert entity.extra_state_attributes["site_reference"] == "YWS00893"


def test_geolocation_entity_replaces_unknown_name_with_site_reference():
    """A provider placeholder must not become the marker's displayed name."""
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
    assert entity.extra_state_attributes["site_reference"] == "SVT00304"


def test_geolocation_entity_only_reports_changed_data():
    """Unchanged provider records should not trigger Home Assistant state writes."""
    site = OverflowSite(
        site_id="severn_trent:SVT00304",
        provider="Severn Trent Water",
        status="active",
        latitude=52.5,
        longitude=-2.7,
    )
    entity = OverflowGeolocationEvent(MagicMock(), site)

    assert entity.update_from_site(site) is False

    site.status = "recent"
    site.status_raw = "Recent"
    assert entity.update_from_site(site) is True
    assert entity.extra_state_attributes["status"] == "recent"
