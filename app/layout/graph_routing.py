"""Rotas ortogonais e etiquetas /min do grafo (sem Qt).

Trabalha em coordenadas de fluxo: u é o eixo do fluxo, v o eixo transversal.
Os belts saem pela face de saída de um cartão, usam os corredores entre
colunas e as faixas entre linhas, e entram na face de entrada do destino.
"""
from .. import progress
from .labels import FEW, column_edges, place_labels
from .spatial import overlaps as _overlaps
from .untouch import untouch

TRACK = 11            # distância entre faixas verticais de um corredor
CLEAR = 5             # folga entre uma faixa e a borda do corredor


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
    for order, link in enumerate(links):     # desempate estável (não por endereço)
        src, dst = cards[link.src], cards[link.dst]
        cs, cd = src.column, dst.column
        if cd == cs + 1:
            keys = [cs]
        else:       # entra sempre pela esquerda: usa o corredor antes do destino
            keys = [cs] + [k for k in (cd - 1,) if k in boundaries and k != cs]
            if cs == cd and cs - 1 in boundaries:
                keys = [cs]
        for col in keys:
            uses.setdefault(col, []).append((link.v_out, link.item, order, id(link)))
    tracks, edges = {}, column_edges(cards)
    for col, group in uses.items():
        group.sort()
        middle, u = boundaries[col], None
        # o corredor vai da borda direita da coluna col à esquerda da seguinte
        right = edges[col][1]
        left = edges[col + 1][0] if col + 1 in edges else None
        if left is not None and right is not None:
            middle = (right + left) / 2
            room = max(0, (left - right) / 2 - CLEAR)
            step = min(TRACK, 2 * room / max(1, len(group) - 1)) if len(group) > 1 else 0
        else:
            step = TRACK
        for i, (*_, key) in enumerate(group):
            tracks[key, col] = middle + (i - (len(group) - 1) / 2) * step
    return tracks


def _corridor(v0: float, v1: float, step: float, v_base: float, used: dict) -> float:
    """Faixa horizontal entre linhas de cartões, o mais próxima possível da ligação."""
    target = (v0 + v1) / 2
    k = round((target - v_base) / step - 0.5)
    chosen = v_base + (k + 0.5) * step
    n = used.get(k, 0)
    used[k] = n + 1
    return chosen + ((n % 3) - 1) * 3    # 4 encostava às Pipeline Junctions


def _route(cards: dict, links: list, boundaries: dict, step: float, v_base: float) -> None:
    tracks, corridors = _tracks(cards, links, boundaries), {}
    below = v_base + (max(c.slot for c in cards.values()) + 1.5) * step
    loops, columns = 0, {}
    for c in cards.values():
        columns.setdefault(c.column, []).append(c)
    for link in links:
        src, dst = cards[link.src], cards[link.dst]
        u0, u1 = src.u + src.du / 2, dst.u - dst.du / 2
        v0, v1 = link.v_out, link.v_in
        cs, cd = src.column, dst.column
        if cs == cd:  # sai à direita, passa entre cartões e entra à esquerda
            g = tracks.get((id(link), cs), u0 + 20)
            gl = u1 - 22
            side = 1 if dst.v > src.v else -1
            near = min((c.v - side * c.dv / 2 for c in columns[cs]
                        if side * (c.v - src.v) > 0),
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
                # para trás, em redes pequenas: fila junto à origem, sem atravessar o
                # corredor de saída (nas enormes juntava demasiados cabos)
                end = v0 if cd < cs and len(links) < FEW else v1
                vc = _corridor(v0, end, step, v_base, corridors)
            points = [(u0, v0), (gs, v0), (gs, vc), (ge, vc), (ge, v1), (u1, v1)]
        link.points = _simplify(points)


def _spread(cards: dict, links: list, gap: float = 8) -> None:
    """Afasta troços paralelos de ligações diferentes que ficaram colados."""
    boxes = [(c.u - c.du / 2 - 4, c.v - c.dv / 2 - 4, c.du + 8, c.dv + 8)
             for c in cards.values()]
    placed = [{}, {}]          # [verticais, horizontais]: balde -> (posição, de, até, ligação)

    def crowded(axis, pos, lo, hi, link):
        return any(abs(pos - p) < gap and min(hi, b) - max(lo, a) > 8
                   and not (o.item == link.item and (o.src == link.src or o.dst == link.dst))
                   for k in range(int(pos // gap) - 1, int(pos // gap) + 2)
                   for p, a, b, o in placed[axis].get(k, ()))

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
            placed[axis].setdefault(int(pos // gap), []).append((pos, lo, hi, link))
        link.points = [tuple(p) for p in points]


def finish(cards: dict, links: list, boundaries: dict, step: float,
           v_base: float = 0, downwards: bool = False) -> tuple:
    """Calcula portas, rotas e etiquetas; devolve (max_u, max_v)."""
    progress.report(progress.GRAPH)
    _ports(cards, links)
    _route(cards, links, boundaries, step, v_base)
    _spread(cards, links)
    untouch(links, [(c.u - c.du / 2 - 4, c.v - c.dv / 2 - 4, c.du + 8, c.dv + 8)
                    for c in cards.values()])
    place_labels(cards, links, step, v_base, downwards)
    max_u = max(c.u + c.du / 2 for c in cards.values())
    max_v = max(c.v + c.dv / 2 for c in cards.values())
    for link in links:
        for u, v in link.points:
            max_u, max_v = max(max_u, u), max(max_v, v)
        x, y, w, h = link.label
        max_u, max_v = max(max_u, x + w), max(max_v, y + h)
    return max_u, max_v
