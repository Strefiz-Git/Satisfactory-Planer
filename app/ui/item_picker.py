"""Janela de escolha de itens em grelha, com pesquisa."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QDialog, QLineEdit, QListWidget, QListWidgetItem, QVBoxLayout

from ..i18n import tr
from .icons import pixmap


class ItemPicker(QDialog):
    def __init__(self, data, items: list, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Itens disponíveis para produção"))
        self.resize(760, 600)
        self.selected = None
        self.search = QLineEdit(placeholderText=tr("Procurar item"))
        self.grid = QListWidget(viewMode=QListWidget.IconMode, resizeMode=QListWidget.Adjust,
                                movement=QListWidget.Static, wordWrap=True)
        self.grid.setIconSize(QSize(64, 64))
        self.grid.setGridSize(QSize(120, 120))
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

    def _filter(self, text):
        for row in range(self.grid.count()):
            entry = self.grid.item(row)
            entry.setHidden(text.lower() not in entry.text().lower())

    def _choose(self, entry):
        self.selected = entry.data(Qt.UserRole)
        self.accept()
