"""Saltos onde dois traços da mesma cor se cruzam sem se ligarem (sem Qt).

Nesta app só os cartões ligam belts: um cruzamento é sempre passagem. O troço
vertical salta em semicírculo; se não couber, salta o horizontal. O arco fica na
própria lista de pontos, para o hover, o tracejado e as bolinhas o seguirem.
"""
from bisect import bisect_left, bisect_right
from math import cos, pi, sin

from .. import progress
from .spatial import Grid

SMALL = 3.5              # raio mínimo que ainda se lê
CORNER, END = 2, 9       # folga a um canto; à ponta (bola de porta)
STEPS = (0, pi / 6, pi / 3, pi / 2)


def _segments(paths, keys) -> dict:
    """cor -> (verticais, horizontais): (posição, de, até, caminho, troço), ordenados."""
    found = {}
    for i, path in enumerate(paths):
        upright, flat = found.setdefault(keys[i], ([], []))
        for n, ((x1, y1), (x2, y2)) in enumerate(zip(path, path[1:])):
            if abs(x1 - x2) < 1e-6 and abs(y1 - y2) > 1e-6:
                upright.append((x1, min(y1, y2), max(y1, y2), i, n))
            elif abs(y1 - y2) < 1e-6 and abs(x1 - x2) > 1e-6:
                flat.append((y1, min(x1, x2), max(x1, x2), i, n))
    for groups in found.values():
        for group in groups:
            group.sort()
    return found


def _between(lines, low, high):
    for k in range(bisect_left(lines, (low,)), bisect_right(lines, (high, float("inf")))):
        yield lines[k]


def _crossings(segment, others):
    """Os traços perpendiculares que atravessam o interior de `segment`."""
    pos, low, high, path, _ = segment
    return [o for o in _between(others, low + .5, high - .5)
            if o[1] + .5 < pos < o[2] - .5 and o[3] != path]


def _rect(upright, across1, across2, along1, along2) -> tuple:
    a, b = sorted((across1, across2))
    return ((a, along1, b - a, along2 - along1) if upright
            else (along1, a, along2 - along1, b - a))


def _fits(segment, last, group, span, radius, side, upright, parallel, others, solid):
    pos, low, high, _, n = segment
    start, end = span
    # o primeiro e o último troço do caminho acabam numa porta
    margins = [CORNER, CORNER]
    for terminal, at_low in ((n == 0, last[0]), (n == last[2] - 2, last[1])):
        if terminal:
            margins[0 if at_low else 1] = END
    if start < low + margins[0] or end > high - margins[1]:
        return False
    if solid.hits(_rect(upright, pos + side, pos + side * (radius + 1), start, end)):
        return False
    reach = sorted((pos + side, pos + side * (radius + 2)))
    for q, a, b, *_ in _between(parallel, *reach):               # outro traço ao lado
        if min(b, end) > max(a, start) - 2:
            return False
    for q, a, b, *_ in _between(others, start - 2, end + 2):     # um canto junto ao arco
        if reach[0] <= a <= reach[1] or reach[0] <= b <= reach[1]:
            return False
    # as linhas saltadas têm de continuar para os dois lados do arco
    return all(o[1] <= min(pos - 2, pos + side * (radius + 2))
               and o[2] >= max(pos + 2, pos + side * (radius + 2)) for o in group)


def _hop(segment, path, crossed, radius, upright, parallel, others, solid):
    """Junta cruzamentos próximos num só arco; devolve (arcos, falhados)."""
    groups = []
    for other in crossed:                                    # já vêm por ordem
        if groups and other[0] - groups[-1][-1][0] < 2 * radius + 2:
            groups[-1].append(other)
        else:
            groups.append([other])
    n = segment[4]
    axis = 1 if upright else 0
    forward = path[n + 1][axis] > path[n][axis]
    ends = (forward, not forward, len(path))     # (início em baixo?, fim em baixo?, pontos)
    arcs, failed = [], []
    sides = (1, -1) if upright else (-1, 1)      # vertical: à direita; horizontal: por cima
    for group in groups:
        for size, side in ((r, s) for r in (radius, SMALL) for s in sides):
            span = (group[0][0] - size, group[-1][0] + size)
            if _fits(segment, ends, group, span, size, side, upright, parallel, others, solid):
                arcs.append((*span, size, side))
                break
        else:
            failed += group
    return arcs, failed


def _arc(pos, start, end, radius, side, upright) -> list:
    spots = [(start + radius * (1 - cos(t)), pos + side * radius * sin(t)) for t in STEPS]
    spots += [(end - radius + radius * sin(t), pos + side * radius * cos(t)) for t in STEPS]
    points = [(across, along) if upright else (along, across) for along, across in spots]
    return [p for k, p in enumerate(points) if not k or p != points[k - 1]]


def bridge(paths, keys, radii, solid=()) -> tuple:
    """(caminhos a desenhar, arcos de cada caminho).

    `keys` é a cor de cada caminho, `radii` o raio do seu salto e `solid` os
    retângulos (cartões, etiquetas, setas, portas) que os arcos não tapam.
    Um cruzamento já escondido por um deles não precisa de salto.
    """
    hidden, found = Grid(solid), _segments(paths, keys)
    arcs = {}                                        # (caminho, troço) -> [(arco)]
    for upright_lines, flat_lines in found.values():
        left = {}                                    # troço horizontal -> verticais
        for segment in upright_lines:
            progress.report(progress.BRIDGES)
            crossed = [o for o in _crossings(segment, flat_lines)
                       if not hidden.hits((segment[0] - .5, o[0] - .5, 1, 1))]
            if not crossed:
                continue
            i, n = segment[3:]
            done, failed = _hop(segment, paths[i], crossed, radii[i], True,
                                upright_lines, flat_lines, hidden)
            arcs[i, n] = [(segment[0], *arc, True) for arc in done]
            for other in failed:
                left.setdefault(other, []).append(segment)
        for segment, crossed in left.items():
            i, n = segment[3:]
            done, _ = _hop(segment, paths[i], sorted(crossed), radii[i], False,
                           flat_lines, upright_lines, hidden)
            arcs[i, n] = [(segment[0], *arc, False) for arc in done]
    drawn, hops = [], []
    for i, path in enumerate(paths):
        points, mine = list(path[:1]), []
        for n, (a, b) in enumerate(zip(path, path[1:])):
            todo = sorted(arcs.get((i, n), ()), key=lambda arc: arc[1])
            if todo:
                axis = 1 if todo[0][-1] else 0
                backwards = b[axis] < a[axis]
                for arc in reversed(todo) if backwards else todo:
                    bend = _arc(*arc)
                    bend = bend[::-1] if backwards else bend
                    points += bend
                    mine.append(bend)
            points.append(b)
        drawn.append(points)
        hops.append(mine)
    return drawn, hops
