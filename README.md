# UK Storm Overflow Monitor

<p align="center">
  <img src="https://raw.githubusercontent.com/MattH-UK/uk-storm-overflow-monitor/main/custom_components/uk_storm_overflow/brand/logo.png" alt="UK Storm Overflow Monitor" width="444">
</p>

<p align="center">
  A national Home Assistant view of publicly reported storm overflow activity across the UK.
</p>

<p align="center">
  <a href="https://github.com/MattH-UK/uk-storm-overflow-monitor/releases/latest"><img src="https://img.shields.io/github/v/release/MattH-UK/uk-storm-overflow-monitor?display_name=tag&sort=semver" alt="Latest release"></a>
  <a href="https://github.com/MattH-UK/uk-storm-overflow-monitor/actions/workflows/tests.yml"><img src="https://github.com/MattH-UK/uk-storm-overflow-monitor/actions/workflows/tests.yml/badge.svg?branch=main" alt="Tests"></a>
  <a href="https://github.com/MattH-UK/uk-storm-overflow-monitor/actions/workflows/hassfest.yml"><img src="https://github.com/MattH-UK/uk-storm-overflow-monitor/actions/workflows/hassfest.yml/badge.svg?branch=main" alt="Hassfest"></a>
  <a href="https://github.com/MattH-UK/uk-storm-overflow-monitor/actions/workflows/validate-hacs.yml"><img src="https://github.com/MattH-UK/uk-storm-overflow-monitor/actions/workflows/validate-hacs.yml/badge.svg?branch=main" alt="HACS validation"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/MattH-UK/uk-storm-overflow-monitor" alt="MIT License"></a>
</p>

UK Storm Overflow Monitor is a Home Assistant custom integration that brings publicly available storm overflow monitoring data from water-company services into one national view. Choose the providers you want to monitor and see national activity, provider health and available site locations from Home Assistant.

> [!IMPORTANT]
> This integration reports information published by water-company data services. It is not a regulatory service, pollution warning system or substitute for official bathing-water, environmental-health or emergency advice. Provider data can be delayed, incomplete, unavailable or revised.

## Features

- **Choose your providers** — enable only the water-company feeds you want to include.
- **National overview** — summary sensors for monitored sites, active and recent overflows, offline monitors, sites under investigation, sites with no data and unknown statuses.
- **Provider health** — availability, last successful update and site counts for each configured provider.
- **Site locations** — map entities for active and recently active sites when valid coordinates are supplied.
- **Useful site details** — provider, site reference, receiving water and event timestamps exposed as entity attributes.
- **Independent provider updates** — a provider failure does not discard the last successful data from other providers.
- **Efficient feed handling** — paged retrieval for ArcGIS feeds and stable provider site identifiers.

## Supported providers

The integration currently supports 11 provider feeds.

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

### HACS

The repository is prepared for HACS. While inclusion in the HACS default catalogue is pending, it can be added as a custom repository:

1. Open **HACS** in Home Assistant.
2. Open **Integrations**, then select the three-dot menu.
3. Choose **Custom repositories**.
4. Add `https://github.com/MattH-UK/uk-storm-overflow-monitor` and select **Integration** as the category.
5. Add the repository, find **UK Storm Overflow Monitor** in HACS and install it.
6. Restart Home Assistant.
7. Go to **Settings → Devices & services → Add integration**.
8. Search for **UK Storm Overflow Monitor**, then select the providers you want to enable.

Once the repository is available in the HACS default catalogue, the custom-repository step will no longer be necessary.

### Manual installation

