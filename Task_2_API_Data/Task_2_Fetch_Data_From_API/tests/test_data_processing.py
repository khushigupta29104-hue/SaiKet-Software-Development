import copy
import pandas as pd
import pytest
from modules import data_processing as dp
from modules.weather_api import APIResponseError
from tests.sample_data import sample_forecast_response


def test_parse_current_extracts_fields():
    current = dp.parse_current(sample_forecast_response())
    assert current["temperature"] == 9.4 and current["feels_like"] == 7.1
    assert current["description"] == "Overcast" and current["is_day"] is True
    assert current["pressure"] == 1013.2
    assert current["visibility"] == pytest.approx(10000 + 14 * 10)  # hour 14 of day 1


def test_parse_current_handles_missing_optional_fields():
    raw = sample_forecast_response()
    for key in ("apparent_temperature", "cloud_cover", "pressure_msl", "surface_pressure", "is_day"):
        raw["current"].pop(key)
    raw.pop("hourly")
    current = dp.parse_current(raw)
    assert current["feels_like"] is None and current["cloud_cover"] is None
    assert current["pressure"] is None and current["visibility"] is None and current["is_day"] is None


def test_pressure_falls_back_to_surface_pressure():
    raw = sample_forecast_response()
    raw["current"].pop("pressure_msl")
    assert dp.parse_current(raw)["pressure"] == 1009.0


def test_missing_temperature_raises():
    raw = sample_forecast_response()
    raw["current"]["temperature_2m"] = None
    with pytest.raises(APIResponseError):
        dp.parse_current(raw)


@pytest.mark.parametrize("bad", [None, [], "text", {}, {"error": True, "reason": "Latitude out of range"}])
def test_unexpected_response_raises(bad):
    with pytest.raises(APIResponseError):
        dp.parse_current(bad)


def test_missing_sections_raise():
    raw = sample_forecast_response()
    del raw["daily"]
    with pytest.raises(APIResponseError, match="daily"):
        dp.parse_daily(raw)


def test_parse_daily_structure():
    daily = dp.parse_daily(sample_forecast_response())
    assert len(daily) == 5
    assert list(daily["day_name"][:2]) == ["Thu", "Fri"]
    assert daily.loc[1, "description"] == "Slight rain"
    assert daily.loc[4, "temp_max"] == 12.2


def test_parse_daily_handles_missing_and_mismatched_arrays():
    raw = copy.deepcopy(sample_forecast_response())
    del raw["daily"]["uv_index_max"]
    raw["daily"]["precipitation_sum"] = [1, 2]  # wrong length -> treated as missing
    daily = dp.parse_daily(raw)
    assert daily["uv_index_max"].isna().all() and daily["precipitation_sum"].isna().all()
    assert dp.today_stats(daily)["uv_index_max"] is None


def test_parse_daily_without_forecast_raises():
    raw = sample_forecast_response()
    raw["daily"]["time"] = []
    with pytest.raises(APIResponseError):
        dp.parse_daily(raw)


def test_parse_hourly_and_empty_case():
    hourly = dp.parse_hourly(sample_forecast_response())
    assert len(hourly) == 120 and hourly["temperature"].notna().all()
    raw = sample_forecast_response()
    del raw["hourly"]
    assert dp.parse_hourly(raw).empty


def test_today_stats():
    stats = dp.today_stats(dp.parse_daily(sample_forecast_response()))
    assert stats["temp_max"] == 10.1 and stats["temp_min"] == 4.2
    assert dp.today_stats(pd.DataFrame())["temp_max"] is None


def test_temperature_column_conversion_to_fahrenheit():
    daily = dp.parse_daily(sample_forecast_response())
    converted = dp.convert_temperature_columns(daily, ["temp_max", "temp_min"], "°F")
    assert converted.loc[0, "temp_max"] == pytest.approx(10.1 * 9 / 5 + 32)
    assert daily.loc[0, "temp_max"] == 10.1  # original untouched
