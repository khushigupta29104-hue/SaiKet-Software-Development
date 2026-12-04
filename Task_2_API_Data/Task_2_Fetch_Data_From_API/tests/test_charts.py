import plotly.graph_objects as go
import pandas as pd
from modules import charts, data_processing as dp
from tests.sample_data import sample_forecast_response


def frames():
    raw = sample_forecast_response()
    return dp.parse_hourly(raw), dp.parse_daily(raw)


def test_all_charts_build_with_data():
    hourly, daily = frames()
    now = "2026-12-03T14:30"
    figs = [
        charts.temperature_trend_chart(hourly, "°C", now),
        charts.humidity_trend_chart(hourly, now),
        charts.wind_speed_chart(hourly, now),
        charts.daily_comparison_chart(daily, "°C"),
    ]
    assert all(isinstance(f, go.Figure) for f in figs)
    assert len(figs[0].data) == 3  # line + warmest + coolest
    assert len(figs[3].data) == 3  # high + low + rain
    assert figs[0].layout.title.text == "Temperature trend"


def test_charts_show_placeholder_without_data():
    empty = pd.DataFrame(columns=["time", "temperature", "humidity", "wind_speed"])
    for fig in (charts.temperature_trend_chart(empty, "°C"), charts.humidity_trend_chart(empty),
                charts.wind_speed_chart(empty), charts.daily_comparison_chart(empty, "°C")):
        assert len(fig.data) == 0 and fig.layout.annotations


def test_daily_chart_skips_rain_when_missing():
    _, daily = frames()
    daily["precipitation_sum"] = float("nan")
    assert len(charts.daily_comparison_chart(daily, "°F").data) == 2


def test_bad_now_marker_is_ignored():
    hourly, _ = frames()
    assert len(charts.humidity_trend_chart(hourly, "not-a-time").layout.shapes) == 0
