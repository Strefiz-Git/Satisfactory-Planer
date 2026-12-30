"""Rede do modo Energia: os geradores são destinos do combustível e da água e fontes de resíduos.

Reutiliza o solver, a rede e o simulador do modo Produtos. Nunca mistura pedidos dos dois modos.
"""
from dataclasses import dataclass, replace
from fractions import Fraction
from math import ceil

from . import energy, planner, rules, validation
from .core import simplex
from .core.machines import Group
from .core.production import Production, solve
from .formatting import number
from .i18n import tr
from .settings import Node, Project


@dataclass(frozen=True)
class Request:
    generator: str
    fuel: str | None = None
    count: int = 1
    clock: float = 100
    purity: str = "normal"


def _supply(data, inputs: dict, fuel, options) -> tuple:
    """(cadeia que dá o combustível e a água, avisos)."""
    if not inputs:
        return Production(), []
    try:
        return solve(data, inputs, options), []
    except simplex.Infeasible as error:    # ex.: biomassa, Plutonium ou alternativa desligada
        rest = {item: value for item, value in inputs.items() if item != fuel}
        found = solve(data, rest, options) if rest else Production()
        found.raw[fuel] = found.raw.get(fuel, 0) + inputs[fuel]
        return found, [tr(
            "{name}: não há cadeia de produção com as receitas ativas ({error}). Aparece como entrada a fornecer por fora.",
            name=data.item_name(fuel), error=str(error))]


def _generators(data, request, total) -> Group:
    geothermal = request.generator == energy.GEOTHERMAL
    clock = Fraction(1) if geothermal else Fraction(str(round(request.clock, 4))) / 100
    fuel = "" if geothermal else request.fuel
    one = energy.calculate(request.generator, request.fuel, 1, 100, request.purity)
    shards = 0 if geothermal else energy.shards_needed(request.clock) * request.count
    power = f"{number(total.power_mw)} MW"
    note = f"{data.item_name(fuel)} · {power}" if fuel else power
    # recipe="" distingue os geradores; power=0 porque Plan.power é só consumo
    return Group("", request.generator, [clock] * request.count, one.inputs, one.outputs,
                 0, shards, 0.0, fuel, note)


def plan(data, request: Request, options) -> planner.Plan:
    total = energy.calculate(request.generator, request.fuel, request.count,
                             request.clock, request.purity)
    if request.count < 1:
        raise ValueError(tr("Indica pelo menos um gerador."))
    problems = validation.problems(data, Project(options=options))
    if problems:
        raise ValueError("\n".join(problems))
    options = replace(options)
    if options.no_overclock:
        options.shards = 0                 # só a fábrica; o clock dos geradores é o pedido
    if options.optimise == "splitters":
        options.optimise = "resources"
    production, warnings = _supply(data, total.inputs, request.fuel, options)
    production.targets = {}                # o combustível vai para os geradores, não para armazém
    for item, value in total.outputs.items():
        production.surplus[item] = production.surplus.get(item, 0) + value
    pump = rules.FLUID_EXTRACTORS[energy.WATER][1]
    nodes = [Node(energy.WATER) for _ in range(ceil(production.raw.get(energy.WATER, 0) / pump))]
    result = planner._assemble(data, Project(options=options, nodes=nodes), production, options,
                               extra=[_generators(data, request, total)])
    for node in result.network.nodes.values():
        if node.kind == "surplus" and node.item in total.outputs:
            node.label = tr("Armazém de resíduos: {name}", name=data.item_name(node.item))
            node.title = tr("Resíduos")
    result.warnings[:0] = warnings
    return result
