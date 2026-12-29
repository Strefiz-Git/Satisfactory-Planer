"""Coletor de fluidos: um pipe que recebe fontes e alimenta destinos, só com junções.

Uma Pipeline Junction não garante divisões exatas. Por isso o coletor junta fontes
inteiras enquanto cabem no pipe e depois alimenta destinos, cada um conforme o seu
consumo. Uma fonte só é repartida quando não há outra forma de encher o pipe.
"""
from .model import PIPE_JUNCTION


def _junction(net, item: str) -> int:
    return net.add(PIPE_JUNCTION, "Pipeline Junction", item=item)


def connect(net, item: str, sources: list, sinks: list, capacity) -> bool:
    """sources e sinks: [(nó, /min)] com somas iguais. True se algo foi repartido."""
    sources = list(sources)
    sinks = sorted(sinks, key=lambda s: net.nodes[s[0]].kind == "surplus")  # excedente no fim
    bus, load, split = None, 0, False
    while sinks:
        whole = next((k for k, (_, r) in enumerate(sources) if load + r <= capacity), None)
        fits = next((k for k, (_, r) in enumerate(sinks) if r <= load), None)
        if whole is not None or (fits is None and sources and load < capacity):
            node, rate = sources.pop(whole or 0)
            used = min(rate, capacity - load)
            if used < rate:  # deriva só a parte que cabe; o resto entra mais à frente
                tee, split = _junction(net, item), True
                net.link(node, tee, item, rate)
                sources.insert(0, (tee, rate - used))
                node = tee
            if bus is None:
                bus = node
            else:
                junction = _junction(net, item)
                net.link(bus, junction, item, load)
                net.link(node, junction, item, used)
                bus = junction
            load += used
            continue
        sink, rate = sinks.pop(fits or 0)
        used = min(rate, load)
        if used < rate:  # destino maior do que um pipe
            sinks.insert(0, (sink, rate - used))
            split = True
        if used == load:
            net.link(bus, sink, item, used)
            bus, load = None, 0
        else:
            junction = _junction(net, item)
            net.link(bus, junction, item, load)
            net.link(junction, sink, item, used)
            bus, load = junction, load - used
    return split
