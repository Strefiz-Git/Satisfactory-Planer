"""Imagens de images/<ClassName>.png, com um ícone de iniciais quando faltam."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPixmap

_cache: dict = {}


def pixmap(data, class_name: str, size=48) -> QPixmap:
    key = (str(data.images_dir), class_name, size)
    if key in _cache:
        return _cache[key]
    path = data.image_path(class_name)
    image = QPixmap(str(path)) if path else QPixmap()
    if image.isNull():
        image = _placeholder(data, class_name, size)
    else:
        image = image.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    _cache[key] = image
    return image


def _placeholder(data, class_name: str, size: int) -> QPixmap:
    name = data.buildings.get(class_name, {}).get("name") or data.item_name(class_name)
    initials = "".join(word[0] for word in name.split()[:2]).upper()
    image = QPixmap(size, size)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(QColor.fromHsv(sum(map(ord, class_name)) % 360, 90, 120))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(0, 0, size, size, 6, 6)
    painter.setPen(QColor("white"))
    font = QFont()
    font.setPixelSize(max(8, size // 3))
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(image.rect(), Qt.AlignCenter, initials)
    painter.end()
    return image


def junction_icon(kind, links, smart=False) -> str:
    if kind == "pipe_junction":
        return f"Build_PipelineJunction_{'T' if links <= 3 else 'Cross'}_C"
    if kind == "merger":
        return "Build_ConveyorAttachmentMerger_C"
    return f"Build_ConveyorAttachmentSplitter{'Smart' if smart else ''}_C"
