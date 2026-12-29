"""Planta 2D em foundations: filas de máquinas, corredores de belts e andares."""
from dataclasses import dataclass, field
from math import ceil

from .. import rules
from .routing import count_crossings, route
from .stages import MACHINE, rows

F = rules.FOUNDATION_M
GAP, LANE = 2, 7          # folga entre peças e altura de uma fila de corredor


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
    floor: int
    points: list
    length: float
    lift: int = 0          # andares percorridos num lift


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


def _lay_row(data, net, keys, wanted, width) -> tuple:
    """Coloca as peças perto da posição desejada, sem sobreposições; quebra em filas."""
    placed, lines = [], []
    for key in sorted(keys, key=lambda k: (wanted[k], k)):
        w, h = _size(data, net.nodes[key])
        choices = [(max(end, wanted[key] - w / 2, 0), i) for i, (end, _) in enumerate(lines)]
        choices = [(x, i) for x, i in choices if x + w <= width]
        if choices:
            x, index = min(choices)
        else:
            x, index = max(0, min(wanted[key] - w / 2, width - w)), len(lines)
            lines.append((0, 0))
        lines[index] = (x + w + GAP, max(lines[index][1], h))
        placed.append((key, x, index, w, h))
    offsets, y = [], 0
    for _, tall in lines:
        offsets.append(y)
        y += max(tall + 3, LANE)
    return [(key, x, offsets[i], w, h) for key, x, i, w, h in placed], y


def build_plant(data, plan, max_depth=12) -> Plant:
    net, where = plan.network, rows(data, plan)
    blocks = {}
    for key, (stage, line) in where.items():
        blocks.setdefault(stage, {}).setdefault(line, []).append(key)
    machine_width = [sum(_size(data, net.nodes[k])[0] + GAP for k in lines.get(MACHINE, []))
                     for lines in blocks.values()]
    width = min(max(machine_width, default=F) + 2 * F, max_depth * F * 2)
    near = {}
    for edge in net.edges:
        near.setdefault(edge.src, []).append(edge.dst)
        near.setdefault(edge.dst, []).append(edge.src)

    plant, x_of, floor, depth = Plant(), {}, 0, 0
    for stage in sorted(blocks):
        lines, placed, height = blocks[stage], [], 0
        for line in (MACHINE, 0, 2):  # máquinas primeiro: os corredores seguem-nas
            keys = lines.get(line, [])
            if not keys:
                continue
            wanted = {}
            for position, key in enumerate(keys):
                known = [x_of[n] for n in near.get(key, []) if n in x_of]
                fallback = position * (width / max(1, len(keys)))
                wanted[key] = sum(known) / len(known) if known else fallback
            laid, used = _lay_row(data, net, keys, wanted, width)
            for key, x, _, w, _ in laid:
                x_of[key] = x + w / 2
            placed.append((line, laid, used))
        placed.sort()
        total = sum(used + GAP for _, _, used in placed)
        if depth and depth + total > max_depth * F:
            plant.floors.append(depth)
            floor, depth = floor + 1, 0
        for _, laid, used in placed:
            for key, x, y, w, h in laid:
                plant.pieces[key] = Piece(key, floor, x, depth + height + y, w, h)
            height += used + GAP
        depth += height
    plant.floors.append(depth)
    plant.floors = [(ceil(width / F), max(1, ceil(d / F))) for d in plant.floors]
    tallest = max((data.buildings.get(n.building, {}).get("size", {}) or {}).get("height_m", 0)
                  for n in net.nodes.values()) if net.nodes else 8
    plant.floor_height = 4 * ceil((tallest + 2) / 4)
    route(data, net, plant)
    plant.crossings = count_crossings(plant)
    return plant
