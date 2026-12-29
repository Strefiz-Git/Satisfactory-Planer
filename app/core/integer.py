"""Modo inverso com máquinas inteiras a 100% (sem overclock nem underclock)."""
from fractions import Fraction

from .production import Production, supply_limits
from .recipes import effective_io, usable

LIMIT = 200_000


def solve(data, items: list, options, nodes) -> Production | None:
    """Só para alvos feitos numa única etapa a partir de recursos.

    Procura quantas máquinas de cada gastam o máximo dos nodes, com pelo menos
    uma de cada; em empate, as quantidades mais equilibradas.
    """
    limits = supply_limits(data, nodes)
    chosen = []
    for item in items:
        options_for = [r for r in data.recipes.values()
                       if item in r.outputs and usable(data, r, options)
                       and all(data.is_resource(i) for i in r.inputs)]
        if not options_for:
            return None
        recipe = min(options_for, key=lambda r: (r.alternate, sum(r.inputs.values())))
        chosen.append((recipe, *effective_io(data, recipe, options)))
    best, visited = None, 0

    def search(index, counts, left):
        nonlocal best, visited
        visited += 1
        if visited > LIMIT:
            return
        if index == len(chosen):
            used = sum(limits[r] - left[r] for r in left)
            score = (used, min(counts), -max(counts))
            if best is None or score > best[0]:
                best = (score, list(counts), dict(left))
            return
        inputs = chosen[index][1]
        top = min((int(left.get(i, 0) / v) for i, v in inputs.items()
                   if not (i == "Desc_Water_C" and i not in limits)), default=0)
        for count in range(top, 0, -1):
            rest = {r: left[r] - inputs.get(r, 0) * count for r in left}
            search(index + 1, counts + [count], rest)

    search(0, [], dict(limits))
    if best is None:
        return None
    result = Production()
    for item, count, (recipe, inputs, outputs) in zip(items, best[1], chosen):
        result.machines[recipe.key] = Fraction(count)
        result.targets[item] = outputs[item] * count
        for resource, rate in inputs.items():
            result.raw[resource] = result.raw.get(resource, 0) + rate * count
        for other, rate in outputs.items():
            if other != item:
                result.surplus[other] = result.surplus.get(other, 0) + rate * count
    return result
