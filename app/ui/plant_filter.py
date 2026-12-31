"""Botão «Filtrar» da Planta: esconde belts e pipes, todos ou por material."""
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMenu, QToolButton

from ..i18n import tr
from .icons import pixmap


class _Menu(QMenu):
    """Fica aberto ao clicar numa caixa, para escolher várias de seguida."""

    def mouseReleaseEvent(self, event):
        action = self.activeAction()
        if action and action.isCheckable() and action.isEnabled():
            action.trigger()
        else:
            super().mouseReleaseEvent(event)


class PlantFilter(QToolButton):
    def __init__(self, view):
        super().__init__()
        self.view = view
        self.off = set()        # "belt" e/ou "pipe": o tipo inteiro
        self.items = set()      # materiais escondidos um a um
        menu = _Menu(self)
        menu.aboutToShow.connect(self.fill)
        self.setMenu(menu)
        self.setPopupMode(QToolButton.InstantPopup)
        self._label()

    def hides(self, item: str) -> bool:
        kind = "pipe" if self.view.data.is_fluid(item) else "belt"
        return kind in self.off or item in self.items

    def fill(self) -> None:
        menu, data, plan = self.menu(), self.view.data, self.view.plan
        menu.clear()
        used = sorted({e.item for e in plan.network.edges}, key=data.item_name) if plan else []
        for kind, name, title in (("belt", tr("Belts"), tr("Belts por material")),
                                  ("pipe", tr("Pipes"), tr("Pipes por material"))):
            self._check(menu, name, kind not in self.off, self.off, kind)
            found = [i for i in used if data.is_fluid(i) == (kind == "pipe")]
            if found:
                sub = _Menu(str(title), menu)
                menu.addMenu(sub)
                sub.setEnabled(kind not in self.off)
                for item in found:
                    action = self._check(sub, data.item_name(item), item not in self.items,
                                         self.items, item)
                    action.setIcon(QIcon(pixmap(data, item, 20)))
        menu.addSeparator()
        menu.addAction(str(tr("Mostrar tudo")), self.reset)

    def _check(self, menu, text, shown, hidden, key):
        action = menu.addAction(str(text))
        action.setCheckable(True)
        action.setChecked(shown)
        action.toggled.connect(lambda on: self._toggle(hidden, key, on))
        return action

    def _toggle(self, hidden, key, shown) -> None:
        hidden.discard(key) if shown else hidden.add(key)
        for action in self.menu().actions():     # o submenu segue a caixa do tipo
            if action.menu():
                kind = "pipe" if action.text() == str(tr("Pipes por material")) else "belt"
                action.menu().setEnabled(kind not in self.off)
        self._apply()

    def reset(self) -> None:
        self.off.clear()
        self.items.clear()
        self._apply()

    def _apply(self) -> None:
        self._label()
        self.view.refresh()

    def _label(self) -> None:
        count = len(self.off) + len(self.items)
        self.setText(str(tr("Filtrar ({n})", n=count) if count else tr("Filtrar")))
