"""Separador Options: desbloqueios, overclock, otimização e receitas alternativas."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit,
                               QListWidget, QListWidgetItem, QPushButton, QScrollArea, QSpinBox,
                               QVBoxLayout, QWidget)

from .. import rules
from ..i18n import tr
from ..settings import Options, depth_value
from ..validation import multiplier_problem
from .option_help import belts, pipes, with_info
from .locked import beside, watch
from .widgets import DepthSpin, checked, combo, wheel_needs_focus

SPINS = {"tier": ("Tier desbloqueado", 0, 9), "shards": ("Power shards por máquina", 0, 3),
         "sloops": ("Somersloops por máquina", 0, 4),
         "max_depth": ("Comprimento máximo (foundations)", 0, 60),
         "max_floors": ("Máximo de andares", 0, 20),
         "max_width": ("Largura máxima (foundations)", 0, 100)}
ZERO = {"max_floors": "Sem limite", "max_width": "Automática", "max_depth": "Automática"}   # o que o 0 quer dizer
CHECKS = {"mam": "Pesquisas MAM concluídas", "smart_splitter": "Smart Splitter desbloqueado",
          "no_overclock": "Sem overclock", "integer_outputs": "Preferir outputs inteiros"}
COMBOS = {
    "belt": ("Belt máximo", [(f"Mk{k} ({v}/min)", k) for k, v in rules.BELT_CAPACITY.items()]),
    "pipe": ("Pipe máximo", [(f"Mk{k} ({v} m³/min)", k) for k, v in rules.PIPE_CAPACITY.items()]),
    "optimise": ("Otimizar por", [("Recursos", "resources"), ("Máquinas", "machines"),
                                  ("Energia", "energy"), ("Menos splitters", "splitters")]),
    "layout": ("Distribuição", [("Manifold", "manifold"), ("Balancer exato", "balancer")]),
    "plant_priority": ("Prioridade da planta", [
        ("Manter atual", "keep"), ("Menos cruzamentos", "crossings"),
        ("Belts mais curtos", "belts"), ("Mais compacta", "depth"), ("Menos lifts", "lifts")]),
}
TEXTS = {"cost_multiplier": "Multiplicador de custo", "energy_multiplier": "Multiplicador de energia"}
# «floor_size» é a linha com max_width e max_depth
GROUPS = (("Progresso", ("tier", "belt", "pipe", "mam", "smart_splitter")),
          ("Produção", ("optimise", "layout", "integer_outputs", "shards", "sloops",
                        "no_overclock")),
          ("Planta", ("floor_size", "max_floors", "plant_priority")),
          ("Jogo", ("cost_multiplier", "energy_multiplier")))


class OptionsTab(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data, self.widgets, self.notes = data, {}, {}
        defaults = Options()
        self._fields(defaults)
        area = QScrollArea(widgetResizable=True)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        body = QWidget()
        page = QVBoxLayout(body)
        for title, names in GROUPS:
            box = QGroupBox(tr(title))
            form = QFormLayout(box)
            form.setRowWrapPolicy(QFormLayout.WrapLongRows)
            for name in names:
                self._add(form, name)
            page.addWidget(box)
        page.addWidget(self._recipes(), 1)
        area.setWidget(body)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(area)
        self.set_options(defaults)
        watch(self)

    def _fields(self, defaults):
        for name, (title, low, high) in SPINS.items():
            spin = DepthSpin(high) if name == "max_depth" else QSpinBox(minimum=low, maximum=high)
            spin.setSpecialValueText(tr(ZERO[name]) if name in ZERO else "")
            spin.setAccessibleName(tr(title))
            self.widgets[name] = spin
        for name, (title, choices) in COMBOS.items():
            self.widgets[name] = combo([(tr(text), value) for text, value in choices],
                                       getattr(defaults, name))
            self.widgets[name].setAccessibleName(tr(title))
        for name, title in TEXTS.items():
            self.widgets[name] = checked(QLineEdit(), multiplier_problem)
            self.widgets[name].setAccessibleName(tr(title))
        for name, title in CHECKS.items():
            self.widgets[name] = QCheckBox(tr(title))
        for name in (*SPINS, *COMBOS):
            wheel_needs_focus(self.widgets[name])

    def _add(self, form, name):
        if name == "floor_size":
            form.addRow(with_info(name, tr("Tamanho máx. por andar (largura × comprimento)")))
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            for key in ("max_width", "max_depth"):
                self.widgets[key].setToolTip(tr(SPINS[key][0]))
            layout.addWidget(self.widgets["max_width"], 1)
            layout.addWidget(QLabel("×"))
            layout.addWidget(self.widgets["max_depth"], 1)
            form.addRow(row)
            return
        field = self.widgets[name]
        if name in ("belt", "pipe", "smart_splitter"):
            field = beside(self, name, field)
        if name in CHECKS:
            form.addRow(with_info(name, tr(CHECKS[name]), field))
            return
        title = SPINS[name][0] if name in SPINS else COMBOS[name][0] if name in COMBOS else TEXTS[name]
        compare = {"belt": belts, "pipe": pipes}.get(name)
        form.addRow(with_info(name, tr(title), compare=compare), field)

    def _recipes(self) -> QGroupBox:
        box = QGroupBox(tr("Receitas alternativas"))
        layout = QVBoxLayout(box)
        heading = tr("Receitas alternativas desbloqueadas")
        layout.addWidget(with_info("alternates", heading))
        self.search = QLineEdit(placeholderText=tr("Procurar receita"))
        self.search.setAccessibleName(tr("Procurar receita"))
        self.alternates = QListWidget()
        self.alternates.setAccessibleName(heading)
        self.alternates.setMinimumHeight(220)
        self._fill()
        self.search.textChanged.connect(self._filter)
        self.import_button = QPushButton(tr("Importar en-US.json do jogo"))
        for widget in (self.search, self.alternates,
                       with_info("import", tr("Importar en-US.json"), self.import_button)):
            layout.addWidget(widget)
        return box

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
                widget.setValue(depth_value(value) if name == "max_depth" else value)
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
