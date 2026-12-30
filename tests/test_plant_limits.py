"""Limites da planta: máximo de andares e largura × comprimento."""
import pytest

from app import checklist, export_text, planner
from app.layout.plant import build_plant
from app.settings import Project, Target


def _plan(data, item="Desc_ModularFrame_C", rate="10"):
    return planner.plan(data, Project(targets=[Target(item, rate)]))


def _no_overlaps(plant):
    pieces = list(plant.pieces.values())
    return not any(a.floor == b.floor and a.x < b.x + b.w - 1e-6 and b.x < a.x + a.w - 1e-6
                   and a.y < b.y + b.h - 1e-6 and b.y < a.y + a.h - 1e-6
                   for i, a in enumerate(pieces) for b in pieces[i + 1:])


def test_sem_limites_nada_muda(real_data):
    plan = _plan(real_data)
    assert build_plant(real_data, plan) == build_plant(real_data, plan, 12, 0, 0)


@pytest.mark.parametrize("floors", [1, 2])
def test_maximo_de_andares_e_respeitado(real_data, floors):
    plan = _plan(real_data)
    assert len(build_plant(real_data, plan).floors) > floors
    plant = build_plant(real_data, plan, max_floors=floors)
    assert len(plant.floors) <= floors and _no_overlaps(plant)
    assert len(plant.pieces) == len(plan.network.nodes)
    if floors == 1:
        assert not any(belt.lift for belt in plant.belts)
    if max(deep for _, deep in plant.floors) > 12:     # alongou: tem de o dizer
        assert "não coube" in plant.warnings[0]


def test_area_que_chega_e_cumprida_sem_aviso(real_data):
    plan = _plan(real_data, "Desc_IronPlate_C", "40")
    plant = build_plant(real_data, plan, max_depth=40, max_width=20)
    assert not plant.warnings
    assert all(wide <= 20 and deep <= 40 for wide, deep in plant.floors)


def test_area_impossivel_avisa_com_o_que_conseguiu(real_data):
    plant = build_plant(real_data, _plan(real_data), max_depth=4, max_floors=1, max_width=4)
    wide, deep = plant.floors[0]
    assert len(plant.floors) == 1 and _no_overlaps(plant)
    assert f"{wide} × {deep} foundations" in plant.warnings[0]


def test_aviso_chega_a_checklist_e_ao_texto(real_data):
    project = Project(targets=[Target("Desc_ModularFrame_C", "10")])
    project.options.max_floors = 1
    plan = planner.plan(real_data, project)
    result = checklist.build(real_data, plan, project.options)
    assert sum(title == "Foundations" for _, title, _ in result.steps) == 1
    assert "não coube" in export_text.as_text(real_data, project, plan, result)


def test_projeto_antigo_fica_sem_limites():
    found = Project.from_dict({"schema_version": 1, "options": {"max_depth": 20}}).options
    assert (found.max_floors, found.max_width, found.max_depth) == (0, 0, 20)
