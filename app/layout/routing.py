"""Belts em ângulos retos entre portas, e contagem de cruzamentos."""
from bisect import bisect_left, bisect_right



def _ports(net, plant) -> dict:
    """Espalha as ligações de cada peça pelo lado de entrada e de saída."""
    ins, outs = {}, {}
    for k, edge in enumerate(net.edges):
        outs.setdefault(edge.src, []).append(k)
        ins.setdefault(edge.dst, []).append(k)
    points = {}
    for table, side, other in ((outs, "out", "dst"), (ins, "in", "src")):
        for key, edges in table.items():
            piece = plant.pieces[key]
            edges.sort(key=lambda k: plant.pieces[getattr(net.edges[k], other)].x)
            for i, k in enumerate(edges):
                x = piece.x + piece.w * (i + 1) / (len(edges) + 1)
                y = piece.y + (piece.h if side == "out" else 0)
                points[(k, side)] = (x, y)
    return points


def route(data, net, plant) -> None:
    from .plant import Belt
    points = _ports(net, plant)
    used = {}
    for k, edge in enumerate(net.edges):
        source, target = plant.pieces[edge.src], plant.pieces[edge.dst]
        (x1, y1), (x2, y2) = points[(k, "out")], points[(k, "in")]
        channel = int(y1 // 4)
        offset = used.get((source.floor, channel), 0)
        used[(source.floor, channel)] = offset + 1
        bend = y1 + 1 + (offset % 6) * 0.5
        path = [(x1, y1), (x1, bend), (x2, bend), (x2, y2)]
        length = sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(path, path[1:]))
        lift = target.floor - source.floor
        length += abs(lift) * plant.floor_height
        plant.belts.append(Belt(k, source.floor, path, max(1, length), lift))


def count_crossings(plant, limit=4000) -> int:
    """Cruzamentos entre troços horizontais e verticais do mesmo andar."""
    total = 0
    for floor in range(len(plant.floors)):
        belts = [b for b in plant.belts if b.floor == floor and not b.lift][:limit]
        flat, upright = [], []
        for index, belt in enumerate(belts):
            for (x1, y1), (x2, y2) in zip(belt.points, belt.points[1:]):
                if y1 == y2 and x1 != x2:
                    flat.append((y1, min(x1, x2), max(x1, x2), index))
                elif x1 == x2 and y1 != y2:
                    upright.append((x1, min(y1, y2), max(y1, y2), index))
        upright.sort()
        xs = [u[0] for u in upright]
        for y, left, right, index in flat:
            for k in range(bisect_right(xs, left), bisect_left(xs, right)):
                if upright[k][1] < y < upright[k][2] and upright[k][3] != index:
                    total += 1
    return total
