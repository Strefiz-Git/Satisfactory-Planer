from app.formatting import percent1
from app.ui.icons import junction_icon


def test_clock_e_icones():
    assert percent1(1 / 6) == "16,7%"
    assert junction_icon("pipe_junction", 3).endswith("_T_C")
    assert junction_icon("pipe_junction", 4).endswith("_Cross_C")
    assert junction_icon("splitter", 3, True).endswith("SplitterSmart_C")


import pytest

from app.layout.graph_layout import layout
from test_fluids import PLANS, make
from test_graph import assert_clean, overlaps


@pytest.mark.parametrize("item,alternates", PLANS)
@pytest.mark.parametrize("simple", [False, True])
@pytest.mark.parametrize("downwards", [False, True])
def test_etiquetas_ricas(real_data, item, alternates, simple, downwards):
    graph = layout(real_data, make(real_data, item, alternates), downwards, simple)
    assert_clean(graph)
    for link in graph.links:
        label = graph.label_box(link)
        points = graph.points(link)
        for x, y in (points[0], points[-1]):
            assert not overlaps(label, (x - 2, y - 2, 4, 4), 0), link.caption
        for other in graph.links:
            if other.item != link.item:
                path = graph.points(other)
                for (a, b), (c, d) in zip(path, path[1:]):
                    assert not overlaps(label, (min(a, c), min(b, d), abs(c - a), abs(d - b)), 0)


def test_planta_icones_bolas_legenda(real_data):
    from PySide6.QtWidgets import QApplication
    from app.layout.plant import build_plant
    from app.ui.plant_view import PlantView
    app = QApplication.instance() or QApplication([])
    result = make(real_data, "Desc_ModularFrame_C", False)
    plant = build_plant(real_data, result)
    view = PlantView(real_data)
    view.show_plant(result, plant)
    items = view.scene().items()
    ends = sum((b.floor == 0) + (b.floor + b.lift == 0) for b in plant.belts)  # saídas e entradas
    assert sum(i.data(0) == "port" for i in items) == ends
    assert sum(i.data(0) == "icon" for i in items) >= sum(p.floor == 0 for p in plant.pieces.values())
    texts = [i.text() for i in items if hasattr(i, "text")]
    assert "Andar 1" in texts and "Tracejado: lift entre andares" in texts


def test_juncoes_quadradas_e_clock_100(real_data):
    """Junções são quadradas e as máquinas mostram o clock mesmo a 100%."""
    from app.layout.graph_layout import JUNCTION, PIPE_CARD
    assert JUNCTION[0] == JUNCTION[1] and PIPE_CARD[0] == PIPE_CARD[1]
    plan = make(real_data, "Desc_ModularFrame_C", False)
    for simple in (False, True):
        for downwards in (False, True):
            graph = layout(real_data, plan, downwards, simple)
            machines = [c for c in graph.cards.values() if c.kind == "machine"]
            assert machines and all(c.clock.startswith("[") for c in machines)
            assert any(c.clock == "[100,0%]" for c in machines)
            if not simple:
                junctions = [c for c in graph.cards.values()
                             if c.kind in ("splitter", "merger", "pipe_junction")]
                assert junctions
                assert all(graph.card_box(c)[2] == graph.card_box(c)[3] for c in junctions)
