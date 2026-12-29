"""Resolução dos ícones adaptada ao zoom."""
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QGraphicsScene

from app.ui import draw, icons, theme

app = QApplication.instance() or QApplication([])


class Data:
    def __init__(self, folder):
        self.images_dir = folder

    def image_path(self, name):
        return self.images_dir / f"{name}.png"


def make(folder):
    png = QImage(256, 256, QImage.Format_ARGB32)
    png.fill(QColor("red"))
    png.save(str(folder / "A.png"))
    return icons.pixmap(Data(folder), "A", 40)


def test_variant_grows_with_zoom_and_stops_at_native(tmp_path):
    scene = QGraphicsScene()
    item = draw.icon(scene, make(tmp_path), 0, 0)
    sides = [item.shown(z).width() for z in (0.5, 1, 2, 3, 4, 20)]
    assert sides == [40, 40, 80, 120, 160, 256]
    assert item.boundingRect().width() <= 41


def test_render_keeps_item_state(tmp_path):
    scene = QGraphicsScene()
    item = draw.icon(scene, make(tmp_path), 20, 20)
    item.setOpacity(0.35)
    out = QPixmap(160, 160)
    painter = QPainter(out)
    scene.render(painter)
    painter.end()
    assert item.opacity() == 0.35 and item.scene() is scene


def test_readable_lifts_only_dark_colours():
    assert theme.readable("#ffeda6") == "#ffeda6"
    r, g, b = (int(theme.readable("#101010")[i:i + 2], 16) for i in (1, 3, 5))
    assert (0.2126 * r + 0.7152 * g + 0.0722 * b) / 255 >= 0.35
