"""Diálogo «Predefinições»: as Options de partida de todos os projetos novos."""
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QMessageBox, QVBoxLayout

from ..settings import Options, to_fraction
from .options_tab import OptionsTab

NOTE = ("Valores de partida dos projetos novos. Cada projeto pode alterar as suas Options; "
        "os projetos já guardados mantêm as deles.")


def _positive(value: str) -> bool:
    try:
        return to_fraction(value) > 0
    except (ValueError, ZeroDivisionError):
        return False


class DefaultsDialog(QDialog):
    def __init__(self, data, current: Options, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Predefinições")
        self.resize(480, 760)
        self.tab = OptionsTab(data)
        self.tab.import_button.parentWidget().hide()  # importar dados não é um default
        self.tab.set_options(current)
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel
                                   | QDialogButtonBox.RestoreDefaults)
        buttons.button(QDialogButtonBox.Save).setText("Guardar")
        buttons.button(QDialogButtonBox.Cancel).setText("Cancelar")
        reset = buttons.button(QDialogButtonBox.RestoreDefaults)
        reset.setText("Repor de origem")
        reset.clicked.connect(lambda: self.tab.set_options(Options()))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        note = QLabel(NOTE)
        note.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.addWidget(note)
        layout.addWidget(self.tab)
        layout.addWidget(buttons)

    def options(self) -> Options:
        return self.tab.options()

    def accept(self):
        chosen = self.options()
        if not (_positive(chosen.cost_multiplier) and _positive(chosen.energy_multiplier)):
            QMessageBox.warning(self, "Aviso", "Os multiplicadores têm de ser números maiores "
                                               "que 0, por exemplo 1 ou 1,5.")
            return
        super().accept()
