"""Peças comuns da interface."""
from PySide6.QtCore import QEvent, QObject, Qt
from PySide6.QtGui import QValidator
from PySide6.QtWidgets import (QComboBox, QFrame, QLabel, QLineEdit, QScrollArea, QSpinBox, QStyle,
                               QVBoxLayout, QWidget)

from ..settings import AUTO_DEPTH, MIN_DEPTH


class DepthSpin(QSpinBox):
    """Comprimento por andar: 0 (automático) ou a partir do mínimo; 1 a 3 não existem."""

    def __init__(self, maximum: int):
        super().__init__(minimum=AUTO_DEPTH, maximum=maximum)
        self._invalid = {str(n) for n in range(AUTO_DEPTH + 1, MIN_DEPTH)}

    def stepBy(self, steps):
        value = self.value() + steps
        if AUTO_DEPTH < value < MIN_DEPTH:
            value = MIN_DEPTH if steps > 0 else AUTO_DEPTH
        self.setValue(value)

    def validate(self, text, position):
        if text.strip() in self._invalid:     # pode ser o início de «12»
            return QValidator.Intermediate, text, position
        return super().validate(text, position)

    def fixup(self, text):
        return str(MIN_DEPTH) if text.strip() in self._invalid else text


class _FocusedWheel(QObject):
    """A roda só altera o campo que tem o foco; senão desloca a página."""

    def eventFilter(self, widget, event):
        if event.type() == QEvent.Wheel and not widget.hasFocus():
            event.ignore()
            return True
        return False


_wheel = None


def wheel_needs_focus(widget) -> None:
    global _wheel
    _wheel = _wheel or _FocusedWheel()
    widget.setFocusPolicy(Qt.StrongFocus)
    widget.installEventFilter(_wheel)


def label(text: str, name: str = "") -> QLabel:
    widget = QLabel(text, wordWrap=True)
    widget.setObjectName(name)
    return widget


def card() -> QFrame:
    frame = QFrame()
    frame.setObjectName("card")
    return frame


def combo(options: list, current) -> QComboBox:
    """options: [(texto, valor)]."""
    box = QComboBox()
    for text, value in options:
        box.addItem(text, value)
    box.setCurrentIndex(max(0, box.findData(current)))
    return box


def scroll(kind=QScrollArea) -> tuple:
    """Área com deslocamento e o layout vertical onde se põe o conteúdo."""
    area, body = kind(widgetResizable=True), QWidget()
    layout = QVBoxLayout(body)
    layout.addStretch()
    area.setWidget(body)
    return area, layout


def clear(layout) -> None:
    while layout.count() > 1:
        item = layout.takeAt(0)
        if item.widget():
            item.widget().hide()
            item.widget().deleteLater()


def checked(edit, problem, hint: str = ""):
    """Contorna o campo a vermelho enquanto `problem(texto)` disser o que está mal."""
    mark = None            # o erro não se vê só pela cor: há também um sinal de aviso

    def update(text):
        nonlocal mark
        found = problem(text)
        message = found[0].upper() + found[1:] if found else ""
        if found and mark is None:
            icon = edit.style().standardIcon(QStyle.SP_MessageBoxWarning)
            mark = edit.addAction(icon, QLineEdit.TrailingPosition)
        if mark is not None:
            mark.setVisible(bool(found))
            mark.setToolTip(message)
        edit.setProperty("invalid", bool(found))
        edit.style().unpolish(edit)
        edit.style().polish(edit)
        edit.setToolTip(message or hint)
        edit.setAccessibleDescription(message or hint)

    edit.textChanged.connect(update)
    update(edit.text())
    return edit


def append(layout, widget) -> None:
    layout.insertWidget(layout.count() - 1, widget)
    widget.show()                # já visível, pode receber o foco
