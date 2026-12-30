"""Painel do modo Energia: escolhas à esquerda, resultados em texto por baixo."""
from PySide6.QtCore import QLocale, Qt
from PySide6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QHBoxLayout, QLabel,
                               QSpinBox, QVBoxLayout, QWidget)

from .. import energy, rules
from ..formatting import number, rate
from ..i18n import tr


class ClockSpin(QDoubleSpinBox):
    """Aceita 4 casas, mas não mostra zeros a mais (100%, não 100.0000%)."""

    def textFromValue(self, value):
        return f"{value:.4f}".rstrip("0").rstrip(".")


class EnergyPanel(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data = data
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

        self.form = form = QFormLayout()
        for title, widget in ((tr("Gerador"), self.generator), (tr("Combustível"), self.fuel),
                              (tr("Quantidade"), self.count), (tr("Clock"), self.clock),
                              (tr("Pureza do géiser"), self.purity),
                              (tr("Augmenters sem combustível"), self.unfueled),
                              (tr("Augmenters com combustível"), self.fueled)):
            form.addRow(title, widget)
        side = QWidget()
        side.setFixedWidth(430)          # a mesma largura do painel de Produtos
        left = QVBoxLayout(side)
        left.addLayout(form)
        left.addStretch()
        self.output.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.output.setMargin(12)
        layout = QHBoxLayout(self)
        layout.addWidget(side)
        layout.addWidget(self.output, 1)

        self.generator.currentIndexChanged.connect(self._generator_changed)
        for box in (self.fuel, self.purity):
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

    def refresh(self, *_):
        key, count, clock = self.generator.currentData(), self.count.value(), self.clock.value()
        result = energy.calculate(key, self.fuel.currentData(), count, clock,
                                  self.purity.currentData())
        grid, matrix = energy.augmented_power(result.power_mw, self.unfueled.value(),
                                              self.fueled.value())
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
        self.output.setText("\n".join(lines))
