"""Shared theme tokens used when constructing widgets."""

from types import SimpleNamespace

LIGHT = {
    "BG": "#f6f7fb",
    "WHITE": "#ffffff",
    "INK": "#202238",
    "MID": "#42465d",
    "MUTED": "#676e86",
    "FAINT": "#858da5",
    "LINE": "#e2e5ef",
    "SOFT": "#f7f8fc",
    "ACCENT": "#6349dc",
    "DEEP": "#4e37c4",
    "TINT": "#f0edff",
    "GREEN": "#14795e",
    "MINT": "#e6f7ef",
    "AMBER": "#a1570b",
    "PEACH": "#fff2df",
    "BLUE": "#2e63be",
    "SKY": "#eaf2ff",
    "RED": "#b93e4b",
    "ROSE": "#ffeaed",
}
DARK = {
    "BG": "#10121b",
    "WHITE": "#1a1d2b",
    "INK": "#f5f6ff",
    "MID": "#d6d8ee",
    "MUTED": "#a7b0cb",
    "FAINT": "#858da5",
    "LINE": "#33384e",
    "SOFT": "#24283a",
    "ACCENT": "#b3a4ff",
    "DEEP": "#c2b6ff",
    "TINT": "#343055",
    "GREEN": "#78debb",
    "MINT": "#143d36",
    "AMBER": "#ffca82",
    "PEACH": "#46311f",
    "BLUE": "#97c5ff",
    "SKY": "#1c3658",
    "RED": "#ff97a5",
    "ROSE": "#4d2636",
}
colors = SimpleNamespace(**LIGHT)


def set_theme(dark):
    vars(colors).update(DARK if dark else LIGHT)
