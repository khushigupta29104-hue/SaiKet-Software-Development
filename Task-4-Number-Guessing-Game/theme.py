"""Colour tokens for the dark and light themes.

The same tokens are used for the CSS variables (assets/style.css) and for the
Plotly charts (analytics.py), so the whole app stays visually consistent.
"""
from __future__ import annotations

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#0E0F1C",
        "sidebar": "#12132A",
        "surface": "#171933",
        "surface2": "#202345",
        "line": "#2E3260",
        "text": "#EEF0FF",
        "muted": "#A0A5CE",
        "primary": "#7B5CFF",
        "primary2": "#A25CFF",
        "accent": "#FFB52E",
        "success": "#35D399",
        "danger": "#FF6B81",
        "info": "#4CC9F0",
        "hero_a": "#241A5E",
        "hero_b": "#14163A",
        "shadow": "rgba(0, 0, 0, 0.35)",
        "on_primary": "#FFFFFF",
    },
    "light": {
        "bg": "#F4F3FB",
        "sidebar": "#ECEAF8",
        "surface": "#FFFFFF",
        "surface2": "#F0EEFB",
        "line": "#DAD6F0",
        "text": "#1A1A33",
        "muted": "#5E6088",
        "primary": "#5B3DF5",
        "primary2": "#8A4DFF",
        "accent": "#D17A00",
        "success": "#12A56D",
        "danger": "#E0405A",
        "info": "#1E8FC0",
        "hero_a": "#E4DEFF",
        "hero_b": "#F6F3FF",
        "shadow": "rgba(60, 40, 140, 0.14)",
        "on_primary": "#FFFFFF",
    },
}


def get_theme(name: str) -> dict[str, str]:
    """Return the token dictionary for ``name`` (falls back to dark)."""
    return THEMES.get(name, THEMES["dark"])


def css_variables(name: str) -> str:
    """Return a ``:root`` block that exposes the tokens as CSS variables."""
    tokens = get_theme(name)
    body = "".join(f"--{key.replace('_', '-')}: {value};" for key, value in tokens.items())
    return f":root{{{body}}}"
