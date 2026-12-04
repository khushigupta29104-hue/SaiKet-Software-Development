"""SkyCast - Live Weather Intelligence Dashboard (main Streamlit app).

Run with:  streamlit run app.py

Flow of one run of this script:
1. Handle a pending search (geocode the city name -> coordinates).
2. Draw the sidebar (settings, API status, recent cities).
3. Draw the header and the search form.
4. Draw the dashboard (fetch weather -> parse -> cards + charts).
"""
from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from modules import charts, data_processing as dp, ui, utils, weather_api as api

st.set_page_config(page_title="SkyCast | Live Weather", page_icon="🌤️", layout="wide", initial_sidebar_state="auto")

LOGGER = logging.getLogger("skycast")
CSS_FILE = Path(__file__).parent / "assets" / "style.css"
FORECAST_CACHE_SECONDS = 50  # Open-Meteo updates every ~15 min; this stops duplicate calls
CHART_CONFIG = {"displayModeBar": False}


# --------------------------------------------------------------------------- caching
@st.cache_data(ttl=3600, show_spinner=False)
def cached_search(city: str) -> list[dict]:
    """City -> coordinates rarely changes, so cache it for an hour."""
    return api.search_city(city)


@st.cache_data(ttl=FORECAST_CACHE_SECONDS, show_spinner=False)
def cached_forecast(latitude: float, longitude: float) -> dict:
    """Weather for a coordinate. Also remembers *when* it was really fetched."""
    return {"raw": api.fetch_forecast(latitude, longitude), "fetched_at": datetime.now().astimezone()}


@st.cache_data(ttl=60, show_spinner=False)
def cached_status() -> dict:
    return api.check_api_status()


# --------------------------------------------------------------------------- state
def init_state() -> None:
    defaults = {"places": [], "place_idx": 0, "recent": [], "notice": None, "pending_query": None, "bootstrapped": False}
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)
    if not st.session_state.bootstrapped:  # first visit: load a default city
        st.session_state.bootstrapped = True
        st.session_state.pending_query = utils.DEFAULT_CITY


def remember_place(place: dict) -> None:
    key = (round(place["latitude"], 2), round(place["longitude"], 2))
    recent = [p for p in st.session_state.recent if (round(p["latitude"], 2), round(p["longitude"], 2)) != key]
    st.session_state.recent = ([place] + recent)[: utils.MAX_RECENT_CITIES]


def submit_search() -> None:
    """Callback for the search form (runs before the page is redrawn)."""
    st.session_state.pending_query = st.session_state.get("city_query", "")


def select_recent(place: dict) -> None:
    st.session_state.places = [place]
    st.session_state.place_idx = 0
    st.session_state.pop("match_choice", None)
    st.session_state.notice = None
    remember_place(place)


def refresh_now() -> None:
    cached_forecast.clear()
    cached_status.clear()


def process_pending_search() -> None:
    query = st.session_state.pending_query
    st.session_state.pending_query = None
    if query is None:
        return
    ok, cleaned, message = utils.validate_city_name(query)
    if not ok:
        st.session_state.notice = ("warning", message)
        return
    try:
        with st.spinner(f"Looking up {cleaned}..."):
            places = cached_search(cleaned)
    except api.WeatherAPIError as exc:
        st.session_state.notice = ("error", str(exc))
        return
    st.session_state.places = places
    st.session_state.place_idx = 0
    st.session_state.pop("match_choice", None)
    remember_place(places[0])


# --------------------------------------------------------------------------- page pieces
def inject_css() -> None:
    try:
        css = CSS_FILE.read_text(encoding="utf-8")
    except OSError:
        st.warning("The style file assets/style.css could not be loaded, so the default look is used.")
        return
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_sidebar() -> None:
    with st.sidebar:
        st.markdown("### ⚙️ Settings")
        st.radio("Temperature unit", [utils.UNIT_CELSIUS, utils.UNIT_FAHRENHEIT], key="unit", horizontal=True)
        st.toggle("Auto-refresh", key="auto_refresh", help="Reload the weather automatically.")
        st.selectbox("Refresh every", [1, 5, 10, 15], index=1, key="refresh_minutes",
                     format_func=lambda m: f"{m} min", disabled=not st.session_state.get("auto_refresh", False))
        st.button("🔄 Refresh now", on_click=refresh_now, key="refresh_btn")

        st.markdown("### 📡 API status")
        status = cached_status()
        if status["online"]:
            st.markdown(ui.status_pill_html(True, f"Online | {status['latency_ms']} ms"), unsafe_allow_html=True)
        else:
            st.markdown(ui.status_pill_html(False, "Unreachable"), unsafe_allow_html=True)
            st.caption(status["message"])
        st.button("Check again", on_click=cached_status.clear, key="status_btn")

        st.markdown("### 🕘 Recent cities")
        if not st.session_state.recent:
            st.caption("Cities you search will appear here.")
        for i, place in enumerate(st.session_state.recent):
            label = f"{place['name']}, {place['country_code'] or place['country']}".strip(", ")
            st.button(f"📍 {label}", key=f"recent_{i}", on_click=select_recent, args=(place,))


