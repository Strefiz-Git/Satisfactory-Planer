"""Lista de construção: passos com id estável, materiais, energia, clocks e avisos."""
import hashlib
from collections import Counter
from dataclasses import dataclass, field
from math import ceil

from . import formatting, progress, rules, shards
from .layout.plant import build_plant
from .network.model import PIPE_JUNCTION
from .step_ids import NodeIds, digest


@dataclass
class Checklist:
    steps: list = field(default_factory=list)      # (id, secção, texto)
    materials: Counter = field(default_factory=Counter)
    shards: int = 0
    sloops: int = 0
    plant: object = None
    seen: Counter = field(default_factory=Counter)   # identidades e textos repetidos
    legacy: dict = field(default_factory=dict)       # id antigo (do texto) -> id atual

    def add(self, section: str, text: str, identity: tuple) -> None:
        key = digest(section, identity, self.seen[identity])
        self.seen[identity] += 1
        old = hashlib.sha1(f"{section}|{text}|{self.seen[section, text]}".encode()).hexdigest()[:12]
        self.seen[section, text] += 1
        self.legacy[old] = key
        self.steps.append((key, section, text))

    def migrate(self, checked: list) -> None:
        """Projetos antigos guardaram ids do texto; troca-os, na própria lista."""
        checked[:] = list(dict.fromkeys(self.legacy.get(key, key) for key in checked))


def _cost(data, result, building: str, times: int) -> None:
    for item, amount in data.build_cost(building):
        result.materials[item] += amount * times


def build(data, plan, options) -> Checklist:
    progress.report(progress.PLANT)
    result = Checklist(plant=build_plant(data, plan, options.max_depth,
                                        options.max_floors, options.max_width))
    net, plant = plan.network, result.plant
    ids = NodeIds(net)
    number = {key: i + 1 for i, key in enumerate(sorted(plant.pieces, key=lambda k: (
        plant.pieces[k].floor, plant.pieces[k].y, plant.pieces[k].x)))}

    def name(key):
        node = net.nodes[key]
        return f"{node.label} #{number[key]}"

    for floor, (wide, deep) in enumerate(plant.floors):
        result.add("Foundations", f"Andar {floor + 1}: {wide} x {deep} foundations "
                                  f"({wide * deep} no total)", (floor, wide, deep))
        _cost(data, result, "Build_Foundation_8x1_01_C", wide * deep)
    for key in sorted(number, key=number.get):
        node, piece = net.nodes[key], plant.pieces[key]
        at = f"andar {piece.floor + 1}, x {piece.x:.0f} m, y {piece.y:.0f} m"
        if node.building:
            what = data.recipes[node.recipe].name if node.recipe else data.item_name(node.item)
            section = "Máquinas" if node.kind == "machine" else "Extratores"
            result.add(section, f"{name(key)}: {what}, clock {formatting.percent(node.clock)} ({at})",
                       ids[key])
            _cost(data, result, node.building, 1)
        elif node.kind == PIPE_JUNCTION:  # o manifold só usa 3 ligações: junção em T
            result.add("Pipeline Junctions", f"{name(key)} ({at})", ids[key])
            _cost(data, result, "Build_PipelineJunction_T_C", 1)
        elif node.kind in ("splitter", "merger"):
            suffix = "Smart" if node.smart else ""
            result.add("Splitters e mergers", f"{name(key)} {suffix} ({at})", ids[key])
            _cost(data, result, f"Build_ConveyorAttachment{node.kind.title()}"
                                f"{'Smart' if node.smart else ''}_C", 1)
    for index, belt in enumerate(plant.belts):
        progress.report(progress.CHECKLIST, index, len(plant.belts))
        edge = net.edges[belt.edge]
        fluid = data.is_fluid(edge.item)
        mk = options.pipe if fluid else options.belt
        kind = "Pipe" if fluid else "Belt"
        lift = ""
        if belt.lift:
            x, y = belt.points[-1]
            lift = (f", lift do andar {belt.floor + 1} para o {belt.floor + belt.lift + 1} "
                    f"em x {x:.0f} m, y {y:.0f} m")
        result.add("Belts e pipes", f"{kind} Mk{mk} {name(edge.src)} para {name(edge.dst)}: "
                   f"{data.item_name(edge.item)} {formatting.rate(edge.rate, fluid)}, "
                   f"cerca de {belt.length:.0f} m{lift}",
                   (kind, mk, edge.item, ids[edge.src], ids[edge.dst]))
        segments = ceil(belt.length / (rules.PIPE_SEGMENT_M if fluid else rules.BELT_SEGMENT_M))
        building = (f"Build_Pipeline{'MK2' if mk == 2 else ''}_C" if fluid
                    else f"Build_ConveyorBeltMk{mk}_C")
        _cost(data, result, building, segments)
    order = ["Foundations", "Extratores", "Máquinas", "Splitters e mergers", "Pipeline Junctions",
             "Belts e pipes"]
    result.steps.sort(key=lambda step: order.index(step[1]))
    result.shards = sum(g.shards for g in plan.groups) + shards.extractors(net)
    result.sloops = sum(g.sloops * g.count for g in plan.groups)
    return result
