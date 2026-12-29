"""Disposição do grafo por etapas, com uma coluna por receita (sem Qt).

A vista realista mostra cada máquina, splitter e merger; os manifolds ficam em
três colunas verticais alinhadas. A vista simples agrupa cada receita num só
cartão ("x8 Smelter"). "Para baixo" é a mesma disposição com os eixos trocados.
"""
from collections import deque
from dataclasses import dataclass, field
from fractions import Fraction
from math import ceil

from .. import formatting
from ..network.model import JUNCTIONS, PIPE_JUNCTION
from . import graph_routing as routing
from .stages import COLLECT, DISTRIBUTE, MACHINE, recipe_stages, rows

CARD = (130, 92)          # (largura, altura) no ecrã, iguais nas duas direções
JUNCTION = (46, 46)       # quadrado: mesmo tamanho no eixo do fluxo e no transversal
PIPE_CARD = (60, 60)      # quadrado: ícone e "Pipeline Junction"
PIPE_ICON = "Build_PipelineJunction_Cross_C"
GROUP_CARD = (150, 92)
STEP, STEP_DOWN = 130, 150                # entre linhas / entre colunas do ecrã
GROUP_STEP, GROUP_STEP_DOWN = 118, 190
GUTTER, V0 = 150, 80


@dataclass
class Card:
    id: object
    kind: str
    column: int
    slot: float
    du: float
    dv: float
    title: str = ""
    subtitle: str = ""
    clock: str = ""
    icon: str = ""
    state: str = ""
    tooltip: str = ""
    u: float = 0
    v: float = 0


@dataclass
class Link:
    src: object
    dst: object
    item: str
    rate: Fraction
    caption: str
    loop: bool = False
    points: list = field(default_factory=list)
    label: tuple = ()


@dataclass
class Graph:
    cards: dict
    links: list
    width: float
    height: float
    downwards: bool = False
    simple: bool = False

    def card_box(self, card: Card) -> tuple:
        """(x, y, w, h) com o centro do cartão, já na orientação escolhida."""
        u, v, du, dv = card.u, card.v, card.du, card.dv
        return (v, u, dv, du) if self.downwards else (u, v, du, dv)

    def points(self, link: Link) -> list:
        return [(v, u) for u, v in link.points] if self.downwards else link.points

    def label_box(self, link: Link) -> tuple:
        """(x, y, w, h) com o canto superior esquerdo da etiqueta."""
        u, v, du, dv = link.label
        return (v, u, dv, du) if self.downwards else (u, v, du, dv)


def _size_of(kind: str) -> tuple:
    if kind == PIPE_JUNCTION:
        return PIPE_CARD
    return JUNCTION if kind in JUNCTIONS else CARD


def _card_for_node(data, node, column, slot) -> Card:
    junction = node.kind in JUNCTIONS
    du, dv = _size_of(node.kind)
    if node.kind == PIPE_JUNCTION:
        title, subtitle, clock, icon, state = node.label, "", "", PIPE_ICON, ""
    elif junction:
        title = "Smart" if node.smart else node.label
        subtitle = clock = icon = ""
        state = ""
    else:
        icon = node.building or node.item
        if node.building:
            title = data.building_name(node.building)
            subtitle = (data.recipes[node.recipe].name if node.recipe
                        else data.item_name(node.item))
        else:
            title = {"output": "Armazém", "surplus": "Excedente"}.get(node.kind, "Entrada")
            subtitle = data.item_name(node.item)
        clock = f"[{formatting.percent1(node.clock)}]" if node.kind == "machine" or node.clock != 1 else ""
        state = ("output" if node.kind in ("output", "surplus")
                 else "partial" if node.clock != 1 else "full")
    return Card(node.id, node.kind, column, slot, du, dv,
                title, subtitle, clock, icon, state,
                node.label + (f" [{formatting.percent(node.clock)}]" if clock else ""))


def _group_key(node) -> object:
    return node.recipe if node.kind == "machine" else (node.kind, node.item)


