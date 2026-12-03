"""Plotly chart builders (all return ``plotly.graph_objects.Figure``)."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from .formatting import format_inr

BLUE_DARK = "#1E3A8A"
BLUE = "#2563EB"
BLUE_LIGHT = "#93C5FD"
SLATE = "#475569"
GRID = "#E2E8F0"
FONT = "Inter, 'Segoe UI', system-ui, sans-serif"


def _base_layout(fig: go.Figure, height: int = 360) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=30, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family=FONT, color=SLATE),
        legend=dict(orientation="h", y=-0.15, x=0.5, xanchor="center"),
        hoverlabel=dict(font_family=FONT),
    )
    return fig


def principal_vs_interest_donut(principal: float, interest: float) -> go.Figure:
    """Donut showing how the total repayment splits between principal and interest."""
    fig = go.Figure(
        go.Pie(
            labels=["Principal", "Interest"],
            values=[principal, interest],
            hole=0.62,
            sort=False,
            marker=dict(colors=[BLUE, BLUE_LIGHT], line=dict(color="#FFFFFF", width=3)),
            textinfo="percent",
            hovertemplate="%{label}: %{customdata}<extra></extra>",
            customdata=[format_inr(principal), format_inr(interest)],
        )
    )
    fig.add_annotation(
        text=f"<b>{format_inr(principal + interest)}</b><br>total repayment",
        showarrow=False,
        font=dict(size=13, color=BLUE_DARK),
    )
    return _base_layout(fig)


def yearly_breakdown_bar(yearly: pd.DataFrame) -> go.Figure:
    """Stacked bars: principal and interest paid in each loan year."""
    fig = go.Figure()
    fig.add_bar(x=yearly["Year"], y=yearly["Principal Paid"], name="Principal", marker_color=BLUE)
    fig.add_bar(x=yearly["Year"], y=yearly["Interest Paid"], name="Interest", marker_color=BLUE_LIGHT)
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title="Loan year", dtick=1 if len(yearly) <= 15 else None, showgrid=False)
    fig.update_yaxes(title="Amount paid (₹)", gridcolor=GRID, tickformat="~s")
    return _base_layout(fig)


def balance_line(schedule: pd.DataFrame) -> go.Figure:
    """Outstanding balance over time, with cumulative interest alongside."""
    opening = pd.DataFrame(
        {"Month": [0], "Closing Balance": [schedule["Opening Balance"].iloc[0]], "Cumulative Interest": [0.0]}
    )
    data = pd.concat([opening, schedule[["Month", "Closing Balance", "Cumulative Interest"]]])
    fig = go.Figure()
    fig.add_scatter(
        x=data["Month"], y=data["Closing Balance"], name="Remaining balance",
        mode="lines", line=dict(color=BLUE, width=3), fill="tozeroy", fillcolor="rgba(37,99,235,0.10)",
    )
    fig.add_scatter(
        x=data["Month"], y=data["Cumulative Interest"], name="Interest paid so far",
        mode="lines", line=dict(color=BLUE_LIGHT, width=3),
    )
    fig.update_xaxes(title="Month", showgrid=False)
    fig.update_yaxes(title="Amount (₹)", gridcolor=GRID, tickformat="~s")
    fig.update_layout(hovermode="x unified")
    return _base_layout(fig)
