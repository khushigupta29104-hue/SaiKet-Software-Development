import pytest
import requests
from modules import weather_api as api
from tests.sample_data import sample_forecast_response, sample_geocoding_response


class FakeResponse:
    def __init__(self, payload=None, status=200, bad_json=False):
        self._payload, self.status_code, self._bad_json = payload, status, bad_json

    def json(self):
        if self._bad_json:
            raise ValueError("not json")
        return self._payload


def patch_get(monkeypatch, result):
    def fake_get(url, params=None, timeout=None, headers=None):
        if isinstance(result, Exception):
            raise result
        return result
    monkeypatch.setattr(requests, "get", fake_get)


def test_search_city_success(monkeypatch):
    patch_get(monkeypatch, FakeResponse(sample_geocoding_response()))
    places = api.search_city("London")
    assert places[0]["country"] == "United Kingdom"
    assert places[0]["latitude"] == pytest.approx(51.50853)


def test_search_city_qualifier_prefers_matching_country(monkeypatch):
    patch_get(monkeypatch, FakeResponse(sample_geocoding_response()))
    assert api.search_city("London, Canada")[0]["country_code"] == "CA"


@pytest.mark.parametrize("payload", [{}, {"results": []}, {"results": None}])
def test_invalid_city_raises_not_found(monkeypatch, payload):
    patch_get(monkeypatch, FakeResponse(payload))
    with pytest.raises(api.CityNotFoundError):
        api.search_city("Zzzzqqq")


def test_results_without_coordinates_are_rejected(monkeypatch):
    patch_get(monkeypatch, FakeResponse({"results": [{"name": "Nowhere"}]}))
    with pytest.raises(api.APIResponseError):
        api.search_city("Nowhere")


def test_timeout_connection_and_generic_errors(monkeypatch):
    patch_get(monkeypatch, requests.exceptions.Timeout())
    with pytest.raises(api.APITimeoutError):
        api.fetch_forecast(10, 10)
    patch_get(monkeypatch, requests.exceptions.ConnectionError())
    with pytest.raises(api.APIConnectionError):
        api.fetch_forecast(10, 10)
    patch_get(monkeypatch, requests.exceptions.RequestException())
    with pytest.raises(api.APIConnectionError):
        api.search_city("Paris")


def test_http_errors(monkeypatch):
    patch_get(monkeypatch, FakeResponse({"reason": "bad param"}, status=400))
    with pytest.raises(api.APIResponseError, match="400"):
        api.fetch_forecast(10, 10)
    patch_get(monkeypatch, FakeResponse({}, status=429))
    with pytest.raises(api.APIResponseError, match="too many"):
        api.fetch_forecast(10, 10)
    patch_get(monkeypatch, FakeResponse(None, status=500, bad_json=True))
    with pytest.raises(api.APIResponseError, match="500"):
        api.fetch_forecast(10, 10)


def test_invalid_json_and_wrong_shape(monkeypatch):
    patch_get(monkeypatch, FakeResponse(bad_json=True))
    with pytest.raises(api.APIResponseError, match="JSON"):
        api.fetch_forecast(10, 10)
    patch_get(monkeypatch, FakeResponse([1, 2, 3]))
    with pytest.raises(api.APIResponseError, match="unexpected"):
        api.fetch_forecast(10, 10)


def test_fetch_forecast_validates_coordinates():
    with pytest.raises(api.APIResponseError):
        api.fetch_forecast(120, 10)
    with pytest.raises(api.APIResponseError):
        api.fetch_forecast("abc", 10)


def test_fetch_forecast_sends_expected_params(monkeypatch):
    seen = {}

    def fake_get(url, params=None, timeout=None, headers=None):
        seen.update(url=url, params=params, timeout=timeout)
        return FakeResponse(sample_forecast_response())
    monkeypatch.setattr(requests, "get", fake_get)
    api.fetch_forecast(51.5, -0.12)
    assert seen["url"] == api.FORECAST_URL
    assert seen["params"]["forecast_days"] == 5 and seen["params"]["timezone"] == "auto"
    assert seen["timeout"] == api.REQUEST_TIMEOUT


def test_check_api_status(monkeypatch):
    patch_get(monkeypatch, FakeResponse(sample_geocoding_response()))
    status = api.check_api_status()
    assert status["online"] and status["latency_ms"] is not None
    patch_get(monkeypatch, requests.exceptions.ConnectionError())
    status = api.check_api_status()
    assert status["online"] is False and "connect" in status["message"].lower()
