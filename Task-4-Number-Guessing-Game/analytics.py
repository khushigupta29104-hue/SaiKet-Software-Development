"""Pandas data preparation and Plotly charts for the Analytics dashboard."""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

DIFF_ORDER = ["Easy", "Medium", "Hard", "Expert"]
MODE_ORDER = ["Classic", "Timed", "Survival", "Challenge", "Practice"]


def prepare(df: pd.DataFrame, include_practice: bool = False) -> pd.DataFrame:
    """Clean a raw ``games`` DataFrame and add helper columns (oldest first)."""
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    if not include_practice:
        out = out[out["mode"] != "Practice"]
    if out.empty:
        return pd.DataFrame()
    out["played_at"] = pd.to_datetime(out["played_at"], errors="coerce")
    out = out.sort_values("id").reset_index(drop=True)
    out["won"] = out["result"].eq("Win")
    out["date"] = out["played_at"].dt.strftime("%Y-%m-%d")
    out["game_no"] = range(1, len(out) + 1)
    return out


def _style(fig: go.Figure, pal: dict, title: str, height: int = 330) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, x=0.0, xanchor="left", font=dict(size=16)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=pal["text"], family="DM Sans, system-ui, sans-serif", size=13),
        margin=dict(l=10, r=10, t=55, b=10),
        height=height,
        legend=dict(orientation="h", y=-0.15, x=0),
        hoverlabel=dict(bgcolor=pal["surface2"], font=dict(color=pal["text"])),
    )
    fig.update_xaxes(gridcolor=pal["line"], zeroline=False, linecolor=pal["line"], automargin=True)
    fig.update_yaxes(gridcolor=pal["line"], zeroline=False, linecolor=pal["line"], automargin=True)
    return fig


def kpis(df: pd.DataFrame) -> dict:
    """Headline numbers for the top of the dashboard."""
    if df.empty:
        return {"games": 0, "wins": 0, "win_rate": 0.0, "avg_score": 0.0, "avg_attempts": None, "avg_time": None}
    wins = df[df["won"]]
    countable = wins[wins["mode"] != "Challenge"]
    return {
        "games": len(df),
        "wins": int(df["won"].sum()),
        "win_rate": 100 * df["won"].mean(),
        "avg_score": df["score"].mean(),
        "avg_attempts": countable["attempts_used"].mean() if not countable.empty else None,
        "avg_time": wins["time_taken"].mean() if not wins.empty else None,
    }


def games_vs_won(df: pd.DataFrame, pal: dict) -> go.Figure:
    daily = df.groupby("date").agg(played=("id", "count"), won=("won", "sum")).tail(14).reset_index()
    fig = go.Figure()
    fig.add_bar(x=daily["date"], y=daily["played"], name="Played", marker_color=pal["primary"])
    fig.add_bar(x=daily["date"], y=daily["won"], name="Won", marker_color=pal["success"])
    fig.update_layout(barmode="group", xaxis=dict(type="category"))
    fig.update_yaxes(dtick=1, rangemode="tozero")
    return _style(fig, pal, "Games played vs games won (per day)")


def win_loss_distribution(df: pd.DataFrame, pal: dict) -> go.Figure:
    counts = df["result"].value_counts()
    colors = {"Win": pal["success"], "Loss": pal["danger"], "Quit": pal["muted"]}
    fig = go.Figure(
        go.Pie(
            labels=list(counts.index), values=list(counts.values), hole=0.62,
            marker=dict(colors=[colors.get(k, pal["muted"]) for k in counts.index], line=dict(color=pal["surface"], width=3)),
            textinfo="label+percent", sort=False, textfont=dict(color="#FFFFFF", size=13),
        )
    )
    fig.update_layout(showlegend=False)
    return _style(fig, pal, "Win / loss distribution")


def score_progression(df: pd.DataFrame, pal: dict) -> go.Figure:
    fig = go.Figure()
    fig.add_scatter(
        x=df["game_no"], y=df["score"], mode="lines+markers", name="Score",
        line=dict(color=pal["primary"], width=2),
        marker=dict(size=8, color=[pal["success"] if w else pal["danger"] for w in df["won"]]),
        customdata=df[["mode", "difficulty", "result"]],
        hovertemplate="Game %{x}<br>%{y} pts<br>%{customdata[0]} / %{customdata[1]} (%{customdata[2]})<extra></extra>",
    )
    if len(df) >= 3:
        fig.add_scatter(
            x=df["game_no"], y=df["score"].rolling(3, min_periods=1).mean().round(1),
            mode="lines", name="3-game average", line=dict(color=pal["accent"], width=2, dash="dot"),
        )
    fig.update_xaxes(title="Game number", dtick=1 if len(df) <= 15 else None)
    fig.update_yaxes(title="Score", rangemode="tozero")
    return _style(fig, pal, "Score progression")


