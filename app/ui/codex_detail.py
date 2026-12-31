"""Detalhe de uma entrada do Codex: só é construído o da entrada aberta."""
from html import escape
from textwrap import fill

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .. import formatting
from ..codex import description
from ..i18n import tr
from . import theme
from .icons import pixmap
from .widgets import card, combo, label, wheel_needs_focus

PICTURE = 96
TILE = 40            # ícone com a quantidade, como no Codex do jogo
PER_ROW = 4


def lock_pixmap(size: int) -> QPixmap:
    """Cadeado desenhado (sem emojis nem ficheiros)."""
    image = QPixmap(size, size)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor(theme.MUTED), size * 0.11))
    painter.drawArc(QRectF(size * 0.3, size * 0.1, size * 0.4, size * 0.55), 0, 180 * 16)
    painter.drawLine(QPointF(size * 0.3, size * 0.37), QPointF(size * 0.3, size * 0.5))
    painter.drawLine(QPointF(size * 0.7, size * 0.37), QPointF(size * 0.7, size * 0.5))
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(theme.MUTED))
    painter.drawRoundedRect(QRectF(size * 0.18, size * 0.45, size * 0.64, size * 0.45), 2, 2)
    painter.end()
    return image


def _canvas(picture: QPixmap, size: int) -> tuple:
    image = QPixmap(size, size)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.drawPixmap((size - picture.width()) // 2, (size - picture.height()) // 2, picture)
    return image, painter


def with_lock(picture: QPixmap, size: int) -> QPixmap:
    """O ícone esbatido, com um cadeado no canto."""
    faded = QPixmap(picture.size())
    faded.fill(Qt.transparent)
    painter = QPainter(faded)
    painter.setOpacity(0.45)
    painter.drawPixmap(0, 0, picture)
    painter.end()
    image, painter = _canvas(faded, size)
    corner = size * 3 // 5
    painter.drawPixmap(size - corner, size - corner, lock_pixmap(corner))
    painter.end()
    return image


def with_amount(picture: QPixmap, size: int, text: str) -> QPixmap:
    """O ícone com a quantidade no canto inferior direito."""
    image, painter = _canvas(picture, size)
    font = QFont()
    font.setPixelSize(max(9, size * 3 // 10))
    font.setBold(True)
    painter.setFont(font)
    metrics = painter.fontMetrics()
    width, height = min(size, metrics.horizontalAdvance(text) + 6), metrics.height()
    badge = QRectF(size - width, size - height, width, height)
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(0, 0, 0, 190))
    painter.drawRoundedRect(badge, 3, 3)
    painter.setPen(QColor("white"))
    painter.drawText(badge, Qt.AlignCenter, text)
    painter.end()
    return image


def button(text: str, name: str = "", kind: str = "") -> QPushButton:
    widget = QPushButton(text)
    widget.setAutoDefault(True)
    widget.setAccessibleName(name or text)
    widget.setMinimumSize(theme.px(24), theme.px(24))
    if kind:
        widget.setObjectName(kind)
    return widget


def lock_label() -> QWidget:
    mark = label("")
    mark.setPixmap(lock_pixmap(theme.px(24)))
    mark.setFixedSize(theme.px(26), theme.px(26))
    mark.setToolTip(tr("Bloqueado"))
    mark.setAccessibleName(tr("Bloqueado"))
    return mark


class Section(QWidget):
    """Título que abre e fecha; o conteúdo só é criado na primeira abertura."""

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
        self.header.setText(f"{'▾' if open_ else '▸'} {self.title}".replace("&", "&&"))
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
        self.add_button = self.variant_box = self.description = None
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
        heading = QHBoxLayout()
        self.title = label(self.entry.name, "heading")
        heading.addWidget(self.title, 1)
        if self.window_.locked_entry(self.entry, self.variant):
            heading.addWidget(lock_label())
        texts.addLayout(heading)
        text = description(self.data, key)
        if text:
            self.description = label(text)
            self.description.setTextFormat(Qt.PlainText)
            self.description.setTextInteractionFlags(Qt.TextSelectableByMouse)
            texts.addWidget(self.description)
        if not self.entry.variants and self.entry.key in self.index.producible:
            self.add_button = button(tr("Adicionar aos Outputs"), kind="primary")
            self.add_button.clicked.connect(
                lambda: self.window_.add_requested.emit(self.entry.key))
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
                          lambda box: [box.addWidget(self._recipe(r)) for r in made])
        used = self._recipes(self.index.consumers.get(key, []))
        builds = sorted(self.index.built_with.get(key, ()),
                        key=lambda k: self.index.entries[k].name.casefold())
        if self.window_.only.isChecked():
            builds = [k for k in builds
                      if not self.window_.locked_entry(self.index.entries[k])]
        if not used and not builds:
            return

        def fill_used(box):
            for recipe in used:
                box.addWidget(self._recipe(recipe))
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
                "Tamanho: {width} × {length} × {height} m",
                width=formatting.number(size["width_m"]),
                length=formatting.number(size["length_m"]),
                height=formatting.number(size["height_m"]))))
        recipe = self.index.builds.get(key)
        locked = bool(recipe) and self.index.recipe_locked(recipe, self.options)
        cost = self.index.cost(key)
        if cost:
            box = self.cost_card = self._card(locked)
            inner = QVBoxLayout(box)
            heading = QHBoxLayout()
            heading.addWidget(label(tr("Custo de construção"), "heading"), 1)
            if locked:
                heading.addWidget(lock_label())
            inner.addLayout(heading)
            for item, amount in cost:
                text = f"{formatting.number(amount)} {self.data.item_name(item)}"
                inner.addWidget(self._link(item, text), 0, Qt.AlignLeft)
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

    def _name(self, key: str) -> str:
        return self.data.item_name(key) if key in self.data.items else self.data.building_name(key)

    def _open(self, widget, key: str) -> QPushButton:
        widget.setToolTip(self.tooltip(key))
        widget.setProperty("codex_key", key)
        widget.clicked.connect(lambda _=False, k=key: self.window_.show_entry(k))
        return widget

    def _link(self, key: str, text: str, size: int = 24) -> QPushButton:
        """Botão que abre o item: ícone e texto; ao passar o rato, descrição e receita."""
        name = self._name(key)
        widget = button(text.replace("&", "&&"),
                        text if name in text else f"{text} {name}", "codexLink")
        widget.setIcon(QIcon(pixmap(self.data, key, theme.px(size))))
        widget.setIconSize(QSize(theme.px(size), theme.px(size)))
        return self._open(widget, key)

    def _tile(self, key: str, amount) -> QPushButton:
        """Só o ícone com a quantidade (receita fechada)."""
        size, quantity = theme.px(TILE), formatting.number(amount)
        widget = button("", f"{quantity} {self._name(key)}", "codexTile")
        widget.setIcon(QIcon(with_amount(pixmap(self.data, key, size), size, quantity)))
        widget.setIconSize(QSize(size, size))
        return self._open(widget, key)

    def tooltip(self, key: str) -> str:
        """Nome, descrição e receita principal (sem a repetir se não houver)."""
        info = self.data.items.get(key) or self.data.buildings.get(key, {})
        lines = [f"<b>{escape(self._name(key))}</b>"]
        wrapped = lambda text: escape(fill(text, 60)).replace("\n", "<br>")
        text = description(self.data, key)
        if text:
            lines.append(wrapped(text))
        found = self.index.producers.get(key)
        if found:
            parts = lambda rows: " + ".join(
                f"{formatting.number(a)} {self.data.item_name(i)}" for i, a in rows)
            recipe = found[0]
            lines.append(wrapped(f"{parts(recipe.inputs)} → {parts(recipe.outputs)}"))
            lines.append(escape(", ".join(self.index.crafters(recipe))))
        return "<br>".join(filter(None, lines))

    def _rate(self, recipe, item, amount) -> str:
        per_min = recipe.per_min(amount)
        return "" if per_min is None else formatting.rate(per_min, self.data.is_fluid(item))

    def _facts(self, layout, recipe, full: bool):
        crafters = ", ".join(self.index.crafters(recipe))
        if crafters:
            layout.addWidget(label(tr("Produzido em: {name}", name=crafters), "accent"))
        main = next((p for p in recipe.outputs if p[0] == self.entry.key), recipe.outputs[0])
        rate = self._rate(recipe, *main)
        if rate:
            layout.addWidget(label(tr("Taxa de produção: {rate}", rate=rate), "accent"))
        if not full:
            return
        if recipe.duration:
            time = f"{formatting.number(recipe.duration)} s"
            layout.addWidget(label(tr("Tempo de ciclo: {time}", time=time), "accent"))
        power = self.index.power(recipe)
        if power:
            shown = " – ".join(dict.fromkeys(formatting.number(v) for v in power))
            layout.addWidget(label(tr("Energia: {power} MW", power=shown), "muted"))
        self._unlock(layout, recipe)

    def _recipe(self, recipe) -> QFrame:
        locked = self.index.recipe_locked(recipe, self.options)
        box = self._card(locked)
        box.setProperty("recipe", recipe.key)
        layout = QVBoxLayout(box)
        compact = self._compact(recipe)

        def body(inner):
            columns = QHBoxLayout()
            for rows, arrow in ((recipe.inputs, False), (recipe.outputs, True)):
                if arrow:
                    columns.addWidget(label("▸", "muted"))
                side = QVBoxLayout()
                for item, amount in rows:
                    self._line(side, recipe, item, amount)
                side.addStretch()
                columns.addLayout(side, 1)
            inner.addLayout(columns)
            self._facts(inner, recipe, True)

        section = Section(recipe.name, body, kind="codexRecipe")
        if locked:
            section.header.setAccessibleName(f"{recipe.name} ({tr('Bloqueado')})")
        box.section = section
        head = QHBoxLayout()
        head.addWidget(section, 1)
        if locked:
            head.addWidget(lock_label(), 0, Qt.AlignTop)
        layout.addLayout(head)
        layout.addWidget(compact)
        section.header.toggled.connect(lambda open_: compact.setVisible(not open_))
        return box

    def _compact(self, recipe) -> QWidget:
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        cells = [self._tile(item, amount) for item, amount in recipe.inputs]
        cells.append(label("▸", "muted"))
        cells += [self._tile(item, amount) for item, amount in recipe.outputs]
        for start in range(0, len(cells), PER_ROW + 1):
            row = QHBoxLayout()
            for cell in cells[start:start + PER_ROW + 1]:
                row.addWidget(cell)
            row.addStretch()
            layout.addLayout(row)
        self._facts(layout, recipe, False)
        return widget

    def _line(self, layout, recipe, item, amount):
        text = f"{formatting.number(amount)} {self.data.item_name(item)}"
        layout.addWidget(self._link(item, text, 32), 0, Qt.AlignLeft)
        rate = self._rate(recipe, item, amount)
        if rate:
            layout.addWidget(label(rate, "accent"))
