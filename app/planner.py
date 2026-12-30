"""Junta tudo: projeto -> produção, máquinas, rede, energia e avisos."""
from dataclasses import dataclass, replace

from . import progress, rules, shards, simulator, validation
from .i18n import tr
from .core import integer, production, shortage, simplex
from .core.machines import build_groups
from .core.production import solve, supply_limits
from .network.builder import build, capacity_of
from .network.model import JUNCTIONS
from .settings import Project, to_fraction


SIMULATION_LIMIT = 2500


@dataclass
class Plan:
    production: object
    groups: list
    network: object
    warnings: list
    power: float


def _unlock_warnings(options, nodes, nodes_of_net) -> list:
    found = []
    if rules.BELT_TIER[options.belt] > options.tier:
        found.append(tr("O belt Mk{mk} só desbloqueia no tier {tier}.", mk=options.belt,
                        tier=rules.BELT_TIER[options.belt]))
    if any(n.kind == "pipe_junction" for n in nodes_of_net) \
            and rules.PIPE_TIER[options.pipe] > options.tier:
        found.append(tr("A pipe Mk{mk} só desbloqueia no tier {tier}.", mk=options.pipe,
                        tier=rules.PIPE_TIER[options.pipe]))
    for miner in sorted({n.miner for n in nodes}):
        if rules.MINER_TIER[miner] > options.tier:
            found.append(tr("O miner Mk{mk} só desbloqueia no tier {tier}.", mk=miner,
                            tier=rules.MINER_TIER[miner]))
    if options.tier < 1:
        found.append(tr("Splitters e mergers só desbloqueiam no tier 1."))
    return found


def _assemble(data, project: Project, result, options, extra=()) -> Plan:
    capacity = capacity_of(data, options)
    groups = build_groups(data, result, options, capacity) + list(extra)
    progress.report(progress.NETWORK)
    net, warnings = build(data, result, groups, options, project.nodes)
    if len(net.nodes) <= SIMULATION_LIMIT:
        progress.report(progress.SIMULATE)
        warnings += simulator.check(net, capacity, name=data.item_name)[:5]
    else:
        warnings.append(tr(
            "Rede com {count} peças: demasiado grande para simular; os caudais não foram verificados.",
            count=len(net.nodes)))
    power = sum(g.power for g in groups)
    for node in net.nodes.values():
        if node.kind == "source" and node.building:
            base = data.buildings.get(node.building, {}).get("power_consumption_mw") or 0
            power += (base * float(node.clock) ** rules.POWER_EXPONENT
                      * float(to_fraction(options.energy_multiplier)))
    if shards.well_overclocked(net):
        warnings.append(tr(
            "Poços de nitrogénio acima de 100 %: os Power Shards vão no Pressurizer e não foram contados."))
    if options.cost_multiplier != "1":
        warnings.append(tr("Multiplicador de custo: o arredondamento do jogo não está confirmado."))
    return Plan(result, groups, net, _unlock_warnings(options, project.nodes, net.nodes.values()) + warnings, power)


def plan(data, project: Project) -> Plan:
    problems = validation.problems(data, project)
    if problems:
        raise ValueError("\n".join(problems))
    options = replace(project.options)
    if options.no_overclock:
        options.shards = 0
    targets = {t.item: to_fraction(t.rate) for t in project.targets}
    if project.inverse:
        if not supply_limits(data, project.nodes):
            raise ValueError(tr("O modo inverso precisa de pelo menos um node."))
        if options.integer_outputs:
            progress.report(progress.SOLVE)
            found = integer.solve(data, list(targets), options, project.nodes)
            if found:
                return _assemble(data, project, found, options)

    def calculate(goal):
        progress.report(progress.SOLVE)
        chosen = replace(options, optimise=goal)
        try:
            result = solve(data, targets, chosen, project.nodes, project.inverse)
        except simplex.Infeasible as error:
            why = shortage.explain(data, targets, chosen, project.nodes, project.inverse)
            raise simplex.Infeasible(why or str(error)) from None
        return _assemble(data, project, result, chosen)

    if options.optimise != "splitters":
        return calculate(options.optimise)
    plans = [calculate(goal) for goal in ("resources", "machines", "energy")]
    return min(plans, key=lambda p: (sum(p.network.count(k) for k in JUNCTIONS),
                                     sum(p.production.raw.values())))
