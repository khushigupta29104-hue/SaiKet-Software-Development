"""Small helper functions used across SkyCast.

Contains unit conversion, text formatting, input validation and the table that
turns Open-Meteo weather codes (WMO codes) into text and emoji icons.
"""
from __future__ import annotations

import re
from datetime import datetime

import pandas as pd

DEFAULT_CITY = "London"
MAX_RECENT_CITIES = 6
UNIT_CELSIUS = "°C"
UNIT_FAHRENHEIT = "°F"
NOT_AVAILABLE = "N/A"

# WMO weather code -> (description, day icon, night icon)
WEATHER_CODES = {
    0: ("Clear sky", "☀️", "🌙"),
    1: ("Mainly clear", "🌤️", "🌙"),
    2: ("Partly cloudy", "⛅", "☁️"),
    3: ("Overcast", "☁️", "☁️"),
    45: ("Fog", "🌫️", "🌫️"),
    48: ("Freezing fog", "🌫️", "🌫️"),
    51: ("Light drizzle", "🌦️", "🌧️"),
    53: ("Moderate drizzle", "🌦️", "🌧️"),
    55: ("Dense drizzle", "🌧️", "🌧️"),
    56: ("Light freezing drizzle", "🌧️", "🌧️"),
    57: ("Dense freezing drizzle", "🌧️", "🌧️"),
    61: ("Slight rain", "🌦️", "🌧️"),
    63: ("Moderate rain", "🌧️", "🌧️"),
    65: ("Heavy rain", "🌧️", "🌧️"),
    66: ("Light freezing rain", "🌧️", "🌧️"),
    67: ("Heavy freezing rain", "🌧️", "🌧️"),
    71: ("Slight snow", "🌨️", "🌨️"),
    73: ("Moderate snow", "🌨️", "🌨️"),
    75: ("Heavy snow", "❄️", "❄️"),
    77: ("Snow grains", "❄️", "❄️"),
    80: ("Slight rain showers", "🌦️", "🌧️"),
    81: ("Moderate rain showers", "🌧️", "🌧️"),
    82: ("Violent rain showers", "⛈️", "⛈️"),
    85: ("Slight snow showers", "🌨️", "🌨️"),
    86: ("Heavy snow showers", "❄️", "❄️"),
    95: ("Thunderstorm", "⛈️", "⛈️"),
    96: ("Thunderstorm with slight hail", "⛈️", "⛈️"),
    99: ("Thunderstorm with heavy hail", "⛈️", "⛈️"),
}

_COMPASS = [
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
]

_BAD_CITY_CHARS = re.compile(r"[\d<>{}\[\]\\/|;:\"=+*&^%$#@!?~`_()]")


def is_missing(value) -> bool:
    """True for None / NaN / pandas NA."""
    if value is None:
        return True
    try:
        return bool(pd.isna(value))
    except (TypeError, ValueError):
        return False


def describe_weather_code(code, is_day: bool = True) -> tuple[str, str]:
    """Return (description, emoji icon) for a WMO weather code."""
    try:
        key = int(code)
    except (TypeError, ValueError):
        return ("Unknown conditions", "🌡️")
    entry = WEATHER_CODES.get(key)
    if entry is None:
        return ("Unknown conditions", "🌡️")
    description, day_icon, night_icon = entry
    return (description, day_icon if is_day else night_icon)


def celsius_to_fahrenheit(celsius: float) -> float:
    return celsius * 9 / 5 + 32


def convert_temperature(value, unit: str):
    """Convert a Celsius value to the chosen unit. Missing values stay None."""
    if is_missing(value):
        return None
    if unit == UNIT_CELSIUS:
        return float(value)
    if unit == UNIT_FAHRENHEIT:
        return celsius_to_fahrenheit(float(value))
    raise ValueError(f"Unsupported temperature unit: {unit!r}")


def format_temperature(value, unit: str, decimals: int = 0) -> str:
    """Format a Celsius value, e.g. 21.4 -> '21°C' (or '71°F')."""
    converted = convert_temperature(value, unit)
    if converted is None:
        return NOT_AVAILABLE
    if round(converted, decimals) == 0:
        converted = 0.0  # avoids "-0°C"
    return f"{converted:.{decimals}f}{unit}"


def format_number(value, suffix: str = "", decimals: int = 0) -> str:
    if is_missing(value):
        return NOT_AVAILABLE
    return f"{float(value):.{decimals}f}{suffix}"


def format_visibility(meters) -> str:
    if is_missing(meters):
        return NOT_AVAILABLE
    return f"{float(meters) / 1000:.1f} km"


def wind_direction_to_compass(degrees) -> str:
    if is_missing(degrees):
        return ""
    index = int((float(degrees) % 360) / 22.5 + 0.5) % 16
    return _COMPASS[index]


def describe_uv(value) -> str:
    if is_missing(value):
        return "Not available"
    value = float(value)
    if value < 3:
        return "Low"
    if value < 6:
        return "Moderate"
    if value < 8:
        return "High"
    if value < 11:
        return "Very high"
    return "Extreme"


def format_place(place: dict) -> str:
    """'Lucknow, Uttar Pradesh, India' (skips empty / repeated parts)."""
    parts: list[str] = []
    for key in ("name", "admin1", "country"):
        text = str(place.get(key) or "").strip()
        if text and (not parts or parts[-1].lower() != text.lower()):
            parts.append(text)
    return ", ".join(parts) if parts else "Unknown place"


def format_timestamp(moment: datetime) -> str:
    """'03 Dec 2026, 14:05:12 UTC+05:30'"""
    moment = moment.astimezone() if moment.tzinfo is None else moment
    offset = moment.strftime("%z") or "+0000"
    return f"{moment:%d %b %Y, %H:%M:%S} UTC{offset[:3]}:{offset[3:]}"


def format_local_time(iso_text) -> str:
    """Turn an API time like '2026-12-03T14:30' into 'Thu 03 Dec, 14:30'."""
    try:
        return datetime.fromisoformat(str(iso_text)).strftime("%a %d %b, %H:%M")
    except (TypeError, ValueError):
        return NOT_AVAILABLE


def validate_city_name(raw) -> tuple[bool, str, str]:
    """Check what the user typed. Returns (is_valid, cleaned_text, message)."""
    cleaned = " ".join(str(raw or "").split())
    if not cleaned:
        return False, "", "Please type a city name before searching."
    if len(cleaned) < 2:
        return False, cleaned, "City names need at least 2 characters."
    if len(cleaned) > 100:
        return False, cleaned, "That name is too long. Please enter a city name under 100 characters."
    if _BAD_CITY_CHARS.search(cleaned):
        return False, cleaned, (
            "City names can't contain numbers or symbols such as @ # $ / ( ). "
            "Try something like 'Paris' or 'New York'."
        )
    if not any(ch.isalpha() for ch in cleaned):
        return False, cleaned, "Please enter a valid city name using letters."
    return True, cleaned, ""
