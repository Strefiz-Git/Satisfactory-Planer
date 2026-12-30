"""Cálculo e importação fora da thread da interface."""
from PySide6.QtCore import QThread, Signal

from .. import progress


class Worker(QThread):
    done = Signal(object)
    failed = Signal(str)
    phase = Signal(str, object)      # fase, percentagem ou None

    def __init__(self, task, parent=None):
        super().__init__(parent)
        self.task = task
        self.cancelled, self._last = False, None

    def _report(self, phase, percent):
        if self.cancelled:
            raise progress.Cancelled
        if (phase, percent) != self._last:
            self._last = phase, percent
            self.phase.emit(phase, percent)

    def run(self):
        try:
            with progress.listener(self._report):
                self.done.emit(self.task())
        except progress.Cancelled:
            pass
        except Exception as error:  # qualquer falha é mostrada na janela
            self.failed.emit(str(error) or type(error).__name__)
