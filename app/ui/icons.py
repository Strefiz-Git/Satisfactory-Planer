"""Imagens de images/<ClassName>.png, com um ícone de iniciais quando faltam."""
from collections import OrderedDict

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QGraphicsPixmapItem

_cache: dict = {}
_sources: dict = {}                     # PNG já sem a margem transparente
_origin: dict = {}                      # cacheKey do pixmap base -> (PNG, tamanho)
_variants: OrderedDict = OrderedDict()  # LRU: (PNG, lado) -> pixmap
_used = 0
MAX_BYTES = 48 * 1024 * 1024
STEPS = (1, 1.5, 2, 3, 4, 6, 8, 12, 16, 24, 32)
_VISIBLE = bytes(255 if a > 8 else 0 for a in range(256))


def clear() -> None:
    """Depois de importar, os nomes (iniciais) e os PNG podem ter mudado."""
    for cache in (_cache, _sources, _origin, _variants):
        cache.clear()
    global _used
    _used = 0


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
        _origin[image.cacheKey()] = (path, size)
    _cache[key] = image
    return image


def variant(path, size: int, zoom: float) -> QPixmap:
    """Versão do ícone para este zoom, por degraus e nunca acima do PNG recortado."""
    global _used
    source = _source(path)
    native = max(source.width(), source.height())
    step = next((s for s in STEPS if s >= zoom - 0.01), STEPS[-1])
    side = round(size * step)
    if side >= native:
        return source
    key = (path, side)
    if key in _variants:
        _variants.move_to_end(key)
        return _variants[key]
    image = source.scaled(side, side, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    _variants[key] = image
    _used += image.width() * image.height() * 4
    while _used > MAX_BYTES and len(_variants) > 1:
        old = _variants.popitem(last=False)[1]
        _used -= old.width() * old.height() * 4
    return image


class IconItem(QGraphicsPixmapItem):
    """Mantém a geometria do pixmap base e pinta a variante do zoom atual."""

    def __init__(self, image: QPixmap):
        super().__init__(image)
        self.origin = _origin.get(image.cacheKey())     # None nas iniciais
        self.setTransformationMode(Qt.SmoothTransformation)

    def shown(self, zoom: float) -> QPixmap:
        return variant(*self.origin, zoom) if self.origin else self.pixmap()

    def paint(self, painter, option, widget=None):
        zoom = option.levelOfDetailFromTransform(painter.worldTransform())
        image = self.shown(zoom * painter.device().devicePixelRatioF())
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        target = QRectF(self.offset(), self.pixmap().deviceIndependentSize())
        painter.drawPixmap(target, image, QRectF(image.rect()))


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
