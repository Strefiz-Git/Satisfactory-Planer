"""Vista com que o Grafo abre."""
import pytest
from PySide6.QtWidgets import QApplication

from app import planner
from app.settings import Project, Target
from app.ui import theme
from app.ui.graph_view import GraphView


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def _view(data, targets, width=900, height=600):
    project = Project(targets=[Target(item, "10") for item in targets])
    view = GraphView(data)
    view.resize(width, height)
    view.show_plan(planner.plan(data, project))     # ainda escondida, como ao calcular
    view.show()
    for _ in range(20):
        QApplication.processEvents()
    return view


def _whole(view) -> bool:
    seen = view.mapToScene(view.viewport().rect()).boundingRect()
    return seen.contains(view.scene().itemsBoundingRect())


def test_grafo_largo_abre_legivel_no_inicio(app, real_data):
    view = _view(real_data, ["Desc_Rotor_C", "Desc_Plastic_C"])
    assert view.transform().m11() == pytest.approx(theme.text_scale)
    seen = view.mapToScene(view.viewport().rect()).boundingRect()
    assert seen.left() <= view.scene().itemsBoundingRect().left()
    view.fit()
    assert _whole(view)


def test_grafo_pequeno_fica_inteiro(app, real_data):
    view = _view(real_data, ["Desc_IronPlate_C"], width=1600)
    assert _whole(view)
