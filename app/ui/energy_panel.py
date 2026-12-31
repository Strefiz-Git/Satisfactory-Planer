"""Painel do modo Energia: escolhas à esquerda; resumo, grafo, planta e checklist à direita."""
from PySide6.QtCore import QLocale, Qt
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel,
                               QPushButton, QScrollArea, QSpinBox, QVBoxLayout,
                               QWidget)

from .. import checklist, defaults, energy, energy_plan, progress, rules
from ..i18n import tr
from .energy_results import EnergyResults
from .energy_summary import EnergySummary
from .graph_view import prepare
from .option_help import belts, fuels, generators, geysers, pipes, with_info
from .render_actions import PROGRESSIVE_FROM
from .worker import Worker


class ClockSpin(QDoubleSpinBox):
    """Aceita 4 casas, mas não mostra zeros a mais (100%, não 100.0000%)."""

    def textFromValue(self, value):
        return f"{value:.4f}".rstrip("0").rstrip(".")


class EnergyPanel(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data = data
        self.plan = self.checklist = None
        self.job, self.workers, self.checked = 0, [], []
        self.options = defaults.load()
        self.belt, self.pipe = QComboBox(), QComboBox()
        for box, sizes, value in ((self.belt, rules.BELT_CAPACITY, self.options.belt),
                                  (self.pipe, rules.PIPE_CAPACITY, self.options.pipe)):
            for mk, capacity in sizes.items():
                box.addItem(f"Mk{mk} ({capacity}/min)", mk)
            box.setCurrentIndex(box.findData(value))
        self.generator, self.fuel, self.purity = QComboBox(), QComboBox(), QComboBox()
        for key in energy.load()["generators"]:
            self.generator.addItem(data.building_name(key), key)
        for key, title in rules.PURITY_LABEL.items():
            self.purity.addItem(tr(title), key)
        self.purity.setCurrentIndex(self.purity.findData("normal"))
        self.count, self.unfueled, self.fueled = QSpinBox(), QSpinBox(), QSpinBox()
        for spin in (self.count, self.unfueled, self.fueled):
            spin.setRange(0, 9999)
        self.count.setValue(1)
        self.clock = ClockSpin()
        self.clock.setLocale(QLocale.c())
        self.clock.setDecimals(4)
        self.clock.setRange(1, 250)
        self.clock.setValue(100)
        self.clock.setSuffix("%")
        self.summary = EnergySummary(data)

        self.form = form = QFormLayout()
        for name, title, widget, compare in (
                ("generator", tr("Gerador"), self.generator, lambda: generators(self.data)),
                ("fuel", tr("Combustível"), self.fuel,
                 lambda: fuels(self.data, self.generator.currentData())),
                ("count", tr("Quantidade"), self.count, None),
                ("clock", tr("Clock"), self.clock, None),
                ("purity", tr("Pureza do géiser"), self.purity, geysers),
                ("unfueled", tr("Augmenters sem combustível"), self.unfueled, None),
                ("fueled", tr("Augmenters com combustível"), self.fueled, None),
                ("belt", tr("Belt"), self.belt, belts),
                ("pipe", tr("Pipe"), self.pipe, pipes)):
            widget.setAccessibleName(title)
            form.addRow(with_info(f"energy_{name}", title, compare=compare), widget)
        inner = QWidget()
        left = QVBoxLayout(inner)
        # com texto grande o painel não cabe em altura: desloca-se
        side = self.side = QScrollArea(widgetResizable=True)
        side.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        side.setWidget(inner)
        side.setFixedWidth(430)          # a janela ajusta-a ao tamanho do texto
        left.addLayout(form)
        self.button = QPushButton(tr("Calcular"))
        self.button.setObjectName("primary")
        self.button.clicked.connect(self.calculate)
        left.addWidget(self.button)
        self.status = QLabel()
        self.status.setWordWrap(True)
        left.addWidget(self.status)
        left.addStretch()
        layout = QHBoxLayout(self)
        layout.addWidget(side)
        self.results = EnergyResults(data, self.summary)
        layout.addWidget(self.results, 1)

        self.generator.currentIndexChanged.connect(self._generator_changed)
        for box in (self.fuel, self.purity, self.belt, self.pipe):
            box.currentIndexChanged.connect(self.refresh)
        for spin in (self.count, self.clock, self.unfueled, self.fueled):
            spin.valueChanged.connect(self.refresh)
        self._generator_changed()

    def _generator_changed(self, *_):
        key = self.generator.currentData()
        geothermal = key == energy.GEOTHERMAL
        self.fuel.blockSignals(True)
        self.fuel.clear()
        for row in energy.load()["generators"][key]["fuels"]:
            self.fuel.addItem(self.data.item_name(row["item"]), row["item"])
        self.fuel.blockSignals(False)
        for widget in (self.fuel, self.clock):
            self.form.setRowVisible(widget, not geothermal)
        self.form.setRowVisible(self.purity, geothermal)
        if geothermal:
            self.clock.setValue(100)
        self.refresh()

    def set_data(self, data):
        """Depois de importar o en-US.json."""
        self.data = self.summary.data = data
        self.results.graph.data = self.results.plant.data = data
        for index in range(self.generator.count()):
            self.generator.setItemText(index, data.building_name(self.generator.itemData(index)))
        self._generator_changed()

    def invalidate(self):
        """Mudou uma escolha: o esquema anterior já não corresponde e sai da vista."""
        self.job += 1
        for worker in self.workers:
            worker.cancelled = True
        self.plan = self.checklist = None
        self.results.empty()
        self.button.setEnabled(True)
        self.status.setText(tr("Carrega em Calcular para desenhar o esquema."))

    def shutdown(self):
        self.invalidate()
        for worker in self.workers:      # destruir uma thread a correr rebentava a app
            worker.wait()

    def calculate(self):
        self.invalidate()
        job, data = self.job, self.data
        self.options = options = defaults.load()
        options.belt, options.pipe = self.belt.currentData(), self.pipe.currentData()
        request = energy_plan.Request(
            self.generator.currentData(), self.fuel.currentData(), self.count.value(),
            self.clock.value(), self.purity.currentData())
        graph = self.results.graph
        downwards, simple = graph.downwards, graph.simple

        def task():
            plan = energy_plan.plan(data, request, options)
            return (plan, checklist.build(data, plan, options),
                    prepare(data, plan, downwards, simple))

        worker = Worker(task, self)
        worker.phase.connect(lambda phase, _: job == self.job and phase == progress.COMPARE
                             and self.status.setText(tr(phase)))
        worker.done.connect(lambda found: job == self.job and self._show(found))
        worker.failed.connect(lambda message: job == self.job and self._failed(message))
        self.workers = [w for w in self.workers if w.isRunning()] + [worker]
        self.button.setEnabled(False)
        self.status.setText(tr("A calcular..."))
        worker.start()

    def _failed(self, message):
        self.button.setEnabled(True)
        self.status.setText(message)

    def _show(self, found):
        self.plan, self.checklist, prepared = found
        self.button.setEnabled(True)
        self.status.setText(tr("Plano calculado"))
        large = len(self.plan.network.edges) > PROGRESSIVE_FROM
        self.results.show_plan(self.plan, self.checklist, prepared, self.checked, large)
        self._summarise(self.plan, self.checklist)

    def refresh(self, *_):
        self.invalidate()
        self._summarise()

    def _summarise(self, plan=None, built=None):
        """Sem plano mostra só os valores dos geradores; com plano, também a fábrica."""
        key, count, clock = self.generator.currentData(), self.count.value(), self.clock.value()
        result = energy.calculate(key, self.fuel.currentData(), count, clock,
                                  self.purity.currentData())
        unfueled, fueled = self.unfueled.value(), self.fueled.value()
        grid, matrix = energy.augmented_power(result.power_mw, unfueled, fueled)
        inputs = dict(result.inputs)
        if matrix:
            inputs["Desc_AlienPowerFuel_C"] = matrix
        geothermal = key == energy.GEOTHERMAL
        notes = []
        if key == "Build_GeneratorBiomass_Automated_C":
            notes.append(tr("Valores máximos, com o gerador a plena carga."))
        if plan:
            notes.append(tr("Os miners das entradas genéricas não entram no consumo."))
            if unfueled or fueled:
                notes.append(tr("Os Augmenters e a sua Alien Power Matrix não entram no esquema."))
        shards = 0 if geothermal else energy.shards_needed(clock) * count
        self.summary.show_energy(result.power_mw, grid, inputs, result.outputs, shards,
                                 notes, plan, built)
