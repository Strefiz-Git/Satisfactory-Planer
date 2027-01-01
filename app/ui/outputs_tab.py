"""Separador Outputs: produtos alvo, um cartão por produto."""
from PySide6.QtCore import QEvent, QSize, Qt, QTimer
from PySide6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout,
                               QScrollArea, QWidget)

from ..i18n import tr
from ..settings import Target
from ..validation import rate_problem
from . import theme
from .codex_link import link, open_in_codex
from .icons import pixmap
from .item_picker import ItemPicker
from .option_help import with_info
from .widgets import append, card, checked, clear, label, scroll


CARD_MARGIN = 8


class _CardArea(QScrollArea):
    """Nunca fica mais estreita do que os cartões: o painel alarga em vez de cortar botões."""

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        if not self.widget():
            return hint
        needed = (self.widget().minimumSizeHint().width() + 2 * self.frameWidth()
                  + self.verticalScrollBar().sizeHint().width())
        return QSize(max(hint.width(), needed), hint.height())

    def eventFilter(self, watched, event):
        if watched is self.widget() and event.type() == QEvent.LayoutRequest:
            # mudaram os cartões ou o texto; avisar depois de a lista se rearranjar,
            # senão o divisor não alarga o painel
            QTimer.singleShot(0, self.updateGeometry)
        return super().eventFilter(watched, event)


def _size_rate(rate) -> None:
    rate.setMinimumWidth(theme.px(64))          # «123,75» tem de se ler inteiro
    rate.setMaximumWidth(theme.px(90))


class OutputsTab(QWidget):
    def __init__(self, data):
        super().__init__()
        self.data, self.targets = data, []
        self.rates, self.removers = [], []
        # Título curto: o texto longo não pode obrigar a janela a crescer além de 1280 px
        # com texto grande; a explicação completa está no «i» e em self.hint.
        self.inverse = QCheckBox(tr("Modo inverso"))
        add = self.add_button = QPushButton(tr("Adicionar produto"))
        add.setAutoDefault(True)
        add.clicked.connect(self._add)
        area, self.cards = scroll(_CardArea)
        self.hint = label("", "muted")
        layout = QVBoxLayout(self)
        layout.addWidget(with_info("output_inverse", tr("Modo inverso"), self.inverse))
        layout.addWidget(self.hint)
        fields = QVBoxLayout()                  # um «i» por campo, não um em cada cartão
        fields.addWidget(with_info("output_product", tr("Produto")))
        fields.addWidget(with_info("output_rate", tr("Quantidade por minuto")))
        # alinhados com o conteúdo dos cartões (margem da lista + contorno + margem do cartão)
        inset = area.frameWidth() + self.cards.contentsMargins().left() + 1 + CARD_MARGIN
        fields.setContentsMargins(inset, 0, 0, 0)
        layout.addLayout(fields)
        layout.addWidget(area)
        layout.addWidget(add)
        self.inverse.toggled.connect(self._update_hint)
        self._update_hint()

    def changeEvent(self, event):
        if event.type() == QEvent.StyleChange:     # mudou o tamanho do texto
            for rate in getattr(self, "rates", []):
                _size_rate(rate)
        super().changeEvent(event)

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
            rows = QVBoxLayout(box)           # duas linhas, para caber num painel estreito
            rows.setContentsMargins(CARD_MARGIN, CARD_MARGIN, CARD_MARGIN, CARD_MARGIN)
            title, controls = QHBoxLayout(), QHBoxLayout()
            rows.addLayout(title)
            rows.addLayout(controls)
            image = label("")
            image.setPixmap(pixmap(self.data, target.item, 48))
            rate = checked(QLineEdit(target.rate), rate_problem)
            _size_rate(rate)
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
            title.addWidget(image)
            title.addWidget(label(product), 1)
            controls.addWidget(rate, 1)
            controls.addWidget(QLabel("/min"))       # sem quebra de linha
            controls.addStretch()
            controls.addWidget(codex)
            controls.addWidget(remove)
            append(self.cards, box)
