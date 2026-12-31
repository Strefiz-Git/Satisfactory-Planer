"""Hover: esbate o resto, destaca a cadeia e anima o sentido do fluxo."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPainterPath, QPen

from ..i18n import tr
from ..layout import chain
from ..layout.spatial import Grid
from . import theme

DIM_LINK, DIM_CARD = 0.15, 0.35   # fora da cadeia; os cartões mantêm algum contexto
THICK, LIFTED = 1.8, 0.1          # traço destacado: mais grosso e acima dos outros
INTERVAL = 30            # ms entre fotogramas
SPEED = 1.44             # píxeis por fotograma (tracejado e bolinhas)
WIDTH = 4                # traço pontilhado; o padrão do Qt mede-se nesta unidade
PATTERN = [0.01, 3]
BALL, SPACING = 3.5, 44
MAX_BALLS = 600          # em cadeias enormes, o resto fica só com o tracejado
TOLERANCE = 7            # píxeis de ecrã à volta de um traço


class Hover:
    """Regista o que a vista desenhou e reage ao rato. `reset` antes de `clear`."""

    def __init__(self, view):
        self.view = view
        self.timer = QTimer(view)
        self.timer.setInterval(INTERVAL)
        self.timer.timeout.connect(self.tick)
        self.reset()

    def reset(self) -> None:
        """Esquece a cena (os itens vão ser apagados por `scene.clear`)."""
        self.timer.stop()
        self.links, self.junctions = [], set()
        self.items = {}                  # ("link"|"card", chave) -> itens desenhados
        self.paths = []                  # (pontos, índice da ligação, cor)
        self.lines = {}                  # índice -> traços da ligação
        self.thick = []                  # (traço, largura, z) a repor
        self.cards, self.labels = [], []  # (retângulo, chave)
        self.target, self.phase = None, 0.0
        self.overlay, self.balls, self.routes = [], [], []
        self.covers = None               # Grid de cartões e etiquetas, feito quando preciso
        self.codex = {}                  # ("link"|"card", chave) -> classe a abrir no Codex

    def network(self, links, junctions) -> None:
        self.links, self.junctions = list(links), set(junctions)

    def add(self, kind, key, *items) -> None:
        self.items.setdefault((kind, key), []).extend(i for i in items if i is not None)

    def line(self, key, *items) -> None:
        """Traço de uma ligação: engrossa quando a cadeia é destacada."""
        self.add("link", key, *items)
        self.lines.setdefault(key, []).extend(items)

    def route(self, key, points, colour) -> None:
        self.paths.append((points, key, colour))

    def card(self, key, rect) -> None:
        self.cards.append((rect, key))

    def label(self, key, rect) -> None:
        self.labels.append((rect, key))

    def at(self, position):
        """O que está em `position` (viewport): ("link"|"card", chave) ou None."""
        point = self.view.mapToScene(position)
        scale = self.view.transform().m11() or 1
        return chain.hit(point.x(), point.y(), self.cards, self.labels,
                         [(p, k) for p, k, _ in self.paths], TOLERANCE / scale)

    def move(self, position) -> None:
        """Rato em `position`, coordenadas do viewport."""
        self.set(self.at(position))

    def set(self, target) -> None:
        if target == self.target:
            return
        self.clear()
        if target is None:
            return
        self.target = target
        kind, key = target
        find = chain.link_chain if kind == "link" else chain.card_chain
        links = find(self.links, self.junctions, key)
        cards = chain.cards_of(self.links, links)
        if kind == "card":
            cards.add(key)
        for (group, name), items in self.items.items():
            lit = name in (links if group == "link" else cards)
            for item in items:
                item.setOpacity(1 if lit else DIM_LINK if group == "link" else DIM_CARD)
        for item in (item for k in links for item in self.lines.get(k, [])):
            pen = item.pen()
            self.thick.append((item, pen.widthF(), item.zValue()))
            pen.setWidthF(pen.widthF() * THICK)
            item.setPen(pen)
            item.setZValue(item.zValue() + LIFTED)
        self.view.viewport().setCursor(Qt.PointingHandCursor)
        self.routes = [(p, colour) for p, k, colour in self.paths if k in links]
        for points, colour in self.routes:
            self._dots(points)
            self._balls(points, colour)
        if self.routes:
            self.tick()
            self.timer.start()

    def clear(self) -> None:
        """Volta ao desenho liso: sem esbatimento, tracejado, bolinhas nem timer."""
        self.timer.stop()
        if self.target is None:
            return
        for items in self.items.values():
            for item in items:
                item.setOpacity(1)
        for item, width, z in self.thick:
            pen = item.pen()
            pen.setWidthF(width)
            item.setPen(pen)
            item.setZValue(z)
        self.view.viewport().setCursor(Qt.OpenHandCursor)
        for item in self.overlay + [ball for group, _ in self.balls for ball in group]:
            self.view.scene().removeItem(item)
        self.target, self.phase = None, 0.0
        self.overlay, self.balls, self.routes, self.thick = [], [], [], []

    def _dots(self, points) -> None:
        path = QPainterPath()
        path.moveTo(*points[0])
        for point in points[1:]:
            path.lineTo(*point)
        pen = QPen(QColor(theme.GLOW), WIDTH, Qt.CustomDashLine, Qt.RoundCap)
        pen.setDashPattern(PATTERN)
        item = self.view.scene().addPath(path, pen)
        item.setZValue(-0.7)             # por cima do traço, por baixo das setas e bolas de porta
        item.setData(0, "flow")
        item.setAcceptedMouseButtons(Qt.NoButton)
        self.overlay.append(item)

    def _balls(self, points, colour) -> None:
        length = sum(abs(c - a) + abs(d - b) for (a, b), (c, d) in zip(points, points[1:]))
        room = MAX_BALLS - sum(len(found) for found, _ in self.balls)
        group = []
        for _ in range(max(0, min(room, int(length // SPACING) + 1))):
            ball = self.view.scene().addEllipse(-BALL, -BALL, 2 * BALL, 2 * BALL,
                                                QPen(QColor(theme.GLOW), 1), QBrush(QColor(colour)))
            ball.setZValue(-0.6)
            ball.setData(0, "ball")
            group.append(ball)
        self.balls.append((group, points))

    def tick(self) -> None:
        self.phase += SPEED
        for item in self.overlay:
            pen = item.pen()
            pen.setDashOffset(-self.phase / WIDTH)   # negativo: avança da origem para o destino
            item.setPen(pen)
        if self.covers is None:
            self.covers = Grid(rect for rect, _ in self.cards + self.labels)
        for group, points in self.balls:
            for i, ball in enumerate(group):
                spot = chain.along(points, self.phase % SPACING + i * SPACING)
                visible = spot is not None and not self.covers.hits(
                    (spot[0] - BALL, spot[1] - BALL, 2 * BALL, 2 * BALL))
                ball.setVisible(visible)
                if visible:
                    ball.setPos(*spot)


def junction_name(kind, smart=False) -> str:
    if kind == "pipe_junction":
        return tr("Pipeline Junction")
    if kind == "merger":
        return tr("Merger")
    return tr("Smart Splitter") if smart else tr("Splitter")
