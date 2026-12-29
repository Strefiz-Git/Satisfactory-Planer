"""Planta 2D: um andar de cada vez, à escala, sobre a grelha de foundations."""
from .. import formatting, rules
from . import draw, theme
from .canvas import Canvas

SCALE = 9   # píxeis por metro


class PlantView(Canvas):
    def __init__(self, data):
        super().__init__()
        self.data, self.plan, self.plant, self.floor = data, None, None, 0

    def show_plant(self, plan, plant, floor=0):
        self.plan, self.plant, self.floor = plan, plant, floor
        scene, net = self.scene(), plan.network
        scene.clear()
        wide, deep = plant.floors[floor]
        side = rules.FOUNDATION_M * SCALE
        for column in range(wide):
            for row in range(deep):
                draw.box(scene, column * side, row * side, side, side, theme.BORDER,
                         theme.PANEL, 0, 1).setZValue(-2)
        for belt in plant.belts:
            if belt.floor != floor:
                continue
            edge = net.edges[belt.edge]
            fluid = self.data.is_fluid(edge.item)
            colour = theme.LOOP if belt.lift else theme.PIPE if fluid else theme.BELT
            line = draw.polyline(scene, [(x * SCALE, y * SCALE) for x, y in belt.points], colour,
                                 bool(belt.lift))
            note = f" (lift para o andar {floor + belt.lift + 1})" if belt.lift else ""
            line.setToolTip(f"{self.data.item_name(edge.item)} "
                            f"{formatting.rate(edge.rate, fluid)}{note}")
        for key, piece in plant.pieces.items():
            if piece.floor == floor:
                self._piece(net.nodes[key], piece)
        self.fit()

    def _piece(self, node, piece):
        x, y, w, h = (v * SCALE for v in (piece.x, piece.y, piece.w, piece.h))
        border = theme.FULL if node.building else theme.MUTED
        if node.kind in ("output", "surplus"):
            border = theme.OUTPUT
        elif node.building and node.clock != 1:
            border = theme.PARTIAL
        shape = draw.box(self.scene(), x, y, w, h, border, radius=3)
        name = self.data.building_name(node.building) if node.building else node.label
        if node.recipe:
            name = f"{name}: {self.data.recipes[node.recipe].name}"
        shape.setToolTip(name)
        if node.building:
            draw.text(self.scene(), self.data.building_name(node.building), x + w / 2,
                      y + h / 2 - 8, 11, bold=True)
            draw.text(self.scene(), formatting.percent(node.clock), x + w / 2, y + h / 2 + 8, 10)
        else:
            letter = {"splitter": "S", "merger": "M", "output": "A", "surplus": "E"}
            draw.text(self.scene(), letter.get(node.kind, "I"), x + w / 2, y + h / 2, 14, bold=True)
