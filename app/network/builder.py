"""Cria a rede completa a partir dos grupos de máquinas."""
from fractions import Fraction
from math import ceil

from .. import rules
from ..core.production import node_rate
from . import balancer, manifold, pipes
from .model import Network


def capacity_of(data, options):
    belt, pipe = rules.BELT_CAPACITY[options.belt], rules.PIPE_CAPACITY[options.pipe]
    return lambda item: Fraction(pipe if data.is_fluid(item) else belt)


def _sources(net, data, production, nodes, capacity, warnings) -> dict:
    found = {}
    for item, need in production.raw.items():
        cap, name = capacity(item), data.item_name(item)
        for node in (n for n in nodes if n.resource == item):
            if need <= 0:
                break
            available = node_rate(data, node)
            if available > cap:
                warnings.append(f"Node de {name}: o extrator dá mais do que o belt; reduz o clock.")
            used = min(available, cap, need)
            building = (rules.FLUID_EXTRACTORS[item][0] if item in rules.FLUID_EXTRACTORS
                        else f"Build_MinerMk{node.miner}_C")
            clock = Fraction(node.clock) / 100 * used / available
            label = f"{data.building_name(building)} ({rules.PURITY_LABEL[node.purity]})"
            key = net.add("source", label, item=item, building=building, clock=clock)
            found.setdefault(item, []).append((key, used))
            need -= used
        if need > 0:  # sem nodes indicados: entradas genéricas, uma por belt
            if any(n.resource == item for n in nodes):
                warnings.append(f"Os nodes de {name} não chegam: faltam {float(need):g}/min.")
            count = ceil(need / cap)
            for _ in range(count):
                key = net.add("source", f"Entrada de {name}", item=item)
                found.setdefault(item, []).append((key, need / count))
    return found


def _pair(net, item, sources, sinks) -> None:
    """Liga diretamente fontes e destinos com a mesma taxa."""
    for source in list(sources):
        match = next((s for s in sinks if s[1] == source[1]), None)
        if match:
            net.link(source[0], match[0], item, source[1])
            sources.remove(source)
            sinks.remove(match)


def build(data, production, groups, options, nodes=()) -> tuple:
    net, warnings = Network(), []
    capacity = capacity_of(data, options)
    sources = _sources(net, data, production, nodes, capacity, warnings)
    sinks = {}
    for group in groups:
        for clock in group.clocks:
            label = data.building_name(group.building)
            key = net.add("machine", label, building=group.building, recipe=group.recipe,
                          clock=clock)
            for item, rate in group.outputs.items():
                sources.setdefault(item, []).append((key, rate * clock))
            for item, rate in group.inputs.items():
                sinks.setdefault(item, []).append((key, rate * clock))
    for kind, wanted, title in (("output", production.targets, "Armazém"),
                                ("surplus", production.surplus, "Excedente")):
        for item, rate in wanted.items():
            count = ceil(rate / capacity(item))
            for _ in range(count):
                key = net.add(kind, f"{title} de {data.item_name(item)}", item=item)
                sinks.setdefault(item, []).append((key, rate / count))
    for item in sorted(set(sources) | set(sinks)):
        feeds, needs = sources.get(item, []), sinks.get(item, [])
        excess = sum(r for _, r in feeds) - sum(r for _, r in needs)
        if excess > 0:
            key = net.add("surplus", f"Excedente de {data.item_name(item)}", item=item)
            needs.append((key, excess))
        elif excess < 0:
            warnings.append(f"Falta {float(-excess):g}/min de {data.item_name(item)}.")
            continue
        _connect(net, data, item, feeds, needs, capacity(item), options, warnings)
    return net, warnings


def _connect(net, data, item, sources, sinks, cap, options, warnings) -> None:
    _pair(net, item, sources, sinks)
    if not sinks:
        return
    name = data.item_name(item)
    if data.is_fluid(item):  # nunca splitters nem mergers em pipes
        if options.layout == "balancer":
            warnings.append(f"{name}: os fluidos não têm balancer; foi usado um coletor de pipes.")
        if pipes.connect(net, item, sources, sinks, cap):
            warnings.append(f"{name}: uma fonte teve de ser repartida entre pipes; confirma no jogo.")
        return
    if options.layout == "balancer":
        try:
            balancer.connect(net, item, sources, sinks, cap)
            return
        except balancer.TooLarge as error:
            warnings.append(f"{name}: {error} Foi usado um manifold.")
    if manifold.connect(net, item, sources, sinks, cap, options.smart_splitter):
        warnings.append(f"{name}: uma divisão entre belts não pôde ser exata; confirma no jogo.")
