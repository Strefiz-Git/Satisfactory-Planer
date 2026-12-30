"""Janela principal: separadores de configuração à esquerda, resultados à direita."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLineEdit, QMainWindow, QPushButton,
                               QSplitter, QTabWidget, QVBoxLayout, QWidget)

from .. import checklist, defaults, planner
from ..data_loader import GameData
from ..settings import Project
from .checklist_view import ChecklistView
from .file_actions import FileActions
from .graph_view import GraphView
from .inputs_tab import InputsTab
from .options_tab import OptionsTab
from .outputs_tab import OutputsTab
from .plant_view import PlantView
from .summary_view import SummaryView
from .widgets import label
from .worker import Worker


class MainWindow(FileActions, QMainWindow):
    def __init__(self, data: GameData):
        super().__init__()
        self.data, self.project = data, Project(options=defaults.load())
        self.from_file = False          # projeto aberto ou guardado em disco
        self.plan = self.checklist = self.worker = None
        self.setWindowTitle("Planeador de fábricas de Satisfactory")
        self.resize(1400, 860)
        self._toolbar()
        split = QSplitter(Qt.Horizontal)
        split.addWidget(self._config_panel())
        split.addWidget(self._results_panel())
        split.setSizes([430, 970])
        self.setCentralWidget(split)

    def _toolbar(self):
        bar = self.addToolBar("Projeto")
        bar.setMovable(False)
        for title, slot in (("Novo", self.new_project), ("Abrir", self.open_project),
                            ("Guardar", self.save_project), ("Exportar PNG", self.export_png),
                            ("Exportar texto", self.export_text),
                            ("Predefinições", self.edit_defaults)):
            action = QAction(title, self)
            action.triggered.connect(slot)
            bar.addAction(action)
        self.name = QLineEdit(self.project.name)
        self.name.setMaximumWidth(280)
        bar.addWidget(label("  Nome "))
        bar.addWidget(self.name)

    def _config_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        tabs = QTabWidget()
        self.outputs, self.inputs = OutputsTab(self.data), InputsTab(self.data)
        self.options = OptionsTab(self.data)
        self.options.set_options(self.project.options)
        for widget, title in ((self.outputs, "Outputs"), (self.inputs, "Inputs"),
                              (self.options, "Options")):
            tabs.addTab(widget, title)
        self.options.import_button.clicked.connect(self.import_data)
        self.button = QPushButton("Calcular")
        self.button.setObjectName("primary")
        self.button.clicked.connect(self.calculate)
        layout.addWidget(tabs)
        layout.addWidget(self.button)
        return panel

    def _results_panel(self):
        self.summary, self.graph = SummaryView(self.data), GraphView(self.data)
        self.plant, self.steps = PlantView(self.data), ChecklistView()
        direction = QComboBox()
        direction.addItems(["Para a direita", "Para baixo"])
        direction.currentIndexChanged.connect(self._direction)
        self.view = QComboBox()
        self.view.addItems(["Realista", "Simples"])
        self.view.currentIndexChanged.connect(self._view_mode)
        self.floors = QComboBox()
        self.floors.currentIndexChanged.connect(self._floor)
        self.results = QTabWidget()
        self.results.addTab(self.summary, "Resumo")
        self.results.addTab(self._with_bar(self.graph, [direction, self.view]), "Grafo")
        self.results.addTab(self._with_bar(self.plant, [self.floors]), "Planta")
        self.results.addTab(self.steps, "Checklist")
        return self.results

    def _with_bar(self, view, controls):
        page, bar = QWidget(), QHBoxLayout()
        fit = QPushButton("Ajustar à janela")
        fit.clicked.connect(view.fit)
        for control in controls:
            bar.addWidget(control)
        bar.addWidget(fit)
        bar.addStretch()
        layout = QVBoxLayout(page)
        layout.addLayout(bar)
        layout.addWidget(view)
        return page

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
            self.plant.show_plant(self.plan, self.checklist.plant, index)

    def current_project(self) -> Project:
        self.project.name = self.name.text().strip() or "Sem nome"
        self.project.targets = self.outputs.targets
        self.project.inverse = self.outputs.inverse.isChecked()
        self.project.nodes = self.inputs.nodes
        self.project.options = self.options.options()
        return self.project

    def calculate(self):
        project = Project.from_dict(self.current_project().to_dict())  # cópia para a thread
        self.button.setEnabled(False)
        self.statusBar().showMessage("A calcular")

        def task():
            plan = planner.plan(self.data, project)
            return plan, checklist.build(self.data, plan, project.options)

        self._run(task, self._show)

    def _run(self, task, on_done):
        self.worker = Worker(task, self)
        self.worker.done.connect(on_done)
        self.worker.failed.connect(self._failed)
        self.worker.start()

    def _failed(self, message):
        self.button.setEnabled(True)
        self.statusBar().showMessage(message)
        self.warn(message)

    def _show(self, result):
        self.plan, self.checklist = result
        self.button.setEnabled(True)
        self.summary.show_plan(self.plan, self.checklist)
        self.graph.show_plan(self.plan)
        self.floors.blockSignals(True)
        self.floors.clear()
        self.floors.addItems([f"Andar {i + 1}" for i in range(len(self.checklist.plant.floors))])
        self.floors.blockSignals(False)
        self.plant.show_plant(self.plan, self.checklist.plant, 0)
        self.steps.show_steps(self.checklist, self.project.checked)
        self.statusBar().showMessage("Plano calculado", 4000)
