"""Separador Inputs: nodes de recursos, um a um."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from .. import rules
from ..i18n import tr
from ..settings import Node
from ..validation import clock_problem
from .codex_link import link, open_in_codex
from .icons import pixmap
from .option_help import miners, purities, with_info
from .widgets import append, card, checked, clear, combo, label, scroll


class InputsTab(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data, self.nodes = data, []
        self.slots = {}          # (índice do node, campo) -> widget
        area, self.cards = scroll()
        add = self.add_button = QPushButton(tr("Adicionar node"))
        add.setAutoDefault(True)
        add.clicked.connect(self._add)
        layout = QVBoxLayout(self)
        layout.addWidget(label(tr("Sem nodes, o plano usa entradas genéricas de recursos."), "muted"))
        fields = QGridLayout()                  # um «i» por campo, não um em cada node
        for index, (name, title, compare) in enumerate((
                ("input_resource", tr("Recurso"), None),
                ("input_purity", tr("Pureza"), purities),
                ("input_miner", tr("Miner"), lambda: miners(self.data)),
                ("input_clock", tr("Clock"), None))):
            fields.addWidget(with_info(name, title, compare=compare), index // 2, index % 2)
        layout.addLayout(fields)
        layout.addWidget(area)
        layout.addWidget(add)

    def _add(self):
        last = self.nodes[-1] if self.nodes else Node("Desc_OreIron_C")
        self.nodes.append(Node(**vars(last)))
        self.refresh()

    def _remove(self, index):
        del self.nodes[index]
        self.refresh()
        left = len(self.nodes)
        found = self.slots[(min(index, left - 1), "remove")] if left else self.add_button
        found.setFocus(Qt.TabFocusReason)

    def set_nodes(self, nodes):
        self.nodes = nodes
        self.refresh()

    def refresh(self):
        focused = self.window().focusWidget()    # refazer os cartões não pode perder o foco
        slot = next((key for key, widget in self.slots.items() if widget is focused), None)
        clear(self.cards)
        self.slots = {}
        resources = [(self.data.item_name(r), r) for r in self.data.resources()]
        for index, node in enumerate(self.nodes):
            box = card()
            grid = QGridLayout(box)
            image = label("")
            image.setPixmap(pixmap(self.data, node.resource, 40))
            codex = QPushButton("Codex")
            codex.setAccessibleName(f"{tr('Abrir no Codex')}: {self.data.item_name(node.resource)}")
            codex.setToolTip(tr("Abrir no Codex"))
            codex.setAutoDefault(True)
            codex.clicked.connect(
                lambda _=False, b=codex, r=node.resource: open_in_codex(b, r))
            link(image, node.resource)
            link(codex, node.resource)
            grid.addWidget(image, 0, 0, Qt.AlignHCenter)
            grid.addWidget(codex, 1, 0)
            resource = combo(resources, node.resource)
            purity = combo([(tr(v), k) for k, v in rules.PURITY_LABEL.items()], node.purity)
            miner = combo([(tr("Miner Mk{m}", m=m), m) for m in (1, 2, 3)], node.miner)
            clock = checked(QLineEdit(node.clock), clock_problem,
                            tr("Clock do extrator, de 1 a 250 %"))
            for box_widget, field in ((resource, "resource"), (purity, "purity"), (miner, "miner")):
                box_widget.currentIndexChanged.connect(
                    lambda _, w=box_widget, n=node, f=field: setattr(n, f, w.currentData()))
            resource.currentIndexChanged.connect(lambda _: self.refresh())
            clock.textChanged.connect(lambda text, n=node: setattr(n, "clock", text))
            for key, field, title in (("resource", resource, tr("Recurso")),
                                      ("purity", purity, tr("Pureza")),
                                      ("miner", miner, tr("Miner")), ("clock", clock, tr("Clock"))):
                field.setAccessibleName(tr("{field} do node {n}", field=title, n=index + 1))
                self.slots[(index, key)] = field
            remove = QPushButton(tr("Remover"))
            remove.clicked.connect(lambda _=False, i=index: self._remove(i))
            remove.setAccessibleName(tr("Remover o node {n}", n=index + 1))
            remove.setAutoDefault(True)
            self.slots[(index, "remove")] = remove
            miner.setVisible(node.resource not in rules.FLUID_EXTRACTORS)
            grid.addWidget(resource, 0, 1, 1, 2)
            grid.addWidget(remove, 0, 3)
            grid.addWidget(purity, 1, 1)
            grid.addWidget(miner, 1, 2)
            grid.addWidget(clock, 1, 3)
            append(self.cards, box)
        if slot in self.slots:
            self.slots[slot].setFocus(Qt.TabFocusReason)
