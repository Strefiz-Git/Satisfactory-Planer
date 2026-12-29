"""Planta 2D: um andar de cada vez, à escala, sobre a grelha de foundations."""
from .. import formatting, rules
from ..layout import arrows
from . import draw, theme
from .canvas import Canvas
from .icons import junction_icon, pixmap
from .legend import legend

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
        colours = theme.item_colours(e.item for e in net.edges)
        belts = [belt for belt in plant.belts if belt.floor == floor]
        paths = [[(x * SCALE, y * SCALE) for x, y in belt.points] for belt in belts]
        obstacles = [(p.x * SCALE, p.y * SCALE, p.w * SCALE, p.h * SCALE)
                     for p in plant.pieces.values() if p.floor == floor]
        for belt, path, head in zip(belts, paths, arrows.place(paths, obstacles)):
            edge = net.edges[belt.edge]
            fluid = self.data.is_fluid(edge.item)
            colour = colours[edge.item]
            note = f" (lift para o andar {floor + belt.lift + 1})" if belt.lift else ""
            tip = f"{self.data.item_name(edge.item)} {formatting.rate(edge.rate, fluid)}{note}"
            if fluid:
                lines = draw.pipe(scene, path, colour, bool(belt.lift))
            else:
                lines = [draw.polyline(scene, path, colour, bool(belt.lift))]
            for line in lines:
                line.setToolTip(tip)
            draw.port(scene, path[0], path[1], colour)
            draw.port(scene, path[-1], path[-2], colour)
            if belt.lift:
                draw.text(scene, f"Lift → Andar {floor + belt.lift + 1}", path[-1][0],
                          path[-1][1] - 12, 10, colour=colour, background=theme.BG)
            if head:
                draw.arrow(scene, head, colour)
        for key, piece in plant.pieces.items():
            if piece.floor == floor:
                self._piece(net.nodes[key], piece)
        draw.text(scene, f"Andar {floor + 1}", wide * side / 2, -16, 16, bold=True)
        items = {net.edges[belt.edge].item for belt in belts}
        legend(scene, self.data, items, colours, 0, deep * side + 16)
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
        shape.setToolTip(f"{name} [{formatting.percent(node.clock)}]" if node.building else name)
        cx, cy = x + w / 2, y + h / 2
        size = max(8, int(min(w, h) * 0.55))
        if node.building:
            name = node.building
        elif node.kind in ("splitter", "merger", "pipe_junction"):
            count = len(self.plan.network.incoming(node.id)) + len(self.plan.network.outgoing(node.id))
            name = junction_icon(node.kind, count, node.smart)
            shape.setToolTip(node.label)
        else:
            name = node.item
        draw.icon(self.scene(), pixmap(self.data, name, size), cx, cy - (6 if node.building else 0))
        if node.building:
            draw.text(self.scene(), formatting.percent1(node.clock), cx, y + h - 9, 10)
