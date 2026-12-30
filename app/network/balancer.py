"""Balancer exato: cada saída recebe a sua parte desde o início."""
from fractions import Fraction

from .trees import MERGER, SPLITTER, merge, smooth_numbers, split, units
from ..i18n import tr

MAX_UNITS = 600
MAX_LEAVES = 1500


class TooLarge(ValueError):
    pass


def _plan(rate: Fraction, total_units: int, capacity) -> tuple | None:
    """Menor 2^a*3^b >= total_units cujo troço (com retorno) cabe no belt."""
    for size, factors in smooth_numbers(total_units, total_units * 4):
        if rate * size / total_units <= capacity:
            return size, factors
    return None


def distribute(net, item, source, weights, capacity) -> list:
    """Divide um belt pelos pesos; devolve [[(nó, taxa)] por peso]."""
    if sum(weights) > MAX_UNITS:
        raise TooLarge(tr("A divisão exata precisaria de {count} partes iguais.",
                          count=sum(weights)))
    node, rate = source
    total = sum(weights)
    if len(weights) == 1:
        return [[source]]
    plan = _plan(rate, total, capacity)
    if plan is None:  # entrada demasiado cheia: metade para cada lado primeiro
        half = net.add(SPLITTER, "Splitter", item=item)
        net.link(node, half, item, rate)
        parts = [distribute(net, item, (half, rate / 2), weights, capacity) for _ in range(2)]
        return [a + b for a, b in zip(*parts)]
    size, factors = plan
    trunk = None
    if size > total:
        trunk = net.add(MERGER, "Merger", item=item)
        net.link(node, trunk, item, rate)
        source = (trunk, rate * size / total)
    leaves = split(net, item, source, weights, factors, rate / total)
    if trunk is not None:
        back, amount = merge(net, item, leaves[-1])
        net.link(back, trunk, item, amount, loop=True)
    return leaves[:-1]


def connect(net, item: str, sources: list, sinks: list, capacity) -> None:
    """sources e sinks: [(nó, /min)] com somas iguais."""
    weights = units([r for _, r in sinks])
    total_units = sum(weights)
    if total_units > MAX_UNITS or len(sources) * total_units > MAX_LEAVES:
        raise TooLarge(tr("O balancer exato precisaria de {count} partes iguais.",
                          count=total_units))
    total = sum(r for _, r in sources)
    size_fits = _plan(total, total_units, capacity) is not None
    if len(sources) > 1 and total <= capacity and size_fits and len(sources) <= 3:
        sources = [merge(net, item, sources)]  # funil: menos peças
    shares = [[] for _ in sinks]
    for source in sources:
        for k, part in enumerate(distribute(net, item, source, weights, capacity)):
            shares[k].extend(part)
    for (sink, rate), feeds in zip(sinks, shares):
        node, amount = merge(net, item, feeds)
        net.link(node, sink, item, amount)
