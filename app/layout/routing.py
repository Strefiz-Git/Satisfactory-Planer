"""Encaminhamento da planta: corredores com faixas próprias e colunas de lifts.

Entre filas de peças há corredores horizontais; cada troço horizontal ocupa uma
faixa livre. Para saltar filas usa-se um troço vertical numa zona sem peças. Os
lifts usam uma coluna sem peças nos andares que atravessam, à mesma posição
(x, y) no andar de partida e no de chegada.
"""
from bisect import bisect_left, bisect_right
from dataclasses import dataclass

from .. import progress
from .lanes import assign_lanes
from .spatial import Intervals, Ranges, nearest_free

MARGIN = 4          # folga lateral livre, em metros
SHAFT = 1.5         # distância entre colunas de lifts
SPACE = 0.75        # distância mínima entre troços verticais paralelos
CLEAR = 0.75        # folga entre um troço vertical e uma peça
STUB = 2            # metros entre uma peça e a primeira faixa do corredor
TRACK = 1           # distância entre faixas horizontais
EMPTY = 3           # altura de um corredor sem faixas


@dataclass
class Routing:
    places: dict    # nó -> (andar, x, y, largura, altura)
    paths: dict     # ligação -> (andar de partida, de chegada, troço, troço de chegada)
    depths: list    # profundidade de cada andar, em metros
    width: float


def _keep_away(taken, x, space=SPACE) -> None:
    taken.add(x - space, x + space)


def _ports(net, where, pieces, aim) -> tuple:
    """x de cada porta, sem dois troços verticais colados no mesmo corredor."""
    table = {}
    for k, edge in enumerate(net.edges):
        table.setdefault((edge.src, "out"), []).append(k)
        table.setdefault((edge.dst, "in"), []).append(k)
    xs, used = {}, {}
    for (node, side), edges in sorted(table.items(), key=lambda t: (t[0][1] == "in", t[0][0])):
        x, w, _ = pieces[node]
        floor, row = where[node]
        taken = used.setdefault((floor, row + (side == "out")), Intervals())
        progress.report(progress.PLANT)
        edges.sort(key=lambda k: aim(k, side))
        for i, k in enumerate(edges):
            ideal = x + w * (i + 1) / (len(edges) + 1)
            other = xs.get((k, "out"))
            edge = net.edges[k]
            if (side == "in" and other is not None and where[edge.src] == (floor, row - 1)
                    and abs(other - ideal) <= 1 and x < other < x + w):
                xs[k, side] = other           # ligação direta, sem curva
                continue
            shifts = [0] + [s * d * 0.25 for d in range(1, int(4 * w)) for s in (1, -1)]
            found = next((ideal + s for s in shifts
                          if x + 0.4 <= ideal + s <= x + w - 0.4 and not taken.hit(ideal + s)),
                         ideal)
            xs[k, side] = found
            _keep_away(taken, found)
    return xs, used


def _column(ideal, sets) -> float:
    """x o mais perto possível de `ideal`, fora das peças e dos outros verticais."""
    return nearest_free(round(ideal * 2) / 2, sets, 0.5)


def _blocked(lines) -> list:
    """Por fila, o que as peças ocupam em x."""
    result = []
    for line in lines:
        spans = Intervals()
        for _, x, w, _ in line:
            spans.add(x - CLEAR, x + w + CLEAR)
        result.append(spans)
    return result


def _lifts(net, where, pieces, blocked, shafts) -> dict:
    """Coluna de cada lift: sem peças em nenhum dos andares que atravessa."""
    chosen = {}
    done = [Intervals() for _ in blocked]         # lifts já colocados, por andar
    solid = []                                    # peças de todas as filas, por andar
    for rows in blocked:
        spans = Intervals()
        for row in rows:
            for a, b in zip(row.starts, row.ends):
                spans.add(a, b)
        solid.append(spans)
    for k, edge in enumerate(net.edges):
        progress.report(progress.PLANT)
        low, high = sorted((where[edge.src][0], where[edge.dst][0]))
        if low == high:
            continue
        floors = range(low, high + 1)
        ideal = sum(pieces[n][0] + pieces[n][1] / 2 for n in (edge.src, edge.dst)) / 2
        x = _column(ideal, [s for f in floors for s in (solid[f], done[f])])
        chosen[k] = x
        for f in floors:
            _keep_away(done[f], x, SHAFT)
            _keep_away(shafts[f], x)              # conta em todos os corredores do andar
    return chosen


def _clean(points) -> list:
    """Retira pontos repetidos e intermédios colineares."""
    result = []
    for p in points:
        if result and result[-1] == p:
            continue
        if len(result) > 1 and any(result[-2][i] == result[-1][i] == p[i] for i in (0, 1)):
            result.pop()
        result.append(p)
    return result


