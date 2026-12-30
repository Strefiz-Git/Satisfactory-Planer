"""Painel do modo Energia: escolhas à esquerda; resumo, grafo, planta e checklist à direita."""
from PySide6.QtCore import QLocale, Qt
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel,
                               QPushButton, QSpinBox, QVBoxLayout, QWidget)

from .. import checklist, defaults, energy, energy_plan, rules
from ..formatting import number, rate
from ..i18n import tr
from .energy_results import EnergyResults
from .graph_view import prepare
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
        self.output = QLabel()
        self.output.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.output.setWordWrap(True)

        self.form = form = QFormLayout()
        for title, widget in ((tr("Gerador"), self.generator), (tr("Combustível"), self.fuel),
                              (tr("Quantidade"), self.count), (tr("Clock"), self.clock),
                              (tr("Pureza do géiser"), self.purity),
                              (tr("Augmenters sem combustível"), self.unfueled),
                              (tr("Augmenters com combustível"), self.fueled),
                              (tr("Belt"), self.belt), (tr("Pipe"), self.pipe)):
            form.addRow(title, widget)
        side = QWidget()
        side.setFixedWidth(430)          # a mesma largura do painel de Produtos
        left = QVBoxLayout(side)
        left.addLayout(form)
        self.button = QPushButton(tr("Calcular"))
        self.button.setObjectName("primary")
        self.button.clicked.connect(self.calculate)
        left.addWidget(self.button)
        self.status = QLabel()
        self.status.setWordWrap(True)
        left.addWidget(self.status)
        left.addStretch()
        self.output.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.output.setMargin(12)
        layout = QHBoxLayout(self)
        layout.addWidget(side)
        self.results = EnergyResults(data, self.output)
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

    def _items(self, amounts):
        return [f"  {self.data.item_name(item)}: {rate(value, self.data.is_fluid(item))}"
                for item, value in amounts.items()]

    def set_data(self, data):
        """Depois de importar o en-US.json."""
        self.data = self.results.graph.data = self.results.plant.data = data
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
        self.output.setText("\n".join([*self._totals(), *self._factory()]))

    def _factory(self) -> list:
        """O que o esquema acrescenta ao resumo: cadeia de combustível, saldo e avisos."""
        plan, built = self.plan, self.checklist
        grid, _ = self._grid()
        lines = ["", tr("Consumo da cadeia de combustível: {n} MW", n=number(plan.power, 1)),
                 tr("Saldo para a rede: {n} MW", n=number(float(grid) - plan.power, 1)),
                 tr("Os miners das entradas genéricas não entram no consumo.")]
        if self.unfueled.value() or self.fueled.value():
            lines.append(tr("Os Augmenters e a sua Alien Power Matrix não entram no esquema."))
        if plan.production.raw:
            lines += ["", tr("Entradas da fábrica"), *self._items(plan.production.raw)]
        lines += ["", tr("Máquinas")]
        lines += [f"  {g.count} x {self.data.building_name(g.building)}" + (
            f" ({self.data.recipes[g.recipe].name})" if g.recipe else "") for g in plan.groups]
        lines += ["", tr("Materiais de construção (aproximados)")]
        lines += [f"  {self.data.item_name(i)}: {n}" for i, n in built.materials.items()]
        warnings = plan.warnings + built.plant.warnings
        if warnings:
            lines += ["", tr("Avisos"), *(f"  {w}" for w in warnings)]
        return lines

    def _grid(self):
        result = energy.calculate(
            self.generator.currentData(), self.fuel.currentData(), self.count.value(),
            self.clock.value(), self.purity.currentData())
        return energy.augmented_power(result.power_mw, self.unfueled.value(), self.fueled.value())

    def refresh(self, *_):
        self.invalidate()
        self.output.setText("\n".join(self._totals()))

    def _totals(self) -> list:
        key, count, clock = self.generator.currentData(), self.count.value(), self.clock.value()
        result = energy.calculate(key, self.fuel.currentData(), count, clock,
                                  self.purity.currentData())
        grid, matrix = self._grid()
        inputs = dict(result.inputs)
        if matrix:
            inputs["Desc_AlienPowerFuel_C"] = matrix
        lines = [tr("Produção dos geradores: {n} MW", n=number(result.power_mw)),
                 tr("Produção na rede: {n} MW", n=number(grid))]
        if inputs:
            lines += ["", tr("Consumo"), *self._items(inputs)]
        if result.outputs:
            lines += ["", tr("Resíduos"), *self._items(result.outputs)]
        if key != energy.GEOTHERMAL and clock > 100:
            lines += ["", tr("Power shards: {n}", n=energy.shards_needed(clock) * count)]
        if key == "Build_GeneratorBiomass_Automated_C":
            lines += ["", tr("Valores máximos, com o gerador a plena carga.")]
        return lines
