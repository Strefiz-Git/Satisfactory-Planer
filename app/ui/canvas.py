"""Vista gráfica com zoom, arrasto e exportação para PNG.

Cenas grandes são construídas por blocos (`build`), para a janela continuar a responder.
"""
from time import monotonic

from PySide6.QtCore import QRectF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QContextMenuEvent, QImage, QPainter
from PySide6.QtWidgets import QApplication, QGraphicsScene, QGraphicsView

from ..codex import CodexIndex
from . import codex_link, theme
from .hover import Hover

MAX_SIDE = 12000
SLICE = 0.04             # segundos de desenho seguidos antes de devolver o controlo


class Canvas(QGraphicsView):
    progress = Signal(int)       # percentagem já desenhada
    built = Signal()

    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.viewport().setMouseTracking(True)
        self.hover = Hover(self)
        self.progressive, self.building = False, False
        self._steps = None
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._slice)

    def empty(self) -> None:
        """Sem plano: nada do anterior fica à vista nem a ser consultado."""
        self.cancel_build()
        self.hover.reset()
        self.scene().clear()
        self.plan = None

    def build(self, steps) -> None:
        """`steps` desenha a cena e devolve a percentagem feita de vez em quando."""
        self.cancel_build()
        if not self.progressive:
            for _ in steps:
                pass
            self.built.emit()
            return
        self._steps, self.building = steps, True
        self.viewport().setUpdatesEnabled(False)     # não repintar a cena a meio
        self._timer.start(0)

    def cancel_build(self) -> bool:
        if not self.building:
            return False
        self._finish()
        self.hover.reset()
        self.scene().clear()
        return True

    def _finish(self) -> None:
        self._timer.stop()
        self._steps, self.building = None, False
        self.viewport().setUpdatesEnabled(True)

    def _slice(self) -> None:
        end, done = monotonic() + SLICE, 0
        try:
            while monotonic() < end:
                done = next(self._steps)
        except StopIteration:
            self._finish()
            self.built.emit()
            return
        except Exception:
            self._finish()
            raise
        self.progress.emit(done)

    def mouseMoveEvent(self, event):
        super().mouseMoveEvent(event)
        if not event.buttons() and not self.building:   # a arrastar mantém-se o destaque
            self.hover.move(event.position().toPoint())

    def leaveEvent(self, event):
        if not QApplication.mouseButtons():      # não se perde o destaque a meio de um arrasto
            self.hover.clear()
        super().leaveEvent(event)

    def hideEvent(self, event):
        self.hover.clear()
        super().hideEvent(event)

    def codex_key(self, target):
        """A classe desse alvo, se o Codex a tiver."""
        key = None if self.building else self.hover.codex.get(target)
        return key if key and key in CodexIndex.of(self.data).entry_of else None

    def contextMenuEvent(self, event):
        keyboard = event.reason() == QContextMenuEvent.Keyboard
        target = self.hover.target if keyboard or self.building else self.hover.at(event.pos())
        key = self.codex_key(target)
        if not key:
            return super().contextMenuEvent(event)
        codex_link.menu(self, event.globalPos(), key, key in self.data.producible_items())
        event.accept()

    def wheelEvent(self, event):
        factor = 1.2 if event.angleDelta().y() > 0 else 1 / 1.2
        self.scale(factor, factor)
        if not self.building:
            self.hover.move(event.position().toPoint())

    def keyPressEvent(self, event):
        """+ e - aproximam, 0 ajusta; as setas deslocam (comportamento do Qt)."""
        factor = {Qt.Key_Plus: 1.2, Qt.Key_Equal: 1.2, Qt.Key_Minus: 1 / 1.2}.get(event.key())
        if event.key() == Qt.Key_F10 and event.modifiers() & Qt.ShiftModifier:
            codex_link.open_in_codex(self, self.codex_key(self.hover.target))
        elif factor:
            self.scale(factor, factor)
        elif event.key() == Qt.Key_0:
            self.fit()
        else:
            super().keyPressEvent(event)

    def fit(self):
        bounds = self.scene().itemsBoundingRect().adjusted(-40, -40, 40, 40)
        self.scene().setSceneRect(bounds)
        self.resetTransform()
        self.fitInView(bounds, Qt.KeepAspectRatio)
        if self.transform().m11() > theme.text_scale:  # com texto maior, pode ampliar mais
            self.resetTransform()
            self.scale(theme.text_scale, theme.text_scale)

    def export_png(self, path: str) -> bool:
        if self.building:
            return False
        self.hover.clear()               # a imagem sai sempre lisa
        bounds = self.scene().itemsBoundingRect().adjusted(-40, -40, 40, 40)
        if bounds.isEmpty():
            return False
        scale = min(1.5, MAX_SIDE / max(bounds.width(), bounds.height()))
        image = QImage(int(bounds.width() * scale), int(bounds.height() * scale), QImage.Format_ARGB32)
        image.fill(QColor(theme.BG))
        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        self.scene().render(painter, QRectF(image.rect()), bounds)
        painter.end()
        return image.save(path, "PNG")
