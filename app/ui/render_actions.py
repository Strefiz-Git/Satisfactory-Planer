"""Cálculo e desenho sem parar a janela: thread, progresso e cancelar.

`job` numera o pedido atual; o resultado de um pedido antigo ou cancelado é ignorado.
"""
from PySide6.QtWidgets import QPushButton

from .graph_view import prepare
from .worker import Worker

PROGRESSIVE_FROM = 600       # ligações a partir das quais nada pesado corre na interface


class RenderActions:
    def _setup_render(self):
        self.job, self.workers, self.computing = 0, [], False
        self.cancel_button = QPushButton("Cancelar")
        self.cancel_button.clicked.connect(self.cancel)
        self.cancel_button.hide()
        self.statusBar().addPermanentWidget(self.cancel_button)
        for view in (self.graph, self.plant):
            view.progress.connect(self._drawing)
            view.built.connect(self._drawn)

    def _run(self, task, on_done):
        self.job += 1
        job = self.job
        worker = Worker(task, self)
        worker.done.connect(lambda result: job == self.job and on_done(result))
        worker.failed.connect(lambda message: job == self.job and self._failed(message))
        self.workers = [w for w in self.workers if w.isRunning()] + [worker]
        self.worker = worker
        worker.start()

    def _busy(self, computing: bool, message: str = ""):
        self.computing = computing
        for control in (self.button, self.direction, self.view):
            control.setEnabled(not computing)
        self.cancel_button.setVisible(computing)
        if message:
            self.statusBar().showMessage(message)

    def _failed(self, message):
        self._busy(False)
        self.statusBar().showMessage(message)
        self.warn(message)

    def _drawing(self, percent: int):
        self.cancel_button.show()
        self.statusBar().showMessage(f"A desenhar: {percent}%")

    def _drawn(self):
        if not (self.computing or self.graph.building or self.plant.building):
            self.cancel_button.hide()
            self.statusBar().showMessage("Plano calculado", 4000)

    def cancel(self):
        """O cálculo em curso acaba em segundo plano, mas o resultado é ignorado."""
        self.job += 1
        self.graph.cancel_build()
        self.plant.cancel_build()
        self._busy(False, "Cancelado. Carrega em Calcular para voltar a desenhar.")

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

        self._busy(True, "A dispor o grafo")
        self._run(lambda: prepare(data, plan, downwards, simple), done)

    def closeEvent(self, event):
        self.job += 1
        self.graph.cancel_build()
        self.plant.cancel_build()
        self.hide()
        for worker in self.workers:      # destruir uma thread a correr rebentava a app
            worker.wait()
        super().closeEvent(event)
