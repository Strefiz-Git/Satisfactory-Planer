"""Checklist de construção por andar, com progresso; as caixas ficam guardadas no projeto."""
import re

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QKeySequence, QPalette, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QProgressBar, QPushButton, QStyle, QStyledItemDelegate,
                               QStyleOptionViewItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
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


BULK = 10                      # acima disto, marcar vários de uma vez pode ser anulado


def _matches(query: str, words: str) -> bool:
    """Um número («23» ou «#23») procura a peça; o resto, texto."""
    number = query.lstrip("#")
    if number.isdigit():
        return re.search(rf"#{number}(?![0-9])", words) is not None
    return query in words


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
    show_in_plant = Signal(object)          # StepInfo do passo escolhido

    def __init__(self, data):
        super().__init__()
        self.data, self.checked, self.total = data, [], []
        self.open: dict = {}           # título -> aberto; sobrevive a recalcular
        self.nodes: dict = {}          # título -> item, pela ordem da árvore
        self.keys: dict = {}           # título -> ids dos passos que contém
        self.items: dict = {}          # id -> item, pela ordem da árvore
        self.info: dict = {}           # id -> StepInfo
        self.words: dict = {}          # id -> texto em que a pesquisa procura
        self.last = None               # (ids, marcados) da última alteração em bloco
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
        view.currentItemChanged.connect(lambda *_: self._enable_show())
        self.setFocusProxy(view)
        for key in (Qt.Key_Return, Qt.Key_Enter):
            QShortcut(QKeySequence(key), view, context=Qt.WidgetShortcut).activated.connect(self.locate)
        self.search = QLineEdit(clearButtonEnabled=True)
        self.search.setPlaceholderText(tr("Pesquisar máquina, material ou número"))
        self.search.setAccessibleName(tr("Pesquisar máquina, material ou número"))
        self.search.textChanged.connect(lambda _: self._filter())
        self.locate_button = QPushButton(tr("Ver na Planta"))
        self.locate_button.setToolTip(tr("Ver na Planta") + " (Enter)")
        self.locate_button.clicked.connect(self.locate)
        self.hide_done = QCheckBox(tr("Esconder concluídos"))
        self.hide_done.toggled.connect(lambda _: self._filter())
        self.materials_button = QPushButton(tr("Materiais"), checkable=True)
        self.materials_button.setToolTip(tr("Materiais de construção (aproximados)"))
        self.materials_button.setAccessibleName(tr("Materiais de construção (aproximados)"))
        self.materials = QTreeWidget()
        self.materials.setColumnCount(2)
        self.materials.setHeaderLabels([tr("Materiais de construção (aproximados)"), ""])
        self.materials.setRootIsDecorated(False)
        self.materials.setAccessibleName(tr("Materiais de construção (aproximados)"))
        self.materials.header().setStretchLastSection(False)
        self.materials.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.materials.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.materials.setVisible(False)
        self.materials_button.toggled.connect(self.materials.setVisible)
        self.notice = QLabel()
        self.undo_button = QPushButton(tr("Anular"))
        self.undo_button.clicked.connect(self.undo)
        self.undo_bar = QWidget()
        undo = QHBoxLayout(self.undo_bar)
        undo.setContentsMargins(0, 0, 0, 0)
        undo.addWidget(self.notice, 1)
        undo.addWidget(self.undo_button)
        self.undo_bar.setVisible(False)
        top = QHBoxLayout()
        top.addWidget(QLabel(tr("Progresso")))
        top.addWidget(self.bar, 1)
        top.addWidget(self.count)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(top)
        find, options = QHBoxLayout(), QHBoxLayout()
        find.addWidget(self.search, 1)
        find.addWidget(self.locate_button)
        options.addWidget(self.hide_done)
        options.addStretch()
        options.addWidget(self.materials_button)
        layout.addLayout(find)
        layout.addLayout(options)
        layout.addWidget(self.undo_bar)
        layout.addWidget(view, 3)
        layout.addWidget(self.materials, 1)
        self._progress()
        self._enable_show()

    def clear(self):
        """Outro projeto: também se esquece o que estava aberto."""
        self.open, self.total, self.checked = {}, [], []
        self.search.clear()
        self._forget_undo()
        self.materials.clear()
        self._empty()
        self._progress()
        self._enable_show()

    def _empty(self):
        self.nodes, self.keys = {}, {}
        self.items, self.info, self.words = {}, {}, {}
        self.tree.clear()

    def show_steps(self, checklist, checked: list):
        view = self.tree
        fresh = not self.total
        position = view.verticalScrollBar().value()
        view.blockSignals(True)
        self._empty()
        self.checked = checked
        self._forget_undo()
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
                        self.items[key], self.info[key] = item, info
                        title = info.title if group is not None else ""
                        self.words[key] = " ".join(
                            (str(text), info.label, title, info.words)).casefold()
                        if pending is None and key not in done:
                            pending = item
        for node, item in self.nodes.items():
            self._count(node, done)
            item.setExpanded(self.open.get(node, False))
        unknown = not any(node in self.open for node in self.nodes if _holds_steps(node))
        if pending is not None and (fresh or unknown):
            self._reveal(pending)
        view.blockSignals(False)
        self._fill_materials(checklist.materials, icon)
        self._progress()
        self._filter()
        self._enable_show()
        view.doItemsLayout()
        view.verticalScrollBar().setValue(position)

    def _fill_materials(self, materials, icon):
        self.materials.clear()
        self.materials.setIconSize(self.tree.iconSize())
        for item, amount in sorted(materials.items(), key=lambda p: self.data.item_name(p[0])):
            row = QTreeWidgetItem(self.materials, [self.data.item_name(item), str(amount)])
            row.setIcon(0, icon(item))
            row.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)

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
        item.setCheckState(0, Qt.Checked if complete else
                           Qt.PartiallyChecked if made else Qt.Unchecked)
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
        """Um passo, ou tudo o que está dentro de um grupo, categoria ou andar."""
        if column != 0:
            return
        key = item.data(0, KEY)
        keys = [key] if key else self.keys[item.data(0, NODE)]
        ticked = item.checkState(0) == Qt.Checked
        done = set(self.checked)
        changed = [k for k in keys if (k in done) != ticked]
        if not changed:
            return
        self._apply(changed, ticked)
        if len(changed) > BULK:
            self.last = (changed, ticked)
            text = (tr("{n} passos marcados", n=len(changed)) if ticked
                    else tr("{n} passos desmarcados", n=len(changed)))
            self.notice.setText(text)
            self.undo_bar.setVisible(True)
        if ticked and not self.search.text().strip():
            self._collapse_finished(item)
        self._filter()

    def _apply(self, keys: list, ticked: bool):
        """Marca ou desmarca de uma vez; a lista do projeto é alterada no próprio sítio."""
        if ticked:
            done = set(self.checked)
            self.checked.extend(k for k in keys if k not in done)
        else:
            gone = set(keys)
            self.checked[:] = [k for k in self.checked if k not in gone]
        done = set(self.checked)
        view = self.tree
        view.setUpdatesEnabled(False)          # um só redesenho, mesmo com milhares de passos
        view.blockSignals(True)
        above: dict = {}
        for key in keys:
            item = self.items[key]
            item.setCheckState(0, Qt.Checked if ticked else Qt.Unchecked)
            parent = item.parent()
            while parent is not None and parent.data(0, NODE) not in above:
                above[parent.data(0, NODE)] = parent
                parent = parent.parent()
        for node in above:
            self._count(node, done)
        view.blockSignals(False)
        view.setUpdatesEnabled(True)
        self._progress()

    def _collapse_finished(self, item):
        done = set(self.checked)
        if item.data(0, KEY) is None:
            self._close(item, done)
            return
        parent = item.parent()
        node = parent.data(0, NODE)
        if _holds_steps(node) and all(k in done for k in self.keys[node]):
            self._close(parent, done)

    def undo(self):
        if not self.last:
            return
        keys, ticked = self.last
        self._forget_undo()
        self._apply(keys, not ticked)
        self._filter()
        self.tree.setFocus()

    def _forget_undo(self):
        self.last = None
        self.undo_bar.setVisible(False)

    def _close(self, group, done):
        """O que ficou concluído recolhe-se e abre-se o grupo seguinte por fazer."""
        self.tree.setCurrentItem(group)
        group.setExpanded(False)
        order = list(self.nodes)
        for node in order[order.index(group.data(0, NODE)) + 1:]:
            if _holds_steps(node) and not all(key in done for key in self.keys[node]):
                self._reveal(self.nodes[node])
                self.nodes[node].setExpanded(True)
                break

    def _filter(self):
        """Pesquisa e «Esconder concluídos»; só muda o que se vê, nunca o que está marcado."""
        query = self.search.text().strip().casefold()
        hide = self.hide_done.isChecked()
        done = set(self.checked)
        view = self.tree
        view.blockSignals(True)         # abrir por causa da pesquisa não conta como escolha
        shown = set()
        for key, item in self.items.items():
            visible = not (hide and key in done) and (not query or _matches(query, self.words[key]))
            item.setHidden(not visible)
            if visible:
                parent = item.parent()
                while parent is not None and parent.data(0, NODE) not in shown:
                    shown.add(parent.data(0, NODE))
                    parent = parent.parent()
        for node, item in self.nodes.items():
            item.setHidden(node not in shown)
            item.setExpanded(bool(query) or self.open.get(node, False))
        view.blockSignals(False)
        self._enable_show()

    def _current_step(self):
        """O id do passo escolhido, se estiver à vista."""
        item = self.tree.currentItem()
        if item is None or item.isHidden():
            return None
        return item.data(0, KEY)

    def _enable_show(self):
        if hasattr(self, "locate_button"):
            self.locate_button.setEnabled(self._current_step() is not None)

    def locate(self):
        key = self._current_step()
        if key:
            self.show_in_plant.emit(self.info[key])
