"""Painéis de resumo: energia, recursos, máquinas, materiais e avisos."""
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QGridLayout, QVBoxLayout, QWidget

from .. import formatting
from ..i18n import tr
from . import theme
from .codex_link import link
from .icons import pixmap
from .widgets import append, card, clear, label, scroll

PER_ROW = {1.0: 8, 1.25: 6, 1.5: 4}     # máximo de cartões de números por linha
HIDDEN_AT_ZERO = ("Pipeline Junctions", "Power shards", "Somersloops")


class _Numbers(QWidget):
    """Cartões que passam para a linha seguinte quando não cabem, em vez de alargar o painel."""

    def __init__(self, boxes: list):
        super().__init__()
        self.boxes, self.columns = boxes, 0
        self.grid = QGridLayout(self)
        self._arrange(PER_ROW[theme.text_scale])

    def _widest(self) -> int:
        return max([theme.px(90), *(box.minimumSizeHint().width() for box in self.boxes)])

    def _arrange(self, columns: int):
        columns = min(columns, len(self.boxes))     # poucos cartões ocupam a largura toda
        if columns == self.columns:
            return
        for column in range(self.columns):
            self.grid.setColumnStretch(column, 0)
        self.columns = columns
        for index, box in enumerate(self.boxes):
            self.grid.addWidget(box, index // columns, index % columns)
        for column in range(columns):
            self.grid.setColumnStretch(column, 1)
        self.updateGeometry()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        margins, gap = self.grid.contentsMargins(), self.grid.horizontalSpacing()
        room = self.width() - margins.left() - margins.right()
        fit = (room + gap) // (self._widest() + gap)
        self._arrange(max(1, min(PER_ROW[theme.text_scale], fit)))

    def minimumSizeHint(self):
        margins = self.grid.contentsMargins()
        return QSize(self._widest() + margins.left() + margins.right(),
                     self.grid.minimumSize().height())


class SummaryView(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data = data
        area, self.body = scroll()
        layout = QVBoxLayout(self)
        layout.addWidget(area)
        self.empty()

    def empty(self):
        clear(self.body)
        append(self.body, label(tr("Adiciona um produto e carrega em Calcular."), "muted"))

    def _stats(self, values: list):
        """Cartões com um número cada: [(título, valor)]."""
        nothing = {tr(title) for title in HIDDEN_AT_ZERO}
        boxes = []
        for title, value in values:
            if value == "0" and title in nothing:
                continue
            box = card()
            inner = QVBoxLayout(box)
            inner.addWidget(label(title, "muted"))
            number = label(value, "heading")
            number.setWordWrap(False)                # «115.5 MW» fica numa linha
            inner.addWidget(number)
            boxes.append(box)
        append(self.body, _Numbers(boxes))

    def _panel(self, title: str, rows: list):
        """rows: [(classe para a imagem ou None, texto, valor)]."""
        producible = set(self.data.producible_items())
        box = card()
        grid = QGridLayout(box)
        grid.addWidget(label(title, "heading"), 0, 0, 1, 3)
        grid.setColumnStretch(1, 1)
        for row, (image, text, value) in enumerate(rows, 1):
            if image:
                picture = label("")
                picture.setPixmap(pixmap(self.data, image, 32))
                grid.addWidget(picture, row, 0)
            name = label(text)
            if image:                    # item ou edifício: menu e Shift+F10 para o Codex
                name.setFocusPolicy(Qt.StrongFocus)
                name.setAccessibleName(text)
                for widget in (picture, name):
                    link(widget, image, image in producible)
            grid.addWidget(name, row, 1)
            grid.addWidget(label(value), row, 2)
        append(self.body, box)

    def _items(self, values: dict) -> list:
        return [(i, self.data.item_name(i), formatting.rate(v, self.data.is_fluid(i)))
                for i, v in values.items()]

    def show_plan(self, plan, checklist):
        clear(self.body)
        data, net = self.data, plan.network
        self._stats([(tr("Energia"), f"{formatting.number(plan.power, 1)} MW"),
                     (tr("Máquinas"), str(net.count("machine"))),
                     (tr("Andares"), str(len(checklist.plant.floors))),
                     (tr("Splitters"), str(net.count("splitter"))),
                     (tr("Mergers"), str(net.count("merger"))),
                     (tr("Pipeline Junctions"), str(net.count("pipe_junction"))),
                     (tr("Power shards"), str(checklist.shards)),
                     (tr("Somersloops"), str(checklist.sloops))])
        warnings = plan.warnings + checklist.plant.warnings
        if warnings:
            self._panel(tr("Avisos"), [(None, w, "") for w in warnings])
        self._panel(tr("Produção"), self._items(plan.production.targets))
        self._panel(tr("Recursos"), self._items(plan.production.raw))
        if plan.production.surplus:
            self._panel(tr("Excedentes"), self._items(plan.production.surplus))
        self._panel(tr("Máquinas"), [(g.building, f"{g.count} x {data.building_name(g.building)} "
                                  f"({data.recipes[g.recipe].name})",
                                  " / ".join(sorted({formatting.percent(c) for c in g.clocks})))
                                 for g in plan.groups])
        self._panel(tr("Materiais de construção (aproximados)"),
                    [(i, data.item_name(i), str(a)) for i, a in checklist.materials.items()])