1. Download the integration ZIP from the [latest release](https://github.com/MattH-UK/uk-storm-overflow-monitor/releases/latest).
2. Extract the `uk_storm_overflow` directory from `custom_components`.
3. Copy it into your Home Assistant `config/custom_components/` directory. The resulting path should be:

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
6. Search for **UK Storm Overflow Monitor** and complete setup.

If the integration does not appear after restarting, check the folder name and file layout, then review the Home Assistant logs.

## Configuration

Setup is performed through the Home Assistant config flow:

1. Add **UK Storm Overflow Monitor** from **Settings → Devices & services**.
2. Select the water-company providers you want to enable.
3. Complete setup and allow the first provider refreshes to run.

You can choose which providers to use, rather than querying every supported feed. This helps keep the integration's workload appropriate for your Home Assistant installation.

## Dashboard example

The following example shows how to build a simple overview using the integration's sensors. It does not require a custom Home Assistant theme or a local background image.

Download the [complete dashboard YAML](docs/uk-overflow-monitor-dashboard.yaml) (the full national overview, supplier maps, rainfall summary and pop-up cards). A smaller [starter example](docs/dashboard-example.yaml) is also available.

The screenshots below show the dashboard in use, including the national overview, supplier-filtered map and regional rainfall summary. The YAML example provides a theme-independent starting point; it can be extended with the additional views shown.

### Dashboard screenshots

**National overview and overflow activity**

![UK Overflow Monitor national dashboard](https://github.com/user-attachments/assets/a37c9c7a-c9a2-42b6-81cb-fb35eba0bbcb)

**Supplier view and regional activity**

![UK Overflow Monitor supplier dashboard](https://github.com/user-attachments/assets/6eee9d41-7aa1-43cf-9c9d-f53a1ea6e48b)

### Frontend requirements

The full example uses these community frontend cards:
- [auto-entities](https://github.com/thomasloven/lovelace-auto-entities)
- [map-card](https://github.com/nekzilo/map-card)
- [Bubble Card](https://github.com/Clooos/Bubble-Card)
- [Popup Card](https://github.com/kinghat/lovelace-popup-card)
- [card-mod](https://github.com/thomasloven/lovelace-card-mod)

It also expects an `input_select.water_company` helper with the supplier names used in the configuration. Create that helper in Home Assistant if it is not already present, and adjust entity IDs or supplier labels if your installation differs.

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

- Provider feeds use different schemas and status definitions. The integration normalises information into common statuses while retaining the provider's raw status value where available.
- A reported active overflow means the provider feed currently reports an active event. It is not independent confirmation of water quality or environmental harm.
- Recent-event history and timestamps depend on the fields supplied by each provider. Some providers may not supply every field.
- Sites without coordinates cannot be shown as map entities.
- Provider outages, source maintenance, API changes, network issues and stale upstream data can affect availability and freshness.
- The integration uses public, read-only provider endpoints. It does not submit data to or control water-company systems.

Always consult the relevant water company and official environmental or public-health authorities for authoritative information.

## Troubleshooting

1. Check **Settings → Devices & services → UK Storm Overflow Monitor** and confirm the integration is loaded.
2. Review the provider health attributes and last successful update values.
3. Check **Settings → System → Logs** for provider refresh or API errors.
4. Confirm Home Assistant can reach the relevant provider service.
5. If one provider is unavailable, other providers should continue to refresh independently.

When reporting a problem, include your Home Assistant version, integration version, affected provider and relevant log message. Remove tokens or other sensitive information before sharing logs.

## Development and testing

The integration domain is `uk_storm_overflow`. Source code is located in `custom_components/uk_storm_overflow/`.

Run the automated tests locally:

```bash
python -m pip install -r requirements_test.txt
python -m pytest -v
```

GitHub Actions runs the test suite, Home Assistant Hassfest validation and HACS validation. A separate manually triggered workflow validates the live public provider feeds.

## Data sources and attribution

The integration reads public feeds operated by the supported water companies. The data remains the property of, and is provided under the terms set by, the respective source organisations. Source schemas, availability and terms can change independently of this project.

Before redistributing provider data or relying on it for a regulated or safety-critical purpose, consult the relevant provider's current terms and notices.

## Support

- **Bug reports and feature requests:** [GitHub Issues](https://github.com/MattH-UK/uk-storm-overflow-monitor/issues)
- **Source code and releases:** [GitHub repository](https://github.com/MattH-UK/uk-storm-overflow-monitor)

When opening an issue, include relevant versions, the affected provider and a concise description of the problem. Redact personal information and secrets from logs.

## License

This project is licensed under the [MIT License](LICENSE).
