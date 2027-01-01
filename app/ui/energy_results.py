"""Separadores do modo Energia: resumo, grafo (esquema), planta e checklist."""
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QPushButton, QTabWidget, QVBoxLayout,
                               QWidget)

from ..i18n import tr
from .checklist_view import ChecklistView
from .graph_view import GraphView
from .plant_view import PlantView


class EnergyResults(QTabWidget):
    def __init__(self, data, summary):
        super().__init__()
        self.plan = self.plant_data = None
        self.graph, self.plant, self.steps = GraphView(data), PlantView(data), ChecklistView(data)
        self.direction, self.view, self.floors = QComboBox(), QComboBox(), QComboBox()
        self.direction.addItems([tr("Para a direita"), tr("Para baixo")])
        self.view.addItems([tr("Realista"), tr("Simples")])
        self.view.setCurrentIndex(1)          # o esquema geral é a primeira leitura
        self.graph.simple = True
        self.direction.setAccessibleName(tr("Direção do grafo"))
        self.view.setAccessibleName(tr("Tipo de vista"))
        self.floors.setAccessibleName(tr("Andar da planta"))
        self.floors.setObjectName("floorPicker")
        self.direction.currentIndexChanged.connect(self._direction)
        self.view.currentIndexChanged.connect(self._view_mode)
        self.floors.currentIndexChanged.connect(self._floor)
        self.addTab(summary, tr("Resumo"))
        self.addTab(self._with_bar(self.graph, [self.direction, self.view]), tr("Grafo"))
        self.addTab(self._with_bar(self.plant, [self.floors, self.plant.filter]), tr("Planta"))
        self.addTab(self.steps, tr("Checklist"))
        self.steps.show_in_plant.connect(self._locate)

    def _locate(self, info):
        if self.plan:
            self.setCurrentIndex(2)
            self.floors.blockSignals(True)
            self.floors.setCurrentIndex(info.floor)
            self.floors.blockSignals(False)
            self.plant.locate(info)

    def _with_bar(self, view, controls):
        page, bar = QWidget(), QHBoxLayout()
        fit = QPushButton(tr("Ajustar à janela"))
        fit.clicked.connect(view.fit)
        for control in (*controls, fit):
            bar.addWidget(control)
        bar.addStretch()
        layout = QVBoxLayout(page)
        layout.addLayout(bar)
        layout.addWidget(view)
        return page

    def show_plan(self, plan, checklist, prepared, checked: list, large: bool):
        self.plan, self.plant_data = plan, checklist.plant
        self.graph.progressive = self.plant.progressive = large
        self.graph.show_plan(plan, prepared)
        self.floors.blockSignals(True)
        self.floors.clear()
        self.floors.addItems([tr("Andar {n}", n=i + 1) for i in range(len(checklist.plant.floors))])
        self.floors.blockSignals(False)
        self.plant.show_plant(plan, checklist.plant, 0)
        self.steps.show_steps(checklist, checked)

    def empty(self):
        self.plan = self.plant_data = None
        self.graph.empty()
        self.plant.empty()
        self.steps.clear()
        self.floors.blockSignals(True)
        self.floors.clear()
        self.floors.blockSignals(False)

    def redraw(self):
        """Depois de mudar o tema."""
        if self.plan:
            self.graph.show_plan(self.plan)
            self._floor(self.floors.currentIndex())

    def _direction(self, index):
        self.graph.downwards = bool(index)
        if self.plan:
            self.graph.show_plan(self.plan)

    def _view_mode(self, index):
        self.graph.simple = bool(index)
        if self.plan:
            self.graph.show_plan(self.plan)

    def _floor(self, index):
        if self.plan and index >= 0:
            self.plant.show_plant(self.plan, self.plant_data, index)
