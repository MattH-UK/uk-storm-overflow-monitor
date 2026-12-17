# UK Storm Overflow Monitor

**Codename: T.I.A. — The Turd Intelligence Agency**  
*Monitoring the nation's movements, one overflow at a time.* 💩🇬🇧

A Home Assistant custom integration for monitoring publicly available storm overflow activity from UK water companies.

> **Early development:** This integration is not yet functional. Provider API clients, parsing, source attribution and tests are still being implemented. Do not rely on it for safety, bathing-water or pollution decisions.

## Planned coverage

The initial target is the validated public feeds for England, Wales and Scotland. Northern Ireland is not included until a suitable public feed has been identified and validated.

## Installation

Installation instructions will be added when the first working release is available. This repository is under active development and is not ready for HACS installation.

## Design principles

- One national config entry, with individual provider enable/disable options.
- Lightweight aggregate sensors by default; no entity per overflow site.
- Independent provider refresh and failure handling.
- Preserve provider-specific fields and original status values.
- A monitoring indication is not laboratory-confirmed pollution or proof of a discharge.
- Public read-only endpoints only.

## Data providers and attribution

Provider endpoints, refresh frequencies, status semantics and licensing/attribution will be documented before the first public release.

## Development

The integration domain is `uk_storm_overflow`; code lives in `custom_components/uk_storm_overflow/`.

Provider handlers are being developed separately for the English ArcGIS feeds, Dŵr Cymru Welsh Water and Scottish Water. This repository is completely separate from the UK Electricity Grid integration.
