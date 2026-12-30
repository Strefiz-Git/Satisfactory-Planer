"""Formatação de números para mostrar (o separador decimal segue a língua)."""
from . import i18n
from .i18n import Text, fmt


def _decimal(text: str) -> Text:
    """Ponto em inglês, vírgula em português e espanhol."""
    comma = text.replace(".", ",")
    return Text(text if i18n.current == "en-US" else comma, comma)


def number(value, places=4) -> str:
    return _decimal(f"{float(value):.{places}f}".rstrip("0").rstrip(".") or "0")


def rate(value, fluid=False) -> str:
    return fmt("{n} m³/min" if fluid else "{n}/min", n=number(value, 3))


def percent(value) -> str:
    return fmt("{n}%", n=number(value * 100))


def percent1(value) -> str:
    """Clock dos cartões: 1 casa decimal (o valor exato fica no tooltip)."""
    return _decimal(f"{float(value * 100):.1f}%")
