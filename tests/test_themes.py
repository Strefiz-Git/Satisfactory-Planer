"""Temas: o de origem não muda, todos se leem e a escolha persiste."""
import os
from pathlib import Path

import pytest

from app import appearance, paths
from app.ui import theme


@pytest.fixture(autouse=True)
def back_to_default():
    yield
    theme.apply(theme.DEFAULT)


def _luminance(colour):
    parts = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
    return sum(k * v for k, v in zip((0.2126, 0.7152, 0.0722), linear))


def _contrast(a, b):
    low, high = sorted((_luminance(a), _luminance(b)))
    return (high + 0.05) / (low + 0.05)


def test_o_tema_de_origem_e_o_de_sempre():
    assert theme.apply(None) == "escuro"
    assert (theme.BG, theme.PANEL, theme.CARD, theme.ACCENT) == (
        "#262626", "#303030", "#3a3a3a", "#e7944a")


@pytest.mark.parametrize("name", theme.NAMES)
def test_cada_tema_se_le(name):
    theme.apply(name)
    for background in (theme.BG, theme.PANEL, theme.CARD):
        assert _contrast(theme.TEXT, background) > 7
        assert _contrast(theme.MUTED, background) > 3.5
    assert _contrast(theme.ACCENT_TEXT, theme.ACCENT) > 4.5
    colours = theme.item_colours(map(str, range(48))).values()
    assert min(_contrast(c, theme.BG) for c in colours) > 2
    for part in theme.style().split("url(\"")[1:]:
        assert Path(part.split("\"")[0]).is_file()


def test_a_escolha_fica_guardada(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "base_dir", lambda: tmp_path)
    assert appearance.load() is None
    appearance.save("roxo")
    assert appearance.load() == "roxo" and paths.load_config()["data_dir"] == "data"


def test_trocar_na_janela_redesenha_sem_sujar_o_projeto(data, monkeypatch):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.settings import Project, Target
    from app.ui.main_window import MainWindow

    app = widgets.QApplication.instance() or widgets.QApplication([])
    saved = []
    monkeypatch.setattr(appearance, "save", saved.append)
    window = MainWindow(data)
    window.load_into_ui(Project(targets=[Target("Desc_IronPlate_C", "40")]))
    window.calculate()
    while window.computing:
        app.processEvents()
    before = len(window.graph.scene().items())
    window.change_theme("claro")
    assert saved == ["claro"] and theme.LIGHT and "#f6f6f4" in app.styleSheet()
    assert len(window.graph.scene().items()) == before and not window.dirty()
    window.change_theme(theme.DEFAULT)
    app.setStyleSheet("")
    window.close()
