"""Diálogo «Predefinições»: as Options de partida de todos os projetos novos."""
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QMessageBox, QVBoxLayout

from ..i18n import tr
from ..settings import Options
from ..validation import multiplier_problem
from . import theme
from .options_tab import OptionsTab

NOTE = ("Valores de partida dos projetos novos. Cada projeto pode alterar as suas Options; "
        "os projetos já guardados mantêm as deles.")


def dialog_size(width: int, height: int, scale: float = 1) -> tuple:
    """480 × 760 (mais com texto maior), ou menos se o ecrã não chegar."""
    return min(round(480 * scale), width - 32), min(round(760 * scale), height - 48)


class DefaultsDialog(QDialog):
    def __init__(self, data, current: Options, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("Predefinições"))
        area = self.screen().availableGeometry()
        self.resize(*dialog_size(area.width(), area.height(), theme.text_scale))
        self.tab = OptionsTab(data)
        self.tab.import_button.parentWidget().hide()  # importar dados não é um default
        self.tab.set_options(current)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel
                                   | QDialogButtonBox.RestoreDefaults)
        buttons.button(QDialogButtonBox.Save).setText(tr("Guardar"))
        buttons.button(QDialogButtonBox.Cancel).setText(tr("Cancelar"))
        reset = buttons.button(QDialogButtonBox.RestoreDefaults)
        reset.setText(tr("Repor de origem"))
        reset.clicked.connect(lambda: self.tab.set_options(Options()))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        note = QLabel(tr(NOTE))
        note.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.addWidget(note)
        layout.addWidget(self.tab)
        layout.addWidget(buttons)

    def options(self) -> Options:
        return self.tab.options()

    def accept(self):
        chosen = self.options()
        if multiplier_problem(chosen.cost_multiplier) or multiplier_problem(chosen.energy_multiplier):
            QMessageBox.warning(self, tr("Aviso"),
                                tr("Os multiplicadores têm de ser números maiores que 0, por exemplo 1 ou 1,5."))
            return
        super().accept()
