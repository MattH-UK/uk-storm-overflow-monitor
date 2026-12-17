"""Constants for UK Storm Overflow Monitor."""
from homeassistant.const import Platform

DOMAIN = "uk_storm_overflow"
NAME = "UK Storm Overflow Monitor"
PLATFORMS: list[Platform] = [Platform.SENSOR]
CONF_ENABLED_PROVIDERS = "enabled_providers"

PROVIDERS = {
    "yorkshire_water": "Yorkshire Water",
    "severn_trent": "Severn Trent Water",
    "anglian_water": "Anglian Water",
    "wessex_water": "Wessex Water",
    "united_utilities": "United Utilities",
    "thames_water": "Thames Water",
    "south_west_water": "South West Water",
    "southern_water": "Southern Water",
    "northumbrian_water": "Northumbrian Water",
    "welsh_water": "Dŵr Cymru Welsh Water",
    "scottish_water": "Scottish Water",
}
DEFAULT_ENABLED_PROVIDERS = tuple(PROVIDERS)

STATUS_ACTIVE = "active"
STATUS_INACTIVE = "inactive"
STATUS_RECENT = "recent"
STATUS_OFFLINE = "offline"
STATUS_UNDER_INVESTIGATION = "under_investigation"
STATUS_NO_DATA = "no_data"
STATUS_UNKNOWN = "unknown"
