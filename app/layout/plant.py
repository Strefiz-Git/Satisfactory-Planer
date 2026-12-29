"""Planta 2D em foundations: filas de máquinas, corredores de belts e andares."""
from dataclasses import dataclass, field
from math import ceil

from .. import rules
from .routing import count_crossings, route
from .stages import MACHINE, rows

F = rules.FOUNDATION_M
GAP = 2                    # folga mínima entre peças da mesma fila
ROW_GUESS = 5              # corredor presumido na primeira divisão por andares


@dataclass
class Piece:
    node: int
    floor: int
    x: float
    y: float
    w: float
    h: float


@dataclass
class Belt:
    edge: int
    floor: int             # andar de partida
    points: list           # troço no andar de partida (até ao lift, se houver)
    length: float
    lift: int = 0          # andares percorridos num lift (negativo: desce)
    arrival: list = field(default_factory=list)  # troço no andar de chegada


@dataclass
class Plant:
    pieces: dict = field(default_factory=dict)
    belts: list = field(default_factory=list)
    floors: list = field(default_factory=list)   # (largura, profundidade) em foundations
    crossings: int = 0
    floor_height: int = 12


def _size(data, node) -> tuple:
    if node.building:
        return data.building_size(node.building)
    side = rules.SPLITTER_SIZE_M
    return side, side


def _lay_row(data, net, keys, wanted, width) -> list:
    """Peças perto da posição desejada, sem sobreposições; quebra em várias filas."""
    lines, ends = [], []
    for key in sorted(keys, key=lambda k: (wanted[k], k)):
        w, h = _size(data, net.nodes[key])
        choices = [(max(end, wanted[key] - w / 2, 0), i) for i, end in enumerate(ends)]
        choices = [(x, i) for x, i in choices if x + w <= width]
        if choices:
            x, index = min(choices)
        else:
            x, index = max(0, min(wanted[key] - w / 2, width - w)), len(lines)
            lines.append([])
            ends.append(0)
        ends[index] = x + w + GAP
        lines[index].append((key, x, w, h))
    return lines


def _stages(data, net, where) -> tuple:
    """etapa -> filas de peças (distribuição, máquinas, recolha) e largura útil."""
    blocks = {}
    for key, (stage, line) in where.items():
        blocks.setdefault(stage, {}).setdefault(line, []).append(key)
    machine_width = [sum(_size(data, net.nodes[k])[0] + GAP for k in lines.get(MACHINE, []))
                     for lines in blocks.values()]
    widest = max((_size(data, n)[0] for n in net.nodes.values()), default=F)
    width = max(min(max(machine_width, default=F) + 2 * F, 2 * F * 12), widest)
    near = {}
    for edge in net.edges:
        near.setdefault(edge.src, []).append(edge.dst)
        near.setdefault(edge.dst, []).append(edge.src)
    stages, x_of = [], {}
    for stage in sorted(blocks):
        lines, placed = blocks[stage], {}
        for line in (MACHINE, 0, 2):  # máquinas primeiro: os corredores seguem-nas
            keys = lines.get(line, [])
            if not keys:
                continue
            wanted = {}
            for position, key in enumerate(keys):
                known = [x_of[n] for n in near.get(key, []) if n in x_of]
                fallback = position * (width / max(1, len(keys)))
                wanted[key] = sum(known) / len(known) if known else fallback
            placed[line] = _lay_row(data, net, keys, wanted, width)
            for row in placed[line]:
                for key, x, w, _ in row:
                    x_of[key] = x + w / 2
        stages.append([row for line in sorted(placed) for row in placed[line]])
    return stages, width


def _split(stages, breaks, limit) -> list:
    """Agrupa etapas em andares: [[índices de etapa], ...]."""
    floors, depth = [[]], 0
    for index, lines in enumerate(stages):
        need = sum(max(p[3] for p in row) + ROW_GUESS for row in lines)
        if floors[-1] and (index in breaks or depth + need > limit):
            floors.append([])
            depth = 0
        floors[-1].append(index)
        depth += need
    return floors


def build_plant(data, plan, max_depth=12) -> Plant:
    net = plan.network
    stages, width = _stages(data, net, rows(data, plan))
    breaks, limit = set(), max_depth * F
    while True:  # as faixas dos corredores só se conhecem depois de encaminhar
        groups = _split(stages, breaks, limit)
        floors = [[row for i in group for row in stages[i]] for group in groups]
        result = route(net, floors, width)
        deep = [g for g, depth in zip(groups, result.depths) if depth > limit and len(g) > 1]
        if not deep:
            break
        breaks.update(g[-1] for g in deep)

    plant = Plant()
    for key, (floor, x, y, w, h) in result.places.items():
        plant.pieces[key] = Piece(key, floor, x, y, w, h)
    plant.floors = [(ceil(result.width / F), max(1, ceil(d / F))) for d in result.depths]
    tallest = max(((data.buildings.get(n.building, {}).get("size", {}) or {}).get("height_m", 0)
                   for n in net.nodes.values()), default=8)
    plant.floor_height = 4 * ceil((tallest + 2) / 4)
    for k in range(len(net.edges)):
        source, target, path, arrival = result.paths[k]
        lift = target - source
        length = sum(abs(b[0] - a[0]) + abs(b[1] - a[1])
                     for part in (path, arrival) for a, b in zip(part, part[1:]))
        length += abs(lift) * plant.floor_height
        plant.belts.append(Belt(k, source, path, max(1, length), lift, arrival))
    plant.crossings = count_crossings(plant)
    return plant
