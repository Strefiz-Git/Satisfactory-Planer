"""Separador Inputs: nodes de recursos, um a um."""
from PySide6.QtWidgets import QGridLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from .. import rules
from ..i18n import tr
from ..settings import Node
from ..validation import clock_problem
from .icons import pixmap
from .option_help import miners, purities, with_info
from .widgets import append, card, checked, clear, combo, label, scroll


class InputsTab(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data, self.nodes = data, []
        area, self.cards = scroll()
        add = QPushButton(tr("Adicionar node"))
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

    def set_nodes(self, nodes):
        self.nodes = nodes
        self.refresh()

    def refresh(self):
        clear(self.cards)
        resources = [(self.data.item_name(r), r) for r in self.data.resources()]
        for index, node in enumerate(self.nodes):
            box = card()
            grid = QGridLayout(box)
            image = label("")
            image.setPixmap(pixmap(self.data, node.resource, 40))
            grid.addWidget(image, 0, 0, 2, 1)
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
            for field, title in ((resource, tr("Recurso")), (purity, tr("Pureza")),
                                 (miner, tr("Miner")), (clock, tr("Clock"))):
                field.setAccessibleName(title)
            remove = QPushButton(tr("Remover"))
            remove.clicked.connect(lambda _=False, i=index: self._remove(i))
            miner.setVisible(node.resource not in rules.FLUID_EXTRACTORS)
            grid.addWidget(resource, 0, 1, 1, 2)
            grid.addWidget(remove, 0, 3)
            grid.addWidget(purity, 1, 1)
            grid.addWidget(miner, 1, 2)
            grid.addWidget(clock, 1, 3)
            append(self.cards, box)
