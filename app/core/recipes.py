"""Que receitas estão disponíveis e como são afetadas pelas opções."""
from fractions import Fraction

from ..settings import Options, to_fraction


def unlocked(data, recipe, options: Options) -> bool:
    if recipe.alternate:
        return recipe.key in options.alternates
    if not recipe.unlocked_by:
        return True
    for key in recipe.unlocked_by:
        schematic = data.schematics.get(key)
        if schematic is None or schematic["type"] == "EST_Tutorial":
            return True
        if schematic["type"] == "EST_Milestone" and schematic["tier"] <= options.tier:
            return True
        if schematic["type"] not in ("EST_Milestone", "EST_Alternate") and options.mam:
            return True
    return False


def usable(data, recipe, options: Options) -> bool:
    if recipe.event or recipe.key.startswith("Recipe_Unpackage"):
        return False
    main = next(iter(recipe.outputs))
    if data.is_resource(main) and main not in recipe.inputs:
        return False  # conversões de recursos: os recursos vêm só de extratores
    return unlocked(data, recipe, options)


def sloops_used(data, machine: str, options: Options) -> int:
    return min(options.sloops, data.somersloop_slots(machine))


def boost(data, machine: str, options: Options) -> Fraction:
    slots = data.somersloop_slots(machine)
    return 1 + Fraction(sloops_used(data, machine, options), slots) if slots else Fraction(1)


def effective_io(data, recipe, options: Options) -> tuple:
    cost = to_fraction(options.cost_multiplier)
    gain = boost(data, recipe.machine, options)
    return ({i: v * cost for i, v in recipe.inputs.items()},
            {i: v * gain for i, v in recipe.outputs.items()})


def base_power(data, recipe) -> float:
    """Consumo a 100% de clock; receitas de potência variável usam a média."""
    fixed = data.buildings.get(recipe.machine, {}).get("power_consumption_mw") or 0
    return fixed or recipe.power_constant + recipe.power_factor / 2
