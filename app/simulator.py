"""Simulador independente do fluxo em regime permanente.

Só usa as regras do jogo: o splitter reparte em partes iguais pelas saídas
ligadas e passa o excesso de uma saída cheia para as outras; o merger soma e,
quando a saída enche, reparte o espaço pelas entradas. A Pipeline Junction faz
as duas coisas (é um modelo: não simula pressão nem altura).
"""
from collections import deque

from .network.model import JUNCTIONS, PIPE_JUNCTION
from .i18n import tr


def water_fill(total: float, limits: list) -> list:
    shares = [0.0] * len(limits)
    order = sorted(range(len(limits)), key=lambda k: limits[k])
    for position, k in enumerate(order):
        shares[k] = min(limits[k], total / (len(order) - position))
        total -= shares[k]
    return shares


def simulate(net, capacity, max_updates=600) -> list:
    """Devolve o caudal de cada aresta de net.edges (fila só dos nós que mudaram)."""
    edges = net.edges
    cap = [float(capacity(e.item)) for e in edges]
    flow, accept = [0.0] * len(edges), list(cap)
    ins, outs = {}, {}
    for k, edge in enumerate(edges):
        outs.setdefault((edge.src, edge.item), []).append(k)
        ins.setdefault((edge.dst, edge.item), []).append(k)
    keys = sorted(set(ins) | set(outs))
    supply = {key: sum(float(edges[k].rate) for k in outs[key]) for key in outs}
    queue, queued = deque(keys), set(keys)
    budget = max_updates * len(keys)
    while queue and budget > 0:
        budget -= 1
        key = queue.popleft()
        queued.discard(key)
        kind = net.nodes[key[0]].kind
        incoming, outgoing = ins.get(key, []), outs.get(key, [])
        if kind == "splitter":
            out = water_fill(sum(flow[k] for k in incoming), [accept[k] for k in outgoing])
            room = [min(cap[k], sum(accept[j] for j in outgoing)) for k in incoming]
        elif kind in ("merger", PIPE_JUNCTION):  # com uma saída, a junção é um merger
            limit = sum(accept[k] for k in outgoing)
            offers = [flow[k] for k in incoming]
            out = water_fill(min(sum(offers), limit), [accept[k] for k in outgoing])
            share = water_fill(limit, offers)
            slack = limit - sum(share)
            room = [min(cap[k], s + slack) for k, s in zip(incoming, share)]
        else:  # máquinas, extratores e armazéns; cada porta é independente
            if kind == "source":
                out = [min(supply[key], accept[outgoing[0]])]
            else:
                out = [min(float(edges[k].rate), accept[k]) for k in outgoing]
            room = [float(edges[k].rate) for k in incoming]
        changed = []
        for values, target, indices, side in ((out, flow, outgoing, "dst"),
                                              (room, accept, incoming, "src")):
            for k, value in zip(indices, values):
                if abs(target[k] - value) > 1e-9:
                    target[k] = value
                    changed.append((getattr(edges[k], side), edges[k].item))
        for other in changed:
            if other not in queued:
                queued.add(other)
                queue.append(other)
    return flow


def check(net, capacity, tolerance=1e-4, name=str) -> list:
    """Lista de problemas; vazia significa que a rede funciona como prometido."""
    problems, pipes = [], {}
    flow = simulate(net, capacity)
    into, out = {}, {}
    for edge, value in zip(net.edges, flow):
        out.setdefault(edge.src, []).append(edge)
        into.setdefault(edge.dst, []).append(edge)
        if edge.rate > capacity(edge.item):
            problems.append(tr("Belt acima da capacidade: {rate}/min.",
                               rate=f"{float(edge.rate):g}"))
        wrong = abs(value - float(edge.rate)) > tolerance
        if wrong and PIPE_JUNCTION in (net.nodes[edge.src].kind, net.nodes[edge.dst].kind):
            pipes[edge.item] = tr(
                "{name}: o simulador não confirma os caudais deste coletor de pipes; confirma no jogo.",
                name=name(edge.item))
        elif wrong:
            problems.append(tr(
                "Fluxo simulado {value} difere do previsto {rate} ({src} para {dst}).",
                value=f"{value:g}", rate=f"{float(edge.rate):g}",
                src=net.nodes[edge.src].label, dst=net.nodes[edge.dst].label))
    for node in net.nodes.values():
        if node.kind in JUNCTIONS:
            feeds, drains = into.get(node.id, []), out.get(node.id, [])
            if sum(e.rate for e in feeds) != sum(e.rate for e in drains):
                problems.append(tr("{label}: entrada diferente da saída.", label=node.label))
            if node.kind == PIPE_JUNCTION:
                too_many = len(feeds) + len(drains) > 4
            else:
                ports = (1, 3) if node.kind == "splitter" else (3, 1)
                too_many = len(feeds) > ports[0] or len(drains) > ports[1]
            if too_many:
                problems.append(tr("{label}: portas a mais.", label=node.label))
    return list(pipes.values()) + problems
