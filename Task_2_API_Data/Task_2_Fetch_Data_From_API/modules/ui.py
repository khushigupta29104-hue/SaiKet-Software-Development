"""Builds the HTML snippets (cards, grids) that app.py renders with st.markdown.

All text that comes from the API is escaped with html.escape before it is put
into HTML. The CSS classes used here are defined in assets/style.css.
"""
from __future__ import annotations

import html

from modules import utils

NA = utils.NOT_AVAILABLE


def _compact(markup: str) -> str:
    """Remove indentation/newlines so Streamlit's Markdown never treats it as a code block."""
    return "".join(line.strip() for line in markup.strip().splitlines())


def esc(value) -> str:
    return html.escape(str(value))


def theme_css(is_day) -> str:
    """Brighter sky background during the day; the default stylesheet is the night look."""
    if is_day:
        return (".stApp{background:radial-gradient(circle at 15% 10%,rgba(255,255,255,.28),transparent 40%),"
                "linear-gradient(135deg,#3b82f6 0%,#6d6bf7 45%,#8b5cf6 70%,#22c1dc 100%) fixed !important;}")
    return ""


def header_html() -> str:
    return _compact("""
    <div class="glass app-header">
      <div class="brand">
        <span class="brand-logo">🌤️</span>
        <div>
          <h1 class="brand-title">SkyCast</h1>
          <p class="brand-subtitle">Your Personal Live Weather Intelligence Dashboard</p>
        </div>
      </div>
      <p class="intro">Search any city to see live conditions, a 5-day outlook and interactive charts.&nbsp;
      Built for the SaiKet Systems internship (Task 2) with Python, Streamlit and the free Open-Meteo API.</p>
    </div>
    """)


def clock_fallback_html(now_text: str) -> str:
    return _compact(f'<div class="glass clock-fallback"><div>{esc(now_text)}</div></div>')


def clock_component_html() -> str:
    """Tiny live clock (runs in the visitor's browser, so it shows *their* local time)."""
    return """
    <style>
      body{margin:0;font-family:'Segoe UI',Arial,sans-serif;color:#fff;}
      .c{height:84px;box-sizing:border-box;padding:14px 18px;border-radius:20px;
         background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.25);}
      #t{font-size:28px;font-weight:700;letter-spacing:.5px;}
      #d{font-size:13px;opacity:.85;margin-top:2px;}
    </style>
    <div class="c"><div id="t"></div><div id="d"></div></div>
    <script>
      function tick(){var n=new Date();
        document.getElementById('t').textContent=n.toLocaleTimeString();
        document.getElementById('d').textContent=n.toLocaleDateString(undefined,
          {weekday:'long',day:'numeric',month:'long',year:'numeric'});}
      tick();setInterval(tick,1000);
    </script>
    """


def section_title(icon: str, text: str) -> str:
    return f'<h2 class="section-title"><span>{icon}</span>{esc(text)}</h2>'


def status_pill_html(online: bool, text: str) -> str:
    cls = "pill pill-ok" if online else "pill pill-bad"
    return f'<span class="{cls}"><span class="dot"></span>{esc(text)}</span>'


def city_card_html(place_label: str, latitude: float, longitude: float, local_time: str, updated: str, timezone: str) -> str:
    return _compact(f"""
    <div class="glass city-card">
      <div>
        <div class="city-name">📍 {esc(place_label)}</div>
        <div class="city-meta">Lat {latitude:.2f}, Lon {longitude:.2f} &nbsp;|&nbsp; Time zone: {esc(timezone or NA)}</div>
      </div>
      <div class="city-right">
        {status_pill_html(True, "Live from Open-Meteo")}
        <div class="city-meta">Local time: {esc(local_time)}</div>
        <div class="city-meta">Last updated: {esc(updated)}</div>
      </div>
    </div>
    """)


