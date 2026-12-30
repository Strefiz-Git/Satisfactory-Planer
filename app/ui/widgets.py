"""Peças comuns da interface."""
from PySide6.QtWidgets import QComboBox, QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget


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


def scroll() -> tuple:
    """Área com deslocamento e o layout vertical onde se põe o conteúdo."""
    area, body = QScrollArea(widgetResizable=True), QWidget()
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
    def update(text):
        found = problem(text)
        edit.setStyleSheet("border: 1px solid #ff6b6b;" if found else "")
        edit.setToolTip(found[0].upper() + found[1:] if found else hint)

    edit.textChanged.connect(update)
    update(edit.text())
    return edit


def append(layout, widget) -> None:
    layout.insertWidget(layout.count() - 1, widget)
