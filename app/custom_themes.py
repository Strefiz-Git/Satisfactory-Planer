"""Temas criados pelo utilizador: um .json por tema na pasta themes/ (sem Qt)."""
import json
import re
from pathlib import Path

from . import paths
from .i18n import tr
from .ui import theme

PREFIX = "custom:"
FIELDS = {"BG": "Fundo", "PANEL": "Painéis", "CARD": "Campos e cartões", "BORDER": "Contornos",
          "TEXT": "Texto", "MUTED": "Texto secundário", "ACCENT": "Destaque"}
_HEX = re.compile(r"#[0-9a-fA-F]{6}")


def luminance(colour: str) -> float:
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return sum(k * v for k, v in zip((0.2126, 0.7152, 0.0722), linear))


def contrast(a: str, b: str) -> float:
    low, high = sorted((luminance(a), luminance(b)))
    return (high + 0.05) / (low + 0.05)


def worst_contrast(colours: dict) -> float:
    """O pior contraste do texto sobre os três fundos."""
    return min(contrast(colours["TEXT"], colours[k]) for k in ("BG", "PANEL", "CARD"))


def palette(colours: dict) -> dict:
    """As sete cores escolhidas mais as que se deduzem delas (belts, estados, etc.)."""
    chosen = {key: colours[key] for key in FIELDS}
    light = luminance(chosen["BG"]) > 0.18
    chosen.update(theme.LIGHT_EXTRAS if light else theme.DARK_EXTRAS)
    chosen["ACCENT_TEXT"] = max(("#1c1c1c", "#ffffff"),
                                key=lambda c: contrast(c, chosen["ACCENT"]))
    return chosen


def file_for(name: str) -> Path:
    safe = re.sub(r"[^\w\- ]", "_", name).strip() or "tema"
    return paths.resolve("themes_dir") / f"{safe}.json"


def name_problem(name: str) -> str | None:
    if not name.strip():
        return tr("Dá um nome ao tema.")
    built_in = {text.casefold() for key, title in theme.NAMES.items()
                if not key.startswith(PREFIX) for text in (title, tr(title))}
    if name.strip().casefold() in built_in:
        return tr("Esse nome é de um tema da aplicação; escolhe outro.")
    return None


def save(name: str, colours: dict) -> str:
    """Grava o tema e devolve a chave com que passa a estar disponível."""
    path = file_for(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    content = {"name": name.strip(), "colors": {key: colours[key] for key in FIELDS}}
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8")
    load_all()
    return PREFIX + path.stem


def delete(key: str) -> None:
    (paths.resolve("themes_dir") / f"{key.removeprefix(PREFIX)}.json").unlink(missing_ok=True)
    load_all()


def _read(path: Path) -> tuple | None:
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
        name, colours = content["name"].strip(), content["colors"]
        if not name or not all(_HEX.fullmatch(colours[key]) for key in FIELDS):
            return None
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None                      # um ficheiro estragado não impede a app de abrir
    return name, colours


def load_all() -> None:
    """(Re)lê a pasta: os temas apagados saem e os novos entram."""
    for key in [k for k in theme.NAMES if k.startswith(PREFIX)]:
        del theme.NAMES[key], theme.PALETTES[key]
    for path in sorted(paths.resolve("themes_dir").glob("*.json")):
        found = _read(path)
        if found:
            theme.NAMES[PREFIX + path.stem] = found[0]
            theme.PALETTES[PREFIX + path.stem] = palette(found[1])
