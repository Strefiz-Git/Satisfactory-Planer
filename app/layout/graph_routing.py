"""Rotas ortogonais e etiquetas /min do grafo (sem Qt).

Trabalha em coordenadas de fluxo: u é o eixo do fluxo, v o eixo transversal.
Os belts saem pela face de saída de um cartão, usam os corredores entre
colunas e as faixas entre linhas, e entram na face de entrada do destino.
"""
from itertools import islice
from math import ceil

TRACK = 11            # distância entre faixas verticais de um corredor
CLEAR = 5             # folga entre uma faixa e a borda do corredor
LABEL_H = 28
LABEL_ICON = 20
PORT = 3.5            # raio da bola de porta
LABEL_CHAR = 5.2


def rect_of(card) -> tuple:
    """Retângulo (u, v, du, dv) de um cartão."""
    return (card.u - card.du / 2, card.v - card.dv / 2, card.du, card.dv)


def _overlaps(a, b) -> bool:
    return (a[0] < b[0] + b[2] and b[0] < a[0] + a[2]
            and a[1] < b[1] + b[3] and b[1] < a[1] + a[3])


def _rect(x1, y1, x2, y2) -> tuple:
    return (min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))


def _simplify(points: list) -> list:
    """Retira pontos repetidos e pontos intermediários colineares."""
    clean = []
    for p in points:
        if not clean or abs(clean[-1][0] - p[0]) > 1e-6 or abs(clean[-1][1] - p[1]) > 1e-6:
            clean.append(p)
    result = []
    for i, p in enumerate(clean):
        if 0 < i < len(clean) - 1:
            a, b = result[-1], clean[i + 1]
            same_u = abs(a[0] - p[0]) < 1e-6 and abs(p[0] - b[0]) < 1e-6
            same_v = abs(a[1] - p[1]) < 1e-6 and abs(p[1] - b[1]) < 1e-6
            if same_u or same_v:
                continue
        result.append(p)
    return result


def _ports(cards: dict, links: list) -> None:
    """Distribui as portas de entrada/saída ao longo da altura de cada cartão."""
    outs, ins = {}, {}
    for link in links:
        outs.setdefault(link.src, []).append(link)
        ins.setdefault(link.dst, []).append(link)
    for key, group in outs.items():
        card = cards[key]
        for i, link in enumerate(group):
            link.v_out = card.v + (i + 1) / (len(group) + 1) * card.dv - card.dv / 2
    for key, group in ins.items():
        card = cards[key]
        for i, link in enumerate(group):
            link.v_in = card.v + (i + 1) / (len(group) + 1) * card.dv - card.dv / 2


def _tracks(cards: dict, links: list, boundaries: dict) -> dict:
    """Atribui a cada ligação uma faixa própria em cada corredor que usa."""
    uses = {}
    for link in links:
        src, dst = cards[link.src], cards[link.dst]
        cs, cd = src.column, dst.column
        if cd == cs + 1:
            keys = [cs]
        else:       # entra sempre pela esquerda: usa o corredor antes do destino
            keys = [cs] + [k for k in (cd - 1,) if k in boundaries and k != cs]
            if cs == cd and cs - 1 in boundaries:
                keys = [cs]
        for col in keys:
            uses.setdefault(col, []).append((link.v_out, link.item, id(link)))
    tracks = {}
    for col, group in uses.items():
        group.sort()
        middle, u = boundaries[col], None
        # o corredor vai da borda direita da coluna col à esquerda da seguinte
        right = cards_by_column(cards, col, "right")
        left = cards_by_column(cards, col + 1, "left")
        if left is not None and right is not None:
            middle = (right + left) / 2
            room = max(0, (left - right) / 2 - CLEAR)
            step = min(TRACK, 2 * room / max(1, len(group) - 1)) if len(group) > 1 else 0
        else:
            step = TRACK
        for i, (_, _, key) in enumerate(group):
            tracks[key, col] = middle + (i - (len(group) - 1) / 2) * step
    return tracks


def cards_by_column(cards: dict, column: int, side: str):
    """Borda extrema de uma coluna ('right' ou 'left') em u."""
    edges = [(c.u + c.du / 2 if side == "right" else c.u - c.du / 2)
             for c in cards.values() if c.column == column]
    return max(edges) if side == "right" else (min(edges) if edges else None)


def _corridor(v0: float, v1: float, step: float, v_base: float, used: dict) -> float:
    """Faixa horizontal entre linhas de cartões, o mais próxima possível da ligação."""
    target = (v0 + v1) / 2
    k = round((target - v_base) / step - 0.5)
    chosen = v_base + (k + 0.5) * step
    n = used.get(k, 0)
    used[k] = n + 1
    return chosen + ((n % 3) - 1) * 4


