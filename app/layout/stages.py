"""Em que etapa e corredor fica cada peça da rede."""
from collections import deque

from ..network.model import PIPE_JUNCTION

DISTRIBUTE, MACHINE, COLLECT = 0, 1, 2


def neighbours(net) -> dict:
    """"back"/"forward" -> nó -> vizinhos (net.incoming percorre tudo de cada vez)."""
    found = {"back": {}, "forward": {}}
    for edge in net.edges:
        found["back"].setdefault(edge.dst, []).append(edge.src)
        found["forward"].setdefault(edge.src, []).append(edge.dst)
    return found


def recipe_stages(data, groups) -> dict:
    """Etapa de cada receita: 1 quando só usa recursos, depois sempre a seguir."""
    made = {}
    for group in groups:
        for item in group.outputs:
            made.setdefault(item, []).append(group)
    stages = {}

    def stage(group, seen):
        if group.recipe not in stages:
            before = [stage(p, seen | {group.recipe}) for i in group.inputs
                      for p in made.get(i, []) if p.recipe not in seen | {group.recipe}]
            stages[group.recipe] = 1 + max(before, default=0)
        return stages[group.recipe]

    for group in groups:
        stage(group, set())
    return stages


def _spread(start: dict, neighbours: dict) -> dict:
    found = dict(start)
    queue = deque(start)
    while queue:
        key = queue.popleft()
        for other in neighbours.get(key, []):
            if other not in found:
                found[other] = found[key]
                queue.append(other)
    return found


def rows(data, plan) -> dict:
    """nó -> (etapa, linha dentro da etapa)."""
    net, stages = plan.network, recipe_stages(data, plan.groups)
    last = max(stages.values(), default=0) + 1
    fixed = {}
    for key, node in net.nodes.items():
        if node.kind == "machine":
            fixed[key] = stages[node.recipe]
        elif node.kind == "source":
            fixed[key] = 0
        elif node.kind in ("output", "surplus"):
            fixed[key] = last
    before, after = {}, {}
    for edge in net.edges:
        if not edge.loop:
            before.setdefault(edge.dst, []).append(edge.src)
            after.setdefault(edge.src, []).append(edge.dst)
    feeds = _spread(fixed, before)    # splitters: etapa que alimentam
    drains = _spread(fixed, after)    # mergers: etapa de onde recolhem
    result = {}
    for key, node in net.nodes.items():
        if key in fixed:
            result[key] = (fixed[key], MACHINE)
        elif drains.get(key) is not None and (node.kind == "merger" or (
                node.kind == PIPE_JUNCTION and len(before.get(key, [])) > 1)):
            result[key] = (drains[key], COLLECT)
        else:
            result[key] = (feeds.get(key, drains.get(key, last)), DISTRIBUTE)
    return result


def pull_splitters(net, where: dict, items) -> dict:
    """Passa os splitters desses materiais para a etapa mais cedo que alimentam.

    Assim o ramo para um consumidor próximo não tem de voltar para trás. Só muda
    a posição na planta: a rede fica igual.
    """
    after = neighbours_forward(net)
    result = dict(where)
    for key, node in net.nodes.items():
        if node.kind != "splitter" or node.item not in items:
            continue
        seen, queue, found = {key}, deque([key]), []
        while queue:
            for other in after.get(queue.popleft(), []):
                if other in seen:
                    continue
                seen.add(other)
                if net.nodes[other].kind in ("splitter", "merger"):
                    queue.append(other)
                else:
                    found.append(where[other][0])
        if found:
            result[key] = (min(found + [where[key][0]]), DISTRIBUTE)
    return result


def neighbours_forward(net) -> dict:
    """nó -> destinos, sem os retornos dos balancers."""
    after = {}
    for edge in net.edges:
        if not edge.loop:
            after.setdefault(edge.src, []).append(edge.dst)
    return after
