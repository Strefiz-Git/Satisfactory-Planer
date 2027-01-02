"""Temas: cores e folha de estilos."""
from functools import lru_cache
from math import ceil
from pathlib import Path

# Os nomes em maiúsculas são as cores do tema atual: ler sempre como `theme.X`,
# porque `apply` troca-as.
_DARK = dict(BELT="#3b82d6", PIPE="#38b6a8", LOOP="#e0913a", FULL="#2fbf46",
             PARTIAL="#d9b21f", OUTPUT="#e8823a", GLOW="#cfe0ff", ACCENT_TEXT="#1c1c1c",
             LIGHT=False)
DARK_EXTRAS = _DARK                  # o que um tema do utilizador não precisa de escolher


def _palette(bg, panel, card, border, text, muted, accent, **other) -> dict:
    return {**_DARK, "BG": bg, "PANEL": panel, "CARD": card, "BORDER": border,
            "TEXT": text, "MUTED": muted, "ACCENT": accent, **other}


DEFAULT = "escuro"
NAMES = {"escuro": "Escuro", "preto": "Mais escuro", "claro": "Claro", "roxo": "Roxo",
         "azul": "Azul", "rosa": "Rosa", "rosa_claro": "Rosa claro"}
_LIGHT = dict(BELT="#1f64b8", PIPE="#137a6f", LOOP="#a85f0c", FULL="#1b8229",
              PARTIAL="#866800", OUTPUT="#b4530c", GLOW="#14347a", LIGHT=True)
LIGHT_EXTRAS = _LIGHT
PALETTES = {
    "escuro": _palette("#262626", "#303030", "#3a3a3a", "#4c4c4c", "#e8e8e8", "#a0a0a0",
                       "#e7944a"),
    "preto": _palette("#111111", "#171717", "#202020", "#343434", "#e8e8e8", "#8f8f8f",
                      "#e7944a"),
    "claro": _palette("#f6f6f4", "#ebebe8", "#ffffff", "#bdbdb6", "#222222", "#5f5f5a",
                      "#e8944a", **_LIGHT),
    "roxo": _palette("#1f1a2b", "#272136", "#322a46", "#4a3f66", "#ece8f5", "#a89fc0",
                     "#b08af5"),
    "azul": _palette("#131d2a", "#192636", "#213247", "#355070", "#e6eef8", "#93a8c2",
                     "#5aabff"),
    "rosa": _palette("#2a1a24", "#35212e", "#43293a", "#654058", "#f8e9f1", "#c2a0b4",
                     "#f584b8"),
    "rosa_claro": _palette("#fbe0ec", "#f7cfe0", "#fdeaf3", "#d98fb0", "#32121f", "#71405a",
                           "#ec6aa6", **_LIGHT),
}
BG = PANEL = CARD = BORDER = TEXT = MUTED = ACCENT = ACCENT_TEXT = ""
BELT = PIPE = LOOP = FULL = PARTIAL = OUTPUT = GLOW = ""
LIGHT = False
FOCUS = ERROR = EDGE = ACCENT_INK = ""   # calculadas em `apply`, com contraste garantido
current = DEFAULT
SCALES = (1.0, 1.25, 1.5)
text_scale = 1.0


def set_scale(value) -> float:
    """Tamanho do texto escolhido na app (soma-se à escala do sistema)."""
    global text_scale
    text_scale = value if value in SCALES else 1.0
    return text_scale


def px(value: float) -> int:
    return round(value * text_scale)


def _luminance(colour: str) -> float:
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return sum(k * v for k, v in zip((0.2126, 0.7152, 0.0722), linear))


def contrast(a: str, b: str) -> float:
    low, high = sorted((_luminance(a), _luminance(b)))
    return (high + 0.05) / (low + 0.05)


def visible(colour: str, backgrounds, ratio: float) -> str:
    """A cor, clareada ou escurecida só o necessário para ter `ratio` sobre todos os fundos."""
    worst = lambda c: min(contrast(c, b) for b in backgrounds)
    if worst(colour) >= ratio:
        return colour
    rgb = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    target = max((0, 255), key=lambda end: worst("#" + f"{end:02x}" * 3))
    for step in range(1, 101):
        mixed = "#" + "".join(f"{round(v + (target - v) * step / 100):02x}" for v in rgb)
        if worst(mixed) >= ratio:
            break
    return mixed


