"""Grafo da rede: vista realista ou simples, com o /min em cada belt."""
from ..layout import arrows
from ..layout.graph_layout import layout
from . import draw, theme
from .canvas import Canvas
from .icons import pixmap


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
        tip = f"{self.data.item_name(link.item)}: {link.caption}"
        if self.data.is_fluid(link.item):
            lines = draw.pipe(self.scene(), graph.points(link), colour, link.loop)
        else:
            lines = [draw.polyline(self.scene(), graph.points(link), colour, link.loop)]
        for line in lines:
            line.setToolTip(tip)
        x, y, w, h = graph.label_box(link)
        draw.text(self.scene(), link.caption, x + w / 2, y + h / 2, 10,
                  colour=colour, background=theme.BG)

    def _card(self, graph, card):
        scene = self.scene()
        cx, cy, w, h = graph.card_box(card)
        x, y = cx - w / 2, cy - h / 2  # card_box dá o centro; o desenho usa o canto
        border = (theme.BORDER if not card.state else
                  theme.OUTPUT if card.state == "output" else
                  theme.PARTIAL if card.state == "partial" else theme.FULL)
        tip = "\n".join(filter(None, (card.tooltip or card.title, card.subtitle)))
        draw.box(scene, x, y, w, h, border).setToolTip(tip)
        if card.kind == "pipe_junction":
            image = scene.addPixmap(pixmap(self.data, card.icon, 18))
            image.setPos(x + w / 2 - 9, y + 3)
            image.setZValue(2)
            for i, word in enumerate(card.title.split()):
                draw.text(scene, word, cx, y + 28 + 11 * i, 9, bold=True, max_width=w - 4)
            return
        if card.kind in ("splitter", "merger"):
            draw.text(scene, card.title, x + w / 2, y + h / 2, 9,
                      bold=True, max_width=w - 4)
            return
        if card.icon:
            image = scene.addPixmap(pixmap(self.data, card.icon, 28))
            image.setPos(x + w / 2 - 14, y + 3)
            image.setZValue(2)
        draw.text(scene, card.title, cx, y + 42, 11, bold=True, max_width=w - 6)
        lines = draw.wrap(card.subtitle, w - 10, 9)
        for i, line in enumerate(lines):
            draw.text(scene, line, cx, y + 57 + 12 * i, 9)
        if card.clock:
            draw.text(scene, card.clock, cx, y + 57 + 12 * len(lines), 9, bold=True)
