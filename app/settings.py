"""Estado de um projeto: alvos, nodes e opções."""
from dataclasses import asdict, dataclass, field
from .i18n import tr
from fractions import Fraction

SCHEMA_VERSION = 1
AUTO_DEPTH = 0      # max_depth: andares aproximadamente quadrados
MIN_DEPTH = 4       # menor comprimento manual, em foundations


def depth_value(value):
    """1 a 3 (e negativos) passam ao mínimo, para nunca virarem «Automática» por engano."""
    return MIN_DEPTH if type(value) is int and value != AUTO_DEPTH and value < MIN_DEPTH else value


def to_fraction(value) -> Fraction:
    return Fraction(str(value).strip().replace(",", ".")).limit_denominator(1_000_000)


@dataclass
class Target:
    item: str
    rate: str = "10"


@dataclass
class Node:
    resource: str
    purity: str = "normal"
    miner: int = 1
    clock: str = "100"


@dataclass
class Options:
    tier: int = 9
    belt: int = 6
    pipe: int = 2
    mam: bool = True
    smart_splitter: bool = False
    alternates: list = field(default_factory=list)
    shards: int = 0
    sloops: int = 0
    no_overclock: bool = True
    integer_outputs: bool = False
    cost_multiplier: str = "1"
    energy_multiplier: str = "1"
    optimise: str = "resources"      # resources | machines | energy | splitters
    layout: str = "manifold"         # manifold | balancer
    max_depth: int = 12              # comprimento por andar, em foundations; 0 = automático
    max_floors: int = 0              # andares da planta; 0 = sem limite
    max_width: int = 0               # foundations de largura; 0 = automática
    plant_priority: str = "keep"     # keep | crossings | belts | depth | lifts


@dataclass
class Project:
    name: str = "Sem nome"
    targets: list = field(default_factory=list)
    nodes: list = field(default_factory=list)
    options: Options = field(default_factory=Options)
    inverse: bool = False
    checked: list = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"schema_version": SCHEMA_VERSION, **asdict(self)}

    @classmethod
    def from_dict(cls, data: dict) -> "Project":
        if data.get("schema_version") != SCHEMA_VERSION:
            raise ValueError(tr("Versão de projeto não suportada."))
        known = Options.__dataclass_fields__
        # um ficheiro editado à mão pode ter números onde a interface espera texto
        targets = [Target(**t) for t in data.get("targets", [])]
        nodes = [Node(**n) for n in data.get("nodes", [])]
        for target in targets:
            target.rate = str(target.rate)
        for node in nodes:
            node.clock = str(node.clock)
        options = Options(**{k: v for k, v in data.get("options", {}).items() if k in known})
        options.max_depth = depth_value(options.max_depth)
        return cls(
            name=data.get("name", "Sem nome"),
            targets=targets, nodes=nodes,
            options=options,
            inverse=data.get("inverse", False),
            checked=data.get("checked", []))
