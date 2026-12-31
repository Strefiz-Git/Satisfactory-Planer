"""Detalhe de uma entrada do Codex: s? ? constru?do o da entrada aberta."""
from textwrap import fill

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .. import formatting
from ..i18n import tr
from . import theme
from .icons import pixmap
from .widgets import card, combo, label, wheel_needs_focus

PICTURE = 96


def button(text: str, name: str = "", kind: str = "") -> QPushButton:
    widget = QPushButton(text)
    widget.setAutoDefault(True)
    widget.setAccessibleName(name or text)
    widget.setMinimumSize(theme.px(24), theme.px(24))
    if kind:
        widget.setObjectName(kind)
    return widget


class Section(QWidget):
    """T?tulo que abre e fecha; o conte?do s? ? criado na primeira abertura."""

    def __init__(self, title: str, build, open_: bool = False, kind: str = "codexSection"):
        super().__init__()
        self.title, self.build, self.body = title, build, None
        self.header = button("", title, kind)
        self.header.setCheckable(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.header)
        self.header.toggled.connect(self._toggle)
        self.header.setChecked(open_)
        self._toggle(open_)

    def _toggle(self, open_: bool):
        self.header.setText(f"{'?' if open_ else '?'} {self.title}")
        if open_ and self.body is None:
            self.body = QWidget()
            self.build(QVBoxLayout(self.body))
            self.body.layout().setContentsMargins(0, 0, 0, 0)
            self.layout().addWidget(self.body)
        if self.body is not None:
            self.body.setVisible(open_)


