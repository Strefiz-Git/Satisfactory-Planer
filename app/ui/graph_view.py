"""Grafo da rede: vista realista ou simples, com o /min em cada belt."""
from collections import Counter

from PySide6.QtCore import QTimer

from .. import formatting
from ..i18n import tr
from ..layout import arrows
from ..layout.bridges import bridge
from ..layout.graph_layout import layout
from ..network.model import JUNCTIONS
from . import draw, theme
from .canvas import Canvas
from .hover import junction_name
from .icons import junction_icon, pixmap


HOP, PIPE_HOP = 6, 8   # raio do salto sobre outro traço
ICON = 36      # ícone dos cartões de máquina, entrada e armazém
BATCH = 20     # ligações ou cartões desenhados entre cedências
# Ao abrir, com o texto a 100 %: um grafo que caiba a WHOLE ou mais fica inteiro;
# os outros abrem a OPEN, porque abaixo disso os nomes mal se leem.
WHOLE, OPEN = 0.8, 1.0
# Acima destas ligações o desenho realista deixa de ser útil e demora demasiado.
REALISTIC_LIMIT = 6000


def too_big(plan) -> bool:
    return len(plan.network.edges) > REALISTIC_LIMIT


def prepare(data, plan, downwards=False, simple=False) -> tuple:
    """(grafo, setas, (traços, saltos)): a parte pesada, sem Qt, que pode correr fora da interface."""
    graph = layout(data, plan, downwards, simple or too_big(plan))
    obstacles = [(x - w / 2, y - h / 2, w, h) for x, y, w, h in
                 map(graph.card_box, graph.cards.values())]
    obstacles += [graph.label_box(link) for link in graph.links]
    obstacles += [(x - 7, y - 7, 14, 14) for link in graph.links
                  for x, y in (graph.points(link)[0], graph.points(link)[-1])]
    paths = [graph.points(link) for link in graph.links]
    heads = arrows.place(paths, obstacles)
    obstacles += [(min(x for x, _ in head), min(y for _, y in head), arrows.SIZE, arrows.SIZE)
                  for head in heads if head]
    radii = [PIPE_HOP if data.is_fluid(link.item) else HOP for link in graph.links]
    return graph, heads, bridge(paths, radii, obstacles)


class GraphView(Canvas):
    def __init__(self, data):
        super().__init__()
        self.data, self.plan = data, None
        self.downwards, self.simple = False, False
        self.start = None               # (x, y) do primeiro cartão da cadeia
        self.opening = False            # falta escolher a vista inicial (ainda escondido)
        self.setAccessibleName(tr("Grafo"))
        self.setAccessibleDescription(tr(
            "+ e - para zoom, 0 ajusta, setas deslocam. O Resumo e a Checklist têm o mesmo em texto."))

    def show_plan(self, plan, prepared=None):
        self.cancel_build()
        self.plan = plan
        self.hover.reset()
        self.scene().clear()
        self.build(self._draw(plan, *(prepared or prepare(
            self.data, plan, self.downwards, self.simple))))

    def _draw(self, plan, graph, heads, bridges):
        scene = self.scene()
        colours = theme.item_colours([e.item for e in plan.network.edges]
                                     + [link.item for link in graph.links])
        self.hover.network([(link.src, link.dst, link.item) for link in graph.links],
                           [c.id for c in graph.cards.values() if c.kind in JUNCTIONS])
        rates = {}                      # splitters simples com saídas diferentes
        for link in graph.links:
            if graph.cards[link.src].kind == "splitter":
                rates.setdefault(link.src, []).append(link.rate)
        self.uneven = {k for k, r in rates.items() if max(r) - min(r) > 1e-6}
        self.degree = Counter(end for link in graph.links for end in {link.src, link.dst})
        total = len(graph.links) + len(graph.cards)
        for index, (link, head) in enumerate(zip(graph.links, heads)):
            self._edge(graph, index, link, colours[link.item],
                       bridges[0][index], bridges[1][index])
            if head:
                self.hover.add("link", index, draw.arrow(scene, head, colours[link.item]))
            if not index % BATCH:
                yield 100 * index // total
        for index, card in enumerate(graph.cards.values()):
            self._card(graph, card)
            if not index % BATCH:
                yield 100 * (len(graph.links) + index) // total
        notes = []
        if too_big(plan) and not self.simple:
            notes.append(tr(
                "Vista Simples: {count} ligações passam o limite de {limit} do desenho Realista",
                count=len(plan.network.edges), limit=REALISTIC_LIMIT))
        if any(link.loop for link in graph.links):
            notes.append(tr("Tracejado: realimentação"))
        if self.uneven:
            notes.append(tr("Borda dupla: o splitter divide por igual até uma saída encher"))
        for note_text in notes:
            end = scene.itemsBoundingRect()
            note = draw.text(scene, note_text, end.center().x(),
                             end.bottom() + 20, 11)
            note.setData(0, "legend")
        self.start = None
        if graph.cards:
            first = min(graph.cards.values(), key=lambda c: (c.u, graph.card_box(c)[:2]))
            self.start = graph.card_box(first)[:2]
        self.opening = True
        self.open_view()

    def open_view(self):
        """Cabe inteiro se os nomes se lerem; senão, amplia no início da cadeia.

        Escondido, a vista ainda não tem o tamanho final: fica para quando for mostrada.
        """
        if not self.opening:
            return
        self.fit()
        if not self.isVisible():
            return
        self.opening = False
        if self.start is None or self.transform().m11() >= WHOLE * theme.text_scale:
            return
        zoom = OPEN * theme.text_scale
        self.resetTransform()
        self.scale(zoom, zoom)
        bounds = self.scene().sceneRect()
        wide, tall = self.viewport().width() / zoom, self.viewport().height() / zoom
        x, y = self.start
        if self.downwards:               # em cima; ao meio se couber na largura
            x = bounds.center().x() if bounds.width() <= wide else x
            y = bounds.top() + tall / 2
        else:                            # à esquerda; ao meio se couber na altura
            x = bounds.left() + wide / 2
            y = bounds.center().y() if bounds.height() <= tall else y
        self.centerOn(x, y)

    def showEvent(self, event):
        super().showEvent(event)
        if self.opening and not self.building:
            QTimer.singleShot(0, self.open_view)   # depois de o separador ter o seu tamanho

    def _edge(self, graph, index, link, colour, shape, hops):
        name = self.data.item_name(link.item)
        fluid = self.data.is_fluid(link.item)
        tip = text = f"{name}\n{formatting.rate(link.rate, fluid)}"
        path = graph.points(link)
        ports = (draw.port(self.scene(), path[0], path[1], colour),
                 draw.port(self.scene(), path[-1], path[-2], colour))
        lines = draw.link(self.scene(), shape, hops, colour, fluid, link.loop)
        special = link.src in self.uneven
        for line in lines:
            line.setToolTip(tip)
        if special:
            tip += tr("\n\nValor com a linha estabilizada. O splitter divide por igual;\nquando uma saída enche, o excesso segue pelas outras.")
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
        self.hover.codex["link", index] = link.item
        self.hover.line(index, *lines)
        self.hover.add("link", index, *ports, *frames, image, *words)
        self.hover.route(index, shape, colour)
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
        self.hover.codex["card", card.id] = (
            junction_icon(card.kind, self.degree[card.id], card.title == "Smart")
            if card.kind in JUNCTIONS else card.icon)
        self.hover.add("card", card.id, shape)
        if card.kind in JUNCTIONS:
            count = self.degree[card.id]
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
