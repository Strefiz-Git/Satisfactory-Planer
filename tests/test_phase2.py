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
    assert sum(i.data(0) == "port" for i in items) == 2 * sum(b.floor == 0 for b in plant.belts)
    assert sum(i.data(0) == "icon" for i in items) >= sum(p.floor == 0 for p in plant.pieces.values())
    texts = [i.text() for i in items if hasattr(i, "text")]
    assert "Andar 1" in texts and "Tracejado: lift entre andares" in texts
