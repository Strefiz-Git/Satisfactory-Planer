"""Nodes insuficientes e dados recarregados sem reiniciar."""
import copy
import os

import pytest

from app import data_reload, planner
from app.settings import Node, Options, Project, Target


def _project(rate="100", inverse=False, resource="Desc_OreIron_C"):
    return Project(targets=[Target("Desc_IronPlate_C", rate)], inverse=inverse,
                   nodes=[Node(resource, "normal", 1, "100")])


def test_diz_o_recurso_e_quanto_falta(data):
    with pytest.raises(ValueError) as error:
        planner.plan(data, _project("100"))           # 150 de minério; o node dá 60
    text = str(error.value)
    assert "Iron Ore: precisas de 150/min, os nodes dão 60/min, faltam 90/min." in text


def test_com_nodes_suficientes_nao_ha_erro(data):
    assert planner.plan(data, _project("40")).production.raw["Desc_OreIron_C"] == 60


def test_modo_inverso_diz_que_node_falta(data):
    with pytest.raises(ValueError, match="falta um node de: Iron Ore"):
        planner.plan(data, _project(inverse=True, resource="Desc_OreCopper_C"))


def test_retira_so_o_que_deixou_de_existir(data):
    project = _project()
    project.targets.append(Target("Desc_Sumiu_C", "5"))
    project.nodes.append(Node("Desc_OreSumiu_C"))
    project.options = Options(alternates=["Recipe_Sumiu_C"])
    removed = data_reload.prune(data, project)
    assert [t.item for t in project.targets] == ["Desc_IronPlate_C"]
    assert [n.resource for n in project.nodes] == ["Desc_OreIron_C"]
    assert not project.options.alternates and len(removed) == 3
    assert data_reload.prune(data, project) == []


@pytest.fixture
def window(data):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow

    widgets.QApplication.instance() or widgets.QApplication([])
    found = MainWindow(data)
    found.warnings = []
    found.warn = found.warnings.append
    found._ask_unsaved = lambda: "discard"
    yield found
    found.close()


def _calculate(window):
    from PySide6.QtWidgets import QApplication

    window.calculate()
    while window.computing:
        QApplication.processEvents()
    assert window.plan


def test_janela_troca_os_dados_e_mantem_o_projeto(window, data):
    window.load_into_ui(_project("40"))
    _calculate(window)
    new = copy.copy(data)
    assert window.reload_data(new) == [] and not window.dirty()
    assert window.outputs.data is new and window.graph.data is new
    assert window.plan is None and not window.floors.count()
    assert [t.item for t in window.outputs.targets] == ["Desc_IronPlate_C"]
    _calculate(window)


def test_janela_com_receitas_que_deixaram_de_existir(window, data):
    window.load_into_ui(_project("40"))
    new = copy.copy(data)
    new.recipes = {}
    assert window.reload_data(new) == ["Produto: Desc_IronPlate_C"]
    assert window.dirty() and not window.outputs.targets


def test_exportar_texto_para_caminho_impossivel(window, tmp_path):
    window.load_into_ui(_project("40"))
    _calculate(window)
    window._ask_save = lambda *_: str(tmp_path / "nao" / "existe.txt")
    window.export_text()
    assert "Não foi possível exportar o texto" in window.warnings[-1]


@pytest.mark.parametrize("readable", [True, False])
def test_importar_atualiza_sem_reiniciar(window, data, monkeypatch, readable):
    from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox

    from app import importer
    from app.ui import data_actions

    new = copy.copy(data)

    def load():
        if not readable:
            raise ValueError("ficheiro a meio")
        return new

    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *_: ("en-US.json", ""))
    monkeypatch.setattr(QMessageBox, "information", lambda *_: None)
    monkeypatch.setattr(importer, "import_docs", lambda path: "")    # não toca em data/
    monkeypatch.setattr(data_actions, "GameData", load)
    window.load_into_ui(_project("40"))
    window.import_data()
    assert not window.centralWidget().isEnabled()                    # nada calcula a meio
    window.workers[-1].wait()
    while not window.centralWidget().isEnabled() or window.computing:
        QApplication.processEvents()
    assert window.data is (new if readable else data)
    assert bool(window.warnings) is not readable
