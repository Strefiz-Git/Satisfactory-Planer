"""Manifold: um belt passa pelas máquinas, com um splitter à frente de cada uma."""
from fractions import Fraction

from . import balancer
from .trees import MERGER, SPLITTER, merge, units


def lanes(sources: list, sinks: list, capacity) -> list:
    """Reparte em belts: [(fontes, destinos)] sem passar da capacidade."""
    result, pending = [], list(sources)
    group, room = [], capacity
    groups = []
    for node, rate in sinks:  # os destinos nunca são partidos
        if group and rate > room:
            groups.append(group)
            group, room = [], capacity
        group.append((node, rate))
        room -= rate
    if group:
        groups.append(group)
    for group in groups:
        need, feeds = sum(r for _, r in group), []
        while need > 0 and pending:
            exact = next((k for k, (_, r) in enumerate(pending) if r <= need), 0)
            node, rate = pending.pop(exact)
            used = min(rate, need)
            feeds.append((node, used))
            need -= used
            if rate > used:
                pending.insert(0, (node, rate - used))
        result.append((feeds, group))
    return result


def _uses(planned: list) -> dict:
    uses = {}
    for feeds, _ in planned:
        for node, rate in feeds:
            uses.setdefault(node, []).append(rate)
    return uses


def connect(net, item: str, sources: list, sinks: list, capacity, smart=False) -> bool:
    """Devolve True se alguma divisão entre belts não pôde ser feita exata."""
    planned = lanes(sources, sinks, capacity)
    uses = _uses(planned)
    if any(len(rates) > 1 for rates in uses.values()):
        # com fontes repartidas, um belt cheio deixa o merger roubar caudal: dar folga
        planned = lanes(sources, sinks, capacity * Fraction(99, 100))
        uses = _uses(planned)
    taps, inexact = {}, False
    for node, rates in uses.items():
        if len(rates) == 1:
            taps[node] = [node]
            continue
        try:  # divisão exata: a pressão de retorno não garante estas quantidades
            parts = balancer.distribute(net, item, (node, sum(rates)), units(rates), capacity)
            taps[node] = [merge(net, item, part)[0] for part in parts]
        except balancer.TooLarge:
            inexact, current, left = True, node, sum(rates)
            taps[node] = []
            for rate in rates[:-1]:
                splitter = net.add(SPLITTER, "Splitter", item=item)
                net.link(current, splitter, item, left)
                taps[node].append(splitter)
                current, left = splitter, left - rate
            taps[node].append(current)
    for feeds, group in planned:
        bus, load = None, 0
        for node, rate in feeds:
            tap = taps[node].pop(0)
            if bus is None:
                bus = tap
            else:
                merger = net.add(MERGER, "Merger", item=item)
                net.link(bus, merger, item, load)
                net.link(tap, merger, item, rate)
                bus = merger
            load += rate
        for sink, rate in group[:-1]:
            surplus = net.nodes[group[-1][0]].kind == "surplus"
            splitter = net.add(SPLITTER, "Splitter", item=item,
                               smart=smart and surplus and sink == group[-2][0])
            net.link(bus, splitter, item, load)
            net.link(splitter, sink, item, rate)
            bus, load = splitter, load - rate
        net.link(bus, group[-1][0], item, group[-1][1])
    return inexact