def hero_html(current: dict, unit: str) -> str:
    is_day = current.get("is_day")
    day_text = NA if is_day is None else ("☀️ Day" if is_day else "🌙 Night")
    compass = utils.wind_direction_to_compass(current.get("wind_direction"))
    wind = utils.format_number(current.get("wind_speed"), " km/h", 1)
    if wind != NA and compass:
        wind = f"{wind} {compass}"
    tiles = [
        ("💧", "Humidity", utils.format_number(current.get("humidity"), "%")),
        ("🌬️", "Wind", wind),
        ("🧭", "Pressure", utils.format_number(current.get("pressure"), " hPa")),
        ("👁️", "Visibility", utils.format_visibility(current.get("visibility"))),
        ("☁️", "Cloud cover", utils.format_number(current.get("cloud_cover"), "%")),
        ("🕒", "Day / night", day_text),
    ]
    tile_html = "".join(
        f'<div class="detail"><span class="detail-icon">{i}</span><div><div class="detail-label">{esc(l)}</div>'
        f'<div class="detail-value">{esc(v)}</div></div></div>' for i, l, v in tiles
    )
    return _compact(f"""
    <div class="glass hero">
      <div class="hero-main">
        <div class="hero-icon">{current.get("icon", "🌡️")}</div>
        <div>
          <div class="hero-temp">{esc(utils.format_temperature(current.get("temperature"), unit))}</div>
          <div class="hero-condition">{esc(current.get("description", "Unknown"))}</div>
          <div class="hero-feels">Feels like {esc(utils.format_temperature(current.get("feels_like"), unit))}</div>
        </div>
      </div>
      <div class="detail-grid">{tile_html}</div>
    </div>
    """)


def metrics_html(stats: dict, current: dict, unit: str) -> str:
    gust = utils.format_number(current.get("wind_gusts"), " km/h", 0)
    cards = [
        ("🔥", "Maximum temperature", utils.format_temperature(stats.get("temp_max"), unit), "Today's high"),
        ("❄️", "Minimum temperature", utils.format_temperature(stats.get("temp_min"), unit), "Today's low"),
        ("💧", "Humidity", utils.format_number(current.get("humidity"), "%"), "Relative humidity now"),
        ("🌬️", "Wind speed", utils.format_number(current.get("wind_speed"), " km/h", 1),
         f"Gusts up to {gust}" if gust != NA else "Gusts not reported"),
        ("🕶️", "UV index", utils.format_number(stats.get("uv_index_max"), "", 1), utils.describe_uv(stats.get("uv_index_max"))),
    ]
    body = "".join(
        f'<div class="glass metric"><div class="metric-icon">{i}</div><div class="metric-label">{esc(l)}</div>'
        f'<div class="metric-value">{esc(v)}</div><div class="metric-note">{esc(n)}</div></div>' for i, l, v, n in cards
    )
    return f'<div class="metric-grid">{body}</div>'


def forecast_html(daily, unit: str) -> str:
    cards = []
    for position, (_, row) in enumerate(daily.iterrows()):
        rain = utils.format_number(row.get("precipitation_sum"), " mm", 1)
        cards.append(
            f'<div class="glass forecast"><div class="fc-day">{"Today" if position == 0 else esc(row["day_name"])}</div>'
            f'<div class="fc-date">{esc(row["date_label"])}</div><div class="fc-icon">{row["icon"]}</div>'
            f'<div class="fc-desc">{esc(row["description"])}</div>'
            f'<div class="fc-temps"><span class="hi">{esc(utils.format_temperature(row.get("temp_max"), unit))}</span>'
            f'<span class="lo">{esc(utils.format_temperature(row.get("temp_min"), unit))}</span></div>'
            f'<div class="fc-rain">💧 {esc(rain)}</div></div>'
        )
    return f'<div class="forecast-grid">{"".join(cards)}</div>'


def empty_state_html() -> str:
    return _compact("""
    <div class="glass empty-state">
      <div class="empty-icon">🔎</div>
      <h3>Search for a city to get started</h3>
      <p>Type a city name above and press Search. SkyCast will load its live weather.</p>
    </div>
    """)


def footer_html() -> str:
    return _compact("""
    <div class="footer">Weather data by <a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo.com</a>
    (CC BY 4.0). SkyCast | SaiKet Systems internship, Task 2: Fetch Data from API.</div>
    """)