def route(net, floors, width) -> Routing:
    where, pieces = {}, {}
    for f, lines in enumerate(floors):
        for r, line in enumerate(lines):
            for key, x, w, h in line:
                where[key], pieces[key] = (f, r), (x, w, h)

    def aim(k, side):
        other = net.edges[k].dst if side == "out" else net.edges[k].src
        return pieces[other][0] + pieces[other][1] / 2

    ports, used = _ports(net, where, pieces, aim)
    blocked = [_blocked(lines) for lines in floors]
    shafts = [Intervals() for _ in floors]        # colunas de lifts, por andar
    shaft_x = _lifts(net, where, pieces, blocked, shafts)
    spans_of = [Ranges(len(lines)) for lines in floors]        # peças, por fila
    used_of = [Ranges(len(lines) + 1) for lines in floors]     # verticais, por corredor
    for f, rows in enumerate(blocked):
        for r, row in enumerate(rows):
            for a, b in zip(row.starts, row.ends):
                spans_of[f].add(r, a, b)
    for (f, c), taken in used.items():
        for a, b in zip(taken.starts, taken.ends):
            used_of[f].add(c, a, b)

    # 1.º passo: x de cada troço vertical e os troços horizontais de cada corredor
    corridors, plans = {}, {}

    def span(floor, corridor, top, bottom, key):
        if abs(top - bottom) > 1e-6:
            corridors.setdefault((floor, corridor), []).append((top, bottom, key))

    for k, edge in enumerate(net.edges):
        progress.report(progress.PLANT)
        (f1, r1), (f2, r2) = where[edge.src], where[edge.dst]
        x1, x2 = ports[k, "out"], ports[k, "in"]
        out, into = r1 + 1, r2
        if f1 != f2:
            xs = shaft_x[k]
            span(f1, out, x1, xs, (k, "a"))
            span(f2, into, xs, x2, (k, "b"))
            plans[k] = (f1, f2, x1, xs, x2, out, into)
        elif out == into:
            span(f1, out, x1, x2, (k, "a"))
            plans[k] = (f1, f2, x1, None, x2, out, into)
        else:
            low, high = sorted((out, into))
            xv = _column((x1 + x2) / 2, spans_of[f1].sets(low, high - 1)
                         + used_of[f1].sets(low, high) + [shafts[f1]])
            for c in range(low, high + 1):
                used_of[f1].add(c, xv - SPACE, xv + SPACE)
            down = out < into
            span(f1, out, x1 if down else xv, xv if down else x1, (k, "a"))
            span(f1, into, xv if down else x2, x2 if down else xv, (k, "b"))
            plans[k] = (f1, f2, x1, xv, x2, out, into)

    # 2.º passo: faixas e alturas; 3.º passo: coordenadas
    lane, count = {}, {}
    for where_at, segments in corridors.items():
        progress.report(progress.PLANT)
        found = assign_lanes(segments)
        lane.update(found)
        count[where_at] = max(found.values()) + 1
    tops, rows_y, places, depths = {}, {}, {}, []
    for f, lines in enumerate(floors):
        y = 0
        for r in range(len(lines) + 1):
            n = count.get((f, r), 0)
            tops[f, r] = y
            y += 2 * STUB + (n - 1) * TRACK if n else EMPTY
            if r < len(lines):
                rows_y[f, r] = y
                for key, *_ in lines[r]:
                    places[key] = (f, pieces[key][0], y, pieces[key][1], pieces[key][2])
                y += max(p[3] for p in lines[r])
        depths.append(y)

    def level(floor, corridor, key):
        return tops[floor, corridor] + STUB + lane.get(key, 0) * TRACK

    paths = {}
    for k, (f1, f2, x1, xv, x2, out, into) in plans.items():
        edge = net.edges[k]
        start = (x1, places[edge.src][2] + places[edge.src][4])
        end = (x2, places[edge.dst][2])
        a, b = level(f1, out, (k, "a")), level(f2, into, (k, "b"))
        if f1 != f2:
            at = min(a, b)                    # o lift está no mesmo (x, y) nos dois andares
            paths[k] = (f1, f2, _clean([start, (x1, a), (xv, a), (xv, at)]),
                        _clean([(xv, at), (xv, b), (x2, b), end]))
        elif xv is None:
            paths[k] = (f1, f2, _clean([start, (x1, a), (x2, a), end]), [])
        else:
            paths[k] = (f1, f2, _clean([start, (x1, a), (xv, a), (xv, b), (x2, b), end]), [])
    # colunas fora das peças podem sair pelos dois lados: recentrar tudo
    xs = [x for f in paths.values() for part in f[2:] for x, _ in part]
    xs += [edge for _, x, _, w, _ in places.values() for edge in (x, x + w)]
    shift = MARGIN - min(xs, default=0)
    places = {k: (f, x + shift, y, w, h) for k, (f, x, y, w, h) in places.items()}
    paths = {k: (a, b, [(x + shift, y) for x, y in one], [(x + shift, y) for x, y in two])
             for k, (a, b, one, two) in paths.items()}
    return Routing(places, paths, depths, max(width, max(xs, default=0) + shift) + MARGIN)


def floor_paths(plant, floor) -> list:
    """(belt, troço, "partida" | "chegada") do que se vê num andar."""
    found = [(b, b.points, "partida") for b in plant.belts if b.floor == floor]
    found += [(b, b.arrival, "chegada") for b in plant.belts
              if b.lift and b.floor + b.lift == floor]
    return found


def count_crossings(plant, limit=4000) -> int:
    """Cruzamentos entre troços horizontais e verticais do mesmo andar."""
    total = 0
    for floor in range(len(plant.floors)):
        progress.report(progress.PLANT)
        flat, upright = [], []
        for belt, points, _ in floor_paths(plant, floor)[:limit]:
            for (x1, y1), (x2, y2) in zip(points, points[1:]):
                if y1 == y2 and x1 != x2:
                    flat.append((y1, min(x1, x2), max(x1, x2), belt.edge))
                elif x1 == x2 and y1 != y2:
                    upright.append((x1, min(y1, y2), max(y1, y2), belt.edge))
        upright.sort()
        xs = [u[0] for u in upright]
        for y, left, right, edge in flat:
            for k in range(bisect_right(xs, left), bisect_left(xs, right)):
                if upright[k][1] < y < upright[k][2] and upright[k][3] != edge:
                    total += 1
    return total
