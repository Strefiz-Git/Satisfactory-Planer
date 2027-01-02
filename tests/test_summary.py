"""Cartões do Resumo: os zeros escondidos e sem scroll horizontal."""
import pytest
from PySide6.QtWidgets import QApplication, QLabel, QScrollArea

from app import planner
from app.checklist import build
from app.settings import Project, Target
from app.ui.summary_view import SummaryView


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def test_cartoes_a_zero_escondidos_e_cabem_na_largura(app, real_data):
    project = Project(targets=[Target("Desc_Rotor_C", "10"), Target("Desc_Plastic_C", "10")])
    plan = planner.plan(real_data, project)
    view = SummaryView(real_data)
    view.resize(420, 600)
    view.show_plan(plan, build(real_data, plan, project.options))
    view.show()
    for _ in range(20):
        QApplication.processEvents()
    texts = [label.text() for label in view.findChildren(QLabel)]
    assert "Somersloops" not in texts and "Pipeline Junctions" not in texts
    assert "Mergers" in texts
    assert "89.2857%" in texts                      # os clocks mantêm as 4 casas
    assert view.findChild(QScrollArea).horizontalScrollBar().maximum() == 0
