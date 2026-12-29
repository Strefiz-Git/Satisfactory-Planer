"""Disposição em camadas (Sugiyama simplificado) para o grafo da rede."""


def _back_edges(net, succ) -> set:
    back, state = set(), {}
    for start in net.nodes:
        if start in state:
            continue
        state[start] = 1
        stack = [(start, iter(succ.get(start, [])))]
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                state[node] = 2
                stack.pop()
            elif state.get(child) == 1:
                back.add((node, child))
            elif child not in state:
                state[child] = 1
                stack.append((child, iter(succ.get(child, []))))
    return back


def layers(net) -> dict:
    succ = {}
    for edge in net.edges:
        if not edge.loop:
            succ.setdefault(edge.src, []).append(edge.dst)
    back = _back_edges(net, succ)
    degree = {key: 0 for key in net.nodes}
    for src, children in succ.items():
        for dst in children:
            if (src, dst) not in back:
                degree[dst] += 1
    depth = {key: 0 for key in net.nodes}
    ready = [key for key, value in degree.items() if not value]
    while ready:
        src = ready.pop()
        for dst in succ.get(src, []):
            if (src, dst) in back:
                continue
            depth[dst] = max(depth[dst], depth[src] + 1)
            degree[dst] -= 1
            if not degree[dst]:
                ready.append(dst)
    return depth


def positions(net, gap_layer=190, gap_node=100, sweeps=6) -> dict:
    """Devolve nó -> (x, y) com o fluxo da esquerda para a direita."""
    depth = layers(net)
    columns = {}
    for key, level in depth.items():
        columns.setdefault(level, []).append(key)
    near = {key: [] for key in net.nodes}
    for edge in net.edges:
        near[edge.src].append(edge.dst)
        near[edge.dst].append(edge.src)
    y = {key: i for column in columns.values() for i, key in enumerate(column)}
    order = sorted(columns)
    for sweep in range(sweeps):
        for level in order if sweep % 2 == 0 else reversed(order):
            step = -1 if sweep % 2 == 0 else 1

            def centre(key):
                found = [y[o] for o in near[key] if depth[o] == level + step]
                return sum(found) / len(found) if found else y[key]

            column = columns[level]
            column.sort(key=centre)
            offset = sum(centre(k) for k in column) / len(column) - (len(column) - 1) / 2
            for i, key in enumerate(column):
                y[key] = offset + i
    return {key: (depth[key] * gap_layer, y[key] * gap_node) for key in net.nodes}
