import pytest
from modules import utils


def test_celsius_to_fahrenheit_known_values():
    assert utils.celsius_to_fahrenheit(0) == 32
    assert utils.celsius_to_fahrenheit(100) == 212
    assert utils.celsius_to_fahrenheit(-40) == -40


def test_convert_and_format_temperature():
    assert utils.convert_temperature(20, "°C") == 20
    assert utils.convert_temperature(20, "°F") == 68
    assert utils.format_temperature(21.4, "°C") == "21°C"
    assert utils.format_temperature(21.4, "°F") == "71°F"
    assert utils.format_temperature(-0.2, "°C") == "0°C"


def test_missing_values_become_na():
    assert utils.format_temperature(None, "°C") == "N/A"
    assert utils.format_temperature(float("nan"), "°F") == "N/A"
    assert utils.format_number(None, "%") == "N/A"
    assert utils.format_visibility(None) == "N/A"


def test_invalid_unit_raises():
    with pytest.raises(ValueError):
        utils.convert_temperature(10, "K")


def test_weather_code_mapping_day_and_night():
    assert utils.describe_weather_code(0, True) == ("Clear sky", "☀️")
    assert utils.describe_weather_code(0, False) == ("Clear sky", "🌙")
    assert utils.describe_weather_code(95)[0] == "Thunderstorm"
    assert utils.describe_weather_code(12345)[0] == "Unknown conditions"
    assert utils.describe_weather_code(None)[0] == "Unknown conditions"


def test_wind_compass_and_uv():
    assert utils.wind_direction_to_compass(0) == "N"
    assert utils.wind_direction_to_compass(90) == "E"
    assert utils.wind_direction_to_compass(225) == "SW"
    assert utils.wind_direction_to_compass(359) == "N"
    assert utils.wind_direction_to_compass(None) == ""
    assert utils.describe_uv(1) == "Low"
    assert utils.describe_uv(7) == "High"
    assert utils.describe_uv(None) == "Not available"


def test_format_place_skips_duplicates():
    place = {"name": "Delhi", "admin1": "Delhi", "country": "India"}
    assert utils.format_place(place) == "Delhi, India"


@pytest.mark.parametrize("text", ["", "   ", None])
def test_empty_city_rejected(text):
    ok, _, message = utils.validate_city_name(text)
    assert not ok and "city name" in message.lower()


@pytest.mark.parametrize("text", ["a", "12345", "Par!s", "<script>", "x" * 101])
def test_invalid_city_rejected(text):
    assert utils.validate_city_name(text)[0] is False


@pytest.mark.parametrize("text", ["Paris", "  New   York ", "Zürich", "St. John's", "Washington, DC", "दिल्ली"])
def test_valid_city_accepted(text):
    ok, cleaned, _ = utils.validate_city_name(text)
    assert ok and "  " not in cleaned
