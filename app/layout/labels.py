"""Coloca as etiquetas /min do grafo sem tapar cartões, belts nem outras etiquetas."""
from bisect import bisect_left, bisect_right
from itertools import islice
from math import ceil

from .. import progress
from .spatial import Grid

LABEL_H = 28
LABEL_ICON = 20
PORT = 3.5            # raio da bola de porta
LABEL_CHAR = 5.2
FAR = 150             # mais longe do que isto da belt, procura-se ponto a ponto
FINE = 3              # passo dessa procura
FEW = 400             # ligações: redes pequenas, onde se procura mais


def rect_of(card) -> tuple:
    """Retângulo (u, v, du, dv) de um cartão."""
    return (card.u - card.du / 2, card.v - card.dv / 2, card.du, card.dv)


def _rect(x1, y1, x2, y2) -> tuple:
    return (min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))


def column_edges(cards: dict) -> dict:
    """coluna -> (borda esquerda, borda direita) em u."""
    result = {}
    for c in cards.values():
        left, right = result.get(c.column, (float("inf"), float("-inf")))
        result[c.column] = (min(left, c.u - c.du / 2), max(right, c.u + c.du / 2))
    return result


def _close_spot(path, w, h, clean):
    """Procura fina à volta da belt, para quando a grelha só dá um ponto longe."""
    xs, ys = [p[0] for p in path], [p[1] for p in path]
    spots = ((x, y)
             for x in range(int(min(xs) - FAR - w / 2), int(max(xs) + FAR - w / 2) + 1, FINE)
             for y in range(int(min(ys) - FAR - h / 2), int(max(ys) + FAR - h / 2) + 1, FINE))
    near = sorted((d, spot) for spot in spots
                  if (d := _distance((spot[0] + w / 2, spot[1] + h / 2), path)) <= FAR)
    return next((spot for _, spot in near if clean(spot)), None)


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
           extra_rows: int) -> tuple:
    """Grelha de pontos livres entre colunas e entre faixas: (xs, ys) ordenados."""
    edges = column_edges(cards)
    columns = sorted(edges)
    gutters = [(edges[col][1] + edges[col + 1][0]) / 2
               for col in columns[:-1] if col + 1 in edges]
    low = min(c.slot for c in cards.values()) - 1
    high = max(c.slot for c in cards.values()) + extra_rows
    xs = sorted((u - w / 2 + d, i, j) for i, u in enumerate(gutters)
                for j, d in enumerate((0, -45, 45)))
    ys = [v_base + (k + 0.5) * step - h / 2 for k in range(int(low), int(high) + 1)]
    return xs, ys


def _nearest_spot(spots, path, w, h, clean):
    """O ponto livre mais próximo da belt: procura em raios crescentes.

    Mesma ordem que ordenar todos os pontos por distância (empates pela linha e coluna).
    """
    xs, ys = spots
    if not xs or not ys:
        return None
    px, py = [p[0] for p in path], [p[1] for p in path]
    limit = (max(abs(xs[0][0] - max(px)), abs(xs[-1][0] - min(px))) + w
             + max(abs(ys[0] - max(py)), abs(ys[-1] - min(py))) + h)
    radius, tried = 64.0, set()
    while True:
        found = {}
        for (x1, y1), (x2, y2) in zip(path, path[1:]):
            left, right = min(x1, x2) - radius - w / 2, max(x1, x2) + radius - w / 2
            top, bottom = min(y1, y2) - radius - h / 2, max(y1, y2) + radius - h / 2
            cols = xs[bisect_left(xs, (left,)):bisect_right(xs, (right, float("inf")))]
            for row in range(bisect_left(ys, top), bisect_right(ys, bottom)):
                for x, col, side in cols:
                    key = (row, col, side, x)
                    if key not in tried and key not in found:
                        distance = _distance((x + w / 2, ys[row] + h / 2), path)
                        if distance <= radius:
                            found[key] = distance
        for key in sorted(found, key=lambda k: (found[k], k)):
            tried.add(key)
            spot = (key[3], ys[key[0]])
            if clean(spot):
                return spot
        if radius > limit:
            return None
        radius *= 2
def place_labels(cards: dict, links: list, step: float, v_base: float,
            downwards: bool) -> None:
    """Coloca as etiquetas /min sem tapar cartões nem outras etiquetas."""
    taken = [rect_of(c) for c in cards.values()]
    for link in links:  # as bolas de porta também são obstáculos
        for (u, v), (nu, _) in ((link.points[0], link.points[1]),
                                (link.points[-1], link.points[-2])):
            u += PORT if nu > u else -PORT
            taken.append((u - PORT, v - PORT, 2 * PORT, 2 * PORT))
    solid, belts = Grid(taken), Grid()
    for link in links:
        for (x1, y1), (x2, y2) in zip(link.points, link.points[1:]):
            belts.add(_rect(x1, y1, x2, y2), link.item)

    def clean(rect, item):
        return not solid.hits(rect) and not belts.hits(rect, item)

    columns = sorted({c.column for c in cards.values()})
    gutters = max(1, len(columns) - 1)
    spot = (LABEL_H, 50) if downwards else (50, LABEL_H)  # (du, dv)
    spots = _spots(cards, step, v_base, *spot, ceil(len(links) / gutters) + 2)
    leftmost = min(c.u for c in cards.values())
    park = max([c.v + c.dv / 2 for c in cards.values()]
               + [v for link in links for _, v in link.points]) + step

    for index, link in enumerate(links):
        progress.report(progress.LABELS, index, len(links))
        w, h = max(map(len, link.caption.split("\n"))) * LABEL_CHAR + 6 + LABEL_ICON, LABEL_H
        if downwards:  # o texto fica horizontal: a largura vai no eixo v
            w, h = h, w
        near = islice(_candidates(link, w, h), 900 if len(links) < 400 else 60)
        found = next(((x, y) for x, y in near if clean((x, y, w, h), link.item)), None)
        if found is None:  # ponto livre mais próximo da própria belt
            free = lambda p: clean((*p, w, h), link.item)
            found = _nearest_spot(spots, link.points, w, h, free)
            if len(links) < FEW and (found is None or _distance(
                    (found[0] + w / 2, found[1] + h / 2), link.points) > FAR):
                found = _close_spot(link.points, w, h, free) or found
        if found is None:  # último recurso: abaixo de todos os cartões
            found = (leftmost - w / 2, park + 16 * len(taken))
        link.label = (*found, w, h)
        taken.append(link.label)
        solid.add(link.label)
