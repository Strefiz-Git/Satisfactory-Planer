"""?Abrir no Codex? a partir das vistas da janela principal: rato e Shift+F10."""
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtWidgets import QMenu

from ..i18n import tr


def open_in_codex(widget, key: str) -> None:
    window = widget.window()
    if hasattr(window, "open_codex"):
        window.open_codex(key, widget)


def menu(widget, position, key: str, add: bool = False) -> QMenu:
    """O menu de contexto de um item; `position` em coordenadas globais."""
    found = QMenu(widget)
    found.addAction(tr("Abrir no Codex")).triggered.connect(lambda: open_in_codex(widget, key))
    window = widget.window()
    if add and hasattr(window, "add_to_outputs"):
        found.addAction(tr("Adicionar aos Outputs")).triggered.connect(
            lambda: window.add_to_outputs(key))
    found.setAttribute(Qt.WA_DeleteOnClose)
    found.popup(position)
    return found


class _Keys(QObject):
    def eventFilter(self, widget, event):
        if event.type() == QEvent.KeyPress and (event.key() == Qt.Key_Menu or (
                event.key() == Qt.Key_F10 and event.modifiers() & Qt.ShiftModifier)):
            open_in_codex(widget, widget.property("codex_key"))
            return True
        if event.type() == QEvent.ContextMenu:
            menu(widget, event.globalPos(), widget.property("codex_key"),
                 bool(widget.property("codex_add")))
            return True
        return False


_keys = None


def link(widget, key: str, add: bool = False) -> None:
    global _keys
    _keys = _keys or _Keys()
    widget.setProperty("codex_key", key)
    widget.setProperty("codex_add", add)
    widget.installEventFilter(_keys)
