"""Interactive Plotly charts for SkyCast (all styled for the glass UI)."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PURPLE = "#A78BFA"
CYAN = "#22D3EE"
BLUE = "#60A5FA"
PINK = "#F472B6"
ORANGE = "#FB923C"
SUN = "#FDE68A"
TEXT = "#EAF0FF"
GRID = "rgba(255,255,255,0.10)"
FONT = "Outfit, Segoe UI, Arial, sans-serif"


def _style(fig: go.Figure, title: str, height: int = 340) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, x=0.01, xanchor="left", font=dict(size=16, color=TEXT)),
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=TEXT),
        height=height,
        margin=dict(l=8, r=8, t=64, b=8),
        hovermode="x unified",
        hoverlabel=dict(bgcolor="rgba(30,27,75,0.92)", font=dict(color="#fff")),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="right", x=1.0),
    )
    fig.update_xaxes(gridcolor=GRID, zeroline=False, showline=False)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, showline=False)
    return fig


def empty_figure(title: str, message: str = "No data available for this chart") -> go.Figure:
    """Placeholder shown when the API did not provide the needed data."""
    fig = go.Figure()
    fig.add_annotation(text=message, showarrow=False, font=dict(size=14, color=TEXT), xref="paper", yref="paper", x=0.5, y=0.5)
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return _style(fig, title)


def _usable(frame: pd.DataFrame | None, column: str) -> bool:
    return frame is not None and not frame.empty and column in frame and frame[column].notna().any()


def _add_now_marker(fig: go.Figure, now) -> None:
    """Dashed vertical line at the current time (skipped if time is unknown)."""
    stamp = pd.to_datetime(now, errors="coerce")
    if pd.isna(stamp):
        return
    fig.add_shape(type="line", x0=stamp, x1=stamp, y0=0, y1=1, xref="x", yref="paper",
                  line=dict(color="rgba(255,255,255,0.55)", width=1, dash="dot"))


def temperature_trend_chart(hourly: pd.DataFrame, unit: str, now=None) -> go.Figure:
    title = "Temperature trend"
    if not _usable(hourly, "temperature"):
        return empty_figure(title)
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=hourly["time"], y=hourly["temperature"], mode="lines", name=f"Temperature ({unit})",
        line=dict(color=SUN, width=3, shape="spline", smoothing=0.8),
        fill="tozeroy", fillcolor="rgba(253,230,138,0.16)",
        hovertemplate=f"%{{y:.1f}}{unit}<extra>Temperature</extra>",
    ))
    peak, low = hourly["temperature"].idxmax(), hourly["temperature"].idxmin()
    for idx, name, color in ((peak, "Warmest hour", ORANGE), (low, "Coolest hour", CYAN)):
        fig.add_trace(go.Scatter(
            x=[hourly.loc[idx, "time"]], y=[hourly.loc[idx, "temperature"]], mode="markers", name=name,
            marker=dict(size=11, color=color, line=dict(color="#fff", width=1.5)),
            hovertemplate=f"%{{y:.1f}}{unit}<extra>{name}</extra>",
        ))
    _add_now_marker(fig, now)
    fig.update_yaxes(title_text=f"Temperature ({unit})")
    return _style(fig, title)


def humidity_trend_chart(hourly: pd.DataFrame, now=None) -> go.Figure:
    title = "Humidity trend"
    if not _usable(hourly, "humidity"):
        return empty_figure(title)
    fig = go.Figure(go.Scatter(
        x=hourly["time"], y=hourly["humidity"], mode="lines", name="Relative humidity (%)",
        line=dict(color=CYAN, width=3, shape="spline", smoothing=0.8),
        fill="tozeroy", fillcolor="rgba(34,211,238,0.18)",
        hovertemplate="%{y:.0f}%<extra>Humidity</extra>",
    ))
    _add_now_marker(fig, now)
    fig.update_yaxes(title_text="Relative humidity (%)", range=[0, 100])
    return _style(fig, title)


def wind_speed_chart(hourly: pd.DataFrame, now=None) -> go.Figure:
    title = "Wind speed"
    if not _usable(hourly, "wind_speed"):
        return empty_figure(title)
    fig = go.Figure(go.Bar(
        x=hourly["time"], y=hourly["wind_speed"], name="Wind speed (km/h)",
        marker=dict(color=hourly["wind_speed"], colorscale=[[0, CYAN], [0.5, "#BFDBFE"], [1, "#F5D0FE"]], line=dict(width=0)),
        hovertemplate="%{y:.1f} km/h<extra>Wind</extra>",
    ))
    _add_now_marker(fig, now)
    fig.update_yaxes(title_text="Wind speed (km/h)")
    return _style(fig, title)


def daily_comparison_chart(daily: pd.DataFrame, unit: str) -> go.Figure:
    title = "Daily weather comparison"
    if not (_usable(daily, "temp_max") or _usable(daily, "temp_min")):
        return empty_figure(title)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=daily["label"], y=daily["temp_max"], name=f"High ({unit})", marker_color=ORANGE,
                         hovertemplate=f"%{{y:.1f}}{unit}<extra>High</extra>"), secondary_y=False)
    fig.add_trace(go.Bar(x=daily["label"], y=daily["temp_min"], name=f"Low ({unit})", marker_color=CYAN,
                         hovertemplate=f"%{{y:.1f}}{unit}<extra>Low</extra>"), secondary_y=False)
    if _usable(daily, "precipitation_sum"):
        fig.add_trace(go.Scatter(x=daily["label"], y=daily["precipitation_sum"], name="Rain (mm)", mode="lines+markers",
                                 line=dict(color=PINK, width=3), marker=dict(size=9),
                                 hovertemplate="%{y:.1f} mm<extra>Rain</extra>"), secondary_y=True)
    fig.update_layout(barmode="group", bargap=0.25)
    fig.update_yaxes(title_text=f"Temperature ({unit})", secondary_y=False)
    fig.update_yaxes(title_text="Rain (mm)", secondary_y=True, showgrid=False, rangemode="tozero")
    return _style(fig, title)
