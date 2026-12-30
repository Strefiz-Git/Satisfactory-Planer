"""Separador Options: desbloqueios, overclock, otimização e receitas alternativas."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QFormLayout, QLineEdit, QListWidget, QListWidgetItem,
                               QPushButton, QSpinBox, QVBoxLayout, QWidget)

from .. import rules
from ..i18n import tr
from ..settings import Options
from ..validation import multiplier_problem
from .option_help import with_info
from .locked import beside, watch
from .widgets import checked, combo, label

SPINS = {"tier": ("Tier desbloqueado", 0, 9), "shards": ("Power shards por máquina", 0, 3),
         "sloops": ("Somersloops por máquina", 0, 4),
         "max_depth": ("Profundidade por andar (foundations)", 4, 60),
         "max_floors": ("Máximo de andares", 0, 20),
         "max_width": ("Largura máxima (foundations)", 0, 100)}
ZERO = {"max_floors": "Sem limite", "max_width": "Automática"}   # o que o 0 quer dizer
CHECKS = {"mam": "Pesquisas MAM concluídas", "smart_splitter": "Smart Splitter desbloqueado",
          "no_overclock": "Sem overclock", "integer_outputs": "Preferir outputs inteiros"}
COMBOS = {
    "belt": ("Belt máximo", [(f"Mk{k} ({v}/min)", k) for k, v in rules.BELT_CAPACITY.items()]),
    "pipe": ("Pipe máximo", [(f"Mk{k} ({v} m³/min)", k) for k, v in rules.PIPE_CAPACITY.items()]),
    "optimise": ("Otimizar por", [("Recursos", "resources"), ("Máquinas", "machines"),
                                  ("Energia", "energy"), ("Menos splitters", "splitters")]),
    "layout": ("Distribuição", [("Manifold", "manifold"), ("Balancer exato", "balancer")]),
}
TEXTS = {"cost_multiplier": "Multiplicador de custo", "energy_multiplier": "Multiplicador de energia"}


class OptionsTab(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data, self.widgets, self.notes = data, {}, {}
        layout = QVBoxLayout(self)
        form = QFormLayout()
        defaults = Options()
        for name, (title, low, high) in SPINS.items():
            self.widgets[name] = QSpinBox(minimum=low, maximum=high)
            self.widgets[name].setSpecialValueText(tr(ZERO[name]) if name in ZERO else "")
            form.addRow(with_info(name, tr(title)), self.widgets[name])
        for name, (title, choices) in COMBOS.items():
            self.widgets[name] = combo([(tr(text), value) for text, value in choices], getattr(defaults, name))
            field = self.widgets[name]
            if name in ("belt", "pipe"):
                field = beside(self, name, field)
            form.addRow(with_info(name, tr(title)), field)
        for name, title in TEXTS.items():
            self.widgets[name] = checked(QLineEdit(), multiplier_problem)
            form.addRow(with_info(name, tr(title)), self.widgets[name])
        for name, title in CHECKS.items():
            self.widgets[name] = QCheckBox(tr(title))
            field = self.widgets[name]
            if name == "smart_splitter":
                field = beside(self, name, field)
            form.addRow(with_info(name, tr(title), field))
        layout.addLayout(form)
        heading = tr("Receitas alternativas desbloqueadas")
        layout.addWidget(with_info("alternates", heading, label(heading, "heading")))
        self.search = QLineEdit(placeholderText=tr("Procurar receita"))
        self.alternates = QListWidget()
        self._fill()
        self.search.textChanged.connect(self._filter)
        self.import_button = QPushButton(tr("Importar en-US.json do jogo"))
        for widget in (self.search, self.alternates,
                       with_info("import", tr("Importar en-US.json"), self.import_button)):
            layout.addWidget(widget)
        self.set_options(defaults)
        watch(self)

    def _fill(self):
        self.alternates.clear()
        for recipe in self.data.alternates():
            entry = QListWidgetItem(recipe.name)
            entry.setData(Qt.UserRole, recipe.key)
            entry.setFlags(entry.flags() | Qt.ItemIsUserCheckable)
            entry.setCheckState(Qt.Unchecked)
            self.alternates.addItem(entry)

    def reload(self, options: Options):
        """A lista de receitas vem dos dados: volta a fazê-la e repõe as escolhas."""
        self._fill()
        self.set_options(options)
        self._filter(self.search.text())

    def _filter(self, text):
        for row in range(self.alternates.count()):
            entry = self.alternates.item(row)
            entry.setHidden(text.lower() not in entry.text().lower())

    def _rows(self):
        return [self.alternates.item(i) for i in range(self.alternates.count())]

    def set_options(self, options: Options):
        for name, widget in self.widgets.items():
            value = getattr(options, name)
            if name in SPINS:
                widget.setValue(value)
            elif name in COMBOS:
                widget.setCurrentIndex(max(0, widget.findData(value)))
            elif name in TEXTS:
                widget.setText(value)
            else:
                widget.setChecked(value)
        for entry in self._rows():
            checked = entry.data(Qt.UserRole) in options.alternates
            entry.setCheckState(Qt.Checked if checked else Qt.Unchecked)

    def options(self) -> Options:
        result = Options()
        for name, widget in self.widgets.items():
            if name in SPINS:
                value = widget.value()
            elif name in COMBOS:
                value = widget.currentData()
            elif name in TEXTS:
                value = widget.text() or "1"
            else:
                value = widget.isChecked()
            setattr(result, name, value)
        result.alternates = [e.data(Qt.UserRole) for e in self._rows() if e.checkState() == Qt.Checked]
        return result
