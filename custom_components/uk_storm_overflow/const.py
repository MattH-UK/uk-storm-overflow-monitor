"""Constants for UK Storm Overflow Monitor."""
from homeassistant.const import Platform

DOMAIN = "uk_storm_overflow"
NAME = "UK Storm Overflow Monitor"
LABEL_OVERFLOW_MAP = "Overflow Map"
PLATFORMS: list[Platform] = [Platform.SENSOR, Platform.GEO_LOCATION]
CONF_ENABLED_PROVIDERS = "enabled_providers"
CONF_ENABLE_MAP_ENTITIES = "enable_map_entities"
DEFAULT_ENABLE_MAP_ENTITIES = False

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
SUPPORTED_PROVIDER_KEYS = (
    "yorkshire_water",
    "severn_trent",
    "anglian_water",
    "wessex_water",
    "united_utilities",
    "thames_water",
    "south_west_water",
    "southern_water",
    "northumbrian_water",
    "welsh_water",
    "scottish_water",
)
DEFAULT_ENABLED_PROVIDERS = SUPPORTED_PROVIDER_KEYS

STATUS_ACTIVE = "active"
STATUS_INACTIVE = "inactive"
STATUS_RECENT = "recent"
STATUS_OFFLINE = "offline"
STATUS_UNDER_INVESTIGATION = "under_investigation"
STATUS_NO_DATA = "no_data"
STATUS_UNKNOWN = "unknown"
