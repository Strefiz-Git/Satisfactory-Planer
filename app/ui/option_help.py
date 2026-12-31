"""Botão redondo «i» e o painel de ajuda (não modal) de cada campo."""
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtWidgets import (QApplication, QFrame, QGridLayout, QHBoxLayout, QLabel, QScrollArea,
                               QToolButton, QVBoxLayout, QWidget)

from .. import energy, i18n, rules
from ..core.production import node_rate
from ..formatting import number
from ..i18n import tr
from ..locales import help as texts
from ..settings import Node
from . import theme

SECTIONS = ("O que faz", "Quando usar", "Valor por omissão", "Exemplo")
# campos das Options: o valor de origem pode ser mudado nas Predefinições
OPTION_FIELDS = {"tier", "shards", "sloops", "floor_size", "max_floors", "belt", "pipe", "optimise",
                 "layout", "cost_multiplier", "energy_multiplier", "mam", "smart_splitter", "plant_priority",
                 "no_overclock", "integer_outputs", "alternates"}
NARROW, WIDE, GAP = 380, 540, 8
_open = None        # só há um painel aberto


# ---- comparações feitas com os números do código -------------------------------------------
def belts() -> list:
    return [(f"Mk{mk}", tr("{rate}/min · tier {tier}", rate=number(rate), tier=rules.BELT_TIER[mk]))
            for mk, rate in rules.BELT_CAPACITY.items()]


def pipes() -> list:
    return [(f"Mk{mk}", tr("{rate} m³/min · tier {tier}", rate=number(rate),
                           tier=rules.PIPE_TIER[mk]))
            for mk, rate in rules.PIPE_CAPACITY.items()]


def purities() -> list:
    return [(tr(title), f"× {number(rules.PURITY[key])}")
            for key, title in rules.PURITY_LABEL.items()]


def miners(data) -> list:
    """Caudal num node normal a 100 %."""
    return [(tr("Miner Mk{m}", m=mk),
             tr("{rate}/min · tier {tier}", tier=rules.MINER_TIER[mk],
                rate=number(node_rate(data, Node("Desc_OreIron_C", "normal", mk, "100")))))
            for mk in rules.MINER_TIER]


def generators(data) -> list:
    """Potência de um gerador a 100 %."""
    found = []
    for key, spec in energy.load()["generators"].items():
        power = spec["power_mw"]
        if key == energy.GEOTHERMAL:
            text = tr("{mw} MW em média num géiser normal", mw=power["normal"]["average"])
        else:
            text = f"{number(power)} MW"
        found.append((data.building_name(key), text))
    return found


def fuels(data, generator: str) -> list:
    """Consumo de um gerador a 100 %."""
    found = []
    for row in energy.load()["generators"][generator].get("fuels", []):
        parts = [f"{number(energy.exact(row['fuel_per_min']))}/min"]
        if row["water_m3_per_min"]:
            parts.append(tr("{rate} m³/min de água", rate=number(row["water_m3_per_min"])))
        if row["waste_item"]:
            parts.append(tr("{rate}/min de resíduos",
                            rate=number(energy.exact(row["waste_per_min"]))))
        found.append((data.item_name(row["item"]), " · ".join(parts)))
    return found


def geysers() -> list:
    spec = energy.load()["generators"][energy.GEOTHERMAL]["power_mw"]
    return [(tr(title), tr("{mw} MW em média ({low} a {high})", mw=spec[key]["average"],
                           low=spec[key]["min"], high=spec[key]["max"]))
            for key, title in rules.PURITY_LABEL.items()]


# ---- painel --------------------------------------------------------------------------------
def _text(value: str, name: str = "", bold: bool = False) -> QLabel:
    widget = QLabel(value, wordWrap=True)
    widget.setTextFormat(Qt.PlainText)
    widget.setObjectName(name)
    widget.setProperty("bold", bold)
    return widget