def _route(cards: dict, links: list, boundaries: dict, step: float, v_base: float) -> None:
    tracks, corridors = _tracks(cards, links, boundaries), {}
    below = v_base + (max(c.slot for c in cards.values()) + 1.5) * step
    loops = 0
    for link in links:
        src, dst = cards[link.src], cards[link.dst]
        u0, u1 = src.u + src.du / 2, dst.u - dst.du / 2
        v0, v1 = link.v_out, link.v_in
        cs, cd = src.column, dst.column
        if cs == cd:  # sai à direita, passa entre cartões e entra à esquerda
            g = tracks.get((id(link), cs), u0 + 20)
            gl = u1 - 22
            side = 1 if dst.v > src.v else -1
            near = min((c.v - side * c.dv / 2 for c in cards.values()
                        if c.column == cs and side * (c.v - src.v) > 0),
                       key=lambda e: side * e)
            edge = src.v + side * src.dv / 2
            # fora do meio, onde passam os corredores das ligações longas
            vc = (edge + near) / 2 + max(0, min(16, abs(near - edge) / 2 - 4))
            points = [(u0, v0), (g, v0), (g, vc), (gl, vc), (gl, v1), (u1, v1)]
        elif cd == cs + 1:
            g = tracks[id(link), cs]
            points = [(u0, v0), (g, v0), (g, v1), (u1, v1)]
        else:
            gs = tracks[id(link), cs]
            ge = tracks.get((id(link), cd - 1), u1 - 30)
            if link.loop:  # realimentação: contorna todos os cartões por baixo
                vc = below + (loops % 4) * 12
                loops += 1
            else:
                vc = _corridor(v0, v1, step, v_base, corridors)
            points = [(u0, v0), (gs, v0), (gs, vc), (ge, vc), (ge, v1), (u1, v1)]
        link.points = _simplify(points)


def _spread(cards: dict, links: list, gap: float = 8) -> None:
    """Afasta troços paralelos de ligações diferentes que ficaram colados."""
    boxes = [(c.u - c.du / 2 - 4, c.v - c.dv / 2 - 4, c.du + 8, c.dv + 8)
             for c in cards.values()]
    placed = [[], []]          # [verticais, horizontais]: (posição, de, até, ligação)

    def crowded(axis, pos, lo, hi, link):
        return any(abs(pos - p) < gap and min(hi, b) - max(lo, a) > 8
                   and not (o.item == link.item and (o.src == link.src or o.dst == link.dst))
                   for p, a, b, o in placed[axis])

    for link in links:
        points = [list(p) for p in link.points]
        for i in range(len(points) - 1):
            a, b = points[i], points[i + 1]
            axis = 0 if a[0] == b[0] else 1
            lo, hi = sorted((a[1 - axis], b[1 - axis]))
            pos = a[axis]
            if 0 < i < len(points) - 2 and crowded(axis, pos, lo, hi, link):
                before, after = points[i - 1][axis], points[i + 2][axis]
                for shift in (8, -8, 16, -16, 24, -24):
                    new = pos + shift
                    rect = (new, lo, 0, hi - lo) if axis == 0 else (lo, new, hi - lo, 0)
                    if ((new - before) * (pos - before) > 0 and (new - after) * (pos - after) > 0
                            and not crowded(axis, new, lo, hi, link)
                            and not any(_overlaps(rect, box) for box in boxes)):
                        a[axis] = b[axis] = pos = new
                        break
            placed[axis].append((pos, lo, hi, link))
        link.points = [tuple(p) for p in points]


def _candidates(link, w: float, h: float):
    """Posições possíveis para a etiqueta, a começar nos troços mais longos."""
    segments = sorted(zip(link.points, link.points[1:]),
                      key=lambda ab: abs(ab[1][0] - ab[0][0]) + abs(ab[1][1] - ab[0][1]),
                      reverse=True)
    for (x1, y1), (x2, y2) in segments:
        horizontal = abs(y2 - y1) < 1e-6
        for t in (0.2, 0.5, 0.8, 0.35, 0.65, 0.05, 0.95, 0.1, 0.9, 0.42, 0.58):
            x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
            for gap in (4, 12, 20, 34, 52):
                if horizontal:
                    yield x - w / 2, y - h - gap
                    yield x - w / 2, y + gap
                else:
                    yield x + gap, y - h / 2
                    yield x - w - gap, y - h / 2


def _distance(point, path) -> float:
    """Distância (retilínea) de um ponto ao troço mais próximo de uma belt."""
    x, y = point
    return min(max(min(x1, x2) - x, 0, x - max(x1, x2)) + max(min(y1, y2) - y, 0, y - max(y1, y2))
               for (x1, y1), (x2, y2) in zip(path, path[1:]))


