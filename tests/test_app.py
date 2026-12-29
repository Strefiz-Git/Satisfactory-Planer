import os

import pytest

from app import checklist, export_text, planner, projects
from app.settings import Node, Options, Project, Target


def frames(**options):
    return Project(name="Teste", targets=[Target("Desc_ModularFrame_C", "10")],
                   options=Options(belt=2, **options))


def test_checklist_and_plant(data):
    project = frames()
    plan = planner.plan(data, project)
    result = checklist.build(data, plan, project.options)
    pieces = list(result.plant.pieces.values())
    assert len(pieces) == len(plan.network.nodes)
    for i, a in enumerate(pieces):
        for b in pieces[i + 1:]:
            apart = (a.floor != b.floor or a.x + a.w <= b.x or b.x + b.w <= a.x
                     or a.y + a.h <= b.y or b.y + b.h <= a.y)
            assert apart, (a, b)
    assert len({key for key, _, _ in result.steps}) == len(result.steps)
    assert result.materials["Desc_Cement_C"] > 0
    assert "Iron Ore: 240/min" in export_text.as_text(data, project, plan, result)


def test_project_round_trip(tmp_path):
    project = frames()
    project.nodes = [Node("Desc_OreIron_C", "pure", 2, "100")]
    project.checked = ["abc"]
    path = projects.save(project, tmp_path / "p.json")
    assert projects.load(path) == project


def test_window_smoke(data, tmp_path):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow

    application = widgets.QApplication.instance() or widgets.QApplication([])
    window = MainWindow(data)
    project = frames()
    window.load_into_ui(project)
    plan = planner.plan(data, window.current_project())
    window._show((plan, checklist.build(data, plan, project.options)))
    assert window.graph.export_png(str(tmp_path / "grafo.png"))
    assert window.plant.export_png(str(tmp_path / "planta.png"))
    application.processEvents()