def performance_by_difficulty(df: pd.DataFrame, pal: dict) -> go.Figure:
    g = df.groupby("difficulty").agg(games=("id", "count"), win_rate=("won", "mean")).reindex(DIFF_ORDER).dropna()
    g["win_rate"] *= 100
    fig = go.Figure(
        go.Bar(
            x=g.index, y=g["win_rate"], marker_color=pal["primary"],
            text=[f"{v:.0f}%" for v in g["win_rate"]], textposition="outside",
            customdata=g["games"], hovertemplate="%{x}: %{y:.0f}% wins over %{customdata} games<extra></extra>",
        )
    )
    fig.update_yaxes(range=[0, 115], title="Win rate (%)")
    return _style(fig, pal, "Performance by difficulty")


def average_attempts(df: pd.DataFrame, pal: dict) -> go.Figure | None:
    wins = df[df["won"] & (df["mode"] != "Challenge")]
    if wins.empty:
        return None
    g = wins.groupby("difficulty")["attempts_used"].mean().reindex(DIFF_ORDER).dropna()
    fig = go.Figure(
        go.Bar(x=g.index, y=g.round(1), marker_color=pal["info"], text=[f"{v:.1f}" for v in g], textposition="outside")
    )
    fig.update_yaxes(title="Attempts per win", rangemode="tozero")
    return _style(fig, pal, "Average attempts per win")


def mode_performance(df: pd.DataFrame, pal: dict) -> go.Figure:
    g = df.groupby("mode").agg(games=("id", "count"), win_rate=("won", "mean"), avg_score=("score", "mean"))
    g = g.reindex([m for m in MODE_ORDER if m in g.index])
    g["win_rate"] *= 100
    fig = go.Figure()
    fig.add_bar(
        x=g.index, y=g["win_rate"], name="Win rate (%)", marker_color=pal["primary"],
        text=[f"{v:.0f}%" for v in g["win_rate"]], textposition="outside",
        customdata=g[["games", "avg_score"]],
        hovertemplate="%{x}<br>%{y:.0f}% wins, %{customdata[0]} games<br>Avg score %{customdata[1]:.0f}<extra></extra>",
    )
    fig.update_yaxes(range=[0, 115], title="Win rate (%)")
    return _style(fig, pal, "Game mode performance")


def insights(df: pd.DataFrame) -> list[str]:
    """Plain-language observations computed from the data."""
    if df.empty:
        return []
    out: list[str] = []
    k = kpis(df)
    out.append(f"You have won {k['wins']} of {k['games']} games ({k['win_rate']:.0f}%).")

    by_diff = df.groupby("difficulty").agg(n=("id", "count"), rate=("won", "mean"))
    eligible = by_diff[by_diff["n"] >= 3]
    if not eligible.empty:
        best = eligible["rate"].idxmax()
        out.append(f"Your strongest level is {best} ({100 * eligible.loc[best, 'rate']:.0f}% wins).")
    if k["avg_attempts"] is not None:
        out.append(f"On average you need {k['avg_attempts']:.1f} attempts to win a single-round game.")
    if k["avg_time"] is not None:
        out.append(f"Your average winning time is {k['avg_time']:.0f} seconds.")
    wins = df[df["won"]]
    if not wins.empty:
        fastest = wins.loc[wins["time_taken"].idxmin()]
        out.append(f"Your fastest win took {fastest['time_taken']:.1f} s ({fastest['mode']}, {fastest['difficulty']}).")
    favourite = df["mode"].value_counts().idxmax()
    out.append(f"{favourite} is your most played mode.")
    if len(df) >= 10:
        recent, earlier = df.tail(5)["won"].mean(), df.iloc[:-5].tail(5)["won"].mean()
        if recent > earlier:
            out.append("Trend: you are winning more often than in your previous five games.")
        elif recent < earlier:
            out.append("Trend: your last five games went worse than the five before. Try Practice mode to reset.")
        else:
            out.append("Trend: your recent results are steady.")
    return out
