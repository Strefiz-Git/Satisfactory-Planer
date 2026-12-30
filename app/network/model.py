"""Rede física: nós (máquinas, splitters, mergers) ligados por belts ou pipes."""
from dataclasses import dataclass, field
from fractions import Fraction

PIPE_JUNCTION = "pipe_junction"                  # só para fluidos e gases
JUNCTIONS = ("splitter", "merger", PIPE_JUNCTION)


@dataclass
class Node:
    id: int
    kind: str            # machine | source | output | surplus | splitter | merger | pipe_junction
    label: str
    item: str = ""
    building: str = ""
    recipe: str = ""
    clock: Fraction = Fraction(1)
    smart: bool = False
    title: str = ""     # título próprio do cartão (armazém de resíduos)


@dataclass
class Edge:
    src: int
    dst: int
    item: str
    rate: Fraction
    loop: bool = False


@dataclass
class Network:
    nodes: dict = field(default_factory=dict)
    edges: list = field(default_factory=list)

    def add(self, kind: str, label: str, **extra) -> int:
        key = len(self.nodes)
        self.nodes[key] = Node(key, kind, label, **extra)
        return key

    def link(self, src: int, dst: int, item: str, rate, loop=False) -> None:
        self.edges.append(Edge(src, dst, item, Fraction(rate), loop))

    def incoming(self, key: int, item=None) -> list:
        return [e for e in self.edges if e.dst == key and item in (None, e.item)]

    def outgoing(self, key: int, item=None) -> list:
        return [e for e in self.edges if e.src == key and item in (None, e.item)]

    def count(self, kind: str) -> int:
        return sum(1 for n in self.nodes.values() if n.kind == kind)
