"""Janela do Codex (não modal): categorias, lista virtualizada, pesquisa e detalhe."""
from PySide6.QtCore import QAbstractListModel, QModelIndex, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QIcon, QKeySequence, QShortcut
from PySide6.QtWidgets import (QApplication, QCheckBox, QHBoxLayout, QLineEdit, QListView,
                               QListWidget, QListWidgetItem, QScrollArea, QSplitter, QVBoxLayout,
                               QWidget)

from ..codex import CATEGORIES, CodexIndex
from ..i18n import tr
from . import theme
from .codex_detail import Detail, button, with_lock
from .icons import pixmap
from .widgets import label

TITLES = {"parts": "Peças", "equipment": "Equipamento", "buildings": "Edifícios",
          "vehicles": "Veículos"}
ICON = 24


class EntryModel(QAbstractListModel):
    """Uma linha por entrada; o ícone só é pedido para as linhas que se desenham."""

    def __init__(self, parent):
        super().__init__(parent)
        self.data_, self.rows, self.locked = None, [], frozenset()

    def show(self, data, rows, locked):
        self.beginResetModel()
        self.data_, self.rows, self.locked = data, rows, locked
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def flags(self, index):
        entry = self.rows[index.row()]
        return Qt.NoItemFlags if entry is None else Qt.ItemIsEnabled | Qt.ItemIsSelectable

    def data(self, index, role=Qt.DisplayRole):
        entry = self.rows[index.row()]
        if entry is None:                                   # cabeçalho das munições
            return tr("Munições") if role in (Qt.DisplayRole, Qt.AccessibleTextRole) else None
        locked = entry.key in self.locked
        if role == Qt.DisplayRole:
            return entry.name
        if role == Qt.AccessibleTextRole:
            return f"{entry.name} ({tr('Bloqueado')})" if locked else entry.name
        if role == Qt.DecorationRole:
            picture = pixmap(self.data_, entry.key, theme.px(ICON))
            return QIcon(with_lock(picture, theme.px(ICON)) if locked else picture)
        if role == Qt.ForegroundRole and locked:
            return QBrush(QColor(theme.MUTED))
        if role == Qt.UserRole:
            return entry.key
        return None


