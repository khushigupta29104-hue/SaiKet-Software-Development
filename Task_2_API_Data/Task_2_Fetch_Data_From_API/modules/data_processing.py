"""Turns the raw Open-Meteo JSON into clean Python dicts and pandas DataFrames.

Every field is read defensively: if something is missing the value becomes None
(shown as N/A in the UI). If something essential is missing we raise an error
instead of inventing numbers.
"""
from __future__ import annotations

import pandas as pd

from modules import utils
from modules.weather_api import APIResponseError


def _to_float(value):
    if utils.is_missing(value) or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _first_value(*values):
    for value in values:
        if value is not None:
            return value
    return None


def _numbers(section: dict, key: str, length: int) -> list:
    values = section.get(key)
    if not isinstance(values, list) or len(values) != length:
        return [None] * length
    return [_to_float(v) for v in values]


def _texts(section: dict, key: str, length: int) -> list:
    values = section.get(key)
    if not isinstance(values, list) or len(values) != length:
        return [None] * length
    return values


def validate_forecast_response(raw) -> None:
    """Raise APIResponseError unless the response has the sections we need."""
    if not isinstance(raw, dict):
        raise APIResponseError("The weather service sent data in an unexpected format.")
    if raw.get("error"):
        reason = raw.get("reason") or "unknown reason"
        raise APIResponseError(f"The weather service reported an error: {reason}.")
    for key in ("current", "daily"):
        if not isinstance(raw.get(key), dict) or not raw[key]:
            raise APIResponseError(
                f"The weather service replied, but the '{key}' data was missing. Please try again shortly."
            )


def _visibility_at(raw: dict, current_time) -> float | None:
    """Visibility is an hourly value, so look up the hour of the current reading."""
    hourly = raw.get("hourly")
    if not isinstance(hourly, dict) or not current_time:
        return None
    times, values = hourly.get("time"), hourly.get("visibility")
    if not isinstance(times, list) or not isinstance(values, list) or len(times) != len(values):
        return None
    hour = str(current_time)[:13]
    for stamp, value in zip(times, values):
        if str(stamp)[:13] == hour:
            return _to_float(value)
    return None


def parse_current(raw: dict) -> dict:
    """Current weather as a flat dict (temperatures still in °C)."""
    validate_forecast_response(raw)
    cur = raw["current"]

    temperature = _to_float(cur.get("temperature_2m"))
    if temperature is None:
        raise APIResponseError("The weather service did not include the current temperature. Please try again shortly.")

    raw_is_day = cur.get("is_day")
    is_day = None if utils.is_missing(raw_is_day) else bool(raw_is_day)
    description, icon = utils.describe_weather_code(cur.get("weather_code"), True if is_day is None else is_day)

    return {
        "time": cur.get("time"),
        "temperature": temperature,
        "feels_like": _to_float(cur.get("apparent_temperature")),
        "humidity": _to_float(cur.get("relative_humidity_2m")),
        "wind_speed": _to_float(cur.get("wind_speed_10m")),
        "wind_direction": _to_float(cur.get("wind_direction_10m")),
        "wind_gusts": _to_float(cur.get("wind_gusts_10m")),
        "pressure": _first_value(_to_float(cur.get("pressure_msl")), _to_float(cur.get("surface_pressure"))),
        "cloud_cover": _to_float(cur.get("cloud_cover")),
        "precipitation": _to_float(cur.get("precipitation")),
        "visibility": _visibility_at(raw, cur.get("time")),
        "is_day": is_day,
        "weather_code": _to_float(cur.get("weather_code")),
        "description": description,
        "icon": icon,
        "timezone": raw.get("timezone"),
    }


def parse_daily(raw: dict) -> pd.DataFrame:
    """Daily forecast as a DataFrame with one row per day (temperatures in °C)."""
    validate_forecast_response(raw)
    daily = raw["daily"]
    times = daily.get("time")
    if not isinstance(times, list) or not times:
        raise APIResponseError("The weather service did not include a daily forecast.")
    n = len(times)

    frame = pd.DataFrame(
        {
            "date": pd.to_datetime(times, errors="coerce"),
            "weather_code": _numbers(daily, "weather_code", n),
            "temp_max": _numbers(daily, "temperature_2m_max", n),
            "temp_min": _numbers(daily, "temperature_2m_min", n),
            "uv_index_max": _numbers(daily, "uv_index_max", n),
            "precipitation_sum": _numbers(daily, "precipitation_sum", n),
            "wind_speed_max": _numbers(daily, "wind_speed_10m_max", n),
            "sunrise": _texts(daily, "sunrise", n),
            "sunset": _texts(daily, "sunset", n),
        }
    )
    for column in ("weather_code", "temp_max", "temp_min", "uv_index_max", "precipitation_sum", "wind_speed_max"):
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    frame = frame.dropna(subset=["date"]).reset_index(drop=True)
    if frame.empty:
        raise APIResponseError("The daily forecast contained no valid dates.")

    descriptions = [utils.describe_weather_code(code, True) for code in frame["weather_code"]]
    frame["description"] = [d[0] for d in descriptions]
    frame["icon"] = [d[1] for d in descriptions]
    frame["day_name"] = frame["date"].dt.strftime("%a")
    frame["date_label"] = frame["date"].dt.strftime("%d %b")
    frame["label"] = frame["day_name"] + " " + frame["date_label"]
    return frame


def parse_hourly(raw: dict) -> pd.DataFrame:
    """Hourly data for the charts. Returns an empty DataFrame if unavailable."""
    columns = ["time", "temperature", "humidity", "wind_speed", "precipitation_probability", "visibility"]
    hourly = raw.get("hourly") if isinstance(raw, dict) else None
    times = hourly.get("time") if isinstance(hourly, dict) else None
    if not isinstance(times, list) or not times:
        return pd.DataFrame(columns=columns)
    n = len(times)
    frame = pd.DataFrame(
        {
            "time": pd.to_datetime(times, errors="coerce"),
            "temperature": _numbers(hourly, "temperature_2m", n),
            "humidity": _numbers(hourly, "relative_humidity_2m", n),
            "wind_speed": _numbers(hourly, "wind_speed_10m", n),
            "precipitation_probability": _numbers(hourly, "precipitation_probability", n),
            "visibility": _numbers(hourly, "visibility", n),
        }
    )
    for column in columns[1:]:
        frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame.dropna(subset=["time"]).reset_index(drop=True)


def today_stats(daily: pd.DataFrame) -> dict:
    """Today's high/low/UV/rain taken from the first forecast row."""
    if daily is None or daily.empty:
        return {"temp_max": None, "temp_min": None, "uv_index_max": None, "precipitation_sum": None}
    row = daily.iloc[0]
    return {key: _to_float(row[key]) for key in ("temp_max", "temp_min", "uv_index_max", "precipitation_sum")}


def convert_temperature_columns(frame: pd.DataFrame, columns: list[str], unit: str) -> pd.DataFrame:
    """Return a copy with the given °C columns converted to `unit`."""
    result = frame.copy()
    for column in columns:
        if column in result.columns:
            result[column] = [utils.convert_temperature(v, unit) for v in result[column]]
            result[column] = pd.to_numeric(result[column], errors="coerce")
    return result
