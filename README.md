# UK Storm Overflow Monitor

A Home Assistant custom integration that brings publicly available storm overflow monitoring data from water companies across England, Wales and Scotland into one national view.

**Codename: T.I.A. — The Turd Intelligence Agency** 💩🇬🇧

> **Important:** This integration reports information published by the water-company data services. It is not a regulatory service, pollution warning system or substitute for official bathing-water, environmental-health or emergency advice. Provider data can be delayed, incomplete, unavailable or revised.

## Features

- One Home Assistant config entry for the national service.
- Choose which water-company providers to enable.
- National summary sensors for monitored sites, active and recent overflows, offline monitors, sites under investigation, sites with no data and unknown statuses.
- Provider health information, including connection availability, last successful update and site counts.
- Map entities for active and recently active sites when usable coordinates are supplied.
- Site references, provider names, receiving-water information and event timestamps exposed as entity attributes.
- Independent provider refresh and failure handling: one provider failing does not discard the last successful data from other providers.
- Paged retrieval for ArcGIS feeds, with stable provider site identifiers.

## Supported providers

The integration currently includes 11 provider feeds:

| Water company | Feed type | Configured refresh interval |
|---|---|---:|
| Yorkshire Water | ArcGIS | 60 minutes |
| Severn Trent Water | ArcGIS | 60 minutes |
| Anglian Water | ArcGIS | 60 minutes |
| Wessex Water | ArcGIS | 5 minutes |
| United Utilities | ArcGIS | 60 minutes |
| Thames Water | ArcGIS | 5 minutes |
| South West Water | ArcGIS | 10 minutes |
| Southern Water | ArcGIS | 2 minutes |
| Northumbrian Water | ArcGIS | 10 minutes |
| Dŵr Cymru Welsh Water | ArcGIS | 10 minutes |
| Scottish Water | Near-real-time API | 15 minutes |

These are the integration's configured polling intervals, not guarantees about how frequently a water company updates its own source data. The coordinator checks for due provider updates every two minutes. A failed provider is retried on a subsequent coordinator cycle; successful data from other providers is retained.

## Installation

### Manual installation

1. Download the integration release ZIP from the repository's **Releases** page.
2. Extract the `uk_storm_overflow` directory from `custom_components`.
3. Copy that directory into your Home Assistant `config/custom_components/` directory so the final path is:

   ```text
   config/
     custom_components/
       uk_storm_overflow/
         __init__.py
         manifest.json
         ...
   ```

4. Restart Home Assistant.
5. Go to **Settings → Devices & services → Add integration**.
6. Search for **UK Storm Overflow Monitor**.
7. Select the water-company providers you want to enable and complete setup.

If the integration is not listed after restarting, check that the folder name and file layout match the path above, then review the Home Assistant logs.

### HACS

The repository includes HACS metadata. HACS installation instructions will be provided once the repository has a published, supported release and is available through the intended HACS distribution route. Until then, use the manual installation instructions above.

## Home Assistant entities

The integration creates national summary and provider-health sensors. Entity IDs use the `uk_storm_overflow_monitor` prefix.

The national summary includes:

- Monitored sites
- Active overflows
- Recent overflows
- Offline monitors
- Sites under investigation
- Sites with no data
- Sites with unknown status

Provider health information includes healthy and unavailable provider counts, the oldest provider data age, the last national update and per-provider diagnostics exposed as attributes.

The geolocation platform creates entities for sites currently reported as active or recently active when the source provides valid latitude and longitude. These entities expose attributes including:

- `site_reference`
- `provider`
- `status` and `status_raw`
- `receiving_water`
- `status_updated_at`
- `latest_event_start`
- `latest_event_end`

A site's presence on the map depends on its reported status and whether coordinates are available. The map is not a complete map of every monitored asset.

## Data interpretation and limitations

- Provider feeds use different schemas and status definitions. The integration normalises the information into common statuses while retaining the provider's raw status value where available.
- A reported active overflow means the provider feed currently reports an active event; it is not independent confirmation of water quality or environmental harm.
- Recent-event history and timestamps depend on the fields supplied by each provider. Some providers may not supply every field.
- Sites without coordinates cannot be shown as map entities.
- Provider outages, source maintenance, API changes, network issues and stale upstream data can affect availability and freshness.
- The integration uses public, read-only provider endpoints. It does not submit data or control water-company systems.

Always consult the relevant water company and official environmental or public-health authorities for authoritative information.

## Troubleshooting

1. Check **Settings → Devices & services → UK Storm Overflow Monitor** and confirm the integration is loaded.
2. Review the integration's provider health attributes and last successful update values.
3. Check **Settings → System → Logs** for provider refresh or API errors.
4. Confirm Home Assistant can reach the relevant provider service.
5. If one provider is unavailable, other providers should continue to refresh independently.

When reporting a problem, include the Home Assistant version, integration version, affected provider and relevant log message. Remove tokens or other sensitive information before sharing logs.

## Development and testing

The integration domain is `uk_storm_overflow`; source code is in `custom_components/uk_storm_overflow/`.

Run the automated tests with:

```bash
python -m pip install -r requirements_test.txt
python -m pytest -v
```

The GitHub Actions test workflow runs the test suite on pushes to `main` and pull requests. A separate manually triggered workflow validates the live public provider feeds.

## Data sources and attribution

The integration reads public feeds operated by the supported water companies. The data remains the property of, and is provided under the terms set by, the respective source organisations. Source schemas, availability and terms can change independently of this project.

Before redistributing provider data or relying on it for a regulated or safety-critical purpose, consult the relevant provider's current terms and notices.

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE).
