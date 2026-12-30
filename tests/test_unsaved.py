"""Alterações por guardar e confirmação antes de substituir (Qt offscreen)."""
import os

import pytest

from app import paths
from app.settings import Project, Target


@pytest.fixture
def window(data, tmp_path, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow

    widgets.QApplication.instance() or widgets.QApplication([])
    real = paths.resolve
    monkeypatch.setattr(paths, "resolve",
                        lambda key: tmp_path if key == "projects_dir" else real(key))
    found = MainWindow(data)
    found.asked, found.answer, found.replace = [], "cancel", False
    found._ask_unsaved = lambda: (found.asked.append("unsaved"), found.answer)[1]
    found._ask_overwrite = lambda path: (found.asked.append(path.name), found.replace)[1]
    yield found
    found.answer = "discard"
    found.close()


def test_sem_alteracoes_nao_pergunta(window):
    window.new_project()
    window.load_into_ui(Project(targets=[Target("Desc_IronPlate_C", "10")]))
    assert not window.dirty() and window.confirm_discard() and not window.asked


def test_desfazer_a_mao_volta_a_ficar_limpo(window):
    window.name.setText("Outro")
    assert window.dirty()
    window.name.setText("Sem nome")
    assert not window.dirty()


def test_cancelar_mantem_o_projeto_e_a_janela(window):
    window.name.setText("Fábrica")
    window.new_project()
    assert window.name.text() == "Fábrica" and not window.close()
    assert window.asked == ["unsaved", "unsaved"]
    window.answer = "discard"
    window.new_project()
    assert window.name.text() == "Sem nome" and not window.dirty()


def test_guardar_e_substituir(window, tmp_path):
    other = tmp_path / "Fábrica.json"
    other.write_text("outro", encoding="utf-8")
    window.name.setText("Fábrica")
    window.answer = "save"
    window.new_project()                       # recusar a substituição cancela tudo
    assert other.read_text(encoding="utf-8") == "outro" and window.name.text() == "Fábrica"
    window.replace = True
    assert window.save_project() and not window.dirty()
    window.asked.clear()
    window.current_project().checked.append("abc")
    assert window.dirty() and window.save_project()
    assert not window.asked                    # é o ficheiro do próprio projeto
