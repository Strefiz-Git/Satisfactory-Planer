"""Lista de construção: passos com id estável, materiais, energia, clocks e avisos."""
import hashlib
from collections import Counter
from dataclasses import dataclass, field
from math import ceil

from . import formatting, progress, rules, shards
from .i18n import fmt, source, tr
from .layout.plant import build_plant
from .network.model import JUNCTIONS, PIPE_JUNCTION
from .step_ids import NodeIds, digest


ORDER = ("Foundations", "Extratores", "Máquinas", "Splitters e mergers", "Pipeline Junctions",
         "Belts e pipes")


@dataclass(frozen=True)
class StepInfo:
    """Onde e como mostrar um passo; não entra no id nem no texto."""
    floor: int                 # 0 = primeiro andar; um belt fica no andar de partida
    label: str                 # nome curto do passo
    detail: str                # texto secundário: posição, caudal
    icon: str                  # classe do jogo
    group: tuple = None        # None: o passo fica direto na categoria
    title: str = ""            # nome do grupo, sem a contagem
    target: tuple = None       # na Planta: ("card", peça), ("link", ligação) ou ("floor", andar)
    material: str = ""         # o que o filtro da Planta pode esconder
    words: str = ""            # nomes que a pesquisa também encontra


@dataclass
class Checklist:
    steps: list = field(default_factory=list)      # (id, secção, texto)
    materials: Counter = field(default_factory=Counter)
    shards: int = 0
    sloops: int = 0
    plant: object = None
    seen: Counter = field(default_factory=Counter)   # identidades e textos repetidos
    legacy: dict = field(default_factory=dict)       # id antigo (do texto) -> id atual
    info: dict = field(default_factory=dict)         # id -> StepInfo

    def add(self, section: str, text: str, identity: tuple, info: StepInfo) -> None:
        key = digest(section, identity, self.seen[identity])
        self.seen[identity] += 1
        portuguese = source(text)       # os ids antigos saíram do texto em português
        old = hashlib.sha1(f"{section}|{portuguese}|{self.seen[section, portuguese]}"
                           .encode()).hexdigest()[:12]
        self.seen[section, portuguese] += 1
        self.legacy[old] = key
        self.steps.append((key, section, text))
        self.info[key] = info

    def migrate(self, checked: list) -> None:
        """Projetos antigos guardaram ids do texto; troca-os, na própria lista."""
        checked[:] = list(dict.fromkeys(self.legacy.get(key, key) for key in checked))


def tree(found: Checklist) -> list:
    """[(andar, [(categoria, [(grupo, [(id, texto)])])])], pela ordem de construção."""
    floors: dict = {}
    for key, section, text in found.steps:
        info = found.info[key]
        groups = floors.setdefault(info.floor, {}).setdefault(section, {})
        groups.setdefault(info.group, []).append((key, text))
    return [(floor, [(section, list(floors[floor][section].items()))
                     for section in ORDER if section in floors[floor]])
            for floor in sorted(floors)]


def group_title(found: Checklist, section: str, steps: list) -> str:
    """«8× Constructor · Iron Rod · 93,75%» nas máquinas; o material nos belts e pipes."""
    title = found.info[steps[0][0]].title
    return title if section == "Belts e pipes" else f"{len(steps)}× {title}"


def _cost(data, result, building: str, times: int) -> None:
    for item, amount in data.build_cost(building):
        result.materials[item] += amount * times