def _spots(cards: dict, step: float, v_base: float, w: float, h: float,
           extra_rows: int) -> dict:
    """Linhas de pontos livres entre colunas e entre faixas de cartões."""
    columns = sorted({c.column for c in cards.values()})
    gutters = []
    for col in columns[:-1]:
        right = cards_by_column(cards, col, "right")
        left = cards_by_column(cards, col + 1, "left")
        if right is not None and left is not None:
            gutters.append((right + left) / 2)
    low = min(c.slot for c in cards.values()) - 1
    high = max(c.slot for c in cards.values()) + extra_rows
    return {k: [(u - w / 2, v_base + (k + 0.5) * step - h / 2) for u in gutters]
            for k in range(int(low), int(high) + 1)}


class _Grid:
    """Retângulos indexados por células, para não comparar com todos."""

    def __init__(self):
        self.cells = {}

    @staticmethod
    def _keys(x, y, w, h):
        return ((i, j) for i in range(int(x // 128), int((x + w) // 128) + 1)
                for j in range(int(y // 128), int((y + h) // 128) + 1))

    def add(self, rect, tag=None):
        for key in self._keys(*rect):
            self.cells.setdefault(key, []).append((rect, tag))

    def hits(self, rect, item=None):
        return any(tag != item and _overlaps(rect, other)
                   for key in self._keys(*rect) for other, tag in self.cells.get(key, ()))


def _labels(cards: dict, links: list, step: float, v_base: float,
            downwards: bool) -> None:
    """Coloca as etiquetas /min sem tapar cartões nem outras etiquetas."""
    taken = [rect_of(c) for c in cards.values()]
    for link in links:  # as bolas de porta também são obstáculos
        for (u, v), (nu, _) in ((link.points[0], link.points[1]),
                                (link.points[-1], link.points[-2])):
            u += PORT if nu > u else -PORT
            taken.append((u - PORT, v - PORT, 2 * PORT, 2 * PORT))
    solid, belts = _Grid(), _Grid()
    for rect in taken:
        solid.add(rect)
    for link in links:
        for (x1, y1), (x2, y2) in zip(link.points, link.points[1:]):
            belts.add(_rect(x1, y1, x2, y2), link.item)

    def clean(rect, item):
        return not solid.hits(rect, item="") and not belts.hits(rect, item)

    columns = sorted({c.column for c in cards.values()})
    gutters = max(1, len(columns) - 1)
    spot = (LABEL_H, 50) if downwards else (50, LABEL_H)  # (du, dv)
    spots = _spots(cards, step, v_base, *spot, ceil(len(links) / gutters) + 2)
    points = [p for row in spots.values() for p in row]
    park = max([c.v + c.dv / 2 for c in cards.values()]
               + [v for link in links for _, v in link.points]) + step

    for link in links:
        w, h = max(map(len, link.caption.split("\n"))) * LABEL_CHAR + 6 + LABEL_ICON, LABEL_H
        if downwards:  # o texto fica horizontal: a largura vai no eixo v
            w, h = h, w
        near = islice(_candidates(link, w, h), 900 if len(links) < 400 else 60)
        found = next(((x, y) for x, y in near if clean((x, y, w, h), link.item)), None)
        if found is None:  # ponto livre mais próximo da própria belt
            free = sorted(((x + d, y) for x, y in points for d in (0, -45, 45)),
                          key=lambda p: _distance((p[0] + w / 2, p[1] + h / 2), link.points))
            found = next((p for p in free if clean((*p, w, h), link.item)), None)
        if found is None:  # último recurso: abaixo de todos os cartões
            found = (min(c.u for c in cards.values()) - w / 2, park + 16 * len(taken))
        link.label = (*found, w, h)
        taken.append(link.label)
        solid.add(link.label)


def finish(cards: dict, links: list, boundaries: dict, step: float,
           v_base: float = 0, downwards: bool = False) -> tuple:
    """Calcula portas, rotas e etiquetas; devolve (max_u, max_v)."""
    _ports(cards, links)
    _route(cards, links, boundaries, step, v_base)
    _spread(cards, links)
    _labels(cards, links, step, v_base, downwards)
    max_u = max(c.u + c.du / 2 for c in cards.values())
    max_v = max(c.v + c.dv / 2 for c in cards.values())
    for link in links:
        for u, v in link.points:
            max_u, max_v = max(max_u, u), max(max_v, v)
        x, y, w, h = link.label
        max_u, max_v = max(max_u, x + w), max(max_v, y + h)
    return max_u, max_v