def _nearest_machine(net, start: int, direction: str, junctions: set) -> int:
    """Junção -> máquina/entrada/saída mais próxima no mesmo ramo."""
    seen = {start}
    queue = deque([start])
    while queue:
        key = queue.popleft()
        node = net.nodes[key]
        if node.kind not in junctions:
            return key
        edges = net.incoming(key) if direction == "back" else net.outgoing(key)
        for edge in edges:
            other = edge.src if direction == "back" else edge.dst
            if other not in seen:
                seen.add(other)
                queue.append(other)
    return None


def _realistic_cards(data, plan, downwards) -> tuple:
    step = STEP_DOWN if downwards else STEP
    across = 0 if downwards else 1                # medida transversal ao fluxo
    net, where = plan.network, rows(data, plan)
    junctions = set(JUNCTIONS)
    bundle_of, targets = {}, {}
    for key, (stage, line) in where.items():
        node = net.nodes[key]
        if line == MACHINE:
            bundle_of[key] = (stage, _group_key(node))
        else:
            direction = "back" if line == COLLECT else "forward"
            target = _nearest_machine(net, key, direction, junctions)
            targets[key] = target
            group = _group_key(net.nodes[target]) if target is not None else ("junção", line)
            bundle_of[key] = (where[target][0] if target is not None else stage, group)
    first = {}
    for key in sorted(where):
        if where[key][1] == MACHINE:
            first.setdefault(bundle_of[key], key)
    bundles = sorted(first, key=lambda b: (b[0], first[b]))
    leftovers = {}
    for key in sorted(where):
        b = bundle_of[key]
        if b not in first:
            leftovers.setdefault(b, key)
    bundles += sorted(leftovers, key=lambda b: (b[0], leftovers[b]))
    member = {b: [] for b in bundles}
    for key in sorted(where):
        member[bundle_of[key]].append((where[key][1], key))

    tallest = {}
    for b in bundles:
        n = sum(1 for l, _ in member[b] if l == MACHINE)
        tallest[b[0]] = max(tallest.get(b[0], 1), n or 1)

    columns, cards = [], {}
    for b in bundles:
        machine_keys = [k for l, k in member[b] if l == MACHINE]
        slots = {k: float(i) for i, k in enumerate(machine_keys)}
        for line in (DISTRIBUTE, MACHINE, COLLECT):
            keys = [k for l, k in member[b] if l == line]
            if not keys:
                continue
            sizes = [_size_of(net.nodes[k].kind) for k in keys]
            du = max(size[0] for size in sizes)
            nudge = (max(size[across] for size in sizes) + 2) / (2 * step)  # par à mesma altura
            if line == MACHINE:
                col = len(columns)
                columns.append((col, du))
                for k in keys:
                    cards[k] = _card_for_node(data, net.nodes[k], col, slots[k])
                continue
            cap = len(slots) or tallest.get(b[0], 1)
            bases = {k: float(slots.get(targets[k], i % cap)) if slots
                     else float(i % cap) for i, k in enumerate(keys)}
            # uma coluna por bloco, com no máximo 2 junções à mesma altura
            parts, used, first_part = [], [], 0
            depth = dict.fromkeys(keys, 0)       # junção que alimenta outra fica antes
            inner = [(e.src, e.dst) for e in net.edges
                     if line == COLLECT and not e.loop and e.src in depth and e.dst in depth]
            for _ in keys:
                changed = False
                for a, z in inner:
                    if depth[z] <= depth[a]:
                        depth[z], changed = depth[a] + 1, True
                if not changed:
                    break
            level = []
            for k in sorted(keys, key=depth.get):
                if level and level[-1] != depth[k]:
                    first_part = len(used)
                level.append(depth[k])
                for p, counts in enumerate(used[first_part:], first_part):
                    if counts.get(bases[k], 0) < 2:
                        parts.append((p, k))
                        counts[bases[k]] = counts.get(bases[k], 0) + 1
                        break
                else:
                    used.append({bases[k]: 1})
                    parts.append((len(used) - 1, k))
            base_col = len(columns)
            columns.extend((base_col + p, du) for p in range(len(used)))
            seen = {}
            for p, k in parts:
                base = bases[k]
                n = seen.get((p, base), 0)
                seen[(p, base)] = n + 1
                offset = 0 if used[p][base] == 1 else (-nudge, nudge)[n % 2]
                cards[k] = _card_for_node(data, net.nodes[k], base_col + p, base + offset)
    links = [Link(e.src, e.dst, e.item, e.rate,
                  f"{data.item_name(e.item)}\n{formatting.rate(e.rate, data.is_fluid(e.item))}", e.loop)
             for e in net.edges if e.src in cards and e.dst in cards]
    return cards, links, columns, step


