"""Acessibilidade da janela principal: atalhos, barra por teclado e tamanho do texto."""
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QComboBox, QPushButton, QToolButton

from .. import appearance
from ..i18n import tr
from . import theme
from .shortcuts_dialog import ShortcutsDialog

SIDE = 430                  # largura do painel de escolhas com o texto a 100 %
PROJECT_KEYS = {"Novo": "Ctrl+N", "Abrir": "Ctrl+O", "Guardar": "Ctrl+S"}


class _EnterClicks(QObject):
    """O QToolButton só reage ao Espaço."""

    def eventFilter(self, button, event):
        if event.type() == QEvent.KeyPress and event.key() in (Qt.Key_Return, Qt.Key_Enter) \
                and not event.modifiers() & Qt.ControlModifier:
            button.click()
            return True
        return False


class AccessActions:
    def _setup_access(self):
        """Depois de a janela estar construída."""
        for key in ("Ctrl+Return", "Ctrl+Enter"):
            QShortcut(QKeySequence(key), self).activated.connect(self.calculate_active)
        QShortcut(QKeySequence("Ctrl+K"), self).activated.connect(lambda: self.open_codex())
        self._enter = _EnterClicks(self)
        for bar in (self.project_bar, self.view_bar):
            for action in bar.actions():
                widget = bar.widgetForAction(action)
                if isinstance(widget, QToolButton):
                    widget.setFocusPolicy(Qt.StrongFocus)
                    widget.setAccessibleName(action.text())
                    widget.installEventFilter(self._enter)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(True)          # o Enter também carrega
        self._fit_width()
        self.splitter.setSizes([theme.px(SIDE), 1400 - theme.px(SIDE)])   # proporção de origem

    def _help_action(self) -> QAction:
        action = QAction(tr("Atalhos"), self)
        action.setShortcut(QKeySequence("F1"))
        action.setToolTip(tr("Atalhos de teclado") + " (F1)")
        action.triggered.connect(self.show_shortcuts)
        return action

    def _scale_box(self) -> QComboBox:
        box = self.scale_box = QComboBox()
        for value in theme.SCALES:
            box.addItem(f"{round(value * 100)}%", value)
        box.setCurrentIndex(box.findData(theme.text_scale))
        box.setAccessibleName(tr("Tamanho do texto"))
        box.setToolTip(tr("Tamanho do texto"))
        box.currentIndexChanged.connect(lambda _: self.change_text_size(box.currentData()))
        return box

    def show_shortcuts(self):
        ShortcutsDialog(self).exec()

    def calculate_active(self):
        """Carregar no botão respeita o que o impede (a calcular, a importar)."""
        products = self.mode.currentData() == "products"
        (self.button if products else self.energy.button).click()

    def change_text_size(self, value: float):
        theme.set_scale(value)
        QApplication.instance().setStyleSheet(theme.style())
        self._fit_width()
        self.splitter.setSizes([self._side_width(), self.width() - self._side_width()])
        self._redraw_all()
        try:
            appearance.save_scale(theme.text_scale)
        except OSError as error:
            self.warn(tr("O tamanho do texto foi aplicado, mas não ficou guardado: {error}",
                         error=error))

    def _side_width(self) -> int:
        return min(theme.px(SIDE), int(self.width() * 0.48))

    def _fit_width(self):
        """Larguras que dependem do texto e da janela; a barra passa a duas linhas se preciso."""
        self.energy.side.setFixedWidth(self._side_width())
        self.name.setMaximumWidth(theme.px(280))
        self.name.setMinimumWidth(theme.px(110))
        bars = (self.project_bar, self.view_bar)
        for bar in bars:
            bar.layout().invalidate()
        needed = sum(bar.sizeHint().width() for bar in bars)
        if needed > self.width():
            if not self.toolBarBreak(self.view_bar):
                self.insertToolBarBreak(self.view_bar)
        elif self.toolBarBreak(self.view_bar):
            self.removeToolBarBreak(self.view_bar)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_enter"):              # só depois de tudo construído
            self._fit_width()
