"""Checklist de construção por andar, com progresso; as caixas ficam guardadas no projeto."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPalette
from PySide6.QtWidgets import (QAbstractItemView, QHBoxLayout, QHeaderView, QLabel, QProgressBar,
                               QStyle, QStyledItemDelegate, QStyleOptionViewItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
                               QWidget)

from .. import checklist as lists
from ..i18n import tr
from . import theme
from .icons import pixmap

KEY = Qt.UserRole              # id do passo (None nos títulos)
NODE = Qt.UserRole + 1         # identidade do título, para lembrar o que estava aberto
DIM = Qt.UserRole + 2          # esbatido: concluído
DETAIL = Qt.UserRole + 3       # texto secundário do passo, à direita do nome
FLAT = ("Foundations", "Splitters e mergers", "Pipeline Junctions")   # sem grupos


def _holds_steps(node) -> bool:
    """NODE é (andar,), (andar, categoria) ou (andar, categoria, grupo)."""
    return len(node) == 3 or (len(node) == 2 and node[1] in FLAT)


class _Delegate(QStyledItemDelegate):
    """A cor é lida ao pintar, por isso acompanha o tema sem refazer a árvore."""

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if index.data(DIM) and not option.state & QStyle.State_Selected:
            option.palette.setColor(QPalette.Text, QColor(theme.MUTED))

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        detail = index.data(DETAIL)
        if not detail:
            return
        # só usa o que o nome deixar livre: em janelas estreitas é este que se abrevia
        found = QStyleOptionViewItem(option)
        self.initStyleOption(found, index)
        style = found.widget.style()
        area = style.subElementRect(QStyle.SE_ItemViewItemText, found, found.widget)
        metrics = found.fontMetrics
        area.setLeft(area.left() + metrics.horizontalAdvance(found.text) + theme.px(16))
        area.setRight(area.right() - 4)
        if area.width() < theme.px(24):
            return
        selected = found.state & QStyle.State_Selected
        painter.save()
        painter.setFont(found.font)
        painter.setPen(QColor(theme.ACCENT_TEXT if selected else theme.MUTED))
        painter.drawText(area, Qt.AlignRight | Qt.AlignVCenter,
                         metrics.elidedText(detail, Qt.ElideRight, area.width()))
        painter.restore()


class ChecklistView(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data, self.checked, self.total = data, [], []
        self.open: dict = {}           # título -> aberto; sobrevive a recalcular
        self.nodes: dict = {}          # título -> item, pela ordem da árvore
        self.keys: dict = {}           # título -> ids dos passos que contém
        self.bar = QProgressBar(textVisible=False)
        self.bar.setObjectName("checklistProgress")
        self.bar.setAccessibleName(tr("Progresso"))
        self.count = QLabel()
        view = self.tree = QTreeWidget()
        view.setColumnCount(2)
        view.setHeaderHidden(True)
        view.setAccessibleName(tr("Checklist"))
        view.setAllColumnsShowFocus(True)
        view.setSelectionBehavior(QAbstractItemView.SelectRows)
        view.setUniformRowHeights(True)
        view.setTextElideMode(Qt.ElideMiddle)    # num belt, origem e destino contam
        view.setItemDelegate(_Delegate(view))
        header = view.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        view.itemChanged.connect(self._toggle)
        view.itemExpanded.connect(lambda item: self._remember(item, True))
        view.itemCollapsed.connect(lambda item: self._remember(item, False))
        self.setFocusProxy(view)
        top = QHBoxLayout()
        top.addWidget(QLabel(tr("Progresso")))
        top.addWidget(self.bar, 1)
        top.addWidget(self.count)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(top)
        layout.addWidget(view)
        self._progress()

    def clear(self):
        """Outro projeto: também se esquece o que estava aberto."""
        self.open, self.total, self.checked = {}, [], []
        self._empty()
        self._progress()

    def _empty(self):
        self.nodes, self.keys = {}, {}
        self.tree.clear()

    def show_steps(self, checklist, checked: list):
        view = self.tree
        fresh = not self.total
        position = view.verticalScrollBar().value()
        view.blockSignals(True)
        self._empty()
        self.checked = checked
        done = set(checked)
        self.total = [key for key, _, _ in checklist.steps]
        side = theme.px(20)
        view.setIconSize(QSize(side, side))
        icons: dict = {}
        pending = None                  # o primeiro passo por fazer

        def icon(class_name):
            if class_name not in icons:
                icons[class_name] = QIcon(pixmap(self.data, class_name, 48))
            return icons[class_name]

        def heading(parent, node, text, steps):
            item = QTreeWidgetItem(parent, [text])
            item.setData(0, NODE, node)
            item.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
            self.nodes[node] = item
            self.keys[node] = [key for key, _ in steps]
            return item

        for floor, sections in lists.tree(checklist):
            everything = [s for _, groups in sections for _, steps in groups for s in steps]
            top = heading(view, (floor,), tr("Andar {n}", n=floor + 1), everything)
            for section, groups in sections:
                inside = [s for _, steps in groups for s in steps]
                category = heading(top, (floor, section), tr(section), inside)
                for group, steps in groups:
                    parent = category
                    if group is not None:
                        info = checklist.info[steps[0][0]]
                        parent = heading(category, (floor, section, group),
                                         lists.group_title(checklist, section, steps), steps)
                        parent.setIcon(0, icon(info.icon))
                        parent.setToolTip(0, parent.text(0))
                    for key, text in steps:
                        info = checklist.info[key]
                        item = QTreeWidgetItem(parent, [info.label])
                        item.setData(0, KEY, key)
                        item.setData(0, DETAIL, info.detail)
                        item.setData(0, Qt.AccessibleTextRole, str(text))
                        item.setToolTip(0, text)
                        if group is None:
                            item.setIcon(0, icon(info.icon))
                        item.setCheckState(0, Qt.Checked if key in done else Qt.Unchecked)
                        if pending is None and key not in done:
                            pending = item
        for node, item in self.nodes.items():
            self._count(node, done)
            item.setExpanded(self.open.get(node, False))
        unknown = not any(node in self.open for node in self.nodes if _holds_steps(node))
        if pending is not None and (fresh or unknown):
            self._reveal(pending)
        view.blockSignals(False)
        self._progress()
        view.doItemsLayout()
        view.verticalScrollBar().setValue(position)

    def _reveal(self, item):
        """Abre o caminho até este item."""
        while (item := item.parent()) is not None:
            item.setExpanded(True)
            self.open[item.data(0, NODE)] = True

    def _remember(self, item, opened: bool):
        node = item.data(0, NODE)
        if node is not None:
            self.open[node] = opened

    def _count(self, node, done):
        keys, item = self.keys[node], self.nodes[node]
        made = sum(key in done for key in keys)
        complete = made == len(keys)
        item.setText(1, f"{made} / {len(keys)}")
        for column in (0, 1):
            item.setData(column, DIM, complete)
        if _holds_steps(node):
            for row in range(item.childCount()):      # os passos esbatem com o grupo
                item.child(row).setData(0, DIM, complete)

    def _progress(self):
        done = set(self.checked)
        total = len(self.total)
        made = sum(key in done for key in self.total)
        self.bar.setRange(0, max(1, total))
        self.bar.setValue(made)
        self.count.setText(f"{made} / {total} ({made * 100 // max(1, total)}%)")

    def _toggle(self, item, column):
        key = item.data(0, KEY)
        if key is None or column != 0:
            return
        ticked = item.checkState(0) == Qt.Checked
        if ticked == (key in self.checked):
            return
        if ticked:
            self.checked.append(key)
        else:
            self.checked.remove(key)
        done = set(self.checked)
        finished = None
        self.tree.blockSignals(True)
        parent = item.parent()
        while parent is not None:
            node = parent.data(0, NODE)
            self._count(node, done)
            if ticked and _holds_steps(node) and all(k in done for k in self.keys[node]):
                finished = parent
            parent = parent.parent()
        self.tree.blockSignals(False)
        self._progress()
        if finished is not None:
            self._close(finished, done)

    def _close(self, group, done):
        """Um grupo (ou categoria sem grupos) acabado recolhe-se e abre-se o seguinte."""
        self.tree.setCurrentItem(group)
        group.setExpanded(False)
        order = list(self.nodes)
        for node in order[order.index(group.data(0, NODE)) + 1:]:
            if _holds_steps(node) and not all(key in done for key in self.keys[node]):
                self._reveal(self.nodes[node])
                self.nodes[node].setExpanded(True)
                break