class HelpPanel(QFrame):
    """Filho da janela: fica por cima dela sem a bloquear.

    Fecha com Esc, clique ou roda fora, Tab para fora e novo clique no «i». O foco volta ao
    «i», exceto se entretanto tiver ido para outro campo.
    """

    def __init__(self, button: "InfoButton", compare: list):
        super().__init__(button.window())
        self.button = button
        self.wide = bool(compare)
        self.setObjectName("help")
        self.setFocusPolicy(Qt.ClickFocus)
        self.setAccessibleName(button.title)
        self.close_button = QToolButton(text="×")
        self.close_button.setAccessibleName(tr("Fechar"))
        self.close_button.setToolTip(tr("Fechar"))
        self.close_button.setFocusPolicy(Qt.StrongFocus)
        self.close_button.clicked.connect(self.dismiss)
        self.header = QHBoxLayout()
        self.header.addWidget(_text(button.title, "heading"), 1)
        self.header.addWidget(self.close_button, 0, Qt.AlignTop)

        self.body = QWidget()
        content = QVBoxLayout(self.body)
        content.setContentsMargins(4, 0, 4, 0)
        spoken = []                              # o mesmo conteúdo, para leitores de ecrã
        entry = texts.T.get(i18n.current, texts.T["pt"])[button.name]
        for heading, value in zip(SECTIONS, entry):
            content.addWidget(_text(tr(heading), "muted", bold=True))
            content.addWidget(_text(value))
            spoken.append(f"{tr(heading)}: {value}")
        if compare:
            content.addWidget(_text(tr("Comparação"), "muted", bold=True))
            content.addLayout(self._side_by_side(compare))
            spoken += [f"{choice}: {value}" for choice, value in compare]
        if button.name in OPTION_FIELDS:
            content.addWidget(_text(tr("Valor de origem; as Predefinições podem mudá-lo."), "muted"))
        content.addStretch()

        self.area = QScrollArea(widgetResizable=True)
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.area.setFocusPolicy(Qt.StrongFocus)         # as setas deslocam o texto
        self.area.setAccessibleName(button.title)
        self.area.setAccessibleDescription("\n".join(spoken))
        self.area.setWidget(self.body)
        layout = QVBoxLayout(self)
        layout.addLayout(self.header)
        layout.addWidget(self.area)

    def _side_by_side(self, compare: list) -> QGridLayout:
        grid = QGridLayout()
        columns = 3 if len(compare) % 3 == 0 else 2
        for index, (choice, value) in enumerate(compare):
            cell = QFrame()
            cell.setObjectName("choice")
            column = QVBoxLayout(cell)
            column.setContentsMargins(6, 4, 6, 4)
            column.addWidget(_text(choice, bold=True))
            column.addWidget(_text(value))
            column.addStretch()
            grid.addWidget(cell, index // columns, index % columns)
        for column in range(columns):
            grid.setColumnStretch(column, 1)
        return grid

    def place(self) -> None:
        """Dentro da janela e sem tapar o «i»: por baixo, por cima ou ao lado."""
        window = self.parentWidget()
        width = min(theme.px(WIDE if self.wide else NARROW), window.width() - 2 * GAP)
        self.ensurePolished()
        for child in self.findChildren(QWidget):
            child.ensurePolished()
        margins = self.layout().contentsMargins()
        inner = width - margins.left() - margins.right() - 4
        wanted = (self.body.layout().totalHeightForWidth(inner) + self.header.sizeHint().height()
                  + margins.top() + margins.bottom() + self.layout().spacing() + 8)
        corner = self.button.mapTo(window, QPoint(0, 0))
        below, above = corner.y() + self.button.height() + 4, corner.y() - 4
        room_below, room_above = window.height() - GAP - below, above - GAP
        beside = corner.x() + self.button.width() + 6
        x = max(GAP, min(corner.x(), window.width() - width - GAP))
        height = wanted
        if wanted <= room_below:
            y = below
        elif wanted <= room_above:
            y = above - height
        elif beside + width <= window.width() - GAP:
            x, height = beside, min(wanted, window.height() - 2 * GAP)
            y = max(GAP, min(corner.y(), window.height() - height - GAP))
        else:                                    # o lado com mais espaço, com deslocamento
            height = min(wanted, max(room_below, room_above))
            y = below if room_below >= room_above else above - height
        self.setGeometry(x, y, width, height)

    def open(self) -> None:
        global _open
        _open = self
        self.place()
        self.show()
        self.raise_()
        self.area.setFocus(Qt.PopupFocusReason)
        application = QApplication.instance()
        application.installEventFilter(self)
        application.focusChanged.connect(self._focus_moved)

    def dismiss(self) -> None:
        global _open
        if _open is not self:
            return
        _open = None
        application = QApplication.instance()
        application.removeEventFilter(self)
        application.focusChanged.disconnect(self._focus_moved)
        focus = QApplication.focusWidget()
        restore = focus is None or self._inside(focus)   # antes de esconder, que muda o foco
        self.hide()
        if restore and self.button.isVisible():
            self.button.setFocus(Qt.PopupFocusReason)
        self.deleteLater()

    def _inside(self, widget) -> bool:
        return widget is self or widget is self.button or self.isAncestorOf(widget)

    def _focus_moved(self, _, now) -> None:
        if now is not None and not self._inside(now):
            self.dismiss()

    def _covers(self, widget, position) -> bool:
        return widget.rect().contains(widget.mapFromGlobal(position))

    def _key(self, watched, event) -> bool:
        """True se a tecla fica aqui (e não chega à janela ou ao diálogo por baixo)."""
        key, pressed = event.key(), event.type() == QEvent.KeyPress
        if event.modifiers() & Qt.ControlModifier:      # os atalhos da janela continuam
            if key in (Qt.Key_Return, Qt.Key_Enter):
                self.dismiss()
            return False
        inside = self._inside(watched)
        if key == Qt.Key_Escape:
            if pressed:
                self.dismiss()
        elif inside and key in (Qt.Key_Return, Qt.Key_Enter):   # não carregar em «Guardar»
            if pressed and watched in (self.close_button, self.button):
                self.dismiss()
        elif inside and pressed and key == Qt.Key_Tab:
            if watched in (self, self.area):
                self.close_button.setFocus(Qt.TabFocusReason)
            else:
                self.dismiss()
        elif inside and pressed and key == Qt.Key_Backtab:
            if watched is self.close_button:
                self.area.setFocus(Qt.BacktabFocusReason)
            else:
                self.dismiss()
        else:
            return False
        event.accept()
        return True

    def eventFilter(self, watched, event):
        if not isinstance(watched, QWidget):
            return False
        kind = event.type()
        if kind in (QEvent.ShortcutOverride, QEvent.KeyPress):
            return watched.window() is self.window() and self._key(watched, event)
        if kind in (QEvent.MouseButtonPress, QEvent.Wheel):
            position = event.globalPosition().toPoint()
            inside = watched.window() is self.window() and (
                self._covers(self, position) or self._covers(self.button, position))
            if not inside:
                self.dismiss()                   # o clique segue para onde ia
        elif (kind == QEvent.Hide and watched is self.button) or (
                kind == QEvent.Resize and watched is self.parentWidget()):
            self.dismiss()
        return False


class InfoButton(QToolButton):
    def __init__(self, name: str, title: str, compare=None):
        """`compare`: função que dá [(escolha, texto)] no momento de abrir."""
        super().__init__(text="i")
        self.name, self.title, self.compare = name, title, compare
        self.setObjectName(f"info_{name}")
        self.resize_to_text()
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setToolTip(tr("O que é «{title}»?", title=title))
        self.setAccessibleName(tr("O que é «{title}»?", title=title))
        self.setProperty("info", True)             # o estilo vem do tema
        self.clicked.connect(self.toggle_help)

    def resize_to_text(self) -> None:
        self.setFixedSize(theme.px(24), theme.px(24))

    def changeEvent(self, event):
        if event.type() == QEvent.StyleChange:     # mudou o tamanho do texto
            self.resize_to_text()
        super().changeEvent(event)

    def toggle_help(self) -> None:
        current = _open
        if current is not None:
            same = current.button is self
            current.dismiss()
            if same:
                return
        if self.compare:
            compare = self.compare()
        else:
            compare = texts.COMPARE.get(i18n.current, texts.COMPARE["pt"]).get(self.name, [])
        HelpPanel(self, compare).open()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Return, Qt.Key_Enter):   # o QToolButton só reage ao Espaço
            self.click()
        else:
            super().keyPressEvent(event)


def with_info(name: str, title: str, widget=None, compare=None) -> QWidget:
    """«i» seguido do título ou do próprio widget."""
    row = QWidget()
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(InfoButton(name, title, compare))
    layout.addWidget(widget or QLabel(title, wordWrap=True), 1)
    return row
