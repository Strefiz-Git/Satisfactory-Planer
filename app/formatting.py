"""Formatação de números para mostrar (vírgula decimal, como em português)."""


def number(value, places=4) -> str:
    text = f"{float(value):.{places}f}".rstrip("0").rstrip(".")
    return text.replace(".", ",") or "0"


def rate(value, fluid=False) -> str:
    return f"{number(value, 3)} m³/min" if fluid else f"{number(value, 3)}/min"


def percent(value) -> str:
    return f"{number(value * 100)}%"