def apply(name: str) -> str:
    """Passa a usar este tema (um nome desconhecido volta ao de origem)."""
    global current
    current = name if name in PALETTES else DEFAULT
    globals().update(PALETTES[current])
    backgrounds = (BG, PANEL, CARD)
    globals().update(MUTED=visible(MUTED, backgrounds, 4.5),
                     PARTIAL=visible(PARTIAL, backgrounds, 4.5),
                     ERROR=visible("#ff6b6b", backgrounds, 4.5),
                     FOCUS=visible(ACCENT, backgrounds, 3),
                     ACCENT_INK=visible(ACCENT, backgrounds, 4.5),
                     EDGE=visible(BORDER, backgrounds, 3))
    return current


apply(DEFAULT)

# Uma cor por material, da mais distinta para a menos (contraste sobre fundo escuro).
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


@lru_cache(maxsize=None)
def shaded(colour: str, ceiling: float = 0.4) -> str:
    """Escurece as cores claras até à luminância máxima (temas claros)."""
    rgb = [int(colour[i:i + 2], 16) for i in (1, 3, 5)]
    lum = sum(k * v for k, v in zip((0.2126, 0.7152, 0.0722), rgb)) / 255
    if lum <= ceiling:
        return colour
    return "#" + "".join(f"{int(v * ceiling / lum):02x}" for v in rgb)


def item_colours(items) -> dict:
    """item -> cor, sem repetições até 48 itens; igual para o mesmo conjunto."""
    fitted = shaded if LIGHT else readable
    return {item: fitted(ITEM_COLORS[i % len(ITEM_COLORS)]) for i, item in enumerate(sorted(set(items)))}


RESOURCES = (Path(__file__).resolve().parent.parent / "resources").as_posix()

