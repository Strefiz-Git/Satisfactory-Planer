"""Botão «Filtrar» da Planta: esconde belts e pipes, todos ou por material."""
from PySide6.QtCore import QEvent, QPointF, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QAbstractButton, QMenu, QPushButton, QScrollArea, QToolTip,
                               QVBoxLayout, QWidget, QWidgetAction)

from ..i18n import tr
from . import theme
from .icons import pixmap

EYE, PAD, INDENT, ICON = 18, 8, 16, 20
MAX_HEIGHT = 440


class Row(QAbstractButton):
    """Linha com o nome à esquerda e o olho à direita. As cores são as do tema atual."""

    def __init__(self, text, image=None):
        super().__init__()
        self.setText(str(text))
        self.image, self.shown = image, True
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_Hover)

    def sizeHint(self):
        metrics = self.fontMetrics()
        left = INDENT + ICON + PAD if self.image else 0
        return QSize(PAD + left + metrics.horizontalAdvance(self.text()) + 3 * PAD + EYE + PAD,
                     max(metrics.height(), ICON) + PAD + 2)

    def eye_rect(self) -> QRect:
        return QRect(self.width() - PAD - EYE, (self.height() - EYE) // 2, EYE, EYE)

    def set_state(self, shown, enabled, tip) -> None:
        self.shown, self.tip = shown, str(tip)
        self.setEnabled(enabled)
        self.setCursor(Qt.PointingHandCursor if enabled else Qt.ArrowCursor)
        self.setAccessibleName(f"{self.text()}: {self.tip}")
        self.update()

    def event(self, event):
        if event.type() == QEvent.ToolTip:      # a dica é a do olho
            if self.eye_rect().contains(event.pos()):
                QToolTip.showText(event.globalPos(), self.tip, self)
            else:
                QToolTip.hideText()
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Up, Qt.Key_Down):
            self.focusNextPrevChild(event.key() == Qt.Key_Down)
        elif event.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.click()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, _):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        active = self.isEnabled() and (self.underMouse() or self.hasFocus())
        if active:
            painter.setPen(QPen(QColor(theme.FOCUS), 1))
            painter.setBrush(QColor(theme.PANEL))
            painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 3, 3)
        x = PAD
        if self.image:
            x += INDENT
            painter.setOpacity(1 if self.shown else 0.4)
            painter.drawPixmap(QRect(x, (self.height() - ICON) // 2, ICON, ICON), self.image)
            painter.setOpacity(1)
            x += ICON + PAD
        font = self.font()
        font.setBold(not self.image)            # Belts e Pipes são os títulos
        painter.setFont(font)
        colour = QColor(theme.TEXT if self.shown else theme.MUTED)
        painter.setPen(colour)
        painter.drawText(self.rect().adjusted(x, 0, 0, 0), Qt.AlignVCenter, self.text())
        self._eye(painter, colour)

    def _eye(self, painter, colour) -> None:
        box = self.eye_rect()
        c = QPointF(box.center()) + QPointF(0.5, 0.5)
        half, lid = EYE / 2 - 1, EYE / 2
        path = QPainterPath(c - QPointF(half, 0))
        path.quadTo(c - QPointF(0, lid), c + QPointF(half, 0))
        path.quadTo(c + QPointF(0, lid), c - QPointF(half, 0))
        painter.setPen(QPen(colour, 1.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.setBrush(Qt.NoBrush)
        painter.drawPath(path)
        painter.setBrush(colour)
        painter.drawEllipse(c, 2.2, 2.2)
        if not self.shown:
            slash = QPointF(half - 1, half - 1)
            back = QColor(theme.CARD)           # folga à volta do risco
            painter.setPen(QPen(back, 4.5, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(c - slash, c + slash)
            painter.setPen(QPen(colour, 1.8, Qt.SolidLine, Qt.RoundCap))
            painter.drawLine(c - slash, c + slash)


class PlantFilter(QPushButton):
    def __init__(self, view):
        super().__init__()
        self.view = view
        self.off = set()        # "belt" e/ou "pipe": o tipo inteiro
        self.items = set()      # materiais escondidos um a um
        self.rows = []          # (linha, tipo, material ou None)
        self.setObjectName("plantFilter")
        menu = QMenu(self)
        menu.setObjectName("plantFilterMenu")
        menu.aboutToShow.connect(self.fill)
        self.setMenu(menu)
        self._label()

    def hides(self, item: str) -> bool:
        kind = "pipe" if self.view.data.is_fluid(item) else "belt"
        return kind in self.off or item in self.items

    def fill(self) -> None:
        menu, data, plan = self.menu(), self.view.data, self.view.plan
        menu.clear()
        self.rows = []
        used = sorted({e.item for e in plan.network.edges}, key=data.item_name) if plan else []
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        for kind, title in (("belt", tr("Belts")), ("pipe", tr("Pipes"))):
            self._row(layout, kind, None, Row(title))
            for item in used:
                if data.is_fluid(item) == (kind == "pipe"):
                    self._row(layout, kind, item,
                              Row(data.item_name(item), pixmap(data, item, ICON)))
        scroll = QScrollArea()
        scroll.setWidget(panel)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        size = panel.sizeHint()
        bar = scroll.verticalScrollBar().sizeHint().width() if size.height() > MAX_HEIGHT else 0
        scroll.setFixedSize(max(size.width() + bar, 220), min(size.height(), MAX_HEIGHT))
        box = QWidget()
        outer = QVBoxLayout(box)
        outer.setContentsMargins(4, 4, 4, 4)
        outer.setSpacing(4)
        outer.addWidget(scroll)
        everything = QPushButton(tr("Mostrar tudo"))
        everything.clicked.connect(self.reset)
        everything.clicked.connect(menu.close)
        outer.addWidget(everything)
        action = QWidgetAction(menu)
        action.setDefaultWidget(box)
        menu.addAction(action)
        self._sync()
        QTimer.singleShot(0, self.rows[0][0].setFocus)

    def _row(self, layout, kind, item, row) -> None:
        row.clicked.connect(lambda: self._toggle(kind, item))
        layout.addWidget(row)
        self.rows.append((row, kind, item))

    def _toggle(self, kind, item) -> None:
        hidden, key = (self.off, kind) if item is None else (self.items, item)
        hidden.symmetric_difference_update({key})
        self._sync()
        self._apply()

    def _sync(self) -> None:
        for row, kind, item in self.rows:
            off, alone = kind in self.off, item in self.items
            enabled = item is None or not off
            shown = not off and not alone
            if not enabled:
                tip = (tr("Escondido com todos os belts. Mostra os Belts primeiro.")
                       if kind == "belt" else
                       tr("Escondido com todos os pipes. Mostra os Pipes primeiro."))
            else:
                tip = (tr("Visível. Clica para esconder.") if shown
                       else tr("Escondido. Clica para mostrar."))
            row.set_state(shown, enabled, tip)

    def show_item(self, item: str) -> None:
        """Volta a mostrar um material; quem chama redesenha a Planta."""
        self.off.discard("pipe" if self.view.data.is_fluid(item) else "belt")
        self.items.discard(item)
        self._label()

    def reset(self) -> None:
        self.off.clear()
        self.items.clear()
        self._apply()

    def _apply(self) -> None:
        self._label()
        self.view.refresh()

    def _label(self) -> None:
        count = len(self.off) + len(self.items)
        self.setText(str(tr("Filtrar ({n})", n=count) if count else tr("Filtrar")))
