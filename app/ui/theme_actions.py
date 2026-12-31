"""Escolha do tema na barra de ferramentas; aplica-se logo, sem reiniciar."""
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication, QComboBox, QMessageBox, QPushButton

from .. import appearance, i18n
from ..i18n import tr
from . import theme
from .theme_editor import ThemeEditor, title_of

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
        box = self.theme_box = QComboBox()
        box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self._fill_themes()
        box.currentIndexChanged.connect(lambda _: self.change_theme(box.currentData()))
        return box

    def _theme_button(self) -> QPushButton:
        button = QPushButton(tr("Criar tema..."))
        button.clicked.connect(self.edit_themes)
        return button

    def _fill_themes(self):
        box = self.theme_box
        box.blockSignals(True)
        box.clear()
        for key in theme.NAMES:
            box.addItem(title_of(key), key)
        box.setCurrentIndex(box.findData(theme.current))
        box.blockSignals(False)

    def edit_themes(self):
        dialog = ThemeEditor(self)
        dialog.exec()
        if dialog.chosen:
            self.change_theme(dialog.chosen)
        self._fill_themes()

    def _language_box(self) -> QComboBox:
        box = QComboBox()
        for code, title in i18n.LANGUAGES.items():
            box.addItem(title, code)
        box.setCurrentIndex(box.findData(i18n.current))
        box.currentIndexChanged.connect(lambda _: self.change_language(box.currentData()))
        return box

    def change_language(self, code: str):
        """Fica guardada; a janela só muda ao reabrir, para não misturar línguas."""
        try:
            appearance.save_language(code)
        except OSError as error:
            return self.warn(tr("A língua não ficou guardada: {error}", error=error))
        QMessageBox.information(
            self, i18n.translate("Língua", code),
            i18n.translate("A língua muda quando voltares a abrir a aplicação.", code))

    def _redraw_all(self):
        """Depois de mudar o tema ou o tamanho do texto."""
        if self.plan and not self.computing:     # o que está a calcular já sai como deve
            self.summary.show_plan(self.plan, self.checklist)
            self.redraw_graph()
            self._floor(self.floors.currentIndex())
        energy = self.energy
        if energy.plan:
            energy._summarise(energy.plan, energy.checklist)
        energy.results.redraw()
        if self.codex:
            self.codex.refresh()

    def change_theme(self, name: str):
        use(QApplication.instance(), name)
        self._redraw_all()
        try:
            appearance.save(theme.current)
        except OSError as error:
            self.warn(tr("O tema foi aplicado, mas não ficou guardado: {error}", error=error))
