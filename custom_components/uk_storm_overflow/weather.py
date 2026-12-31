"""Regional Open-Meteo weather lookup for the selected water company."""
from __future__ import annotations

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=15)
LOCAL_TZ = ZoneInfo("Europe/London")

# Representative regional centres. These are indicative locations, not
# forecasts for every part of a water company's service area.
SUPPLIER_LOCATIONS: dict[str, tuple[str, float, float]] = {
    "Severn Trent": ("Birmingham", 52.4862, -1.8904),
    "United Utilities": ("Manchester", 53.4808, -2.2426),
    "Yorkshire Water": ("Leeds", 53.8008, -1.5491),
    "Anglian Water": ("Peterborough", 52.5695, -0.2405),
    "Wessex Water": ("Bristol", 51.4545, -2.5879),
    "Thames Water": ("London", 51.5072, -0.1276),
    "Southern Water": ("Southampton", 50.9097, -1.4044),
    "South West Water": ("Exeter", 50.7184, -3.5339),
    "Dŵr Cymru Welsh Water": ("Cardiff", 51.4816, -3.1791),
    "Welsh Water": ("Cardiff", 51.4816, -3.1791),
    "Northumbrian Water": ("Newcastle", 54.9783, -1.6178),
    "Scottish Water": ("Glasgow", 55.8642, -4.2518),
}

WEATHER_CODES = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    56: "Light freezing drizzle",
    57: "Dense freezing drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    66: "Light freezing rain",
    67: "Heavy freezing rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    77: "Snow grains",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    85: "Slight snow showers",
    86: "Heavy snow showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


async def async_fetch_regional_weather(
    hass: HomeAssistant, supplier: str
) -> dict:
    """Fetch current conditions and 24-hour rainfall for one selected supplier."""
    location = SUPPLIER_LOCATIONS.get(supplier)
    if location is None:
        raise ValueError(f"No representative weather location configured for {supplier}")

    city, latitude, longitude = location
    session = async_get_clientsession(hass)
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": (
            "temperature_2m,relative_humidity_2m,apparent_temperature,"
            "precipitation,rain,showers,weather_code,cloud_cover,"
            "wind_speed_10m,wind_direction_10m"
        ),
        "hourly": "precipitation,precipitation_probability",
        "past_days": 1,
        "forecast_days": 2,
        "timezone": "Europe/London",
    }

    async with session.get(
        "https://api.open-meteo.com/v1/forecast",
        params=params,
        timeout=REQUEST_TIMEOUT,
    ) as response:
        response.raise_for_status()
        payload = await response.json(content_type=None)

    current = payload.get("current") or {}
    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []
    precipitation = hourly.get("precipitation") or []
    probabilities = hourly.get("precipitation_probability") or []
    now = datetime.now(LOCAL_TZ)
    previous_cutoff = now - timedelta(hours=24)
    next_cutoff = now + timedelta(hours=24)
    past_rain = 0.0
    forecast_rain = 0.0
    forecast_probabilities: list[float] = []

    for index, value in enumerate(times):
        if index >= len(precipitation):
            break
        try:
            point_time = datetime.fromisoformat(value).replace(tzinfo=LOCAL_TZ)
            amount = float(precipitation[index] or 0)
        except (TypeError, ValueError):
            continue
        if previous_cutoff <= point_time <= now:
            past_rain += amount
        elif now < point_time <= next_cutoff:
            forecast_rain += amount
            if index < len(probabilities) and probabilities[index] is not None:
                forecast_probabilities.append(float(probabilities[index]))

    code = current.get("weather_code")
    return {
        "supplier": supplier,
        "location": city,
        "latitude": latitude,
        "longitude": longitude,
        "temperature": current.get("temperature_2m"),
        "feels_like": current.get("apparent_temperature"),
        "condition": WEATHER_CODES.get(code, "Unknown"),
        "weather_code": code,
        "humidity": current.get("relative_humidity_2m"),
        "current_rainfall": current.get("precipitation"),
        "rainfall_last_24h": round(past_rain, 1),
        "rainfall_next_24h": round(forecast_rain, 1),
        "rain_chance_next_24h": max(forecast_probabilities) if forecast_probabilities else None,
        "wind_speed": current.get("wind_speed_10m"),
        "wind_direction": current.get("wind_direction_10m"),
        "cloud_cover": current.get("cloud_cover"),
        "updated_at": datetime.now(LOCAL_TZ).isoformat(),
        "attribution": "Open-Meteo",
        "error": None,
    }
