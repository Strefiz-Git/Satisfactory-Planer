"""Cores e folha de estilos do tema escuro."""
from functools import lru_cache
from math import ceil
from pathlib import Path

BG, PANEL, CARD, BORDER = "#262626", "#303030", "#3a3a3a", "#4c4c4c"
TEXT, MUTED = "#e8e8e8", "#a0a0a0"
BELT, PIPE, LOOP = "#3b82d6", "#38b6a8", "#e0913a"
FULL, PARTIAL, OUTPUT, ACCENT = "#2fbf46", "#d9b21f", "#e8823a", "#e7944a"

# Uma cor por material, da mais distinta para a menos (contraste sobre o fundo escuro).
ITEM_COLORS = (
    "#59a7ff", "#0dff0d", "#ff2d0d", "#ff0dff", "#ffeda6", "#ff80aa",
    "#0dffff", "#08a647", "#ffff0d", "#ff9e0d", "#bf73e6", "#85a1a6",
    "#cc6b47", "#91a608", "#ff0dae", "#f1ccff", "#a6ffb8", "#ff335c",
    "#b2ff59", "#0dff7e", "#08a686", "#0dcfff", "#a6893a", "#ccfff1",
    "#ffb8a6", "#597aff", "#ffde59", "#87a66c", "#a685a6", "#ff7733",
    "#a67b6c", "#b259ff", "#3ecc0a", "#c7e673", "#0dffcf", "#b095e6",
    "#ff80dd", "#ccc1a3", "#cce4ff", "#7ae673", "#ffa759", "#ff59e9",
    "#66cccc", "#ff0d7e", "#52a608", "#0891a6", "#669ccc", "#ff8080",
)


@lru_cache(maxsize=None)
def readable(colour: str, floor: float = 0.35) -> str:
    """Mistura com branco as cores escuras até à luminância mínima."""
    rgb = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    lum = sum(k * v for k, v in zip((0.2126, 0.7152, 0.0722), rgb)) / 255
    if lum >= floor:
        return colour
    mix = (floor - lum) / (1 - lum)
    return "#" + "".join(f"{ceil(v + (255 - v) * mix):02x}" for v in rgb)


def item_colours(items) -> dict:
    """item -> cor, sem repetições até 48 itens; igual para o mesmo conjunto."""
    return {item: readable(ITEM_COLORS[i % len(ITEM_COLORS)]) for i, item in enumerate(sorted(set(items)))}


RESOURCES = (Path(__file__).resolve().parent.parent / "resources").as_posix()

STYLE = f"""
QWidget {{ background: {PANEL}; color: {TEXT}; font-size: 13px; }}
QMainWindow, QScrollArea, QGraphicsView {{ background: {BG}; border: none; }}
QFrame#card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 4px; }}
QFrame#card QWidget {{ background: transparent; }}
QLabel#heading {{ font-size: 15px; font-weight: 600; padding: 6px 0; }}
QLabel#muted {{ color: {MUTED}; }}
QPushButton {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 3px; padding: 6px 12px; }}
QPushButton:hover, QPushButton:focus {{ border-color: {ACCENT}; }}
QPushButton#primary {{ background: {ACCENT}; color: #1c1c1c; font-weight: 600; }}
QPushButton:disabled {{ color: {MUTED}; }}
QLineEdit, QComboBox, QSpinBox, QListWidget, QTreeWidget, QPlainTextEdit {{
    background: {BG}; border: 1px solid {BORDER}; border-radius: 3px; padding: 4px; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {ACCENT}; }}
QSpinBox {{ padding-right: 24px; }}
QSpinBox::up-button, QSpinBox::down-button {{
    subcontrol-origin: border; width: 22px; background: {CARD}; border-left: 1px solid {BORDER}; }}
QSpinBox::up-button {{ subcontrol-position: top right; border-bottom: 1px solid {BORDER}; }}
QSpinBox::down-button {{ subcontrol-position: bottom right; }}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background: {BORDER}; }}
QSpinBox::up-arrow {{ image: url("{RESOURCES}/arrow-up.png"); width: 10px; height: 6px; }}
QSpinBox::down-arrow {{ image: url("{RESOURCES}/arrow-down.png"); width: 10px; height: 6px; }}
QSpinBox::up-arrow:disabled, QSpinBox::up-arrow:off {{ image: url("{RESOURCES}/arrow-up-off.png"); }}
QSpinBox::down-arrow:disabled, QSpinBox::down-arrow:off {{ image: url("{RESOURCES}/arrow-down-off.png"); }}
QTabBar::tab {{ background: {BG}; padding: 8px 18px; border: 1px solid {BORDER}; }}
QTabBar::tab:selected {{ background: {CARD}; border-bottom: 2px solid {ACCENT}; }}
QToolBar {{ spacing: 6px; padding: 4px; }}
"""