def _simple_cards(data, plan, downwards) -> tuple:
    groups, production = plan.groups, plan.production
    stages = recipe_stages(data, groups)
    last = max(stages.values(), default=0) + 1
    cards, columns, supply, demand = {}, [], {}, {}

    def add_card(cid, stage, kind, title, subtitle, icon="", clock="", state="full"):
        col = stage
        while len(columns) <= col:
            columns.append((len(columns), GROUP_CARD[0]))
        slot = sum(1 for c in cards.values() if c.column == col)
        cards[cid] = Card(cid, kind, col, float(slot), *GROUP_CARD,
                          title, subtitle, clock, icon, state, title)
        return cid

    for item, rate in production.raw.items():
        cid = add_card(("src", item), 0, "source", "Entrada", data.item_name(item),
                       icon=item, clock=formatting.rate(rate, data.is_fluid(item)))
        supply.setdefault(item, []).append((cid, rate))
    for group in groups:
        total = sum(group.clocks, Fraction(0))
        count = len(group.clocks)
        avg = total / count
        clock = f"[{formatting.percent1(avg)}]"
        cid = add_card(("recipe", group.recipe), stages[group.recipe], "machine",
                       f"x{count} {data.building_name(group.building)}",
                       data.recipes[group.recipe].name,
                       icon=group.building, clock=clock)
        cards[cid].tooltip += f" [{formatting.percent(avg)}]"
        for item, rate in group.outputs.items():
            supply.setdefault(item, []).append((cid, rate * total))
        for item, rate in group.inputs.items():
            demand.setdefault(item, []).append((cid, rate * total))
    for kind, title, wanted in (("output", "Armazém", production.targets),
                                ("surplus", "Excedente", production.surplus)):
        for item, rate in wanted.items():
            cid = add_card((kind, item), last, kind, title, data.item_name(item),
                           icon=item, state="output")
            demand.setdefault(item, []).append((cid, rate))

    links = []
    for item in sorted(set(supply) | set(demand)):
        fluid = data.is_fluid(item)
        srcs, dsts = list(supply.get(item, [])), list(demand.get(item, []))
        while srcs and dsts:
            src, have = srcs[0]
            dst, need = dsts[0]
            amount = min(have, need)
            if amount > 0:
                links.append(Link(src, dst, item, amount, f"{data.item_name(item)}\n{formatting.rate(amount, fluid)}"))
            if have <= need:
                srcs.pop(0)
            else:
                srcs[0] = (src, have - amount)
            if need <= have:
                dsts.pop(0)
            else:
                dsts[0] = (dst, need - amount)
    return cards, links, columns, GROUP_STEP_DOWN if downwards else GROUP_STEP


def _position(cards: dict, columns: list, step: float) -> dict:
    u, boundaries = 0.0, {}
    joints = {col for col, _ in columns}           # colunas só com junções
    joints -= {c.column for c in cards.values() if c.kind not in JUNCTIONS}
    for col, du in columns:
        du = max((c.du for c in cards.values() if c.column == col), default=du)
        u += du / 2
        for card in cards.values():
            if card.column == col:
                card.u, card.v = u, V0 + card.slot * step
        gutter = GUTTER * (0.65 if {col, col + 1} <= joints else 1)
        boundaries[col] = u + du / 2 + gutter / 2
        u += du / 2 + gutter
    return boundaries


def layout(data, plan, downwards=False, simple=False) -> Graph:
    """Devolve o grafo pronto a desenhar, com rotas e etiquetas calculadas."""
    cards, links, columns, step = (
        _simple_cards(data, plan, downwards) if simple
        else _realistic_cards(data, plan, downwards))
    if downwards:  # trocam-se os eixos, mas os cartões ficam deitados no ecrã
        for card in cards.values():
            card.du, card.dv = card.dv, card.du
    boundaries = _position(cards, columns, step)
    width, height = routing.finish(cards, links, boundaries, step, V0, downwards)
    return Graph(cards, links, width + 60, height + 60, downwards, simple)
