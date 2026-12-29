"""Fase 3: cadeia destacada, hover sem rasto, bolinhas no sentido do fluxo."""
import os

import pytest

from app.layout import chain
from app.layout.plant import build_plant
from test_fluids import PLANS, make

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
widgets = pytest.importorskip("PySide6.QtWidgets")

# 0 -> S(10) -> máquinas 1 e 2 -> M(11) -> 3 -> 4
LINKS = [(0, 10, "a"), (10, 1, "a"), (10, 2, "a"), (1, 11, "b"), (2, 11, "b"),
         (11, 3, "b"), (3, 4, "c")]
JOINTS = {10, 11}


def test_cadeia_atravessa_juncoes_ate_a_maquina():
    assert chain.link_chain(LINKS, JOINTS, 0) == {0, 1, 2}      # para na máquina
    assert chain.link_chain(LINKS, JOINTS, 1) == {0, 1}         # não arrasta a outra saída
    assert chain.link_chain(LINKS, JOINTS, 3) == {3, 5}         # nem a outra entrada
    assert chain.link_chain(LINKS, JOINTS, 5) == {3, 4, 5}
    assert chain.card_chain(LINKS, JOINTS, 1) == {0, 1, 3, 5}
    assert chain.card_chain(LINKS, JOINTS, 10) == {0, 1, 2}
    loop = [(10, 11, "a"), (11, 10, "a")]
    assert chain.link_chain(loop, JOINTS, 0) == {0, 1}


def test_so_o_traco_apanha_o_rato():
    path = [([(0, 0), (100, 0), (100, 100)], 7)]
    assert chain.hit(50, 4, [], [], path, 6) == ("link", 7)
    assert chain.hit(60, 40, [], [], path, 6) is None           # interior do "L"
    assert chain.along(path[0][0], 130) == (100, 30)
    assert chain.along(path[0][0], 201) is None


def application():
    return widgets.QApplication.instance() or widgets.QApplication([])


def flow_items(view, kind):
    return [i for i in view.scene().items() if i.data(0) == kind]


def assert_plain(view):
    assert not view.hover.timer.isActive()
    assert not flow_items(view, "flow") and not flow_items(view, "ball")
    assert not view.hover.thick
    assert all(i.opacity() == 1 for i in view.scene().items())


@pytest.mark.parametrize("item,alternates", PLANS)
@pytest.mark.parametrize("downwards", [False, True])
@pytest.mark.parametrize("simple", [False, True])
def test_hover_no_grafo(real_data, item, alternates, simple, downwards):
    from app.ui.graph_view import GraphView

    app = application()
    view = GraphView(real_data)
    view.downwards, view.simple = downwards, simple
    view.show_plan(make(real_data, item, alternates))
    assert_plain(view)
    hover = view.hover
    hover.set(("link", 0))
    lit = chain.link_chain(hover.links, hover.junctions, 0)
    assert hover.timer.isActive()
    assert len(flow_items(view, "flow")) == len(lit)
    for (kind, key), items in hover.items.items():
        if kind == "link":
            assert {round(i.opacity(), 2) for i in items} == ({1} if key in lit else {0.15})
    widths = {i: i.pen().widthF() for i in hover.lines[0]}
    for _ in range(40):
        hover.tick()
        for ball in flow_items(view, "ball"):
            if ball.isVisible():
                x, y = ball.pos().x(), ball.pos().y()
                assert not any(a < x < a + w and b < y < b + h
                               for (a, b, w, h), _ in hover.cards + hover.labels)
    assert all(i.pen().dashOffset() < 0 for i in flow_items(view, "flow"))
    hover.set(None)
    assert_plain(view)
    assert all(i.pen().widthF() < w for i, w in widths.items())
    hover.set(("card", hover.cards[0][1]))
    view.show_plan(view.plan)                                    # limpar a cena em pleno hover
    assert_plain(view)
    app.processEvents()


def test_hover_na_planta_e_saida_do_rato(real_data):
    from PySide6.QtCore import QEvent
    from app.ui.plant_view import PlantView

    app = application()
    plan = make(real_data, "Desc_ModularFrame_C", False)
    plant = build_plant(real_data, plan)
    view = PlantView(real_data)
    for floor in range(len(plant.floors)):
        view.show_plant(plan, plant, floor)
        assert_plain(view)
        _, edge, _ = view.hover.paths[0]
        view.hover.set(("link", edge))
        assert view.hover.timer.isActive() and flow_items(view, "flow")
        view.leaveEvent(QEvent(QEvent.Leave))
        assert_plain(view)
    app.processEvents()


def test_rato_real_e_tooltips(real_data):
    from PySide6.QtCore import QEvent, QPointF, Qt
    from PySide6.QtGui import QMouseEvent
    from app.ui.graph_view import GraphView

    app = application()
    view = GraphView(real_data)
    view.resize(1200, 800)
    view.show_plan(make(real_data, "Desc_ModularFrame_C", False))
    rect, key = view.hover.cards[0]
    view.centerOn(rect[0] + rect[2] / 2, rect[1] + rect[3] / 2)
    spot = QPointF(view.mapFromScene(rect[0] + rect[2] / 2, rect[1] + rect[3] / 2))
    view.mouseMoveEvent(QMouseEvent(QEvent.MouseMove, spot, spot, Qt.NoButton, Qt.NoButton,
                                    Qt.NoModifier))
    assert view.hover.target == ("card", key)
    tips = {i.toolTip() for i in view.scene().items()}
    assert {"Splitter", "Merger"} <= tips
    assert any("/min" in tip for tip in tips)
    app.processEvents()


def test_borda_dupla_nas_divisoes_desiguais(real_data):
    from app.ui.graph_view import GraphView

    application()
    view = GraphView(real_data)
    view.show_plan(make(real_data, "Desc_ModularFrame_C", False))
    assert view.uneven and flow_items(view, "uneven")
    view.hover.set(("link", 0))
    view.hover.clear()
    assert_plain(view)