class Detail(QWidget):
    def __init__(self, window, entry, variant: str):
        super().__init__()
        self.window_, self.entry, self.variant = window, entry, variant
        self.index, self.data, self.options = window.index, window.data, window.options
        self.add_button = self.variant_box = None
        self.sections = {}
        layout = self.column = QVBoxLayout(self)
        key = variant or entry.key
        info = (self.data.buildings if entry.variants else self.data.items).get(key, {})
        self._head(key, info)
        if entry.variants:
            self._building(key, info)
        else:
            self._item(entry.key)
        layout.addStretch()

    def _head(self, key, info):
        row = QHBoxLayout()
        picture = label("")
        picture.setPixmap(pixmap(self.data, key, theme.px(PICTURE)))
        picture.setAccessibleName(self.entry.name)
        row.addWidget(picture, 0, Qt.AlignTop)
        texts = QVBoxLayout()
        title = self.entry.name
        if self.window_.locked_entry(self.entry, self.variant):
            title += " ??"
        self.title = label(title, "heading")
        texts.addWidget(self.title)
        if info.get("description"):
            self.description = label(info["description"])
            self.description.setTextInteractionFlags(Qt.TextSelectableByMouse)
            texts.addWidget(self.description)
        if not self.entry.variants and self.entry.key in self.index.producible:
            self.add_button = button(tr("Adicionar aos Outputs"), kind="primary")
            self.add_button.clicked.connect(lambda: self.window_.add_requested.emit(self.entry.key))
            texts.addWidget(self.add_button, 0, Qt.AlignLeft)
        texts.addStretch()
        row.addLayout(texts, 1)
        self.column.addLayout(row)

    def _section(self, name, title, build, open_=True):
        section = self.sections[name] = Section(title, build, open_)
        self.column.addWidget(section)

    def _recipes(self, found) -> list:
        if not self.window_.only.isChecked():
            return found
        return [r for r in found if not self.index.recipe_locked(r, self.options)]

    def _item(self, key):
        made = self._recipes(self.index.producers.get(key, []))
        if made:
            self._section("recipes", tr("Receitas"),
                          lambda box: [box.addWidget(self._recipe(r, True)) for r in made])
        used = self._recipes(self.index.consumers.get(key, []))
        builds = sorted(self.index.built_with.get(key, ()),
                        key=lambda k: self.index.entries[k].name.casefold())
        if self.window_.only.isChecked():
            builds = [k for k in builds if not self.window_.locked_entry(self.index.entries[k])]
        if not used and not builds:
            return

        def fill_used(box):
            for recipe in used:
                box.addWidget(self._recipe(recipe, False))
            if builds:
                section = self.sections["builds"] = Section(
                    tr("Usado para construir ({n})", n=len(builds)),
                    lambda inner: [inner.addWidget(self._link(k, self.index.entries[k].name),
                                                   0, Qt.AlignLeft) for k in builds])
                box.addWidget(section)

        self._section("used", tr("Usado em"), fill_used)

    def _building(self, key, info):
        if len(self.entry.variants) > 1:
            row = QHBoxLayout()
            row.addWidget(label(tr("Variante")))
            names = [(v.removeprefix("Build_").removesuffix("_C").replace("_", " "), v)
                     for v in self.entry.variants]
            self.variant_box = combo(names, key)
            self.variant_box.setAccessibleName(tr("Variante"))
            wheel_needs_focus(self.variant_box)
            self.variant_box.currentIndexChanged.connect(
                lambda _: self.window_.set_variant(self.variant_box.currentData()))
            row.addWidget(self.variant_box, 1)
            self.column.addLayout(row)
        power = info.get("power_consumption_mw")
        if power:
            self.column.addWidget(label(tr("Energia: {power} MW", power=formatting.number(power))))
        size = info.get("size") or {}
        if all(size.get(k) for k in ("width_m", "length_m", "height_m")):
            self.column.addWidget(label(tr(
                "Tamanho: {width} ? {length} ? {height} m",
                width=formatting.number(size["width_m"]), length=formatting.number(size["length_m"]),
                height=formatting.number(size["height_m"]))))
        recipe = self.index.builds.get(key)
        locked = bool(recipe) and self.index.recipe_locked(recipe, self.options)
        cost = self.index.cost(key)
        if cost:
            box = self.cost_card = self._card(locked)
            inner = QVBoxLayout(box)
            inner.addWidget(label(tr("Custo de constru??o") + (" ??" if locked else ""), "heading"))
            for item, amount in cost:
                inner.addWidget(self._link(item, f"{formatting.number(amount)} {self.data.item_name(item)}"),
                                0, Qt.AlignLeft)
            self.column.addWidget(box)
        if recipe:
            self._unlock(self.column, recipe)

    def _unlock(self, layout, recipe):
        names = [self.data.schematics[k]["name"] for k in recipe.unlocked_by
                 if k in self.data.schematics]
        if names:
            layout.addWidget(label(tr("Desbloqueio: {name}", name=", ".join(names)), "muted"))

    @staticmethod
    def _card(locked: bool) -> QFrame:
        box = card()
        box.setProperty("locked", locked)
        return box

    def _link(self, key: str, text: str, size: int = 24) -> QPushButton:
        """Bot?o que abre o item: ?cone, texto e, ao passar o rato, descri??o e receita."""
        name = self.data.items.get(key, {}).get("name") or self.data.building_name(key)
        widget = button(text, text if name in text else f"{text} {name}", "codexLink")
        widget.setIcon(QIcon(pixmap(self.data, key, theme.px(size))))
        widget.setIconSize(QSize(theme.px(size), theme.px(size)))
        widget.setToolTip(self.tooltip(key))
        widget.setProperty("codex_key", key)
        widget.clicked.connect(lambda _=False, k=key: self.window_.show_entry(k))
        return widget

    def tooltip(self, key: str) -> str:
        info = self.data.items.get(key) or self.data.buildings.get(key, {})
        lines = [info.get("name", key)]
        if info.get("description"):
            lines.append(fill(info["description"], 60))
        found = self.index.producers.get(key)
        if found:
            parts = lambda rows: " + ".join(
                f"{formatting.number(a)} {self.data.item_name(i)}" for i, a in rows)
            recipe = found[0]
            lines.append(fill(f"{parts(recipe.inputs)} ? {parts(recipe.outputs)}", 60))
            lines.append(", ".join(self.index.crafters(recipe)))
        return "\n".join(lines)

    def _rate(self, recipe, item, amount) -> str:
        per_min = recipe.per_min(amount)
        return "" if per_min is None else formatting.rate(per_min, self.data.is_fluid(item))

    def _seconds(self, recipe) -> str:
        return f"{formatting.number(recipe.duration)} s" if recipe.duration else ""

    def _recipe(self, recipe, summary: bool) -> QFrame:
        locked = self.index.recipe_locked(recipe, self.options)
        box = self._card(locked)
        box.setProperty("recipe", recipe.key)
        layout = QVBoxLayout(box)
        compact = self._compact(recipe) if summary else None

        def body(inner):
            for item, amount in recipe.inputs:
                self._line(inner, recipe, item, amount, "")
            for item, amount in recipe.outputs:
                self._line(inner, recipe, item, amount, "? ")
            facts = [", ".join(self.index.crafters(recipe)), self._seconds(recipe)]
            power = self.index.power(recipe)
            if power:
                facts.append(" ? ".join(dict.fromkeys(formatting.number(v) for v in power)) + " MW")
            inner.addWidget(label(" ? ".join(filter(None, facts))))
            self._unlock(inner, recipe)

        title = recipe.name + (" ??" if locked else "")
        section = Section(title, body, kind="codexRecipe")
        if locked:
            section.header.setAccessibleName(f"{recipe.name} ({tr('Bloqueado')})")
        box.section = section
        layout.addWidget(section)
        if compact is not None:
            layout.addWidget(compact)
            section.header.toggled.connect(lambda open_: compact.setVisible(not open_))
        return box

    def _compact(self, recipe) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        total = len(recipe.inputs) + len(recipe.outputs)
        row, count = None, 0
        for rows, arrow in ((recipe.inputs, False), (recipe.outputs, True)):
            for position, (item, amount) in enumerate(rows):
                if count % 4 == 0:
                    row = QHBoxLayout()
                    layout.addLayout(row)
                if arrow and not position:
                    row.addWidget(label("?"))
                row.addWidget(self._link(item, formatting.number(amount)))
                count += 1
                if count % 4 == 0 or count == total:
                    row.addStretch()
        main = next((pair for pair in recipe.outputs if pair[0] == self.entry.key), recipe.outputs[0])
        facts = [", ".join(self.index.crafters(recipe)),
                 self._rate(recipe, *main) or self._seconds(recipe)]
        layout.addWidget(label(" ? ".join(filter(None, facts)), "muted"))
        return widget

    def _line(self, layout, recipe, item, amount, arrow):
        row = QHBoxLayout()
        if arrow:
            row.addWidget(label(arrow.strip()))
        row.addWidget(self._link(item, f"{formatting.number(amount)} {self.data.item_name(item)}"))
        row.addStretch()
        rate = self._rate(recipe, item, amount)
        if rate:
            row.addWidget(label(rate))
        layout.addLayout(row)
