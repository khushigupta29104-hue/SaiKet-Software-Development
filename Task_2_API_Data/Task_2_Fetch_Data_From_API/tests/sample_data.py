"""Test-only helpers that build responses shaped like the real Open-Meteo API.

These are used ONLY by the automated tests. The app itself never uses them.
"""
from __future__ import annotations

from datetime import date, timedelta


def sample_geocoding_response() -> dict:
    return {"results": [
        {"name": "London", "latitude": 51.50853, "longitude": -0.12574, "country": "United Kingdom",
         "country_code": "GB", "admin1": "England", "timezone": "Europe/London"},
        {"name": "London", "latitude": 42.98339, "longitude": -81.23304, "country": "Canada",
         "country_code": "CA", "admin1": "Ontario", "timezone": "America/Toronto"},
    ]}


def sample_forecast_response(days: int = 5) -> dict:
    start = date(2026, 12, 3)
    day_list = [(start + timedelta(days=i)).isoformat() for i in range(days)]
    hours = [f"{d}T{h:02d}:00" for d in day_list for h in range(24)]
    n = len(hours)
    return {
        "latitude": 51.5, "longitude": -0.12, "timezone": "Europe/London", "timezone_abbreviation": "GMT",
        "current": {
            "time": "2026-12-03T14:30", "temperature_2m": 9.4, "relative_humidity_2m": 78,
            "apparent_temperature": 7.1, "is_day": 1, "precipitation": 0.0, "weather_code": 3,
            "cloud_cover": 88, "pressure_msl": 1013.2, "surface_pressure": 1009.0,
            "wind_speed_10m": 14.4, "wind_direction_10m": 225, "wind_gusts_10m": 29.5,
        },
        "hourly": {
            "time": hours,
            "temperature_2m": [5 + (i % 24) * 0.3 for i in range(n)],
            "relative_humidity_2m": [60 + (i % 24) for i in range(n)],
            "wind_speed_10m": [8 + (i % 12) for i in range(n)],
            "precipitation_probability": [10] * n,
            "visibility": [10000 + i * 10 for i in range(n)],
        },
        "daily": {
            "time": day_list,
            "weather_code": [3, 61, 0, 2, 95][:days],
            "temperature_2m_max": [10.1, 11.0, 8.5, 9.0, 12.2][:days],
            "temperature_2m_min": [4.2, 5.0, 2.1, 3.3, 6.0][:days],
            "uv_index_max": [1.0, 1.2, 1.5, 1.1, 0.9][:days],
            "precipitation_sum": [0.0, 4.2, 0.0, 0.3, 9.8][:days],
            "wind_speed_10m_max": [20, 25, 15, 18, 35][:days],
            "sunrise": [f"{d}T07:45" for d in day_list],
            "sunset": [f"{d}T15:55" for d in day_list],
        },
    }
