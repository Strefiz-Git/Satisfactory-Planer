"""Vista gráfica com zoom, arrasto e exportação para PNG."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView

from . import theme

MAX_SIDE = 12000


class Canvas(QGraphicsView):
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)

    def wheelEvent(self, event):
        factor = 1.2 if event.angleDelta().y() > 0 else 1 / 1.2
        self.scale(factor, factor)

    def fit(self):
        bounds = self.scene().itemsBoundingRect().adjusted(-40, -40, 40, 40)
        self.scene().setSceneRect(bounds)
        self.resetTransform()
        self.fitInView(bounds, Qt.KeepAspectRatio)
        if self.transform().m11() > 1:
            self.resetTransform()

    def export_png(self, path: str) -> bool:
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
