"""Janela de escolha de itens em grelha, com pesquisa."""
from PySide6.QtCore import QEvent, QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QDialog, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout

from ..i18n import tr
from . import theme
from .icons import pixmap


class ItemPicker(QDialog):
    def __init__(self, data, items: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Itens disponíveis para produção"))
        screen = self.screen().availableGeometry()
        self.resize(min(theme.px(760), screen.width() - 32), min(theme.px(600), screen.height() - 48))
        self.selected = None
        self.search = QLineEdit(placeholderText=tr("Procurar item"))
        self.grid = QListWidget(viewMode=QListWidget.IconMode, resizeMode=QListWidget.Adjust,
                                movement=QListWidget.Static, wordWrap=True)
        self.grid.setIconSize(QSize(64, 64))
        self.grid.setGridSize(QSize(theme.px(120), theme.px(120)))
        self.search.setAccessibleName(tr("Procurar item"))
        self.grid.setAccessibleName(tr("Itens disponíveis para produção"))
        self.search.installEventFilter(self)
        for key in items:
            entry = QListWidgetItem(QIcon(pixmap(data, key, 64)), data.item_name(key))
            entry.setData(Qt.UserRole, key)
            self.grid.addItem(entry)
        layout = QVBoxLayout(self)
        layout.addWidget(self.search)
        layout.addWidget(self.grid)
        self.search.textChanged.connect(self._filter)
        self.grid.itemActivated.connect(self._choose)
        self.grid.itemClicked.connect(self._choose)

    def eventFilter(self, watched, event):
        """Na pesquisa: Enter escolhe o primeiro encontrado; seta para baixo vai à lista."""
        if watched is self.search and event.type() == QEvent.KeyPress:
            shown = [self.grid.item(r) for r in range(self.grid.count())
                     if not self.grid.item(r).isHidden()]
            if event.key() in (Qt.Key_Return, Qt.Key_Enter):
                if shown and self.search.text():
                    self._choose(shown[0])
                return True
            if event.key() == Qt.Key_Down and shown:
                self.grid.setCurrentItem(shown[0])
                self.grid.setFocus(Qt.TabFocusReason)
                return True
        return super().eventFilter(watched, event)

    def _filter(self, text):
        for row in range(self.grid.count()):
            entry = self.grid.item(row)
            entry.setHidden(text.lower() not in entry.text().lower())

    def _choose(self, entry):
        self.selected = entry.data(Qt.UserRole)
        self.accept()
