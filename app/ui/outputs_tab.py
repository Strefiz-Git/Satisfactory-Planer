"""Separador Outputs: produtos alvo, um cartão por produto."""
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from ..i18n import tr
from ..settings import Target
from ..validation import rate_problem
from .icons import pixmap
from .item_picker import ItemPicker
from .option_help import with_info
from .widgets import append, card, checked, clear, label, scroll


class OutputsTab(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data, self.targets = data, []
        self.inverse = QCheckBox(tr("Modo inverso (produzir o máximo com os nodes)"))
        add = QPushButton(tr("Adicionar produto"))
        add.clicked.connect(self._add)
        area, self.cards = scroll()
        self.hint = label("", "muted")
        layout = QVBoxLayout(self)
        layout.addWidget(with_info("output_inverse", tr("Modo inverso"), self.inverse))
        layout.addWidget(self.hint)
        fields = QHBoxLayout()                  # um «i» por campo, não um em cada cartão
        fields.addWidget(with_info("output_product", tr("Produto")), 1)
        fields.addWidget(with_info("output_rate", tr("Quantidade por minuto")), 1)
        layout.addLayout(fields)
        layout.addWidget(area)
        layout.addWidget(add)
        self.inverse.toggled.connect(self._update_hint)
        self._update_hint()

    def _update_hint(self):
        self.hint.setText(tr("Os valores são proporções entre produtos.") if self.inverse.isChecked()
                          else tr("Quantidade pretendida de cada produto, por minuto."))

    def _add(self):
        picker = ItemPicker(self.data, self.data.producible_items(), self)
        if picker.exec() and picker.selected:
            self.targets.append(Target(picker.selected))
            self.refresh()

    def _remove(self, target):
        self.targets.remove(target)
        self.refresh()

    def set_targets(self, targets, inverse):
        self.targets = targets
        self.inverse.setChecked(inverse)
        self.refresh()

    def refresh(self):
        clear(self.cards)
        for target in self.targets:
            box = card()
            row = QHBoxLayout(box)
            image = label("")
            image.setPixmap(pixmap(self.data, target.item, 48))
            rate = checked(QLineEdit(target.rate), rate_problem)
            rate.setMaximumWidth(80)
            rate.setAccessibleName(tr("Quantidade por minuto"))
            rate.textChanged.connect(lambda text, t=target: setattr(t, "rate", text))
            remove = QPushButton(tr("Remover"))
            remove.clicked.connect(lambda _=False, t=target: self._remove(t))
            row.addWidget(image)
            row.addWidget(label(self.data.item_name(target.item)), 1)
            for widget in (rate, label("/min"), remove):
                row.addWidget(widget)
            append(self.cards, box)
