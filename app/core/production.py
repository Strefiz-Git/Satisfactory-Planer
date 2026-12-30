"""Cálculo de produção: que receitas, quantas máquinas e que recursos."""
from dataclasses import dataclass, field
from fractions import Fraction

from .. import rules
from ..i18n import tr
from ..settings import Options, to_fraction
from . import simplex
from .recipes import base_power, effective_io, usable

EPSILON = Fraction(1, 10000)


@dataclass
class Production:
    machines: dict = field(default_factory=dict)   # receita -> máquinas a 100%
    raw: dict = field(default_factory=dict)        # recurso -> /min
    surplus: dict = field(default_factory=dict)    # item -> /min a mais
    targets: dict = field(default_factory=dict)    # item -> /min pedido
    scale: Fraction = Fraction(1)                  # fator no modo inverso


def node_rate(data, node) -> Fraction:
    clock = to_fraction(node.clock) / 100
    if node.resource in rules.FLUID_EXTRACTORS:
        base = Fraction(rules.FLUID_EXTRACTORS[node.resource][1])
    else:
        building = data.buildings.get(f"Build_MinerMk{node.miner}_C", {})
        cycle = building.get("extract_cycle_time_s")
        base = 60 / Fraction(str(cycle)) if cycle else Fraction(60 * 2 ** (node.miner - 1))
    if node.resource == "Desc_Water_C":
        return base * clock  # a água não tem pureza
    return base * rules.PURITY[node.purity] * clock


def supply_limits(data, nodes) -> dict:
    limits = {}
    for node in nodes:
        limits[node.resource] = limits.get(node.resource, 0) + node_rate(data, node)
    return limits


def _reachable(data, targets, options) -> list:
    """Receitas que podem contribuir para os alvos, sem becos sem saída."""
    candidates = [r for r in data.recipes.values() if usable(data, r, options)]
    feasible, made = [], set()
    changed = True
    while changed:  # só entram receitas cujos ingredientes se conseguem obter
        changed = False
        for recipe in candidates:
            if recipe not in feasible and all(i in made or data.is_resource(i)
                                              for i in recipe.inputs):
                feasible.append(recipe)
                made.update(recipe.outputs)
                changed = True
    chosen, pending, seen = {}, list(targets), set()
    while pending:
        item = pending.pop()
        if item in seen or data.is_resource(item):
            continue
        seen.add(item)
        if item not in made:
            raise simplex.Infeasible(tr("Sem receita disponível para {item}.",
                                            item=data.item_name(item)))
        for recipe in feasible:
            if item in recipe.outputs:
                chosen[recipe.key] = recipe
                pending.extend(recipe.inputs)
    return list(chosen.values())


def solve(data, targets: dict, options: Options, nodes=(), inverse=False,
          relax=False) -> Production:
    """targets: item -> /min. No modo inverso os valores são proporções.

    `relax` deixa passar os limites dos nodes pelo mínimo possível, para dizer o que falta.
    """
    targets = {i: Fraction(v) for i, v in targets.items() if v > 0}
    if not targets:
        raise simplex.Infeasible(tr("Indica pelo menos um produto com /min acima de zero."))
    recipes = _reachable(data, targets, options)
    io = [effective_io(data, r, options) for r in recipes]
    items = sorted(set(targets) | {i for ins, outs in io for i in (*ins, *outs)})
    raws = [i for i in items if data.is_resource(i)]
    limits = supply_limits(data, nodes)

    n, extract = len(recipes), {item: len(recipes) + k for k, item in enumerate(raws)}
    columns = n + len(raws) + (1 if inverse else 0)
    costs = [Fraction(0)] * columns
    for j, recipe in enumerate(recipes):
        if options.optimise == "machines":
            costs[j] = Fraction(1)
        elif options.optimise == "energy":
            costs[j] = Fraction(str(base_power(data, recipe))) + EPSILON
        else:
            costs[j] = EPSILON
    for item, j in extract.items():
        weight = Fraction(1, 1000) if item == "Desc_Water_C" else Fraction(1)
        costs[j] = weight if options.optimise in ("resources", "splitters") else EPSILON
    if inverse:
        costs = [c * EPSILON for c in costs[:-1]] + [Fraction(1000)]

    rows, bounds = [], []
    for item in items:
        row = {}
        for j, (ins, outs) in enumerate(io):
            net = outs.get(item, 0) - ins.get(item, 0)
            if net:
                row[j] = net
        if item in extract:
            row[extract[item]] = Fraction(1)
        rows.append(row)
        bounds.append(targets.get(item, 0))
    for item, j in extract.items():
        unlimited = item == "Desc_Water_C" and item not in limits
        if inverse and not unlimited:
            rows.append({j: -1, columns - 1: limits.get(item, 0)})
            bounds.append(0)
        elif not inverse and limits and item in limits:
            row = {j: -1}
            if relax:                    # coluna extra, muito cara: o que falta nos nodes
                row[len(costs)] = 1
                costs.append(Fraction(10 ** 6))
            rows.append(row)
            bounds.append(-limits[item])

    values = simplex.solve(costs, rows, bounds)
    scale = Fraction(1)
    if inverse:
        usage = values[-1]
        if usage <= 0:
            raise simplex.Infeasible(tr("No modo inverso os alvos têm de gastar recursos dos nodes."))
        scale = 1 / usage
    result = Production(scale=scale, targets={i: v * scale for i, v in targets.items()})
    result.machines = {r.key: values[j] * scale for j, r in enumerate(recipes) if values[j]}
    result.raw = {i: values[j] * scale for i, j in extract.items() if values[j]}
    for item, row, need in zip(items, rows, bounds):
        extra = (sum(c * values[j] for j, c in row.items()) - need) * scale
        if extra > 0:
            result.surplus[item] = extra
            if item in result.raw:  # nunca extrair o que sobra
                result.raw[item] -= extra
                del result.surplus[item]
    return result
