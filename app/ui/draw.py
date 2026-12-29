"""Primitivas de desenho partilhadas pelo grafo e pela planta."""
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QFont, QFontMetricsF, QPainterPath,
                           QPainterPathStroker, QPen, QPolygonF)
from PySide6.QtWidgets import QGraphicsPathItem

from . import theme
from .icons import IconItem


def box(scene, x, y, w, h, border, fill=theme.CARD, radius=5, width=2):
    path = QPainterPath()
    path.addRoundedRect(QRectF(x, y, w, h), radius, radius)
    return scene.addPath(path, QPen(QColor(border), width), QBrush(QColor(fill)))


def wrap(content, width, size, max_lines=2) -> list:
    """Reparte o texto por linhas medidas em píxeis; o que sobrar leva "…"."""
    font = QFont()
    font.setPixelSize(size)
    metrics = QFontMetricsF(font)
    lines = []
    for word in content.split():
        joined = f"{lines[-1]} {word}" if lines else word
        if lines and metrics.horizontalAdvance(joined) <= width:
            lines[-1] = joined
        else:
            lines.append(word)
    if len(lines) > max_lines:
        lines[max_lines - 1:] = [" ".join(lines[max_lines - 1:])]
    return [metrics.elidedText(line, Qt.ElideRight, width) for line in lines]


def text(scene, content, cx, cy, size=10, colour=theme.TEXT, bold=False,
         background=None, max_width=None):
    font = QFont()
    font.setPixelSize(size)
    font.setBold(bold)
    if max_width is not None:
        content = QFontMetricsF(font).elidedText(content, Qt.ElideRight, max_width)
    item = scene.addSimpleText(content, font)
    item.setBrush(QColor(colour))
    bounds = item.boundingRect()
    item.setPos(cx - bounds.width() / 2, cy - bounds.height() / 2)
    item.setZValue(3)
    if background:
        back = scene.addRect(item.sceneBoundingRect().adjusted(-3, -1, 3, 1),
                             QPen(Qt.NoPen), QBrush(QColor(background)))
        back.setZValue(2)
        item.setData(1, back)
    return item


class _Line(QGraphicsPathItem):
    """Só o traço conta para o rato; o Qt contaria também o interior do "L"."""

    def shape(self):
        stroker = QPainterPathStroker()
        stroker.setWidth(max(self.pen().widthF(), 4))
        return stroker.createStroke(self.path())


def polyline(scene, points, colour, dashed=False, width=2):
    path = QPainterPath()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    pen = QPen(QColor(colour), width)
    if dashed:
        pen.setStyle(Qt.DashLine)
    item = _Line(path)
    item.setPen(pen)
    scene.addItem(item)
    item.setZValue(-1)
    return item


def pipe(scene, points, colour, dashed=False):
    """Pipe: traço largo com o interior escuro, para se distinguir do belt."""
    item = polyline(scene, points, colour, dashed, 5)
    core = polyline(scene, points, theme.BG, False, 1.5)
    core.setZValue(-0.9)
    core.setToolTip(item.toolTip())
    return item, core


def port(scene, end, towards, colour, r=3.5):
    """Bola de porta encostada à face do cartão, do lado de fora."""
    dx, dy = towards[0] - end[0], towards[1] - end[1]
    size = abs(dx) + abs(dy) or 1
    x, y = end[0] + r * dx / size, end[1] + r * dy / size
    dot = scene.addEllipse(x - r, y - r, 2 * r, 2 * r, QPen(Qt.NoPen), QBrush(QColor(colour)))
    dot.setZValue(1)
    dot.setData(0, "port")
    return dot


def icon(scene, image, cx, cy):
    item = IconItem(image)
    scene.addItem(item)
    item.setPos(cx - image.width() / 2, cy - image.height() / 2)
    item.setZValue(2.5)
    item.setData(0, "icon")
    return item


def arrow(scene, shape, colour):
    item = scene.addPolygon(QPolygonF([QPointF(*p) for p in shape]), QPen(Qt.NoPen),
                            QBrush(QColor(colour)))
    item.setZValue(-0.5)
    return item