def render_header() -> None:
    left, right = st.columns([3, 1.2])
    with left:
        st.markdown(ui.header_html(), unsafe_allow_html=True)
    with right:
        try:
            components.html(ui.clock_component_html(), height=90)
        except Exception:  # fall back to server time if the iframe component is unavailable
            st.markdown(ui.clock_fallback_html(utils.format_timestamp(datetime.now())), unsafe_allow_html=True)


def render_search() -> None:
    with st.form("search_form"):
        col_input, col_button = st.columns([5, 1])
        with col_input:
            st.text_input("City name", key="city_query", placeholder="Search a city, e.g. Paris, Tokyo, New York...",
                          label_visibility="collapsed")
        with col_button:
            st.form_submit_button("🔍 Search", on_click=submit_search)

    places = st.session_state.places
    if len(places) > 1:
        choice = st.selectbox("Other matches for your search", range(len(places)),
                              format_func=lambda i: utils.format_place(places[i]), key="match_choice")
        st.session_state.place_idx = choice

    notice = st.session_state.notice
    st.session_state.notice = None
    if notice:
        kind, message = notice
        {"error": st.error, "warning": st.warning}.get(kind, st.info)(message)


def render_charts(current: dict, daily, hourly, unit: str) -> None:
    hourly_view = dp.convert_temperature_columns(hourly, ["temperature"], unit)
    daily_view = dp.convert_temperature_columns(daily, ["temp_max", "temp_min"], unit)
    now = current.get("time")
    row1 = st.columns(2)
    row2 = st.columns(2)
    with row1[0]:
        st.plotly_chart(charts.temperature_trend_chart(hourly_view, unit, now), theme=None, config=CHART_CONFIG, key="chart_temp")
    with row1[1]:
        st.plotly_chart(charts.humidity_trend_chart(hourly_view, now), theme=None, config=CHART_CONFIG, key="chart_humidity")
    with row2[0]:
        st.plotly_chart(charts.wind_speed_chart(hourly_view, now), theme=None, config=CHART_CONFIG, key="chart_wind")
    with row2[1]:
        st.plotly_chart(charts.daily_comparison_chart(daily_view, unit), theme=None, config=CHART_CONFIG, key="chart_daily")


def build_dashboard() -> None:
    places = st.session_state.places
    if not places:
        st.markdown(ui.empty_state_html(), unsafe_allow_html=True)
        return
    place = places[min(st.session_state.place_idx, len(places) - 1)]
    unit = st.session_state.get("unit", utils.UNIT_CELSIUS)

    try:
        with st.spinner("Fetching live weather data..."):
            payload = cached_forecast(place["latitude"], place["longitude"])
            raw = payload["raw"]
            current = dp.parse_current(raw)
            daily = dp.parse_daily(raw)
            hourly = dp.parse_hourly(raw)
    except api.WeatherAPIError as exc:
        st.markdown(ui.status_pill_html(False, "Weather service problem"), unsafe_allow_html=True)
        st.error(f"⚠️ {exc}")
        st.caption("No weather values are shown because SkyCast never displays made-up data. Try again with 'Refresh now'.")
        return
    except Exception:  # last safety net: show a friendly message, log details for the developer
        LOGGER.exception("Unexpected error while building the dashboard")
        st.error("⚠️ Something unexpected went wrong while preparing the weather data. Please try again.")
        return

    st.markdown(f"<style>{ui.theme_css(current['is_day'])}</style>", unsafe_allow_html=True)
    st.markdown(ui.city_card_html(utils.format_place(place), place["latitude"], place["longitude"],
                                  utils.format_local_time(current["time"]),
                                  utils.format_timestamp(payload["fetched_at"]), raw.get("timezone")),
                unsafe_allow_html=True)

    st.markdown(ui.section_title("🌡️", "Current weather"), unsafe_allow_html=True)
    st.markdown(ui.hero_html(current, unit), unsafe_allow_html=True)

    st.markdown(ui.section_title("📊", "Weather statistics"), unsafe_allow_html=True)
    st.markdown(ui.metrics_html(dp.today_stats(daily), current, unit), unsafe_allow_html=True)

    st.markdown(ui.section_title("🗓️", "5-day forecast"), unsafe_allow_html=True)
    st.markdown(ui.forecast_html(daily, unit), unsafe_allow_html=True)

    st.markdown(ui.section_title("📈", "Data visualization"), unsafe_allow_html=True)
    render_charts(current, daily, hourly, unit)


def main() -> None:
    init_state()
    inject_css()
    process_pending_search()
    render_sidebar()
    render_header()
    render_search()

    refresh_seconds = st.session_state.refresh_minutes * 60 if st.session_state.get("auto_refresh") else None
    st.fragment(run_every=refresh_seconds)(build_dashboard)()  # re-runs by itself when auto-refresh is on

    st.markdown(ui.footer_html(), unsafe_allow_html=True)


main()
