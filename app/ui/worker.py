"""Cálculo e importação fora da thread da interface."""
from PySide6.QtCore import QThread, Signal


class Worker(QThread):
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, task, parent=None):
        super().__init__(parent)
        self.task = task

    def run(self):
        try:
            self.done.emit(self.task())
        except Exception as error:  # qualquer falha é mostrada na janela
            self.failed.emit(str(error) or type(error).__name__)
