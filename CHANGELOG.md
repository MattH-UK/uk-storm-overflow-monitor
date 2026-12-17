# Changelog

## 0.1.0

Initial public-release candidate.

- Add a single national Home Assistant config entry with selectable water-company providers.
- Add national summary and provider-health sensors.
- Add independent provider polling and failure handling while retaining last successful data.
- Add site-level geolocation entities for active and recent overflow events with valid coordinates.
- Support nine English ArcGIS provider feeds, Dŵr Cymru Welsh Water and Scottish Water.
- Expose stable site references, provider details, receiving-water information and event timestamps.
- Add automated tests for provider parsing, pagination, coordinator behaviour, config flow, sensors and geolocation entities.
