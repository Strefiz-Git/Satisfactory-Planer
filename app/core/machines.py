"""Transforma máquinas fracionárias em máquinas reais com clock, energia e shards."""
from dataclasses import dataclass
from fractions import Fraction
from math import ceil

from .. import rules, shards as power_shards
from ..settings import to_fraction
from .recipes import base_power, effective_io, sloops_used


@dataclass
class Group:
    recipe: str
    building: str
    clocks: list          # um clock (Fraction) por máquina
    inputs: dict          # item -> /min a 100% por máquina
    outputs: dict
    sloops: int
    shards: int
    power: float
    item: str = ""        # só geradores (modo Energia): o combustível
    note: str = ""        # só geradores: legenda do cartão na vista Simples

    @property
    def count(self) -> int:
        return len(self.clocks)


def _clocks(data, total, inputs, outputs, options, capacity) -> list:
    max_clock = Fraction(1) if options.no_overclock else 1 + Fraction(options.shards, 2)
    peak = max((v / capacity(i) for i, v in (*inputs.items(), *outputs.items())), default=0)
    if peak > 0:
        max_clock = min(max_clock, 1 / peak)  # nenhuma porta acima do belt
    count = max(1, ceil(total / max_clock))
    if options.integer_outputs and total != count * max_clock:
        main = next(iter(outputs.values()))
        for candidate in range(count, 2 * count + 1):
            if (main * total / candidate).denominator == 1:
                return [total / candidate] * candidate
        whole = int(total / max_clock)
        rest = total - whole * max_clock
        return [max_clock] * whole + ([rest] if rest else [])
    return [total / count] * count


def build_groups(data, production, options, capacity) -> list:
    energy = float(to_fraction(options.energy_multiplier))
    groups = []
    for key, total in production.machines.items():
        recipe = data.recipes[key]
        inputs, outputs = effective_io(data, recipe, options)
        clocks = _clocks(data, total, inputs, outputs, options, capacity)
        sloops = sloops_used(data, recipe.machine, options)
        slots = data.somersloop_slots(recipe.machine)
        amplifier = (1 + sloops / slots) ** 2 if slots else 1
        power = sum(base_power(data, recipe) * float(c) ** rules.POWER_EXPONENT for c in clocks)
        shards = sum(power_shards.needed(c) for c in clocks)
        groups.append(Group(key, recipe.machine, clocks, inputs, outputs, sloops, shards,
                            power * amplifier * energy))
    return groups
