"""Fase 1: fluidos só em Pipeline Junctions, uma cor por material e setas."""
import os

import pytest

from app import simulator
from app.layout import arrows
from app.layout.graph_layout import layout
from app.network.builder import capacity_of
from app.planner import plan
from app.settings import Options, Project, Target
from app.ui.theme import item_colours

from test_graph import assert_clean, card_rects, overlaps

IONIZED = "Desc_PackagedIonizedFuel_C"
PLANS = [("Desc_ModularFrame_C", False), ("Desc_LiquidTurboFuel_C", False),
         (IONIZED, False), (IONIZED, True)]


def make(data, item, all_alternates):
    alternates = [r.key for r in data.alternates()] if all_alternates else []
    options = Options(tier=9, mam=True, alternates=alternates)
    return plan(data, Project(targets=[Target(item, "10")], options=options))


@pytest.mark.parametrize("alternates", [False, True])
def test_fluids_only_use_pipe_junctions(real_data, alternates):
    result = make(real_data, IONIZED, alternates)
    net = result.network
    for node in net.nodes.values():
        if node.kind in ("splitter", "merger"):
            assert not real_data.is_fluid(node.item), node
        if node.kind == "pipe_junction":
            assert real_data.is_fluid(node.item), node
            assert node.label == "Pipeline Junction"
            assert len(net.incoming(node.id)) + len(net.outgoing(node.id)) <= 4
    assert net.count("pipe_junction") > 0
    fluids = {n.item for n in net.nodes.values() if n.kind == "pipe_junction"}
    assert "Desc_Water_C" in fluids
    capacity = capacity_of(real_data, Options(tier=9, mam=True))
    assert simulator.check(net, capacity) == []


@pytest.mark.parametrize("item,alternates", PLANS)
def test_one_colour_per_material(real_data, item, alternates):
    items = {e.item for e in make(real_data, item, alternates).network.edges}
    colours = item_colours(items)
    assert len(set(colours.values())) == len(items)
    assert colours == item_colours(sorted(items, reverse=True))


@pytest.mark.parametrize("item,alternates", PLANS)
@pytest.mark.parametrize("downwards", [False, True])
@pytest.mark.parametrize("simple", [False, True])
def test_geometry_and_arrows(real_data, item, alternates, downwards, simple):
    graph = layout(real_data, make(real_data, item, alternates), downwards, simple)
    assert_clean(graph)
    rects = card_rects(graph)
    for i, a in enumerate(rects):
        assert not any(overlaps(a, b) for b in rects[i + 1:])
    blocked = rects + [graph.label_box(link) for link in graph.links]
    heads = arrows.place([graph.points(link) for link in graph.links], blocked)
    for link, head in zip(graph.links, heads):
        assert head, (link.item, link.caption)
        box = arrows._bounds(head)
        assert not any(overlaps(box, r, 0) for r in blocked)


def test_arrow_points_along_the_flow():
    (tip, left, right), = arrows.place([[(0, 0), (50, 0), (50, -40)]], [])
    assert tip == (50, -40) and left[1] == right[1] == -40 + arrows.SIZE


def test_junctions_are_drawn_with_text(real_data):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.graph_view import GraphView
    from app.ui.plant_view import PlantView
    from app.layout.plant import build_plant

    application = widgets.QApplication.instance() or widgets.QApplication([])
    result = make(real_data, IONIZED, False)
    view = GraphView(real_data)
    for downwards in (False, True):
        view.downwards = downwards
        view.show_plan(result)
        items = view.scene().items()
        words = [i.text() for i in items if isinstance(i, widgets.QGraphicsSimpleTextItem)]
        # sem fontes instaladas (offscreen), a elisão pode dar "Junct…" em vez de "Junction"
        assert sum(w.startswith("Junc") for w in words) == result.network.count("pipe_junction")
        boxes = [i.path().boundingRect() for i in items
                 if isinstance(i, widgets.QGraphicsPathItem) and i.zValue() == 0]
        for text in (i for i in items if isinstance(i, widgets.QGraphicsSimpleTextItem)):
            bounds = text.sceneBoundingRect()
            assert all(b.contains(bounds) for b in boxes if b.contains(bounds.center()))
    plant_view, plant = PlantView(real_data), build_plant(real_data, result)
    for floor in range(len(plant.floors)):
        plant_view.show_plant(result, plant, floor)
    application.processEvents()


def test_unconfirmed_pipe_flow_is_reported(real_data):
    """Mais de um pipe de fluido: o que o simulador não confirma fica avisado."""
    result = make(real_data, "Desc_MotorLightweight_C", False)
    capacity = capacity_of(real_data, Options(tier=9, mam=True))
    assert all(e.rate <= capacity(e.item) for e in result.network.edges)
    assert any("coletor de pipes" in w for w in result.warnings)
    assert not any("Fluxo simulado" in w for w in result.warnings)
