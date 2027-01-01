"""Aviso quando o pedido mudou e os resultados à vista são do cálculo anterior."""
from dataclasses import asdict

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QLabel

from ..i18n import tr

EVERY = 300          # ms; comparar o pedido apanha todas as formas de o mudar


class StaleActions:
    def _setup_stale(self):
        self.planned = self.requested = None        # pedido do plano à vista e do cálculo em curso
        self.stale = QLabel(tr("Mudaste o pedido. Carrega em Calcular para atualizar."))
        self.stale.setObjectName("warning")
        self.stale.setWordWrap(True)
        self.stale.setVisible(False)
        layout = self.button.parentWidget().layout()
        layout.insertWidget(layout.indexOf(self.button), self.stale)
        timer = QTimer(self)
        timer.timeout.connect(self.check_stale)
        timer.start(EVERY)

    def request(self) -> tuple:
        """O que entra no cálculo: o nome e as caixas marcadas não contam."""
        return ([asdict(t) for t in self.outputs.targets], self.outputs.inverse.isChecked(),
                [asdict(n) for n in self.inputs.nodes], asdict(self.options.options()))

    def check_stale(self):
        stale = (self.plan is not None and not self.computing
                 and self.request() != self.planned)
        if stale != self.stale.isHidden():          # já está como deve
            return
        self.stale.setVisible(stale)
        if self.mode.currentData() == "products" and not self.computing:
            message = tr("Resultados desatualizados") if stale else (
                tr("Plano calculado") if self.plan else "")
            self.statusBar().showMessage(message)
