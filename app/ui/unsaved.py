"""Alterações por guardar: o que conta e o que se pergunta.

Há alterações quando o que seria guardado (nome, produtos, modo inverso, nodes,
options e caixas da checklist) difere do que foi aberto ou guardado por último.
Desfazer a alteração à mão volta a deixar o projeto limpo.
"""
import os
from pathlib import Path

from PySide6.QtWidgets import QMessageBox


class Unsaved:
    def _state(self) -> dict:
        state = self.current_project().to_dict()
        state["checked"] = sorted(set(state["checked"]))    # a ordem dos cliques não conta
        return state

    def mark_saved(self):
        self.saved_state = self._state()

    def dirty(self) -> bool:
        return self._state() != self.saved_state

    def is_current_file(self, path: Path) -> bool:
        def key(found):
            return os.path.normcase(os.path.abspath(found))
        return self.saved_path is not None and key(path) == key(self.saved_path)

    def confirm_discard(self) -> bool:
        """True se se pode avançar sem perder trabalho que o utilizador queira."""
        if not self.dirty():
            return True
        choice = self._ask_unsaved()
        if choice == "save":
            return self.save_project()
        return choice == "discard"

    def _ask_unsaved(self) -> str:
        """"save", "discard" ou "cancel" (também ao fechar a pergunta)."""
        box = QMessageBox(QMessageBox.Question, "Alterações por guardar",
                          "O projeto tem alterações por guardar.", parent=self)
        save = box.addButton("Guardar", QMessageBox.AcceptRole)
        discard = box.addButton("Não guardar", QMessageBox.DestructiveRole)
        cancel = box.addButton("Cancelar", QMessageBox.RejectRole)
        box.setDefaultButton(save)
        box.setEscapeButton(cancel)
        box.exec()
        return {save: "save", discard: "discard"}.get(box.clickedButton(), "cancel")

    def _ask_overwrite(self, path: Path) -> bool:
        box = QMessageBox(QMessageBox.Warning, "Substituir projeto",
                          f"Já existe «{path.name}». Queres substituí-lo?", parent=self)
        replace = box.addButton("Substituir", QMessageBox.DestructiveRole)
        cancel = box.addButton("Cancelar", QMessageBox.RejectRole)
        box.setDefaultButton(cancel)
        box.setEscapeButton(cancel)
        box.exec()
        return box.clickedButton() is replace
