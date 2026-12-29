"""Imagens de images/<ClassName>.png, com um ícone de iniciais quando faltam."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPixmap

_cache: dict = {}
_sources: dict = {}                     # PNG já sem a margem transparente
_VISIBLE = bytes(255 if a > 8 else 0 for a in range(256))


def trim(image: QPixmap) -> QPixmap:
    """Recorta, só em memória, a margem transparente à volta do desenho."""
    alpha = image.toImage().convertToFormat(QImage.Format_Alpha8)
    width, height, stride = alpha.width(), alpha.height(), alpha.bytesPerLine()
    raw = bytes(alpha.constBits()).translate(_VISIBLE)
    rows = [raw[y * stride:y * stride + width] for y in range(height)]
    used = [y for y, row in enumerate(rows) if any(row)]
    if not used:
        return image
    left = min(width - len(rows[y].lstrip(b"\0")) for y in used)
    right = max(len(rows[y].rstrip(b"\0")) for y in used)
    return image.copy(left, used[0], right - left, used[-1] - used[0] + 1)


def _source(path) -> QPixmap:
    if path not in _sources:
        image = QPixmap(str(path))
        _sources[path] = image if image.isNull() else trim(image)
    return _sources[path]


def pixmap(data, class_name: str, size=48) -> QPixmap:
    key = (str(data.images_dir), class_name, size)
    if key in _cache:
        return _cache[key]
    path = data.image_path(class_name)
    image = _source(path) if path else QPixmap()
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