class CodexWindow(QWidget):
    add_requested = Signal(str)

    def __init__(self, data, options, parent=None):
        """`options`: função que devolve as Options atuais do modo Produtos."""
        super().__init__(parent, Qt.Window)
        self._options_of, self.options = options, options()
        self._data, self.index = data, CodexIndex.of(data)
        self.history, self.position = [], -1
        self.detail, self.origin, self._syncing = None, None, False
        self.setWindowTitle("Codex")
        self._build()
        self._shortcuts()
        self._pending = QTimer(self, singleShot=True, interval=0)
        self._pending.timeout.connect(self.refresh)
        screen = self.screen().availableGeometry()
        self.resize(min(theme.px(1100), 1280, screen.width() - 32),
                    min(theme.px(640), 640, screen.height() - 48))
        self.categories.setCurrentRow(0)
        self._fill()
        self._placeholder()
        self._buttons()

    def _build(self):
        self.back = button("←", tr("Voltar"))
        self.forward = button("→", tr("Avançar"))
        self.back.setToolTip(tr("Voltar") + " (Alt+←)")
        self.forward.setToolTip(tr("Avançar") + " (Alt+→)")
        self.back.clicked.connect(lambda: self._step(-1))
        self.forward.clicked.connect(lambda: self._step(1))
        self.search = QLineEdit(placeholderText=tr("Procurar…"), clearButtonEnabled=True)
        self.search.setAccessibleName(tr("Procurar no Codex"))
        self.search.setMinimumHeight(theme.px(24))
        self.search.textChanged.connect(lambda _: self._fill())
        self.only = QCheckBox(tr("Só desbloqueadas"))
        self.only.setAccessibleName(tr("Só desbloqueadas"))
        self.only.setMinimumHeight(theme.px(24))
        self.only.toggled.connect(lambda _: self.refresh())
        self.categories = QListWidget()
        self.categories.setAccessibleName(tr("Categorias"))
        for category in CATEGORIES:
            item = QListWidgetItem(tr(TITLES[category]))
            item.setData(Qt.UserRole, category)
            self.categories.addItem(item)
        self.categories.currentRowChanged.connect(lambda _: self._syncing or self._fill())
        self.model = EntryModel(self)
        self.list = QListView()
        self.list.setUniformItemSizes(True)
        self.list.setIconSize(QSize(theme.px(ICON), theme.px(ICON)))
        self.list.setModel(self.model)
        self.list.setAccessibleName(tr("Entradas do Codex"))
        self.list.selectionModel().currentChanged.connect(self._chosen)
        self.list.activated.connect(self._chosen)
        self.area = QScrollArea(widgetResizable=True)
        self.area.setFocusPolicy(Qt.StrongFocus)
        self.area.setObjectName("codexDetail")
        self.area.setAccessibleName(tr("Detalhe"))
        self.area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        split = self.splitter = QSplitter(Qt.Horizontal, childrenCollapsible=False)
        for widget in (self.categories, self.list, self.area):
            split.addWidget(widget)
        split.setStretchFactor(2, 1)
        split.setSizes([theme.px(170), theme.px(270), theme.px(640)])
        bar = QHBoxLayout()
        bar.addWidget(self.back)
        bar.addWidget(self.forward)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.only)
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(split, 1)

    def _shortcuts(self):
        for keys, slot in (("Esc", self.close), ("Alt+Left", lambda: self._step(-1)),
                           ("Alt+Right", lambda: self._step(1)), ("Shift+F10", self._open_focused),
                           ("Ctrl+K", self.focus_search),
                           ("F1", self._help)):
            QShortcut(QKeySequence(keys), self).activated.connect(slot)

    @property
    def data(self):
        return self._data

    @data.setter
    def data(self, data):
        """Dados importados: índice novo e histórico limpo."""
        self._data, self.index = data, CodexIndex.of(data)
        self.history, self.position = [], -1
        self.options = self._options_of()
        self._placeholder()
        self._fill()
        self._buttons()

    def open(self, key: str = None, origin=None):
        if origin is not None and origin.window() is not self:
            self.origin = origin
        self.refresh_if_changed()
        self.show()
        self.raise_()
        self.activateWindow()
        if key:
            self.show_entry(key)
        else:
            self.focus_search()

    def focus_search(self):
        self.search.setFocus(Qt.ShortcutFocusReason)
        self.search.selectAll()

    def closeEvent(self, event):
        super().closeEvent(event)
        origin, self.origin = self.origin, None
        if origin is not None:
            try:
                origin.window().activateWindow()
                origin.setFocus(Qt.OtherFocusReason)
            except RuntimeError:
                pass

    def options_changed(self, *_):
        self._pending.start()

    def refresh_if_changed(self):
        if self._options_of() != self.options:
            self.refresh()

    def refresh(self):
        """Depois de mudar as Options, o filtro, o tema ou o tamanho do texto."""
        self.options = self._options_of()
        self.list.setIconSize(QSize(theme.px(ICON), theme.px(ICON)))
        self._fill()
        if self.position >= 0:
            self._show_detail()

    def locked_entry(self, entry, variant: str = "") -> bool:
        if variant:
            recipe = self.index.builds.get(variant)
            return bool(recipe) and self.index.recipe_locked(recipe, self.options)
        return self.index.locked(entry, self.options)

    def _fill(self):
        text = self.search.text().strip().casefold()
        locked = frozenset(k for k, e in self.index.entries.items() if self.locked_entry(e))
        found = {c: [] for c in CATEGORIES}
        for entry in self.index.entries.values():
            if text in entry.name.casefold() and not (self.only.isChecked() and entry.key in locked):
                found[entry.category].append(entry)
        current = max(0, self.categories.currentRow())
        if text and not found[CATEGORIES[current]]:
            current = next((i for i, c in enumerate(CATEGORIES) if found[c]), current)
        self._syncing = True
        for row, category in enumerate(CATEGORIES):
            self.categories.item(row).setText(tr(
                "{name} ({count})", name=tr(TITLES[category]), count=len(found[category])))
        self.categories.setCurrentRow(current)
        entries = sorted(found[CATEGORIES[current]], key=lambda e: (e.ammo, e.name.casefold(), e.key))
        first = next((i for i, e in enumerate(entries) if e.ammo), None)
        if first is not None:
            entries.insert(first, None)
        self.model.show(self.data, entries, locked)
        self._syncing = False
        self._select()

    def _select(self):
        if self.position < 0:
            return
        key = self.history[self.position][0]
        for row, entry in enumerate(self.model.rows):
            if entry is not None and entry.key == key:
                self._syncing = True
                index = self.model.index(row)
                self.list.setCurrentIndex(index)
                self.list.scrollTo(index)
                self._syncing = False
                return

    def _chosen(self, index, _=None):
        if not self._syncing and index.isValid():
            key = index.data(Qt.UserRole)
            if key:
                self.show_entry(key, follow=False)

    def show_entry(self, key: str, follow: bool = True):
        """Abre um item, edifício ou variante; `follow` leva a lista até lá."""
        found = self.index.entry_of.get(key)
        if found is None:
            return
        entry = self.index.entries[found]
        variant = ""
        if entry.variants:
            variant = key if key in entry.variants else next(
                (v for v in entry.variants
                 if self.data.buildings[v].get("descriptor") == key), entry.variants[0])
        state = (entry.key, variant)
        same = self.position >= 0 and self.history[self.position][0] == entry.key
        if not (same and (not follow or self.history[self.position] == state)):
            del self.history[self.position + 1:]
            self.history.append(state)
            self.position += 1
            self._show_detail()
        if follow:
            self._reveal(entry)
        self._buttons()

    def _reveal(self, entry):
        if entry.name.casefold().find(self.search.text().strip().casefold()) < 0:
            self.search.clear()
        self._syncing = True
        self.categories.setCurrentRow(CATEGORIES.index(entry.category))
        self._syncing = False
        self._fill()

    def set_variant(self, variant: str):
        self.history[self.position] = (self.history[self.position][0], variant)
        self._show_detail()
        if self.detail.variant_box:
            self.detail.variant_box.setFocus(Qt.TabFocusReason)

    def _step(self, delta: int):
        target = self.position + delta
        if 0 <= target < len(self.history):
            self.position = target
            self._show_detail()
            self._reveal(self.index.entries[self.history[target][0]])
            self._buttons()

    def _buttons(self):
        self.back.setEnabled(self.position > 0)
        self.forward.setEnabled(self.position < len(self.history) - 1)

    def _replace(self, widget):
        focused = QApplication.focusWidget()
        old = self.area.takeWidget()
        inside = old is not None and focused is not None and old.isAncestorOf(focused)
        if old is not None:
            old.hide()
            old.deleteLater()
        self.area.setWidget(widget)
        if inside:
            self.area.setFocus(Qt.TabFocusReason)

    def _placeholder(self):
        self.detail = None
        hint = label(tr("Escolhe uma entrada da lista."), "muted")
        hint.setAlignment(Qt.AlignCenter)
        self._replace(hint)

    def _show_detail(self):
        key, variant = self.history[self.position]
        self.detail = Detail(self, self.index.entries[key], variant)
        self._replace(self.detail)

    def _help(self):
        if hasattr(self.parent(), "show_shortcuts"):
            self.parent().show_shortcuts()

    def _open_focused(self):
        widget = self.focusWidget()
        if widget is self.list:
            self._chosen(self.list.currentIndex())
        elif widget is not None and widget.property("codex_key"):
            self.show_entry(widget.property("codex_key"))
