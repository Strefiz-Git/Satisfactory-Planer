"""Separador Outputs: produtos alvo, um cartão por produto."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLineEdit, QPushButton, QVBoxLayout, QWidget

from ..i18n import tr
from ..settings import Target
from ..validation import rate_problem
from . import theme
from .codex_link import link, open_in_codex
from .icons import pixmap
from .item_picker import ItemPicker
from .option_help import with_info
from .widgets import append, card, checked, clear, label, scroll


class OutputsTab(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data, self.targets = data, []
        # Título curto: o texto longo não pode obrigar a janela a crescer além de 1280 px
        # com texto grande; a explicação completa está no «i» e em self.hint.
        self.inverse = QCheckBox(tr("Modo inverso"))
        add = self.add_button = QPushButton(tr("Adicionar produto"))
        add.setAutoDefault(True)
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
            self.rates[-1].setFocus(Qt.TabFocusReason)

    def _remove(self, target):
        index = self.targets.index(target)
        self.targets.remove(target)
        self.refresh()
        found = self.removers[min(index, len(self.removers) - 1)] if self.removers else self.add_button
        found.setFocus(Qt.TabFocusReason)

    def set_targets(self, targets, inverse):
        self.targets = targets
        self.inverse.setChecked(inverse)
        self.refresh()

    def refresh(self):
        clear(self.cards)
        self.rates, self.removers = [], []
        for target in self.targets:
            box = card()
            row = QHBoxLayout(box)
            image = label("")
            image.setPixmap(pixmap(self.data, target.item, 48))
            rate = checked(QLineEdit(target.rate), rate_problem)
            rate.setMaximumWidth(theme.px(90))
            product = self.data.item_name(target.item)
            rate.setAccessibleName(tr("Quantidade por minuto de {name}", name=product))
            rate.textChanged.connect(lambda text, t=target: setattr(t, "rate", text))
            remove = QPushButton(tr("Remover"))
            remove.clicked.connect(lambda _=False, t=target: self._remove(t))
            remove.setAccessibleName(tr("Remover {name}", name=product))
            remove.setAutoDefault(True)
            codex = QPushButton("Codex")
            codex.setAccessibleName(f"{tr('Abrir no Codex')}: {product}")
            codex.setToolTip(tr("Abrir no Codex"))
            codex.setAutoDefault(True)
            codex.clicked.connect(lambda _=False, b=codex, i=target.item: open_in_codex(b, i))
            link(image, target.item)
            link(codex, target.item)
            self.rates.append(rate)
            self.removers.append(remove)
            row.addWidget(image)
            row.addWidget(label(self.data.item_name(target.item)), 1)
            for widget in (rate, label("/min"), codex, remove):
                row.addWidget(widget)
            append(self.cards, box)
