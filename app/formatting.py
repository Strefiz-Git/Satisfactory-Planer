"""Formatação de números para mostrar: ponto decimal e espaços de milhar."""
import re

from .i18n import Text, fmt


def _group(integer: str) -> str:
    """Agrupa a parte inteira de 3 em 3 algarismos: 1234567 -> '1 234 567'."""
    return re.sub(r"(?<=\d)(?=(?:\d{3})+$)", " ", integer)


def _decimal(text: str) -> Text:
    """Ponto decimal e espaços a cada 3 algarismos, em todas as línguas."""
    sign = "-" if text.startswith("-") else ""
    whole, dot, frac = text[len(sign):].partition(".")
    shown = sign + _group(whole) + (dot + frac if dot else "")
    return Text(shown, shown)


def number(value, places=4) -> str:
    return _decimal(f"{float(value):.{places}f}".rstrip("0").rstrip(".") or "0")


def rate(value, fluid=False) -> str:
    return fmt("{n} m³/min" if fluid else "{n}/min", n=number(value, 3))


def percent(value) -> str:
    return fmt("{n}%", n=number(value * 100))


def percent1(value) -> str:
    """Clock dos cartões: 1 casa decimal (o valor exato fica no tooltip)."""
    return _decimal(f"{float(value * 100):.1f}%")
