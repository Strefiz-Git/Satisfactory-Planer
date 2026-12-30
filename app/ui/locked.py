"""Aviso amarelo no que o tier escolhido ainda não desbloqueou (sem impedir a escolha)."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHBoxLayout, QLabel, QStyledItemDelegate, QWidget

from .. import rules
from ..i18n import tr
from . import theme

TEXT = "Ainda não desbloqueado"
LOCKED = Qt.UserRole + 1
SMART_SPLITTER_TIER = 3          # campo «tier» da pesquisa MAM nos dados do jogo
TIERS = {"belt": rules.BELT_TIER, "pipe": rules.PIPE_TIER}


class _Delegate(QStyledItemDelegate):
    """Escreve o aviso à direita de cada escolha bloqueada da lista."""

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        if index.data(LOCKED):
            painter.save()
            painter.setPen(QColor(theme.PARTIAL))
            painter.drawText(option.rect.adjusted(0, 0, -8, 0),
                             Qt.AlignRight | Qt.AlignVCenter, tr(TEXT))
            painter.restore()

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setWidth(size.width() + option.fontMetrics.horizontalAdvance(tr(TEXT)) + 24)
        return size


def beside(tab, name: str, widget) -> QWidget:
    """O campo com o aviso à sua direita."""
    if not hasattr(tab, "notes"):
        tab.notes = {}
    note = tab.notes[name] = QLabel(tr(TEXT))
    note.setObjectName("warning")
    note.hide()
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(widget, 1)
    layout.addWidget(note)
    return row


def watch(tab) -> None:
    """Atualiza os avisos quando muda o tier ou a escolha."""
    def update(*_):
        tier = tab.widgets["tier"].value()
        for name, tiers in TIERS.items():
            combo = tab.widgets[name]
            for i in range(combo.count()):
                combo.setItemData(i, tiers[combo.itemData(i)] > tier, LOCKED)
            tab.notes[name].setVisible(tiers.get(combo.currentData(), 0) > tier)
        tab.notes["smart_splitter"].setVisible(tier < SMART_SPLITTER_TIER)

    tab.widgets["tier"].valueChanged.connect(update)
    for name in TIERS:
        combo = tab.widgets[name]
        combo.setItemDelegate(_Delegate(combo))
        combo.currentIndexChanged.connect(update)
    update()
    for name in TIERS:
        view = tab.widgets[name].view()
        view.setMinimumWidth(view.sizeHintForColumn(0))
