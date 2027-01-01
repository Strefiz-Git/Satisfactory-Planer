"""Checklist por andar: agrupamento, contagens, caixas guardadas e export."""
import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from app import checklist, energy_plan, export_text, planner
from app.settings import Project, Target
from app.ui.checklist_view import KEY, ChecklistView
from app.ui.plant_view import PlantView


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def built(real_data):
    project = Project(targets=[Target("Desc_Rotor_C", "10"), Target("Desc_Plastic_C", "10")])
    plan = planner.plan(real_data, project)
    return project, plan, checklist.build(real_data, plan, project.options)


def _flat(found):
    return [(floor, section, group, steps) for floor, sections in checklist.tree(found)
            for section, groups in sections for group, steps in groups]


def _items(view):
    def walk(item):
        if item.data(0, KEY):
            yield item
        for row in range(item.childCount()):
            yield from walk(item.child(row))

    return list(walk(view.tree.invisibleRootItem()))


def test_cada_passo_aparece_uma_vez_no_seu_andar(built):
    _, _, found = built
    keys = [key for *_, steps in _flat(found) for key, _ in steps]
    assert sorted(keys) == sorted(key for key, _, _ in found.steps)
    for floor, section, group, steps in _flat(found):
        for key, _ in steps:
            info = found.info[key]
            assert (info.floor, info.group) == (floor, group)
        assert (group is None) == (section in ("Foundations", "Splitters e mergers",
                                               "Pipeline Junctions"))


def test_maquinas_agrupadas_por_edificio_receita_e_clock(built):
    _, _, found = built
    groups = [(group, steps) for _, section, group, steps in _flat(found) if section == "Máquinas"]
    assert all(len(group) == 3 for group, _ in groups)
    for _, steps in groups:
        title = checklist.group_title(found, "Máquinas", steps)
        assert title.startswith(f"{len(steps)}× ")


def test_caixas_guardadas_ficam_marcadas_e_contam(app, real_data, built):
    _, _, found = built
    checked = [key for key, _, _ in found.steps[::7]]
    before = list(checked)
    view = ChecklistView(real_data)
    view.show_steps(found, checked)
    marked = {i.data(0, KEY) for i in _items(view) if i.checkState(0) == Qt.Checked}
    assert marked == set(before) and checked == before
    assert view.count.text().startswith(f"{len(before)} / {len(found.steps)} ")
    for node, item in view.nodes.items():
        made = sum(key in marked for key in view.keys[node])
        assert item.text(1) == f"{made} / {len(view.keys[node])}"


def test_concluir_um_grupo_recolhe_e_abre_o_seguinte(app, real_data, built):
    _, _, found = built
    view = ChecklistView(real_data)
    view.show_steps(found, [])
    first = view.nodes[(0, "Foundations")]
    assert first.isExpanded()
    first.child(0).setCheckState(0, Qt.Checked)
    assert not first.isExpanded()
    assert any(len(node) == 3 and item.isExpanded() for node, item in view.nodes.items())


def test_recalcular_mantem_o_que_estava_aberto(app, real_data, built):
    _, _, found = built
    view = ChecklistView(real_data)
    view.show_steps(found, [])
    view.nodes[(0, "Belts e pipes")].setExpanded(True)
    view.nodes[(0, "Foundations")].setExpanded(False)
    view.show_steps(found, [])
    assert view.nodes[(0, "Belts e pipes")].isExpanded()
    assert not view.nodes[(0, "Foundations")].isExpanded()


def test_export_segue_a_organizacao_por_andar(real_data, built):
    project, plan, found = built
    project.checked = [found.steps[0][0]]
    text = export_text.as_text(real_data, project, plan, found)
    assert "Andar 1\n  Foundations\n    [x] " in text
    assert all(str(step) in text for _, _, step in found.steps)
    assert text.count("[x]") == 1


def test_modo_energia_tambem_agrupa(app, real_data):
    options = Project().options
    request = energy_plan.Request("Build_GeneratorCoal_C", "Desc_Coal_C", 4)
    found = checklist.build(real_data, energy_plan.plan(real_data, request, options), options)
    view = ChecklistView(real_data)
    view.show_steps(found, [])
    assert len(_items(view)) == len(found.steps)


def test_marcar_uma_categoria_marca_tudo_e_anula(app, real_data, built):
    _, _, found = built
    checked = []
    view = ChecklistView(real_data)
    view.show_steps(found, checked)
    belts = view.nodes[(0, "Belts e pipes")]
    inside = view.keys[(0, "Belts e pipes")]
    belts.setCheckState(0, Qt.Checked)
    assert sorted(checked) == sorted(inside) and len(inside) > 10
    assert view.nodes[(0,)].checkState(0) == Qt.PartiallyChecked
    assert not view.undo_bar.isHidden()
    view.undo()
    assert checked == [] and view.nodes[(0,)].checkState(0) == Qt.Unchecked


def test_esconder_e_pesquisar_nao_mudam_as_marcas(app, real_data, built):
    _, _, found = built
    first = found.steps[0][0]
    checked = [first]
    view = ChecklistView(real_data)
    view.show_steps(found, checked)
    view.hide_done.setChecked(True)
    assert view.items[first].isHidden()
    view.hide_done.setChecked(False)
    view.search.setText("#21")
    shown = [view.info[k].label for k, item in view.items.items() if not item.isHidden()]
    assert shown and all("#21" in label for label in shown)
    view.search.setText("")
    assert not any(item.isHidden() for item in view.items.values())
    assert checked == [first]


def test_ver_na_planta_mostra_o_material_escondido(app, real_data, built):
    _, plan, found = built
    plant = PlantView(real_data)
    plant.resize(600, 400)
    plant.show_plant(plan, found.plant, 0)
    info = next(i for i in found.info.values() if i.target[0] == "link" and i.floor == 1)
    plant.filter.off.add("belt")
    plant.filter.items.add(info.material)
    plant.locate(info)
    assert plant.floor == 1 and not plant.filter.hides(info.material)
    assert plant.hover.target == info.target
