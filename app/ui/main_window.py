"""Janela principal: separadores de configuração à esquerda, resultados à direita."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLineEdit, QMainWindow, QPushButton,
                               QSplitter, QStackedWidget, QTabWidget,
                               QVBoxLayout, QWidget)

from .. import appearance, checklist, defaults, planner, validation
from ..data_loader import GameData
from ..i18n import tr
from ..settings import Project, Target
from .access import PROJECT_KEYS, AccessActions
from .checklist_view import ChecklistView
from .codex_view import CodexWindow
from .data_actions import DataActions
from .energy_panel import EnergyPanel
from .file_actions import FileActions
from .graph_view import GraphView, prepare
from .inputs_tab import InputsTab
from .options_tab import OptionsTab
from .outputs_tab import OutputsTab
from .plant_view import PlantView
from .stale import StaleActions
from .render_actions import PROGRESSIVE_FROM, RenderActions
from .summary_view import SummaryView
from .theme_actions import ThemeActions
from .unsaved import Unsaved
from .widgets import label


class MainWindow(StaleActions, AccessActions, RenderActions, FileActions, DataActions, ThemeActions, Unsaved, QMainWindow):
    def __init__(self, data: GameData):
        super().__init__()
        self.data, self.project = data, Project(name=tr("Sem nome"), options=defaults.load())
        self.from_file = False          # projeto aberto ou guardado em disco
        self.saved_path = self.saved_state = None
        self.plan = self.checklist = self.worker = None
        self.codex = None               # janela criada na primeira vez que se abre
        self.setWindowTitle(tr("Planeador de fábricas de Satisfactory"))
        screen = self.screen().availableGeometry()    # já conta com a escala do sistema
        self.resize(min(1400, screen.width()), min(860, screen.height() - 40))
        self._toolbar()
        split = self.splitter = QSplitter(Qt.Horizontal)
        split.addWidget(self._config_panel())
        split.addWidget(self._results_panel())
        self.pages = QStackedWidget()
        self.pages.addWidget(split)
        self.energy = EnergyPanel(data)
        self.pages.addWidget(self.energy)
        self.setCentralWidget(self.pages)
        self._setup_render()
        self._setup_stale()
        self._setup_access()
        self.mark_saved()
        self._apply_mode()

    def _toolbar(self):
        bar = self.project_bar = self.addToolBar(tr("Projeto"))
        bar.setMovable(False)
        self.project_actions = []
        for title, slot in (("Novo", self.new_project), ("Abrir", self.open_project),
                            ("Guardar", self.save_project), ("Exportar PNG", self.export_png),
                            ("Exportar texto", self.export_text),
                            ("Predefinições", self.edit_defaults)):
            action = QAction(tr(title), self)
            action.triggered.connect(slot)
            if title in PROJECT_KEYS:
                action.setShortcut(QKeySequence(PROJECT_KEYS[title]))
                action.setToolTip(f"{tr(title)} ({PROJECT_KEYS[title]})")
            bar.addAction(action)
            self.project_actions.append(action)
        self.name = QLineEdit(self.project.name)
        self.name.setAccessibleName(tr("Nome do projeto"))
        bar.addWidget(label(tr("  Nome ")))
        bar.addWidget(self.name)
        bar = self.view_bar = self.addToolBar(tr("Vista"))
        bar.setMovable(False)
        bar.addWidget(label(tr("  Tema ")))
        bar.addWidget(self._theme_box())
        self.theme_box.setAccessibleName(tr("Tema"))
        bar.addWidget(self._theme_button())
        bar.addWidget(label(tr("  Língua ")))
        language = self._language_box()
        language.setAccessibleName(tr("Língua"))
        bar.addWidget(language)
        bar.addWidget(label(tr("  Modo ")))
        self.mode = QComboBox()
        for code, title in zip(appearance.MODES, (tr("Produtos"), tr("Energia"))):
            self.mode.addItem(title, code)
        self.mode.setCurrentIndex(self.mode.findData(appearance.load_mode()))
        self.mode.currentIndexChanged.connect(self._change_mode)
        self.mode.setAccessibleName(tr("Modo"))
        bar.addWidget(self.mode)
        bar.addWidget(label(tr("  Texto ")))
        bar.addWidget(self._scale_box())
        bar.addAction(self._help_action())

    def _change_mode(self, _):
        self._apply_mode()
        try:
            appearance.save_mode(self.mode.currentData())
        except OSError as error:
            self.warn(tr("O modo não ficou guardado: {error}", error=error))

    def _apply_mode(self):
        """Só uma página fica ativa; as ações de projeto são do modo Produtos."""
        products = self.mode.currentData() == "products"
        self.pages.setCurrentIndex(0 if products else 1)
        for item in [*self.project_actions, self.name]:
            item.setEnabled(products)

    def _config_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        tabs = self.config_tabs = QTabWidget()
        self.outputs, self.inputs = OutputsTab(self.data), InputsTab(self.data)
        self.options = OptionsTab(self.data)
        self.options.set_options(self.project.options)
        for widget, title in ((self.outputs, "Outputs"), (self.inputs, "Inputs"),
                              (self.options, "Options")):
            tabs.addTab(widget, tr(title))
        self.options.import_button.clicked.connect(self.import_data)
        self.button = QPushButton(tr("Calcular"))
        self.button.setObjectName("primary")
        self.button.clicked.connect(self.calculate)
        layout.addWidget(tabs)
        layout.addWidget(self.button)
        return panel

    def _results_panel(self):
        self.summary, self.graph = SummaryView(self.data), GraphView(self.data)
        self.plant, self.steps = PlantView(self.data), ChecklistView(self.data)
        direction = self.direction = QComboBox()
        direction.addItems([tr("Para a direita"), tr("Para baixo")])
        direction.setAccessibleName(tr("Direção do grafo"))
        direction.currentIndexChanged.connect(self._direction)
        self.view = QComboBox()
        self.view.addItems([tr("Realista"), tr("Simples")])
        self.view.currentIndexChanged.connect(self._view_mode)
        self.floors = QComboBox()
        self.floors.setObjectName("floorPicker")
        self.view.setAccessibleName(tr("Tipo de vista"))
        self.floors.setAccessibleName(tr("Andar da planta"))
        self.floors.currentIndexChanged.connect(self._floor)
        self.results = QTabWidget()
        self.results.addTab(self.summary, tr("Resumo"))
        self.results.addTab(self._with_bar(self.graph, [direction, self.view]), tr("Grafo"))
        self.results.addTab(self._with_bar(self.plant, [self.floors, self.plant.filter]), tr("Planta"))
        self.results.addTab(self.steps, tr("Checklist"))
        self.steps.show_in_plant.connect(self._locate)
        return self.results

    def _with_bar(self, view, controls):
        page, bar = QWidget(), QHBoxLayout()
        fit = QPushButton(tr("Ajustar à janela"))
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
        self.redraw_graph()

    def _view_mode(self, index):
        self.graph.simple = bool(index)
        self.redraw_graph()

    def _locate(self, info):
        if self.plan and not self.computing:
            self.results.setCurrentIndex(2)
            self.floors.blockSignals(True)
            self.floors.setCurrentIndex(info.floor)
            self.floors.blockSignals(False)
            self.plant.locate(info)

    def _floor(self, index):
        if self.plan and index >= 0:
            self.plant.show_plant(self.plan, self.checklist.plant, index)

    def closeEvent(self, event):
        if not self.confirm_discard():
            return event.ignore()
        if self.codex:
            self.codex.close()
        self.energy.shutdown()
        super().closeEvent(event)

    def open_codex(self, key: str = None, origin=None):
        """Janela não modal, criada só no primeiro pedido."""
        if self.codex is None:
            self.codex = CodexWindow(self.data, self.options.options, self)
            self.codex.add_requested.connect(self.add_to_outputs)
            for signal in (self.options.widgets["tier"].valueChanged,
                           self.options.widgets["mam"].toggled,
                           self.options.alternates.itemChanged):
                signal.connect(self.codex.options_changed)
        self.codex.open(key, origin)

    def add_to_outputs(self, item: str):
        """Junta o produto (uma só vez) e deixa o foco na quantidade."""
        if item not in self.data.producible_items() or not self.outputs.isEnabled():
            return
        self.mode.setCurrentIndex(self.mode.findData("products"))   # nada se apaga
        self.config_tabs.setCurrentWidget(self.outputs)
        found = next((i for i, t in enumerate(self.outputs.targets) if t.item == item), None)
        if found is None:
            self.outputs.targets.append(Target(item))
            self.outputs.refresh()
            found = len(self.outputs.targets) - 1
        if self.codex:
            self.codex.origin = None     # fechar o Codex já não rouba o foco
        self.activateWindow()
        self.outputs.rates[found].setFocus(Qt.TabFocusReason)

    def current_project(self) -> Project:
        self.project.name = self.name.text().strip() or tr("Sem nome")
        self.project.targets = self.outputs.targets
        self.project.inverse = self.outputs.inverse.isChecked()
        self.project.nodes = self.inputs.nodes
        self.project.options = self.options.options()
        return self.project

    def calculate(self):
        project = Project.from_dict(self.current_project().to_dict())  # cópia para a thread
        problems = validation.problems(self.data, project)
        if problems:                     # o plano anterior fica à vista
            self.statusBar().showMessage(tr("Corrige os valores assinalados a vermelho."), 8000)
            return self.warn(tr("Não dá para calcular:\n\n") + "\n".join(problems))
        self.requested = self.request()
        self.graph.cancel_build()
        self.plant.cancel_build()
        self._busy(True, tr("A calcular..."))
        data, downwards, simple = self.data, self.graph.downwards, self.graph.simple

        def task():
            plan = planner.plan(data, project)
            return (plan, checklist.build(data, plan, project.options),
                    prepare(data, plan, downwards, simple))

        self._run(task, self._show)

    def _show(self, result):
        self.plan, self.checklist, *prepared = result
        self.planned = self.requested
        self.stale.setVisible(False)
        self._busy(False)
        self.activity = tr("A calcular...")      # até o desenho acabar
        large = len(self.plan.network.edges) > PROGRESSIVE_FROM
        self.graph.progressive = self.plant.progressive = large
        self.summary.show_plan(self.plan, self.checklist)
        self.graph.show_plan(self.plan, *prepared)
        self.floors.blockSignals(True)
        self.floors.clear()
        self.floors.addItems([tr("Andar {n}", n=i + 1) for i in range(len(self.checklist.plant.floors))])
        self.floors.blockSignals(False)
        self.plant.show_plant(self.plan, self.checklist.plant, 0)
        clean = not self.dirty()
        self.checklist.migrate(self.project.checked)
        if clean:                        # só mudou o formato dos ids
            self.mark_saved()
        self.steps.show_steps(self.checklist, self.project.checked)
        self._drawn()
