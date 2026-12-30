"""Importar o en-US.json e passar a usar os dados novos sem reiniciar."""
from PySide6.QtWidgets import QFileDialog, QMessageBox, QToolBar

from .. import data_reload, importer
from ..data_loader import GameData
from . import icons
from .worker import Worker


class DataActions:
    def import_data(self):
        if not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Escolhe o en-US.json", "", "JSON (*.json)")
        if not path:
            return
        if self.computing:
            self.cancel()
        self._lock(True)                 # nada calcula com os dados a meio de serem escritos
        self.statusBar().showMessage("A importar os dados...")
        worker = Worker(lambda: importer.import_docs(path), self)
        worker.done.connect(lambda _: self._imported())
        worker.failed.connect(self._import_failed)
        self.workers.append(worker)      # fechar a janela espera por ele
        worker.start()

    def _lock(self, locked: bool):
        for widget in (self.centralWidget(), *self.findChildren(QToolBar)):
            widget.setEnabled(not locked)

    def _import_failed(self, message: str):
        self._lock(False)
        self.statusBar().clearMessage()
        self.warn(f"A importação falhou: {message}")

    def _imported(self):
        try:
            data = GameData()
        except (OSError, ValueError, KeyError) as error:
            return self._import_failed(f"os dados novos não se conseguem ler ({error}). "
                                       "A app continua com os anteriores.")
        self._lock(False)
        removed = self.reload_data(data)
        message = "Dados importados."
        if removed:
            message += ("\n\nDeixaram de existir nos dados novos e foram retirados do projeto "
                        "(o ficheiro guardado não mudou):\n" + "\n".join(removed))
        QMessageBox.information(self, "Importação", message)
        if self.project.targets:
            self.calculate()

    def reload_data(self, data) -> list:
        """Troca os dados em toda a janela; devolve o que saiu do projeto."""
        clean = not self.dirty()
        project = self.current_project()
        removed = data_reload.prune(data, project)
        self.data = data
        icons.clear()
        self.cancel()                    # o plano anterior refere os dados antigos
        for view in (self.outputs, self.inputs, self.options, self.summary,
                     self.graph, self.plant):
            view.data = data
        self.plan = self.checklist = None
        self.summary.empty()
        self.graph.empty()
        self.plant.empty()
        self.steps.clear()
        self.floors.blockSignals(True)
        self.floors.clear()
        self.floors.blockSignals(False)
        self.outputs.set_targets(project.targets, project.inverse)
        self.inputs.set_nodes(project.nodes)
        self.options.reload(project.options)
        if clean and not removed:
            self.mark_saved()
        self.statusBar().showMessage("Dados atualizados", 4000)
        return removed
