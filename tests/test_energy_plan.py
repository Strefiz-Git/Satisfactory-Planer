"""Integração do modo Energia na rede, Grafo, Planta e Checklist (com data/ real)."""
from fractions import Fraction

import pytest

from app import checklist, energy_plan as ep, planner, rules, simulator
from app.data_loader import GameData
from app.energy import GEOTHERMAL
from app.network.builder import capacity_of
from app.settings import Options
from app.ui.graph_view import prepare
from test_graph import assert_clean

COAL = "Build_GeneratorCoal_C"
NUCLEAR = "Build_GeneratorNuclear_C"
BIOMASS = "Build_GeneratorBiomass_Automated_C"


def _plan(real_data, generator, fuel=None, count=8, clock=100, purity="normal", **options):
    opts = Options(**options)
    return ep.plan(real_data, ep.Request(generator, fuel, count, clock, purity), opts), opts


def _generators(plan, building):
    return [n for n in plan.network.nodes.values()
            if n.kind == "machine" and n.building == building]


def test_carvao_entra_na_rede_e_na_checklist(real_data):
    result, options = _plan(real_data, COAL, "Desc_Coal_C")
    assert result.production.raw == {"Desc_Coal_C": Fraction(120), "Desc_Water_C": Fraction(360)}
    assert result.power == pytest.approx(3 * 20)   # 3 bombas de água, sem overclock
    machines = _generators(result, COAL)
    assert len(machines) == 8 and all(n.clock == 1 for n in machines)
    assert simulator.check(result.network, capacity_of(real_data, options),
                           name=real_data.item_name) == []
    built = checklist.build(real_data, result, options)
    assert built.steps and built.plant.floors
    assert built.shards == 0
    assert result.warnings == []


def test_clock_e_shards_dos_geradores(real_data):
    result, options = _plan(real_data, COAL, "Desc_Coal_C", count=2, clock=150)
    assert result.production.raw["Desc_Coal_C"] == Fraction(45)
    assert result.production.raw["Desc_Water_C"] == Fraction(135)
    assert all(n.clock == Fraction(3, 2) for n in _generators(result, COAL))
    assert checklist.build(real_data, result, options).shards == 2


def test_nuclear_residuos_vao_para_armazem(real_data):
    result, options = _plan(real_data, NUCLEAR, "Desc_NuclearFuelRod_C", count=2)
    assert result.production.surplus["Desc_NuclearWaste_C"] == Fraction(20)
    assert len(_generators(result, NUCLEAR)) == 2
    wastes = [n for n in result.network.nodes.values() if n.title == "Resíduos"]
    assert len(wastes) == 1 and wastes[0].item == "Desc_NuclearWaste_C"
    assert "Uranium Waste" in wastes[0].label
    assert checklist.build(real_data, result, options).steps


def test_geotermico_sem_combustivel_nem_clock(real_data):
    result, options = _plan(real_data, GEOTHERMAL, count=8, purity="pure")
    assert result.production.raw == {} and result.production.surplus == {}
    assert len(_generators(result, GEOTHERMAL)) == 8
    assert checklist.build(real_data, result, options).shards == 0


def test_sem_cadeia_avisa_e_entra_como_entrada(real_data):
    result, options = _plan(real_data, BIOMASS, "Desc_Leaves_C", count=4)
    assert result.production.raw["Desc_Leaves_C"] == Fraction(480)
    assert len(_generators(result, BIOMASS)) == 4
    assert len(result.warnings) == 1 and "Leaves" in result.warnings[0]
    assert checklist.build(real_data, result, options).steps


@pytest.mark.parametrize("generator,fuel,count,purity", [
    (COAL, "Desc_Coal_C", 4, "normal"),
    (NUCLEAR, "Desc_NuclearFuelRod_C", 2, "normal"),
    (GEOTHERMAL, None, 4, "pure"),
    (BIOMASS, "Desc_Leaves_C", 4, "normal"),
])
@pytest.mark.parametrize("downwards", [False, True])
@pytest.mark.parametrize("simple", [True, False])
def test_grafos_e_planta_do_esquema(real_data, generator, fuel, count, purity, downwards, simple):
    result, options = _plan(real_data, generator, fuel, count, 100, purity)
    built = checklist.build(real_data, result, options)
    assert built.steps and built.plant.floors
    graph, heads, bridges = prepare(real_data, result, downwards, simple)
    assert graph.cards
    if graph.links:                       # geotérmico não consome nem produz nada
        assert len(heads) == len(graph.links) == len(bridges[0])
    assert_clean(graph)


def test_modo_produtos_nao_tem_geradores(real_data):
    from app.settings import Project, Target
    plan = planner.plan(real_data, Project(targets=[Target("Desc_IronPlate_C", "25")]))
    assert not any(n.building in ("Build_GeneratorCoal_C", "Build_GeneratorFuel_C",
                                  "Build_GeneratorNuclear_C", GEOTHERMAL, BIOMASS)
                   for n in plan.network.nodes.values())


def test_pelo_menos_um_gerador(real_data):
    with pytest.raises(ValueError, match="gerador"):
        _plan(real_data, COAL, "Desc_Coal_C", count=0)
