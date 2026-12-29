"""Grafo da rede: cada splitter, merger e máquina, com o /min em cada belt."""
from .. import formatting
from ..layout.graph_layout import positions
from . import draw, theme
from .canvas import Canvas
from .icons import pixmap

SIZES = {"splitter": (46, 36), "merger": (46, 36)}
CARD = (118, 82)


class GraphView(Canvas):
    def __init__(self, data):
        super().__init__()
        self.data, self.plan, self.downwards = data, None, False

    def show_plan(self, plan):
        self.plan = plan
        self.scene().clear()
        net = plan.network
        where = positions(net, 120 if self.downwards else 200, 135 if self.downwards else 96)
        if self.downwards:
            where = {k: (y, x) for k, (x, y) in where.items()}
        for edge in net.edges:
            self._edge(net, edge, where)
        for key, node in net.nodes.items():
            self._node(node, *where[key])
        self.fit()
        if self.transform().m11() < 0.55:  # redes grandes: legíveis, a começar nas entradas
            self.resetTransform()
            self.scale(0.75, 0.75)
            first = min(where, key=lambda k: where[k][1 if self.downwards else 0])
            self.centerOn(where[first][0] + (0 if self.downwards else 500),
                          where[first][1] + (300 if self.downwards else 0))

    def _edge(self, net, edge, where):
        (x1, y1), (x2, y2) = where[edge.src], where[edge.dst]
        first = SIZES.get(net.nodes[edge.src].kind, CARD)
        second = SIZES.get(net.nodes[edge.dst].kind, CARD)
        if self.downwards:
            start, end = (x1, y1 + first[1] / 2), (x2, y2 - second[1] / 2)
            middle = (start[1] + end[1]) / 2
            points = [start, (start[0], middle), (end[0], middle), end]
        else:
            start, end = (x1 + first[0] / 2, y1), (x2 - second[0] / 2, y2)
            middle = (start[0] + end[0]) / 2
            points = [start, (middle, start[1]), (middle, end[1]), end]
        fluid = self.data.is_fluid(edge.item)
        colour = theme.LOOP if edge.loop else theme.PIPE if fluid else theme.BELT
        line = draw.polyline(self.scene(), points, colour, edge.loop)
        caption = formatting.rate(edge.rate, fluid)
        line.setToolTip(f"{self.data.item_name(edge.item)}: {caption}")
        draw.text(self.scene(), caption, (points[2][0] + end[0]) / 2,
                  (points[2][1] + end[1]) / 2 - (0 if self.downwards else 8), 9,
                  background=theme.BG)

    def _node(self, node, x, y):
        scene = self.scene()
        if node.kind in SIZES:
            w, h = SIZES[node.kind]
            draw.box(scene, x - w / 2, y - h / 2, w, h, theme.BORDER).setToolTip(node.label)
            name = "Smart" if node.smart else node.label
            draw.text(scene, name, x, y, 10, bold=True)
            return
        w, h = CARD
        partial = node.kind in ("machine", "source") and node.clock != 1
        border = theme.OUTPUT if node.kind in ("output", "surplus") else (
            theme.PARTIAL if partial else theme.FULL)
        card = draw.box(scene, x - w / 2, y - h / 2, w, h, border)
        card.setToolTip(node.label)
        image = scene.addPixmap(pixmap(self.data, node.building or node.item, 30))
        image.setPos(x - 15, y - h / 2 + 5)
        image.setZValue(2)
        if node.building:
            title = self.data.building_name(node.building)
            product = (self.data.recipes[node.recipe].name if node.recipe
                       else self.data.item_name(node.item))
            second = f"[{formatting.percent(node.clock)}]"
        else:
            title = {"output": "Armazém", "surplus": "Excedente"}.get(node.kind, "Entrada")
            product, second = self.data.item_name(node.item), ""
        for line, offset, bold in ((title, 3, True), (second, 17, True), (f"({product})", 31, False)):
            if line:
                draw.text(scene, line[:24], x, y + offset, 10, bold=bold)
