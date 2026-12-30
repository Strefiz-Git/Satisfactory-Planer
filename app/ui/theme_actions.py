"""Escolha do tema na barra de ferramentas; aplica-se logo, sem reiniciar."""
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QComboBox

from .. import appearance
from . import theme

_ROLES = {"Window": "PANEL", "WindowText": "TEXT", "Base": "BG", "AlternateBase": "CARD",
          "Text": "TEXT", "Button": "CARD", "ButtonText": "TEXT", "Highlight": "ACCENT",
          "HighlightedText": "ACCENT_TEXT", "ToolTipBase": "CARD", "ToolTipText": "TEXT",
          "PlaceholderText": "MUTED"}
_original = None                  # a paleta do sistema, que o tema de origem mantém


def use(application, name: str) -> None:
    """Cores, folha de estilos e paleta (caixas de seleção e listas suspensas)."""
    global _original
    if _original is None:
        _original = QPalette(application.palette())
    theme.apply(name)
    palette = QPalette(_original)
    if theme.current != theme.DEFAULT:
        for role, colour in _ROLES.items():
            palette.setColor(getattr(QPalette, role), QColor(getattr(theme, colour)))
    application.setPalette(palette)
    application.setStyleSheet(theme.style())


class ThemeActions:
    def _theme_box(self) -> QComboBox:
        box = QComboBox()
        for key, title in theme.NAMES.items():
            box.addItem(title, key)
        box.setCurrentIndex(box.findData(theme.current))
        box.currentIndexChanged.connect(lambda _: self.change_theme(box.currentData()))
        return box

    def change_theme(self, name: str):
        use(QApplication.instance(), name)
        if self.plan and not self.computing:     # o que está a calcular já sai com o tema novo
            self.redraw_graph()
            self._floor(self.floors.currentIndex())
        try:
            appearance.save(theme.current)
        except OSError as error:
            self.warn(f"O tema foi aplicado, mas não ficou guardado: {error}")
