"""Ações de ficheiro da janela principal: projetos, exportações e importação."""
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from .. import export_text, importer, paths, projects
from ..data_loader import GameData
from ..settings import Project


class FileActions:
    def warn(self, message: str):
        QMessageBox.warning(self, "Aviso", message)

    def _folder(self) -> Path:
        folder = paths.resolve("projects_dir")
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def load_into_ui(self, project: Project):
        self.project = project
        self.name.setText(project.name)
        self.outputs.set_targets(project.targets, project.inverse)
        self.inputs.set_nodes(project.nodes)
        self.options.set_options(project.options)

    def new_project(self):
        self.load_into_ui(Project())

    def open_project(self):
        path, _ = QFileDialog.getOpenFileName(self, "Abrir projeto", str(self._folder()),
                                              "Projetos (*.json)")
        if not path:
            return
        try:
            self.load_into_ui(projects.load(path))
        except (OSError, ValueError, TypeError) as error:
            self.warn(f"Não foi possível abrir o projeto: {error}")
            return
        if self.project.targets:
            self.calculate()

    def save_project(self):
        try:
            path = projects.save(self.current_project())
            self.statusBar().showMessage(f"Guardado em {path}", 4000)
        except OSError as error:
            self.warn(f"Não foi possível guardar: {error}")

    def _ask_save(self, title: str, suffix: str) -> str:
        start = self._folder() / f"{projects.project_path(self.current_project().name).stem}.{suffix}"
        path, _ = QFileDialog.getSaveFileName(self, title, str(start), f"*.{suffix}")
        return path

    def export_png(self):
        if not self.plan:
            return self.warn("Calcula o plano primeiro.")
        view = self.plant if self.results.currentIndex() == 2 else self.graph
        path = self._ask_save("Exportar PNG", "png")
        if path and not view.export_png(path):
            self.warn("Não foi possível exportar a imagem.")

    def export_text(self):
        if not self.plan:
            return self.warn("Calcula o plano primeiro.")
        path = self._ask_save("Exportar texto", "txt")
        if path:
            text = export_text.as_text(self.data, self.project, self.plan, self.checklist)
            Path(path).write_text(text, encoding="utf-8")

    def import_data(self):
        path, _ = QFileDialog.getOpenFileName(self, "Escolhe o en-US.json", "", "JSON (*.json)")
        if not path:
            return
        self.statusBar().showMessage("A importar os dados")

        def done(_):
            self.data = GameData()
            QMessageBox.information(self, "Importação", "Dados importados. Reinicia a aplicação.")

        self._run(lambda: importer.import_docs(path), done)
