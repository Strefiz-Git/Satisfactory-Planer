"""Checklist de construção com caixas que ficam guardadas no projeto."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QTreeWidget, QTreeWidgetItem

from ..i18n import tr


class ChecklistView(QTreeWidget):
    def __init__(self):
        super().__init__()
        self.setHeaderHidden(True)
        self.setAccessibleName(tr("Checklist"))
        self.checked: list = []
        self.itemChanged.connect(self._toggle)

    def show_steps(self, checklist, checked: list):
        self.blockSignals(True)
        self.clear()
        self.checked = checked
        sections = {}
        for key, title, text in checklist.steps:
            if title not in sections:
                sections[title] = QTreeWidgetItem(self, [tr(title)])
                sections[title].setExpanded(title != "Belts e pipes")
            item = QTreeWidgetItem(sections[title], [text])
            item.setData(0, Qt.UserRole, key)
            item.setCheckState(0, Qt.Checked if key in checked else Qt.Unchecked)
        self.blockSignals(False)

    def _toggle(self, item, _column):
        key = item.data(0, Qt.UserRole)
        if key is None:
            return
        if item.checkState(0) == Qt.Checked and key not in self.checked:
            self.checked.append(key)
        elif item.checkState(0) == Qt.Unchecked and key in self.checked:
            self.checked.remove(key)
