"""Planta 2D: um andar de cada vez, à escala, sobre a grelha de foundations."""
from collections import Counter

from .. import formatting, rules
from ..layout import arrows, chain
from ..layout.bridges import bridge
from ..layout.routing import floor_paths
from ..network.model import JUNCTIONS
from ..i18n import tr
from . import draw, theme
from .canvas import Canvas
from .hover import junction_name
from .icons import junction_icon, pixmap
from .legend import legend
from .plant_filter import PlantFilter

SCALE = 9      # píxeis por metro
LIFT = 5       # meio lado da marca de um lift
HOP, PIPE_HOP = 4, 5    # raio do salto: as faixas estão a 1 m (9 px)
ICON_MAX = 176
TAG = 14       # ícone do material sobre o belt
BATCH = 20     # troços ou peças desenhados entre cedências


class PlantView(Canvas):
    def __init__(self, data):
        super().__init__()
        self.data, self.plan, self.plant, self.floor = data, None, None, 0
        self.keep_view = False
        self.filter = PlantFilter(self)
        self.wanted = None             # peça a mostrar quando o desenho acabar
        self.built.connect(self._show_wanted)
        self.setAccessibleName(tr("Planta"))
        self.setAccessibleDescription(tr(
            "+ e - para zoom, 0 ajusta, setas deslocam. O Resumo e a Checklist têm o mesmo em texto."))

    def refresh(self):
        """Redesenha com o filtro novo, sem mexer no zoom nem na posição."""
        if not self.plan:
            return
        centre = self.mapToScene(self.viewport().rect().center())
        self.show_plant(self.plan, self.plant, self.floor, centre)

    def show_plant(self, plan, plant, floor=0, centre=None):
        self.keep_view, self.wanted = centre, None
        self.cancel_build()
        self.plan, self.plant, self.floor = plan, plant, floor
        self.hover.reset()
        self.scene().clear()
        self.build(self._draw(plan, plant, floor))

    def locate(self, info):
        """Mostra o andar do passo, centra e destaca a peça (volta a mostrar o seu material)."""
        if info.material:
            self.filter.show_item(info.material)
        self.show_plant(self.plan, self.plant, info.floor)
        self.wanted = info.target
        if not self.building:
            self._show_wanted()
        self.setFocus()

    def _show_wanted(self):
        if not self.wanted:
            return
        (kind, key), self.wanted = self.wanted, None
        if kind == "floor":
            return                     # o andar inteiro já está ajustado
        if kind == "card":
            piece = self.plant.pieces[key]
            x, y = piece.x + piece.w / 2, piece.y + piece.h / 2
        else:
            points = next(b for b in self.plant.belts if b.edge == key).points
            length = sum(abs(c - a) + abs(d - b) for (a, b), (c, d) in zip(points, points[1:]))
            x, y = chain.along(points, length / 2) or points[0]
        self.resetTransform()
        self.scale(theme.text_scale, theme.text_scale)
        # folga à volta, para uma peça junto à margem também ficar ao centro («Ajustar» repõe)
        across = self.viewport().width() / (2 * theme.text_scale)
        down = self.viewport().height() / (2 * theme.text_scale)
        self.setSceneRect(self.scene().itemsBoundingRect().adjusted(-across, -down, across, down))
        self.centerOn(x * SCALE, y * SCALE)
        self.hover.set((kind, key))

    def _draw(self, plan, plant, floor):
        scene, net = self.scene(), plan.network
        self.degree = Counter(end for e in net.edges for end in (e.src, e.dst))
        self.hover.network([(e.src, e.dst, e.item) for e in net.edges],
                           [k for k, n in net.nodes.items() if n.kind in JUNCTIONS])
        wide, deep = plant.floors[floor]
        side = rules.FOUNDATION_M * SCALE
        scene.addItem(draw.Foundations(wide, deep, side))
        colours = theme.item_colours(e.item for e in net.edges)
        hides = self.filter.hides
        shown = [found for found in floor_paths(plant, floor)
                 if not hides(net.edges[found[0].edge].item)]
        # splitters, mergers e junctions de um material escondido saem com ele
        pieces = {k: p for k, p in plant.pieces.items()
                  if not (net.nodes[k].kind in JUNCTIONS and hides(net.nodes[k].item))}
        paths = [[(x * SCALE, y * SCALE) for x, y in points] for _, points, _ in shown]
        obstacles = [(p.x * SCALE, p.y * SCALE, p.w * SCALE, p.h * SCALE)
                     for p in pieces.values() if p.floor == floor]
        ends = [path[-1 if end == "partida" else 0]
                for (belt, _, end), path in zip(shown, paths) if belt.lift]
        obstacles += [(x - LIFT, y - LIFT, 2 * LIFT, 2 * LIFT) for x, y in ends]
        total = len(shown) + len(pieces)
        yield 0
        heads = arrows.place(paths, obstacles)
        obstacles += [(min(x for x, _ in head), min(y for _, y in head),
                       arrows.SIZE, arrows.SIZE) for head in heads if head]
        obstacles += [(x - 4, y - 4, 8, 8) for path in paths for x, y in (path[0], path[-1])]
        items_shown = [net.edges[belt.edge].item for belt, _, _ in shown]
        shapes, hops = bridge(paths, [PIPE_HOP if self.data.is_fluid(item) else HOP
                               for item in items_shown], obstacles)
        for index, ((belt, _, end), path, head) in enumerate(zip(shown, paths, heads)):
            if not index % BATCH:
                yield 100 * index // total
            self._belt(belt, end, path, shapes[index], hops[index],
                       colours[net.edges[belt.edge].item])
            if head:
                self.hover.add("link", belt.edge,
                               draw.arrow(scene, head, colours[net.edges[belt.edge].item]))
        self._materials(paths, [(belt.edge, item) for (belt, _, _), item in zip(shown, items_shown)],
                        obstacles)
        for belt in plant.belts:  # lifts que só atravessam este andar
            low, high = sorted((belt.floor, belt.floor + belt.lift))
            if low < floor < high and not hides(net.edges[belt.edge].item):
                x, y = (v * SCALE for v in belt.points[-1])
                self._lift(belt.edge, x, y, colours[net.edges[belt.edge].item], "",
                           tr("Lift de passagem: andar {a} para {b}",
                              a=belt.floor + 1, b=belt.floor + belt.lift + 1))
        for index, (key, piece) in enumerate(pieces.items()):
            if not index % BATCH:
                yield 100 * (len(shown) + index) // total
            if piece.floor == floor:
                self._piece(net.nodes[key], piece)
        draw.text(scene, tr("Andar {n}", n=floor + 1), wide * side / 2, -16, 16, bold=True)
        items = {net.edges[belt.edge].item for belt, _, _ in shown}
        legend(scene, self.data, items, colours, 0, deep * side + 16)
        if self.keep_view is None:
            self.fit()
        else:
            self.centerOn(self.keep_view)

    def _materials(self, paths, belts, obstacles):
        """Ícone do material no troço mais longo de cada belt: não depender só da cor."""
        taken = list(obstacles)
        for path, (edge, item) in zip(paths, belts):
            segments = sorted(zip(path, path[1:]), reverse=True,
                              key=lambda s: abs(s[1][0] - s[0][0]) + abs(s[1][1] - s[0][1]))
            for (ax, ay), (bx, by) in segments:
                if abs(bx - ax) + abs(by - ay) < 2 * TAG:
                    break
                x, y = (ax + bx) / 2, (ay + by) / 2
                box = (x - TAG / 2, y - TAG / 2, TAG, TAG)
                if any(box[0] < ox + ow and ox < box[0] + TAG and box[1] < oy + oh
                       and oy < box[1] + TAG for ox, oy, ow, oh in taken):
                    continue
                taken.append(box)
                image = draw.icon(self.scene(), pixmap(self.data, item, TAG), x, y)
                image.setData(0, "material")
                image.setToolTip(self.data.item_name(item))
                self.hover.add("link", edge, image)
                break

    def _belt(self, belt, end, path, shape, hops, colour):
        """Um troço visível neste andar: do porto de saída, ou até ao de entrada."""
        scene, edge = self.scene(), self.plan.network.edges[belt.edge]
        fluid = self.data.is_fluid(edge.item)
        tip = f"{self.data.item_name(edge.item)} {formatting.rate(edge.rate, fluid)}"
        target = belt.floor + belt.lift + 1
        if belt.lift:
            tip += tr(" (lift do andar {a} para o andar {b})", a=belt.floor + 1, b=target)
        lines = draw.link(scene, shape, hops, colour, fluid, bool(belt.lift))
        for line in lines:
            line.setToolTip(tip)
        self.hover.codex["link", belt.edge] = edge.item
        self.hover.line(belt.edge, *lines)
        self.hover.route(belt.edge, shape, colour)
        if not belt.lift or end == "partida":
            self.hover.add("link", belt.edge, draw.port(scene, path[0], path[1], colour))
        if not belt.lift or end == "chegada":
            self.hover.add("link", belt.edge, draw.port(scene, path[-1], path[-2], colour))
        if not belt.lift:
            return
        arrow = "▲" if belt.lift > 0 else "▼"
        if end == "partida":
            self._lift(belt.edge, *path[-1], colour, f"{arrow}{target}", tip)
        else:
            self._lift(belt.edge, *path[0], colour, tr("de{n}", n=belt.floor + 1), tip)

    def _lift(self, edge, x, y, colour, label, tip):
        """Marca do lift: quadrado na coluna, com o andar de destino ou de origem."""
        mark = draw.box(self.scene(), x - LIFT, y - LIFT, 2 * LIFT, 2 * LIFT, colour,
                        theme.BG, 2, 2)
        mark.setZValue(1.5)
        mark.setData(0, "lift")
        mark.setToolTip(tip)
        self.hover.add("link", edge, mark)
        self.hover.label(edge, (x - LIFT, y - LIFT, 2 * LIFT, 2 * LIFT))
        if label:
            text = draw.text(self.scene(), label, x, y - LIFT - 6, 9, colour=colour, bold=True,
                             background=theme.BG)
            text.setToolTip(tip)
            self.hover.add("link", edge, text, text.data(1))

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
        # sem edifício, o contorno não basta para distinguir entradas de saídas
        kind = "" if node.building or node.kind in JUNCTIONS else str(
            {"output": tr("Armazém"), "surplus": tr("Excedente")}.get(node.kind, tr("Entrada")))
        label = 18 if node.building else 12 if kind else 0
        size = int(min(ICON_MAX, w - 6, h - label - 6))
        if node.building:
            name = node.building
        elif node.kind in ("splitter", "merger", "pipe_junction"):
            count = self.degree[node.id]
            name = junction_icon(node.kind, count, node.smart)
            shape.setToolTip(junction_name(node.kind, node.smart))
        else:
            name = node.item
        self.hover.card(node.id, (x, y, w, h))
        self.hover.codex["card", node.id] = name
        self.hover.add("card", node.id, shape, draw.icon(
            self.scene(), pixmap(self.data, name, size), cx, cy - label / 2))
        if node.building:
            self.hover.add("card", node.id, draw.text(
                self.scene(), formatting.percent1(node.clock), cx, y + h - 10, 11))
        elif kind:
            self.hover.add("card", node.id, draw.text(
                self.scene(), kind, cx, y + h - 8, 8, max_width=w - 3))
