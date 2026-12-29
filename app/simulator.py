"""Simulador independente do fluxo em regime permanente.

Só usa as regras do jogo: o splitter reparte em partes iguais pelas saídas
ligadas e passa o excesso de uma saída cheia para as outras; o merger soma e,
quando a saída enche, reparte o espaço pelas entradas.
"""
from collections import deque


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
        elif kind == "merger":
            limit = accept[outgoing[0]]
            offers = [flow[k] for k in incoming]
            out = [min(sum(offers), limit)]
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


def check(net, capacity, tolerance=1e-4) -> list:
    """Lista de problemas; vazia significa que a rede funciona como prometido."""
    problems = []
    flow = simulate(net, capacity)
    into, out = {}, {}
    for edge, value in zip(net.edges, flow):
        out.setdefault(edge.src, []).append(edge)
        into.setdefault(edge.dst, []).append(edge)
        if edge.rate > capacity(edge.item):
            problems.append(f"Belt acima da capacidade: {float(edge.rate):g}/min.")
        if abs(value - float(edge.rate)) > tolerance:
            problems.append(f"Fluxo simulado {value:g} difere do previsto {float(edge.rate):g} "
                            f"({net.nodes[edge.src].label} para {net.nodes[edge.dst].label}).")
    for node in net.nodes.values():
        if node.kind in ("splitter", "merger"):
            feeds, drains = into.get(node.id, []), out.get(node.id, [])
            if sum(e.rate for e in feeds) != sum(e.rate for e in drains):
                problems.append(f"{node.label}: entrada diferente da saída.")
            ports = (1, 3) if node.kind == "splitter" else (3, 1)
            if len(feeds) > ports[0] or len(drains) > ports[1]:
                problems.append(f"{node.label}: portas a mais.")
    return problems
