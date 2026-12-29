"""Cores e folha de estilos do tema escuro."""
import zlib

BG, PANEL, CARD, BORDER = "#262626", "#303030", "#3a3a3a", "#4c4c4c"
TEXT, MUTED = "#e8e8e8", "#a0a0a0"
BELT, PIPE, LOOP = "#3b82d6", "#38b6a8", "#e0913a"
FULL, PARTIAL, OUTPUT, ACCENT = "#2fbf46", "#d9b21f", "#e8823a", "#e7944a"

# Uma cor estável por item, para distinguir belts e pipes no grafo.
ITEM_COLORS = (
    "#4da3ff", "#44c7a8", "#f2b84b", "#e07a5f", "#b48ead", "#8ac926",
    "#5bc8d8", "#f78c6b", "#9b9df2", "#d9a05b", "#6fcf97", "#e27396",
)


def item_colour(item: str) -> str:
    return ITEM_COLORS[zlib.crc32(item.encode("utf-8")) % len(ITEM_COLORS)]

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
QTabBar::tab {{ background: {BG}; padding: 8px 18px; border: 1px solid {BORDER}; }}
QTabBar::tab:selected {{ background: {CARD}; border-bottom: 2px solid {ACCENT}; }}
QToolBar {{ spacing: 6px; padding: 4px; }}
"""
