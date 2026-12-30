"""Ações de ficheiro da janela principal: projetos, exportações e importação."""
from pathlib import Path

from PySide6.QtWidgets import QFileDialog, QMessageBox

from .. import defaults, export_text, importer, paths, projects
from ..data_loader import GameData
from ..settings import Project
from .defaults_dialog import DefaultsDialog


class FileActions:
    def warn(self, message: str):
        QMessageBox.warning(self, "Aviso", message)

    def _folder(self) -> Path:
        folder = paths.resolve("projects_dir")
        folder.mkdir(parents=True, exist_ok=True)
        return folder

    def load_into_ui(self, project: Project):
        self.project, self.saved_path = project, None
        self.steps.clear()               # as caixas do projeto anterior já não contam
        self.name.setText(project.name)
        self.outputs.set_targets(project.targets, project.inverse)
        self.inputs.set_nodes(project.nodes)
        self.options.set_options(project.options)
        self.mark_saved()

    def new_project(self):
        if not self.confirm_discard():
            return
        self.load_into_ui(Project(options=defaults.load()))
        self.from_file = False

    def edit_defaults(self):
        old = defaults.load()
        dialog = DefaultsDialog(self.data, old, self)
        if dialog.exec():
            self.apply_defaults(old, dialog.options())

    def apply_defaults(self, old, new):
        try:
            defaults.save(new)
        except OSError as error:
            return self.warn(f"Não foi possível guardar as predefinições: {error}")
        clean = not self.dirty()
        # um projeto novo com as Options intactas passa a usar os novos valores
        if not self.from_file and self.options.options() == old:
            self.options.set_options(new)
            if clean:
                self.mark_saved()
        self.statusBar().showMessage("Predefinições guardadas", 4000)

    def open_project(self):
        if not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Abrir projeto", str(self._folder()),
                                              "Projetos (*.json)")
        if not path:
            return
        try:
            self.load_into_ui(projects.load(path))
            self.from_file, self.saved_path = True, Path(path)
        except (OSError, ValueError, TypeError) as error:
            self.warn(f"Não foi possível abrir o projeto: {error}")
            return
        if self.project.targets:
            self.calculate()

    def save_project(self) -> bool:
        """False se não ficou guardado (cancelado ou erro)."""
        project = self.current_project()
        try:
            path = projects.project_path(project.name)
            if path.exists() and not self.is_current_file(path) and not self._ask_overwrite(path):
                return False
            projects.save(project, path)
        except OSError as error:
            self.warn(f"Não foi possível guardar: {error}")
            return False
        self.from_file, self.saved_path = True, path
        self.mark_saved()
        self.statusBar().showMessage(f"Guardado em {path}", 4000)
        return True

    def _ask_save(self, title: str, suffix: str) -> str:
        start = self._folder() / f"{projects.project_path(self.current_project().name).stem}.{suffix}"
        path, _ = QFileDialog.getSaveFileName(self, title, str(start), f"*.{suffix}")
        return path

    def export_png(self):
        if not self.plan:
            return self.warn("Calcula o plano primeiro.")
        view = self.plant if self.results.currentIndex() == 2 else self.graph
        if view.building:
            return self.warn("Espera que o desenho acabe.")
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
        if not self.confirm_discard():
            return
        path, _ = QFileDialog.getOpenFileName(self, "Escolhe o en-US.json", "", "JSON (*.json)")
        if not path:
            return
        self.statusBar().showMessage("A importar os dados")

        def done(_):
            self.data = GameData()
            QMessageBox.information(self, "Importação", "Dados importados. Reinicia a aplicação.")

        self._run(lambda: importer.import_docs(path), done)
