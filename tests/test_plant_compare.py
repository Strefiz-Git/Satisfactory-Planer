"""Escolha automática entre o layout atual e o dos splitters mais cedo."""
import pytest

from app import progress
from app.layout import plant as plant_module
from app.layout.compare import metrics, prefers_early
from app.planner import plan as make_plan
from app.settings import Options, Project, Target

ATUAL = {"belts": 100, "crossings": 10, "depth": 20, "lifts": 2}


def test_ordem_da_escolha():
    melhor = dict(ATUAL, crossings=5)
    misto = dict(ATUAL, crossings=5, belts=120)
    assert prefers_early(ATUAL, melhor, "keep")          # claramente melhor, mesmo a manter
    assert not prefers_early(melhor, ATUAL, "keep")
    assert not prefers_early(ATUAL, dict(ATUAL), "belts")
    assert not prefers_early(ATUAL, misto, "keep")
    assert prefers_early(ATUAL, misto, "crossings")
    assert not prefers_early(ATUAL, misto, "belts")
    assert not prefers_early(ATUAL, misto, "lifts")      # empatado no critério
    assert not prefers_early(ATUAL, misto, "desconhecida")
    assert not prefers_early(ATUAL, melhor, "keep", True, False)    # limites primeiro
    assert prefers_early(melhor, ATUAL, "keep", False, True)


def _plant(data, item, rate, depth, priority="keep"):
    plan = make_plan(data, Project(targets=[Target(item, rate)],
                                   options=Options(max_depth=depth)))
    return plant_module.build_plant(data, plan, depth, priority=priority)


@pytest.mark.parametrize("item,rate,depth,early", [
    ("Desc_ModularFrame_C", "2", 12, True),
    ("Desc_ModularFrame_C", "2", 0, True),
    ("Desc_ModularFrame_C", "10", 12, False),
    ("Desc_ModularFrame_C", "10", 0, False),
    ("Desc_MotorLightweight_C", "2", 12, False),
    ("Desc_MotorLightweight_C", "2", 0, True),
])
def test_escolha_nos_casos_reais(real_data, item, rate, depth, early):
    assert _plant(real_data, item, rate, depth).early is early


def test_prioridade_decide_o_caso_misto(real_data):
    atual = _plant(real_data, "Desc_ModularFrame_C", "10", 12)
    curtos = _plant(real_data, "Desc_ModularFrame_C", "10", 12, "belts")
    assert curtos.early and not atual.early
    assert metrics(curtos)["belts"] < metrics(atual)["belts"]
    assert metrics(curtos)["crossings"] > metrics(atual)["crossings"]


@pytest.mark.parametrize("item,segunda", [("Desc_ModularFrame_C", True),
                                          ("Desc_IronPlate_C", False)])
def test_segunda_geracao_so_quando_um_splitter_muda(real_data, monkeypatch, item, segunda):
    calls, real = [], plant_module._generate
    monkeypatch.setattr(plant_module, "_generate",
                        lambda *args: calls.append(1) or real(*args))
    phases = []
    with progress.listener(lambda phase, percent: phases.append(phase)):
        _plant(real_data, item, "2", 12)
    assert len(calls) == (2 if segunda else 1)
    assert (progress.COMPARE in phases) is segunda


def test_a_comparacao_nao_muda_a_rede(real_data):
    plan = make_plan(real_data, Project(targets=[Target("Desc_ModularFrame_C", "10")]))

    def snapshot():
        return ([(e.src, e.dst, e.item, e.rate, e.loop) for e in plan.network.edges],
                [(k, n.kind, n.recipe, n.clock) for k, n in plan.network.nodes.items()])

    before = snapshot()
    plant_module.build_plant(real_data, plan, priority="belts")
    assert snapshot() == before


def test_a_janela_mostra_a_comparacao(real_data):
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow

    app = widgets.QApplication.instance() or widgets.QApplication([])
    window = MainWindow(real_data)
    window._phase(progress.COMPARE)
    assert not window.comparing.isHidden() and "layouts" in window.phase.text()
    window._busy(False)
    assert window.comparing.isHidden()
    window.close()
    app.processEvents()
