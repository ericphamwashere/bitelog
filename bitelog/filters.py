"""Small Jinja helpers used by the restaurant templates."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

from flask import Flask, request, url_for

# One accent colour per cuisine, used for the card monogram tiles.
CUISINE_TONES = {
    "mexican": "chili", "italian": "basil", "pizza": "tomato", "japanese": "plum",
    "thai": "lime", "american": "ember", "chinese": "jade", "vietnamese": "herb",
    "indian": "saffron",
}


def price_symbols(level) -> str:
    return "$" * int(level) if level else ""


def money(value) -> str:
    if value is None:
        return ""
    return f"${Decimal(value):,.2f}"


def nice_date(value) -> str:
    if isinstance(value, (date, datetime)):
        return f"{value:%b} {value.day}, {value.year}"
    return ""


def initials(name: str) -> str:
    words = [w for w in name.replace("&", " ").split() if w[0].isalnum()]
    return "".join(w[0] for w in words[:2]).upper()


def tone(cuisines) -> str:
    for c in cuisines or []:
        if c.lower() in CUISINE_TONES:
            return CUISINE_TONES[c.lower()]
    return "ember"


def url_without(key: str) -> str:
    """Current results URL with one filter removed (for the filter chips)."""
    args = {k: v for k, v in request.args.items() if v and k != key}
    return url_for("restaurants.index", **args)


def register(app: Flask) -> None:
    app.jinja_env.filters.update(
        price=price_symbols, money=money, nice_date=nice_date,
        initials=initials, tone=tone,
    )
    app.jinja_env.globals.update(url_without=url_without)
