"""Colours for chat lines sent to the game (issue #40).

Vendetta Online colours chat text with ``\\127RRGGBB`` (hex): the text after
the code takes that colour until the next code. Other plugins use the same
codes (Neoloader, TargetTools, Trade Assistant 2). The plugin starts every
line in white, so each highlight here switches back to white after itself.

The colour of a price follows its credits per cu, with the same scale as
Trade Assistant 2, so the web UI can use the same thresholds later
(docs/specs/in-game-commands.md, "Colours").
"""

from __future__ import annotations

import re

WHITE = "FFFFFF"
ITEM = "FFE4A0"  # pale gold: item names
GAIN = "4CFF4C"  # green: profits and credits gained
LOSS = "FF5A5A"  # red: losses and credits spent
DYNAMIC = "FFA500"  # orange: the D after a dynamic-economy station
HEAD = "7FD4FF"  # light blue: [1], [2] choice numbers

# Credits per cu, highest first: at or above the threshold takes the colour.
PRICE_SCALE: list[tuple[float, str]] = [
    (7500, "00FF7F"),  # spring green
    (5000, "00D000"),  # green
    (3500, "FFFF00"),  # yellow
    (2000, "FFA500"),  # orange
    (0, "FF4040"),  # red
]

CODE = re.compile("\x7f[0-9A-Fa-f]{6}")


def code(rgb: str) -> str:
    return "\x7f" + rgb


def paint(text: str, rgb: str) -> str:
    """text in that colour, then back to white."""
    return f"{code(rgb)}{text}{code(WHITE)}"


def item(name: str) -> str:
    return paint(name, ITEM)


def choice(n: int) -> str:
    return paint(f"[{n}]", HEAD)


def station(name: str, dynamic: bool) -> str:
    """A station's name, with an orange D when its economy is dynamic."""
    return f"{name} {paint('D', DYNAMIC)}" if dynamic else name


def gain(text: str, n: float) -> str:
    """A signed amount: green above 0, red below, white at 0."""
    if round(n) > 0:
        return paint(text, GAIN)
    if round(n) < 0:
        return paint(text, LOSS)
    return text


def price_colour(per_cu: float) -> str:
    for threshold, rgb in PRICE_SCALE:
        if per_cu >= threshold:
            return rgb
    return PRICE_SCALE[-1][1]


def price(text: str, unit_price: float | None, volume_cu: float | None) -> str:
    """A price coloured by credits per cu; left white when either is unknown."""
    if unit_price is None or not volume_cu:
        return text
    return paint(text, price_colour(unit_price / volume_cu))


def plain(text: str) -> str:
    """The line without colour codes."""
    return CODE.sub("", text)
