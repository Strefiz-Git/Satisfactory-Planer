from fractions import Fraction as F

import pytest

from app import energy

COAL = "Build_GeneratorCoal_C"
FUEL = "Build_GeneratorFuel_C"


def test_coal_power_fuel_water():
    r = energy.calculate(COAL, "Desc_Coal_C", count=4)
    assert r.power_mw == 300
    assert r.inputs == {"Desc_Coal_C": 60, energy.WATER: 180}


def test_exact_fractions_and_overclock():
    assert energy.calculate(COAL, "Desc_CompactedCoal_C").inputs["Desc_CompactedCoal_C"] == F(50, 7)
    r = energy.calculate(FUEL, "Desc_RocketFuel_C", clock=250)
    assert r.power_mw == 625
    assert r.inputs["Desc_RocketFuel_C"] == F(125, 12)


@pytest.mark.parametrize("clock,shards", [(100, 0), (101, 1), (150, 1), (200, 2), (250, 3)])
def test_shards(clock, shards):
    assert energy.shards_needed(clock) == shards


def test_nuclear_waste():
    r = energy.calculate("Build_GeneratorNuclear_C", "Desc_NuclearFuelRod_C", clock=50)
    assert r.outputs == {"Desc_NuclearWaste_C": 5}


def test_geothermal():
    assert energy.calculate(energy.GEOTHERMAL, count=2, purity="pure").power_mw == 800
    with pytest.raises(ValueError):
        energy.calculate(energy.GEOTHERMAL, clock=150)


def test_augmenter():
    assert energy.augmented_power(1000, unfueled=1, fueled=1) == (2800, 5)


@pytest.mark.parametrize("fuel,clock", [("Desc_PackagedRocketFuel_C", 100), ("Desc_LiquidFuel_C", 251)])
def test_rejected(fuel, clock):
    with pytest.raises(ValueError):
        energy.calculate(FUEL, fuel, clock=clock)
