"""Entradas inválidas, limites de clock e Power Shards dos extratores."""
import os

import pytest

from app import checklist, planner, shards, validation
from app.settings import Node, Options, Project, Target


@pytest.mark.parametrize("text", ["abc", "", "-5", "1e9", "1/2", "nan", "200000"])
def test_taxa_invalida(text):
    assert validation.rate_problem(text)


def test_taxas_e_clocks_validos():
    assert not any(map(validation.rate_problem, ["10", "2,5", " 7.25 ", ".5", "0"]))
    assert not any(map(validation.clock_problem, ["1", "100", "132,5", "250"]))
    assert all(map(validation.clock_problem, ["0", "0,5", "250,1", "999", "-50", "x"]))


def _project(clock="100", rate="100", **extra):
    return Project(targets=[Target("Desc_IronPlate_C", rate)],
                   nodes=[Node("Desc_OreIron_C", "pure", 2, clock)], **extra)


def test_o_calculo_diz_onde_esta_o_erro(data):
    with pytest.raises(ValueError) as error:
        planner.plan(data, _project("999", "abc"))
    text = str(error.value)
    assert "Produto Iron Plate" in text and "Node 1 (Iron Ore)" in text and "250 %" in text


@pytest.mark.parametrize("clock, expected", [("1", 0), ("100", 0), ("150", 1),
                                             ("151", 2), ("250", 3)])
def test_shards_por_clock(clock, expected):
    assert shards.needed(validation.number(clock) / 100) == expected


def test_shards_contam_o_clock_realmente_usado(data):
    project = _project("250", "320")            # 480 de minério: 200 % do node puro Mk2
    plan = planner.plan(data, project)
    assert shards.extractors(plan.network) == 2 and project.options.no_overclock
    used = [n for n in plan.network.nodes.values() if n.kind == "source" and n.building]
    assert shards.extractors(plan.network) == sum(shards.needed(n.clock) for n in used)
    result = checklist.build(data, plan, project.options)
    assert result.shards == shards.extractors(plan.network)


def test_projeto_antigo_com_numeros_no_json():
    found = Project.from_dict({"schema_version": 1, "targets": [{"item": "x", "rate": 10}],
                               "nodes": [{"resource": "y", "clock": 150}]})
    assert found.targets[0].rate == "10" and found.nodes[0].clock == "150"


def test_janela_avisa_assinala_e_nao_calcula(data):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow

    widgets.QApplication.instance() or widgets.QApplication([])
    window, shown = MainWindow(data), []
    window.warn = shown.append
    window.load_into_ui(_project("999", "abc"))
    red = [e for e in window.findChildren(widgets.QLineEdit) if e.property("invalid")]
    assert {e.text() for e in red} == {"999", "abc"}
    window.calculate()
    assert window.plan is None and not window.computing and "abc" in shown[0]
    for edit in red:
        edit.setText("100")
    assert not any(e.property("invalid") for e in red)
    window._ask_unsaved = lambda: "discard"
    window.close()
