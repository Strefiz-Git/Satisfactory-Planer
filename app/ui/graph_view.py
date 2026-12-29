"""Grafo da rede: vista realista ou simples, com o /min em cada belt."""
from .. import formatting
from ..layout import arrows
from ..layout.graph_layout import layout
from . import draw, theme
from .canvas import Canvas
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
        for link, head in zip(graph.links, heads):
            self._edge(graph, link, colours[link.item])
            if head:
                draw.arrow(scene, head, colours[link.item])
        for card in graph.cards.values():
            self._card(graph, card)
        self.fit()
        if self.transform().m11() < 0.55:  # redes grandes: legíveis, a começar nas entradas
            self.resetTransform()
            self.scale(0.75, 0.75)
            first = min(graph.cards.values(), key=lambda c: c.u)
            x, y = graph.card_box(first)[:2]
            self.centerOn(x + (0 if self.downwards else 400),
                          y + (400 if self.downwards else 0))

    def _edge(self, graph, link, colour):
        name = self.data.item_name(link.item)
        fluid = self.data.is_fluid(link.item)
        tip = text = f"{name}\n{formatting.rate(link.rate, fluid)}"
        path = graph.points(link)
        draw.port(self.scene(), path[0], path[1], colour)
        draw.port(self.scene(), path[-1], path[-2], colour)
        if self.data.is_fluid(link.item):
            lines = draw.pipe(self.scene(), graph.points(link), colour, link.loop)
        else:
            lines = [draw.polyline(self.scene(), graph.points(link), colour, link.loop)]
        for line in lines:
            line.setToolTip(tip)
        x, y, w, h = graph.label_box(link)
        draw.box(self.scene(), x, y, w, h, colour, theme.BG, 3, 1).setZValue(2)
        draw.icon(self.scene(), pixmap(self.data, link.item, 18), x + 11, y + h / 2)
        for row, line in enumerate(text.split("\n")):
            draw.text(self.scene(), line, x + 10 + w / 2, y + 8 + 12 * row, 10,
                      colour=colour, max_width=w - 22)

    def _card(self, graph, card):
        scene = self.scene()
        cx, cy, w, h = graph.card_box(card)
        x, y = cx - w / 2, cy - h / 2  # card_box dá o centro; o desenho usa o canto
        border = (theme.BORDER if not card.state else
                  theme.OUTPUT if card.state == "output" else
                  theme.PARTIAL if card.state == "partial" else theme.FULL)
        tip = "\n".join(filter(None, (card.tooltip or card.title, card.subtitle)))
        draw.box(scene, x, y, w, h, border).setToolTip(tip)
        if card.kind in ("pipe_junction", "splitter", "merger"):
            count = sum(card.id in (link.src, link.dst) for link in graph.links)
            name = junction_icon(card.kind, count, card.title == "Smart")
            words = card.title.split() if card.kind == "pipe_junction" else []
            size = 26 if words else int(min(w, h)) - 4
            draw.icon(scene, pixmap(self.data, name, size), cx, y + 15 if words else cy)
            for i, word in enumerate(words):
                draw.text(scene, word, cx, y + 34 + 10 * i, 9, bold=True, max_width=w - 4)
            return
        if card.icon:
            draw.icon(scene, pixmap(self.data, card.icon, ICON), cx, y + 2 + ICON / 2)
        draw.text(scene, card.title, cx, y + 46, 11, bold=True, max_width=w - 6)
        lines = draw.wrap(card.subtitle, w - 10, 9)
        for i, line in enumerate(lines):
            draw.text(scene, line, cx, y + 59 + 11 * i, 9)
        if card.clock:
            draw.text(scene, card.clock, cx, y + 59 + 11 * len(lines), 9, bold=True)
