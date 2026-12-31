"""Cálculo e desenho sem parar a janela: thread, progresso e cancelar.

`job` numera o pedido atual; o resultado de um pedido antigo ou cancelado é ignorado.
"""
from PySide6.QtWidgets import QLabel, QProgressBar, QPushButton

from .. import progress
from ..i18n import tr
from .graph_view import prepare
from .worker import Worker

PROGRESSIVE_FROM = 600       # ligações a partir das quais nada pesado corre na interface


class RenderActions:
    def _setup_render(self):
        self.job, self.workers, self.computing = 0, [], False
        self.activity, self.drawing = "", {}     # texto à esquerda; vista -> % desenhada
        self.phase = QLabel()                    # fase em curso, à direita
        self.statusBar().addPermanentWidget(self.phase)
        self.comparing = QProgressBar(minimum=0, maximum=0, textVisible=False)  # sempre a mexer
        self.comparing.setFixedWidth(120)
        self.comparing.hide()
        self.statusBar().addPermanentWidget(self.comparing)
        self.cancel_button = QPushButton(tr("Cancelar"))
        self.cancel_button.clicked.connect(self.cancel)
        self.cancel_button.hide()
        self.statusBar().addPermanentWidget(self.cancel_button)
        for name, view in (("o grafo", self.graph), ("a planta", self.plant)):
            view.progress.connect(lambda percent, name=name: self._drawing(name, percent))
            view.built.connect(self._drawn)

    def _run(self, task, on_done):
        self.job += 1
        job = self.job
        self._stop_workers()                     # o pedido anterior já não interessa
        worker = Worker(task, self)
        worker.phase.connect(lambda *found: job == self.job and self._phase(*found))
        worker.done.connect(lambda result: job == self.job and on_done(result))
        worker.failed.connect(lambda message: job == self.job and self._failed(message))
        self.workers = [w for w in self.workers if w.isRunning()] + [worker]
        self.worker = worker
        worker.start()

    def _stop_workers(self):
        for worker in self.workers:
            worker.cancelled = True

    def _phase(self, phase: str, percent=None):
        self.comparing.setVisible(phase == progress.COMPARE)
        phase = tr(phase)
        self.phase.setText(phase if percent is None else f"{phase} {percent}%")

    def _busy(self, computing: bool, message: str = ""):
        self.computing = computing
        self.activity = message
        self.drawing = {}
        self.phase.clear()
        self.comparing.hide()
        for control in (self.button, self.direction, self.view):
            control.setEnabled(not computing)
        self.cancel_button.setVisible(computing)
        if message:
            self.statusBar().showMessage(message)

    def _failed(self, message):
        self._busy(False)
        self.statusBar().showMessage(message.split("\n")[0])
        self.warn(message)

    def _drawing(self, name: str, percent: int):
        self.cancel_button.show()
        self.drawing[name] = percent
        self.statusBar().showMessage(self.activity or tr("A desenhar..."))
        self.phase.setText(tr("a desenhar ") + " · ".join(
            f"{tr(key)} {value}%" for key, value in self.drawing.items()
            if (self.graph if key == "o grafo" else self.plant).building))

    def _drawn(self):
        if not (self.computing or self.graph.building or self.plant.building):
            self.cancel_button.hide()
            self.activity, self.drawing = "", {}
            self.phase.clear()
            self.statusBar().showMessage(tr("Plano calculado"), 4000)

    def cancel(self):
        """O cálculo em curso pára no próximo ponto; o que ainda chegar é ignorado."""
        self.job += 1
        self._stop_workers()
        self.graph.cancel_build()
        self.plant.cancel_build()
        self._busy(False, tr("Cancelado. Carrega em Calcular para voltar a desenhar."))

    def redraw_graph(self):
        if not self.plan:
            return
        if len(self.plan.network.edges) <= PROGRESSIVE_FROM:
            return self.graph.show_plan(self.plan)
        self.graph.cancel_build()
        data, plan = self.data, self.plan
        downwards, simple = self.graph.downwards, self.graph.simple

        def done(prepared):
            self._busy(False)
            self.graph.show_plan(plan, prepared)

        self._busy(True, tr("A dispor o grafo..."))
        self._run(lambda: prepare(data, plan, downwards, simple), done)

    def closeEvent(self, event):
        self.job += 1
        self._stop_workers()
        self.graph.cancel_build()
        self.plant.cancel_build()
        self.hide()
        for worker in self.workers:      # destruir uma thread a correr rebentava a app
            worker.wait()
        super().closeEvent(event)