def style() -> str:
    """Folha de estilos do tema atual, no tamanho de texto escolhido."""
    tone = "-light" if LIGHT else ""
    # a marca da caixa tem de se ler sobre a cor de destaque
    check = "dark" if contrast("#1c1c1c", ACCENT) > contrast("#ffffff", ACCENT) else "light"
    fields = "QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox"
    focused = "QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus"
    boxes = "QCheckBox::indicator, QListView::indicator, QTreeView::indicator"
    ticked = ("QCheckBox::indicator:checked, QListView::indicator:checked, "
              "QTreeView::indicator:checked")
    return f"""
QWidget {{ background: {PANEL}; color: {TEXT}; font-size: {px(13)}px; }}
QMainWindow, QScrollArea {{ background: {BG}; border: none; }}
QGraphicsView {{ background: {BG}; border: 1px solid transparent; }}
QGraphicsView:focus {{ border-color: {FOCUS}; }}
QFrame#card {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 4px; }}
QFrame#card QWidget {{ background: transparent; }}
QLabel#heading {{ font-size: {px(15)}px; font-weight: 600; padding: 6px 0; }}
QLabel#muted {{ color: {MUTED}; }}
QPushButton {{ background: {CARD}; border: 1px solid {EDGE}; border-radius: 4px;
    padding: 5px 11px; min-height: {px(18)}px; }}
QPushButton:hover, QPushButton:focus {{ border-color: {FOCUS}; }}
QPushButton#primary {{ background: {ACCENT}; color: {ACCENT_TEXT}; font-weight: 600; }}
QPushButton#primary:focus {{ border-color: {TEXT}; }}
QPushButton:disabled {{ color: {MUTED}; }}
QComboBox#floorPicker {{ min-height: {px(18) + 2}px; }}
QPushButton#plantFilter {{ padding-right: 24px; }}
QPushButton#plantFilter::menu-indicator {{ image: url("{RESOURCES}/arrow-down{tone}.png"); width: 10px; height: 6px;
    subcontrol-origin: padding; subcontrol-position: center right; right: 8px; }}
QMenu#plantFilterMenu {{ background: {CARD}; border: 1px solid {EDGE}; border-radius: 4px; }}
QMenu#plantFilterMenu QWidget, QMenu#plantFilterMenu QScrollArea {{ background: {CARD}; }}
QToolButton:disabled, QLineEdit:disabled {{ color: {MUTED}; }}
{fields}, QListView, QTreeWidget, QPlainTextEdit {{
    background: {BG}; border: 1px solid {EDGE}; border-radius: 3px; padding: 4px; }}
{fields} {{ min-height: {px(16)}px; }}
{focused}, QListView:focus, QTreeWidget:focus {{ border: 1px solid {FOCUS}; padding: 4px; }}
QLineEdit[invalid="true"] {{ border: 1px solid {ERROR}; padding: 4px; }}
QSpinBox, QDoubleSpinBox {{ padding-right: 24px; }}
QSpinBox::up-button, QDoubleSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::down-button {{
    subcontrol-origin: border; width: 24px; background: {CARD}; border-left: 1px solid {BORDER}; }}
QSpinBox::up-button, QDoubleSpinBox::up-button {{ subcontrol-position: top right; border-bottom: 1px solid {BORDER}; }}
QSpinBox::down-button, QDoubleSpinBox::down-button {{ subcontrol-position: bottom right; }}
QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover, QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{ background: {BORDER}; }}
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{ image: url("{RESOURCES}/arrow-up{tone}.png"); width: 10px; height: 6px; }}
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{ image: url("{RESOURCES}/arrow-down{tone}.png"); width: 10px; height: 6px; }}
QSpinBox::up-arrow:disabled, QDoubleSpinBox::up-arrow:disabled, QSpinBox::up-arrow:off, QDoubleSpinBox::up-arrow:off {{ image: url("{RESOURCES}/arrow-up{tone}-off.png"); }}
QSpinBox::down-arrow:disabled, QDoubleSpinBox::down-arrow:disabled, QSpinBox::down-arrow:off, QDoubleSpinBox::down-arrow:off {{ image: url("{RESOURCES}/arrow-down{tone}-off.png"); }}
QCheckBox {{ border: 1px solid transparent; border-radius: 3px; padding: 1px; min-height: {px(22)}px; spacing: 6px; }}
QCheckBox:focus {{ border-color: {FOCUS}; }}
{boxes} {{ width: {px(14) + 2}px; height: {px(14) + 2}px; border: 1px solid {EDGE}; border-radius: 3px;
    background: {BG}; }}
{ticked} {{ background: {ACCENT}; image: url("{RESOURCES}/check-{check}.png"); }}
QListView::item, QTreeWidget::item {{ min-height: {px(24)}px; }}
QListView::item:selected, QTreeWidget::item:selected {{ background: {ACCENT}; color: {ACCENT_TEXT}; }}
QTabBar::tab {{ background: {BG}; padding: 7px 17px; border: 1px solid {BORDER};
    min-height: {px(16)}px; }}
QTabBar::tab:selected {{ background: {CARD}; border-bottom: 2px solid {FOCUS}; font-weight: 600; }}
QTabBar::tab:selected:focus {{ border: 1px solid {FOCUS}; border-bottom-width: 2px; }}
QToolBar {{ spacing: 6px; padding: 4px; }}
QToolBar QToolButton {{ border: 1px solid transparent; border-radius: 4px; padding: 3px 5px;
    min-height: {px(20)}px; min-width: {px(24)}px; }}
QToolBar QToolButton:hover {{ border-color: {EDGE}; }}
QToolBar QToolButton:focus {{ border-color: {FOCUS}; }}
QToolButton#topMenuButton {{ padding-right: {px(18)}px; }}
QToolButton#topMenuButton::menu-indicator {{ image: url("{RESOURCES}/arrow-down{tone}.png"); width: 10px;
    height: 6px; subcontrol-origin: padding; subcontrol-position: center right; right: 4px; }}
QMenu#topMenu {{ background: {CARD}; border: 1px solid {EDGE}; padding: 4px; }}
QMenu#topMenu::item {{ background: transparent; border-radius: 3px;
    padding: {px(5)}px {px(24)}px {px(5)}px {px(28)}px; }}
QMenu#topMenu::item:selected {{ background: {ACCENT}; color: {ACCENT_TEXT}; }}
QMenu#topMenu::item:disabled {{ color: {MUTED}; }}
QMenu#topMenu::separator {{ height: 1px; background: {BORDER}; margin: 4px 6px; }}
QMenu#topMenu::indicator {{ width: {px(14)}px; height: {px(14)}px; left: 6px; border-radius: 3px; }}
QMenu#topMenu::indicator:checked {{ background: {ACCENT}; border: 1px solid {EDGE};
    image: url("{RESOURCES}/check-{check}.png"); }}
QComboBox QAbstractItemView {{ min-width: {px(120)}px; outline: 0; }}
QTreeView::indicator:indeterminate {{ border: 1px solid {EDGE}; border-radius: 3px;
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 {BG}, stop:0.34 {BG},
        stop:0.35 {ACCENT}, stop:0.65 {ACCENT}, stop:0.66 {BG}, stop:1 {BG}); }}
QProgressBar#checklistProgress {{ background: {BG}; border: 1px solid {EDGE}; border-radius: 4px; }}
QProgressBar#checklistProgress::chunk {{ background: {ACCENT}; border-radius: 3px; }}
QLabel#warning {{ color: {PARTIAL}; }}
QGroupBox {{ border: 1px solid {BORDER}; border-radius: 4px; margin-top: {px(18)}px; padding-top: 6px; }}
QGroupBox::title {{ subcontrol-origin: margin; subcontrol-position: top left; left: 4px;
    padding: 0 4px; font-weight: 600; }}
QToolButton[info="true"] {{ border: 1px solid {MUTED}; border-radius: {px(24) // 2}px; padding: 0;
    font-weight: bold; }}
QToolButton[info="true"]:hover {{ border-color: {FOCUS}; }}
QToolButton[info="true"]:focus {{ border: 1px solid {FOCUS}; }}
QFrame#help {{ background: {CARD}; border: 1px solid {FOCUS}; border-radius: 6px; }}
QFrame#help QWidget {{ background: {CARD}; }}
QFrame#help QScrollArea {{ border: 1px solid transparent; }}
QFrame#help QScrollArea:focus {{ border: 1px solid {FOCUS}; }}
QFrame#help QToolButton {{ border: 1px solid {EDGE}; border-radius: 3px; padding: 0;
    min-width: {px(22)}px; min-height: {px(22)}px; }}
QFrame#help QToolButton:focus {{ border-color: {FOCUS}; }}
QFrame#help QFrame#choice {{ border: 1px solid {BORDER}; border-radius: 4px; }}
QFrame#help QLabel[bold="true"] {{ font-weight: 600; }}
QLabel:focus {{ border: 1px solid {FOCUS}; }}
QScrollArea#codexDetail {{ border: 1px solid transparent; }}
QScrollArea#codexDetail:focus {{ border-color: {FOCUS}; }}
QPushButton#codexSection, QPushButton#codexRecipe {{ background: transparent; text-align: left;
    border-color: transparent; font-weight: 600; min-height: {px(20)}px; }}
QPushButton#codexSection {{ font-size: {px(15)}px; border-bottom-color: {BORDER}; }}
QPushButton#codexLink, QPushButton#codexTile {{ background: transparent; border-color: transparent;
    text-align: left; padding: 1px 4px; }}
QPushButton#codexTile {{ background: {BG}; padding: 1px; }}
QPushButton#codexSection:hover, QPushButton#codexSection:focus, QPushButton#codexRecipe:hover,
QPushButton#codexRecipe:focus, QPushButton#codexLink:hover, QPushButton#codexLink:focus,
QPushButton#codexTile:hover, QPushButton#codexTile:focus {{ border-color: {FOCUS}; }}
QLabel#accent {{ color: {ACCENT_INK}; }}
QFrame#card[locked="true"] {{ background: {PANEL}; }}
QFrame#card[locked="true"] QLabel, QFrame#card[locked="true"] QPushButton {{ color: {MUTED}; }}
"""
