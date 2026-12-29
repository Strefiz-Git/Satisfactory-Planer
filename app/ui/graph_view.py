"""Grafo da rede: vista realista ou simples, com o /min em cada belt."""
from .. import formatting
from ..layout import arrows
from ..layout.graph_layout import layout
from ..network.model import JUNCTIONS
from . import draw, theme
from .canvas import Canvas
from .hover import junction_name
from .icons import junction_icon, pixmap


ICON = 36      # ícone dos cartões de máquina, entrada e armazém


class GraphView(Canvas):
    def __init__(self, data):
        super().__init__()
        self.data, self.plan = data, None
        self.downwards, self.simple = False, False

    def show_plan(self, plan):
        self.plan = plan
        scene = self.scene()
        self.hover.reset()
        scene.clear()
        graph = layout(self.data, plan, self.downwards, self.simple)
        colours = theme.item_colours([e.item for e in plan.network.edges]
                                     + [link.item for link in graph.links])
        obstacles = [(x - w / 2, y - h / 2, w, h) for x, y, w, h in
                     map(graph.card_box, graph.cards.values())]
        obstacles += [graph.label_box(link) for link in graph.links]
        obstacles += [(x - 7, y - 7, 14, 14) for link in graph.links
                      for x, y in (graph.points(link)[0], graph.points(link)[-1])]
        heads = arrows.place([graph.points(link) for link in graph.links], obstacles)
        self.hover.network([(link.src, link.dst, link.item) for link in graph.links],
                           [c.id for c in graph.cards.values() if c.kind in JUNCTIONS])
        rates = {}                      # splitters simples com saídas diferentes
        for link in graph.links:
            if graph.cards[link.src].kind == "splitter":
                rates.setdefault(link.src, []).append(link.rate)
        self.uneven = {k for k, r in rates.items() if max(r) - min(r) > 1e-6}
        for index, (link, head) in enumerate(zip(graph.links, heads)):
            self._edge(graph, index, link, colours[link.item])
            if head:
                self.hover.add("link", index, draw.arrow(scene, head, colours[link.item]))
        for card in graph.cards.values():
            self._card(graph, card)
        notes = []
        if any(link.loop for link in graph.links):
            notes.append("Tracejado: realimentação")
        if self.uneven:
            notes.append("Borda dupla: o splitter divide por igual até uma saída encher")
        for note_text in notes:
            end = scene.itemsBoundingRect()
            note = draw.text(scene, note_text, end.center().x(),
                             end.bottom() + 20, 11)
            note.setData(0, "legend")
        self.fit()
        if self.transform().m11() < 0.55:  # redes grandes: legíveis, a começar nas entradas
            self.resetTransform()
            self.scale(0.75, 0.75)
            first = min(graph.cards.values(), key=lambda c: c.u)
            x, y = graph.card_box(first)[:2]
            self.centerOn(x + (0 if self.downwards else 400),
                          y + (400 if self.downwards else 0))

    def _edge(self, graph, index, link, colour):
        name = self.data.item_name(link.item)
        fluid = self.data.is_fluid(link.item)
        tip = text = f"{name}\n{formatting.rate(link.rate, fluid)}"
        path = graph.points(link)
        ports = (draw.port(self.scene(), path[0], path[1], colour),
                 draw.port(self.scene(), path[-1], path[-2], colour))
        if self.data.is_fluid(link.item):
            lines = draw.pipe(self.scene(), graph.points(link), colour, link.loop)
        else:
            lines = [draw.polyline(self.scene(), graph.points(link), colour, link.loop)]
        special = link.src in self.uneven
        for line in lines:
            line.setToolTip(tip)
        if special:
            tip += ("\n\nValor com a linha estabilizada. O splitter divide por igual;\n"
                    "quando uma saída enche, o excesso segue pelas outras.")
        x, y, w, h = graph.label_box(link)
        frame = draw.box(self.scene(), x, y, w, h, colour, theme.BG, 3, 1)
        frame.setZValue(2)
        frame.setToolTip(tip)
        words = [draw.text(self.scene(), line, x + 10 + w / 2, y + 8 + 12 * row, 10,
                           colour=colour, max_width=w - 22)
                 for row, line in enumerate(text.split("\n"))]
        frames = [frame]
        if special:                     # borda dupla, por dentro da etiqueta
            frames.append(draw.box(self.scene(), x + 3, y + 3, w - 6, h - 6,
                                   colour, theme.BG, 2, 1))
            frames[1].setZValue(2)
            frames[1].setToolTip(tip)
            frames[1].setData(0, "uneven")
        image = draw.icon(self.scene(), pixmap(self.data, link.item, 18), x + 11, y + h / 2)
        self.hover.line(index, *lines)
        self.hover.add("link", index, *ports, *frames, image, *words)
        self.hover.route(index, path, colour)
        self.hover.label(index, (x, y, w, h))

    def _card(self, graph, card):
        scene = self.scene()
        cx, cy, w, h = graph.card_box(card)
        x, y = cx - w / 2, cy - h / 2  # card_box dá o centro; o desenho usa o canto
        border = (theme.BORDER if not card.state else
                  theme.OUTPUT if card.state == "output" else
                  theme.PARTIAL if card.state == "partial" else theme.FULL)
        tip = "\n".join(filter(None, (card.tooltip or card.title, card.subtitle)))
        if card.kind in JUNCTIONS:
            tip = junction_name(card.kind, card.title == "Smart")
        shape = draw.box(scene, x, y, w, h, border)
        shape.setToolTip(tip)
        self.hover.card(card.id, (x, y, w, h))
        self.hover.add("card", card.id, shape)
        if card.kind in JUNCTIONS:
            count = sum(card.id in (link.src, link.dst) for link in graph.links)
            name = junction_icon(card.kind, count, card.title == "Smart")
            words = card.title.split() if card.kind == "pipe_junction" else []
            size = 26 if words else int(min(w, h)) - 4
            parts = [draw.icon(scene, pixmap(self.data, name, size), cx, y + 15 if words else cy)]
            parts += [draw.text(scene, word, cx, y + 34 + 10 * i, 9, bold=True, max_width=w - 4)
                      for i, word in enumerate(words)]
            self.hover.add("card", card.id, *parts)
            return
        parts = []
        if card.icon:
            parts.append(draw.icon(scene, pixmap(self.data, card.icon, ICON), cx, y + 2 + ICON / 2))
        parts.append(draw.text(scene, card.title, cx, y + 46, 11, bold=True, max_width=w - 6))
        lines = draw.wrap(card.subtitle, w - 10, 9)
        parts += [draw.text(scene, line, cx, y + 59 + 11 * i, 9) for i, line in enumerate(lines)]
        if card.clock:
            parts.append(draw.text(scene, card.clock, cx, y + 59 + 11 * len(lines), 9, bold=True))
        self.hover.add("card", card.id, *parts)
