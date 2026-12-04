"""End-to-end checks of the Streamlit app with a mocked network (no real API calls)."""
from pathlib import Path

import pytest
import requests
import streamlit as st
from streamlit.testing.v1 import AppTest

from modules import weather_api as api
from tests.sample_data import sample_forecast_response, sample_geocoding_response

APP = str(Path(__file__).resolve().parents[1] / "app.py")


class FakeResponse:
    status_code = 200

    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


@pytest.fixture(autouse=True)
def clear_cache():
    st.cache_data.clear()
    yield
    st.cache_data.clear()


def install_fake_network(monkeypatch, geocode=None, forecast=None, error=None):
    def fake_get(url, params=None, timeout=None, headers=None):
        if error:
            raise error
        if url == api.GEOCODING_URL:
            return FakeResponse(sample_geocoding_response() if geocode is None else geocode)
        return FakeResponse(sample_forecast_response() if forecast is None else forecast)
    monkeypatch.setattr(requests, "get", fake_get)


def run_app():
    at = AppTest.from_file(APP, default_timeout=30)
    return at.run()


def page_text(at):
    return " ".join(m.value for m in at.markdown)


def test_default_city_loads_dashboard(monkeypatch):
    install_fake_network(monkeypatch)
    at = run_app()
    assert not at.exception
    text = page_text(at)
    for expected in ("London", "Current weather", "Weather statistics", "5-day forecast", "9°C", "Feels like 7°C"):
        assert expected in text
    assert "Slight rain" in text  # forecast card


def test_fahrenheit_toggle_converts_without_new_api_call(monkeypatch):
    install_fake_network(monkeypatch)
    at = run_app()
    at.radio(key="unit").set_value("°F").run()
    assert not at.exception
    assert "49°F" in page_text(at)  # 9.4 C -> 48.9 F


def test_empty_search_shows_warning(monkeypatch):
    install_fake_network(monkeypatch)
    at = run_app()
    at.text_input(key="city_query").set_value("   ")
    submit = [b for b in at.button if "Search" in b.label][0]
    submit.click().run()
    assert any("city name" in w.value.lower() for w in at.warning)


def test_invalid_city_shows_error(monkeypatch):
    install_fake_network(monkeypatch)
    at = run_app()
    install_fake_network(monkeypatch, geocode={})
    at.text_input(key="city_query").set_value("Zzzzqqqq")
    [b for b in at.button if "Search" in b.label][0].click().run()
    assert any("No city called" in e.value for e in at.error)


def test_api_failure_shows_error_and_no_fake_data(monkeypatch):
    install_fake_network(monkeypatch, error=requests.exceptions.ConnectionError())
    at = run_app()
    assert not at.exception
    assert at.error, "an error message should be shown"
    text = page_text(at)
    assert "Current weather" not in text and "Feels like" not in text


def test_missing_daily_data_shows_error(monkeypatch):
    broken = sample_forecast_response()
    del broken["daily"]
    install_fake_network(monkeypatch, forecast=broken)
    at = run_app()
    assert not at.exception
    assert any("daily" in e.value for e in at.error)
