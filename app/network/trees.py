"""Árvores de mergers e de splitters com divisão exata (incluindo loopback)."""
from fractions import Fraction
from math import gcd, lcm

SPLITTER, MERGER = "splitter", "merger"


def merge(net, item: str, feeds: list) -> tuple:
    """Junta [(nó, /min)] num só belt, em árvore, com 3 entradas por merger."""
    feeds = list(feeds)
    while len(feeds) > 1:
        group, feeds = feeds[:3], feeds[3:]
        merger = net.add(MERGER, "Merger", item=item)
        for node, rate in group:
            net.link(node, merger, item, rate)
        feeds.append((merger, sum(rate for _, rate in group)))
    return feeds[0]


def units(rates: list) -> list:
    """Converte taxas exatas nas menores partes inteiras com a mesma proporção."""
    scale = lcm(*(r.denominator for r in rates))
    whole = [int(r * scale) for r in rates]
    divisor = gcd(*whole)
    return [w // divisor for w in whole]


def smooth_numbers(low: int, high: int) -> list:
    """Números 2^a*3^b em [low, high], com os fatores (os 2 primeiro)."""
    found = []
    two, a = 1, 0
    while two <= high:
        value, b = two, 0
        while value <= high:
            if value >= low:
                found.append((value, [2] * a + [3] * b))
            value, b = value * 3, b + 1
        two, a = two * 2, a + 1
    return sorted(found)


def split(net, item: str, start: tuple, weights: list, factors: list, per_unit: Fraction) -> list:
    """Divide o belt start=(nó, taxa). Devolve, por dono, [(nó, taxa, nó_origem)].

    O último dono da lista devolvida é o retorno (vazio se não houver sobra).
    """
    total = 1
    for factor in factors:
        total *= factor
    owners = [k for k, w in enumerate(weights) for _ in range(w)]
    owners += [len(weights)] * (total - len(owners))
    leaves = [[] for _ in range(len(weights) + 1)]

    def walk(source, low, high, depth):
        if len(set(owners[low:high])) == 1:
            leaves[owners[low]].append((source, per_unit * (high - low)))
            return
        factor = factors[depth]
        step = (high - low) // factor
        node = net.add(SPLITTER, "Splitter", item=item)
        net.link(source, node, item, per_unit * (high - low))
        for k in range(factor):
            walk(node, low + k * step, low + (k + 1) * step, depth + 1)

    walk(start[0], 0, total, 0)
    return leaves