def build(data, plan, options) -> Checklist:
    progress.report(progress.PLANT)
    result = Checklist(plant=build_plant(data, plan, options.max_depth,
                                        options.max_floors, options.max_width,
                                        options.plant_priority))
    net, plant = plan.network, result.plant
    ids = NodeIds(net)
    number = {key: i + 1 for i, key in enumerate(sorted(plant.pieces, key=lambda k: (
        plant.pieces[k].floor, plant.pieces[k].y, plant.pieces[k].x)))}

    def name(key):
        node = net.nodes[key]
        return fmt("{label} #{n}", label=node.label, n=number[key])

    for floor, (wide, deep) in enumerate(plant.floors):
        result.add("Foundations", tr(
            "Andar {floor}: {wide} x {deep} foundations ({total} no total)",
            floor=floor + 1, wide=wide, deep=deep, total=wide * deep), (floor, wide, deep),
                   StepInfo(floor, tr("{wide} × {deep} foundations ({total} no total)",
                                      wide=wide, deep=deep, total=wide * deep), "",
                            "Build_Foundation_8x1_01_C", target=("floor", floor)))
        _cost(data, result, "Build_Foundation_8x1_01_C", wide * deep)
    for key in sorted(number, key=number.get):
        node, piece = net.nodes[key], plant.pieces[key]
        at = tr("andar {floor}, x {x} m, y {y} m", floor=piece.floor + 1,
                x=f"{piece.x:.0f}", y=f"{piece.y:.0f}")
        spot = f"x {piece.x:.0f} m, y {piece.y:.0f} m"
        carried = data.item_name(node.item) if node.item else ""
        hidden = node.item if node.kind in JUNCTIONS else ""
        if node.building:
            what = (data.recipes[node.recipe].name if node.recipe else
                    data.item_name(node.item) if node.item else
                    data.building_name(node.building))            # geotérmico: sem combustível
            section = "Máquinas" if node.kind == "machine" else "Extratores"
            result.add(section, fmt("{name}: {what}, clock {clock} ({at})", name=name(key),
                                    what=what, clock=formatting.percent(node.clock), at=at),
                       ids[key],
                       StepInfo(piece.floor, name(key), spot, node.building,
                                (node.building, str(what), node.clock),
                                f"{data.building_name(node.building)} · {what} · "
                                f"{formatting.percent(node.clock)}", target=("card", key),
                                words=f"{data.building_name(node.building)} {carried}"))
            _cost(data, result, node.building, 1)
        elif node.kind == PIPE_JUNCTION:  # o manifold só usa 3 ligações: junção em T
            result.add("Pipeline Junctions", fmt("{name} ({at})", name=name(key), at=at), ids[key],
                       StepInfo(piece.floor, name(key), spot, "Build_PipelineJunction_T_C",
                                target=("card", key), material=hidden, words=carried))
            _cost(data, result, "Build_PipelineJunction_T_C", 1)
        elif node.kind in ("splitter", "merger"):
            suffix = "Smart" if node.smart else ""
            result.add("Splitters e mergers", fmt("{name} {suffix} ({at})", name=name(key),
                                                 suffix=suffix, at=at), ids[key],
                       StepInfo(piece.floor, f"{name(key)} {suffix}".strip(), spot,
                                f"Build_ConveyorAttachment{node.kind.title()}{suffix}_C",
                                target=("card", key), material=hidden, words=carried))
            _cost(data, result, f"Build_ConveyorAttachment{node.kind.title()}{suffix}_C", 1)
    for index, belt in enumerate(plant.belts):
        progress.report(progress.CHECKLIST, index, len(plant.belts))
        edge = net.edges[belt.edge]
        fluid = data.is_fluid(edge.item)
        mk = options.pipe if fluid else options.belt
        kind = "Pipe" if fluid else "Belt"
        lift = ""
        if belt.lift:
            x, y = belt.points[-1]
            lift = (tr(", lift do andar {a} para o {b} em x {x} m, y {y} m", a=belt.floor + 1,
                      b=belt.floor + belt.lift + 1, x=f"{x:.0f}", y=f"{y:.0f}"))
        detail = [formatting.rate(edge.rate, fluid), f"{belt.length:.0f} m"]
        if belt.lift:
            detail.insert(0, tr("sobe para o andar {n}" if belt.lift > 0 else "desce para o andar {n}",
                             n=belt.floor + belt.lift + 1) + f" (x {x:.0f} m, y {y:.0f} m)")
        detail.insert(1 if belt.lift else 0, f"{tr(kind)} Mk{mk}")
        info = StepInfo(belt.floor, f"{name(edge.src)} → {name(edge.dst)}",
                        " · ".join(detail), edge.item, (edge.item,), data.item_name(edge.item),
                        ("link", belt.edge), edge.item)
        result.add("Belts e pipes", tr(
            "{kind} Mk{mk} {src} para {dst}: {item} {rate}, cerca de {length} m{lift}",
            kind=tr(kind), mk=mk, src=name(edge.src), dst=name(edge.dst),
            item=data.item_name(edge.item), rate=formatting.rate(edge.rate, fluid),
            length=f"{belt.length:.0f}", lift=lift),
                   (kind, mk, edge.item, ids[edge.src], ids[edge.dst]), info)
        segments = ceil(belt.length / (rules.PIPE_SEGMENT_M if fluid else rules.BELT_SEGMENT_M))
        building = (f"Build_Pipeline{'MK2' if mk == 2 else ''}_C" if fluid
                    else f"Build_ConveyorBeltMk{mk}_C")
        _cost(data, result, building, segments)
    result.steps.sort(key=lambda step: ORDER.index(step[1]))
    result.shards = sum(g.shards for g in plan.groups) + shards.extractors(net)
    result.sloops = sum(g.sloops * g.count for g in plan.groups)
    return result
