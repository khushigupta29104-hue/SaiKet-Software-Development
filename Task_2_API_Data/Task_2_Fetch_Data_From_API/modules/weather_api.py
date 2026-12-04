"""Talks to the Open-Meteo REST APIs (no API key needed).

Two endpoints are used:
1. Geocoding API -> turns a city name into latitude / longitude.
2. Forecast API  -> turns coordinates into current weather + forecast JSON.

Every network problem is converted into a small, friendly exception so the
Streamlit app can show a helpful message instead of crashing.
"""
from __future__ import annotations

import time

import requests

GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
REQUEST_TIMEOUT = 10  # seconds
STATUS_TIMEOUT = 5
FORECAST_DAYS = 5
HEADERS = {"User-Agent": "SkyCast/1.0 (student internship project)"}

CURRENT_FIELDS = (
    "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,"
    "weather_code,cloud_cover,pressure_msl,surface_pressure,wind_speed_10m,"
    "wind_direction_10m,wind_gusts_10m"
)
HOURLY_FIELDS = "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation_probability,visibility"
DAILY_FIELDS = (
    "weather_code,temperature_2m_max,temperature_2m_min,uv_index_max,"
    "precipitation_sum,wind_speed_10m_max,sunrise,sunset"
)


class WeatherAPIError(Exception):
    """Base error. str(error) is always safe to show to the user."""


class CityNotFoundError(WeatherAPIError):
    """The geocoding API found no place with that name."""


class APIConnectionError(WeatherAPIError):
    """Could not reach the API (offline, DNS problem, blocked...)."""


class APITimeoutError(WeatherAPIError):
    """The API did not answer in time."""


class APIResponseError(WeatherAPIError):
    """The API answered, but with an error or unexpected content."""


def _get_json(url: str, params: dict, timeout: float = REQUEST_TIMEOUT) -> dict:
    """GET a URL and return the decoded JSON object, or raise a WeatherAPIError."""
    try:
        response = requests.get(url, params=params, timeout=timeout, headers=HEADERS)
    except requests.exceptions.Timeout as exc:
        raise APITimeoutError(
            "The weather service took too long to respond. Please try again in a few seconds."
        ) from exc
    except requests.exceptions.ConnectionError as exc:
        raise APIConnectionError(
            "Could not connect to the weather service. Check your internet connection and try again."
        ) from exc
    except requests.exceptions.RequestException as exc:
        raise APIConnectionError(f"The request to the weather service failed ({type(exc).__name__}).") from exc

    if response.status_code == 429:
        raise APIResponseError("The weather service is receiving too many requests. Please wait a minute and retry.")
    if response.status_code >= 400:
        reason = ""
        try:
            body = response.json()
            if isinstance(body, dict) and body.get("reason"):
                reason = f": {body['reason']}"
        except ValueError:
            pass
        raise APIResponseError(f"The weather service returned an error (HTTP {response.status_code}){reason}.")

    try:
        data = response.json()
    except ValueError as exc:
        raise APIResponseError("The weather service sent a reply that is not valid JSON.") from exc
    if not isinstance(data, dict):
        raise APIResponseError("The weather service sent a reply in an unexpected format.")
    return data


def _apply_qualifier(places: list[dict], qualifier: str) -> list[dict]:
    """For input like 'Paris, France' put places matching 'France' first."""
    q = qualifier.strip().lower()
    if not q:
        return places
    matches = [
        p for p in places
        if q in (p["admin1"] or "").lower()
        or q in (p["country"] or "").lower()
        or q == (p["country_code"] or "").lower()
    ]
    return matches + [p for p in places if p not in matches] if matches else places


def search_city(name: str, count: int = 5) -> list[dict]:
    """Find up to `count` places matching `name`. Raises CityNotFoundError if none."""
    name = (name or "").strip()
    if not name:
        raise CityNotFoundError("Please enter a city name.")
    query, _, qualifier = name.partition(",")
    query = query.strip() or name

    data = _get_json(
        GEOCODING_URL,
        {"name": query, "count": 10 if qualifier else count, "language": "en", "format": "json"},
    )
    results = data.get("results")
    if not isinstance(results, list) or not results:
        raise CityNotFoundError(
            f"No city called '{name}' was found. Check the spelling or try a nearby larger city."
        )

    places: list[dict] = []
    for item in results:
        if not isinstance(item, dict):
            continue
        try:
            latitude = float(item["latitude"])
            longitude = float(item["longitude"])
        except (KeyError, TypeError, ValueError):
            continue  # skip entries without usable coordinates
        places.append(
            {
                "name": item.get("name") or query,
                "admin1": item.get("admin1") or "",
                "country": item.get("country") or "",
                "country_code": item.get("country_code") or "",
                "latitude": latitude,
                "longitude": longitude,
                "timezone": item.get("timezone") or "",
            }
        )
    if not places:
        raise APIResponseError("The location service answered, but without usable coordinates.")
    return _apply_qualifier(places, qualifier)[:count]


def fetch_forecast(latitude: float, longitude: float) -> dict:
    """Download current weather, hourly data and the 5-day forecast (always in °C and km/h)."""
    try:
        lat, lon = float(latitude), float(longitude)
    except (TypeError, ValueError) as exc:
        raise APIResponseError("The selected place has invalid coordinates.") from exc
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise APIResponseError("The selected place has coordinates outside the valid range.")

    return _get_json(
        FORECAST_URL,
        {
            "latitude": lat,
            "longitude": lon,
            "current": CURRENT_FIELDS,
            "hourly": HOURLY_FIELDS,
            "daily": DAILY_FIELDS,
            "timezone": "auto",
            "forecast_days": FORECAST_DAYS,
            "temperature_unit": "celsius",
            "wind_speed_unit": "kmh",
        },
    )


def check_api_status() -> dict:
    """Quick health check. Never raises; returns {'online', 'latency_ms', 'message'}."""
    started = time.perf_counter()
    try:
        _get_json(GEOCODING_URL, {"name": "London", "count": 1}, timeout=STATUS_TIMEOUT)
    except WeatherAPIError as exc:
        return {"online": False, "latency_ms": None, "message": str(exc)}
    latency = int((time.perf_counter() - started) * 1000)
    return {"online": True, "latency_ms": latency, "message": "Open-Meteo is reachable."}
