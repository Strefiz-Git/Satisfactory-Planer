"""Verificações com a pasta data/ verdadeira (ignoradas se não existir)."""
from fractions import Fraction

import pytest

from app.core.production import _reachable
from app.core.simplex import Infeasible
from app.planner import plan
from app.settings import Node, Options, Project, Target


def run(data, item, rate="10", **options):
    return plan(data, Project(targets=[Target(item, rate)], options=Options(**options)))


def test_frames(real_data):
    result = run(real_data, "Desc_ModularFrame_C", belt=2)
    assert result.production.raw == {"Desc_OreIron_C": 240}
    assert max(e.rate for e in result.network.edges) <= 120
    assert result.warnings == []


def test_quartz_split(real_data):
    result = plan(real_data, Project(
        targets=[Target("Desc_Silica_C", "1"), Target("Desc_QuartzCrystal_C", "1")],
        nodes=[Node("Desc_RawQuartz_C", "pure", 2, "87.5")],
        options=Options(integer_outputs=True), inverse=True))
    assert result.production.raw == {"Desc_RawQuartz_C": 210}
    assert all(clock == 1 for group in result.groups for clock in group.clocks)


def test_fluids_are_in_cubic_metres(real_data):
    result = run(real_data, "Desc_Plastic_C", "20")
    assert result.production.raw["Desc_LiquidOil_C"] == 30
    assert result.production.surplus["Desc_HeavyOilResidue_C"] == 10


@pytest.mark.parametrize("item", ["Desc_AluminumPlate_C", "Desc_Computer_C",
                                  "Desc_ModularFrameHeavy_C"])
def test_long_chains_with_all_alternates(real_data, item):
    alternates = [r.key for r in real_data.alternates()]
    result = run(real_data, item, "5", alternates=alternates)
    assert result.production.targets[item] == Fraction(5)


def test_somersloops_and_multipliers(real_data):
    base = run(real_data, "Desc_IronPlate_C", "40")
    boosted = run(real_data, "Desc_IronPlate_C", "40", sloops=1)
    assert boosted.production.raw["Desc_OreIron_C"] < base.production.raw["Desc_OreIron_C"]
    doubled = run(real_data, "Desc_IronPlate_C", "40", cost_multiplier="2")
    assert doubled.production.raw["Desc_OreIron_C"] == 240
    hungry = run(real_data, "Desc_IronPlate_C", "40", energy_multiplier="2")
    assert hungry.power == pytest.approx(base.power * 2)


# Sem cadeia automática: começam em itens apanhados à mão ou em resíduos nucleares (ver BUGS.md).
HAND_GATHERED = {
    "Desc_AlienProtein_C", "Desc_AlienDNACapsule_C", "Desc_GenericBiomass_C", "Desc_Biofuel_C",
    "Desc_LiquidBiofuel_C", "Desc_PackagedBiofuel_C", "Desc_NobeliskGas_C",
}
NUCLEAR_WASTE = {
    "Desc_NonFissibleUranium_C", "Desc_PlutoniumPellet_C", "Desc_PlutoniumCell_C",
    "Desc_PlutoniumFuelRod_C", "Desc_Ficsonium_C", "Desc_FicsoniumFuelRod_C",
}


def test_every_machine_item_has_a_chain(real_data):
    options = Options(tier=9, mam=True, alternates=[r.key for r in real_data.alternates()])
    missing = {}
    for item in real_data.producible_items():
        try:
            _reachable(real_data, [item], options)
        except Infeasible as error:
            missing[item] = str(error)
    expected = HAND_GATHERED | NUCLEAR_WASTE
    assert set(missing) == expected, "\n".join(f"{k}: {v}" for k, v in sorted(missing.items()))


def test_turbofuel_without_alternates(real_data):
    result = run(real_data, "Desc_LiquidTurboFuel_C")
    assert "Recipe_Alternate_Turbofuel_C" in result.production.machines


def test_alternates_need_an_alternate_schematic(real_data):
    for recipe in real_data.alternates():
        types = {real_data.schematics[k]["type"] for k in recipe.unlocked_by}
        assert "EST_Alternate" in types, recipe.key
