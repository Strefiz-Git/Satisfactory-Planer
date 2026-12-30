"""Identidade lógica dos passos da checklist (sem Qt).

Não entram coordenadas, números de peça, clocks nem caudais: mudam com a quantidade
pedida sem que a peça já construída deixe de ser a mesma.
"""
import hashlib
from collections import Counter

from .network.model import JUNCTIONS


def digest(*parts) -> str:
    return hashlib.sha1(repr(parts).encode()).hexdigest()[:12]


class NodeIds:
    """Cada nó da rede -> quem é.

    Máquinas, extratores e destinos: receita ou item e a ordem entre os iguais.
    Splitters, mergers e junções: a primeira dessas peças que servem (ou de que recebem).
    """

    def __init__(self, net):
        self.net, seen, self.found = net, Counter(), {}
        for key, node in net.nodes.items():
            if node.kind not in JUNCTIONS:
                same = (node.kind, node.recipe or node.item, node.building)
                self.found[key] = (*same, seen[same])
                seen[same] += 1
        self.after, self.before = {}, {}
        for edge in net.edges:
            self.after.setdefault(edge.src, []).append(edge.dst)
            self.before.setdefault(edge.dst, []).append(edge.src)
        repeated = Counter()
        anchors = {key: self._anchor(key) for key, n in net.nodes.items() if n.kind in JUNCTIONS}
        for key, anchor in anchors.items():
            node = net.nodes[key]
            same = (node.kind, node.smart, node.item, anchor)
            self.found[key] = (*same, repeated[same])
            repeated[same] += 1

    def _anchor(self, start):
        """A peça (não junção) mais próxima no sentido do trabalho desta junção."""
        kind = self.net.nodes[start].kind
        ways = ((self.before,) if kind == "merger" else
                (self.after,) if kind == "splitter" else (self.after, self.before))
        for way in ways:
            level, seen = [start], {start}
            while level:
                level = [n for key in level for n in way.get(key, ()) if n not in seen]
                seen.update(level)
                ends = [self.found[n] for n in level if self.net.nodes[n].kind not in JUNCTIONS]
                if ends:
                    return min(ends)
        return None

    def __getitem__(self, key):
        return self.found[key]
