"""Acessibilidade: atalhos, teclado, nomes, contraste e tamanho do texto."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QToolButton  # noqa: E402

from app import paths  # noqa: E402
from app.settings import Node, Target  # noqa: E402
from app.ui import theme  # noqa: E402
from app.ui.main_window import MainWindow  # noqa: E402

app = QApplication.instance() or QApplication([])


@pytest.fixture
def window(data, tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "base_dir", lambda: tmp_path)
    found = MainWindow(data)
    found.resize(1280, 680)
    found.show()
    found.activateWindow()
    app.processEvents()
    yield found
    theme.set_scale(1.0)
    theme.apply(theme.DEFAULT)
    app.setStyleSheet("")
    found.mark_saved()
    found.close()


def test_atalhos_e_modo_energia(window, monkeypatch):
    done = []
    for name in ("new_project", "open_project", "save_project"):
        action = window.project_actions[("new_project", "open_project", "save_project").index(name)]
        action.triggered.disconnect()
        action.triggered.connect(lambda *_, n=name: done.append(n))
    window.button.clicked.disconnect()
    window.button.clicked.connect(lambda: done.append("produtos"))
    window.energy.button.clicked.disconnect()
    window.energy.button.clicked.connect(lambda: done.append("energia"))
    keys = (Qt.Key_N, Qt.Key_O, Qt.Key_S, Qt.Key_Return)
    for key in keys:
        QTest.keyClick(window.name, key, Qt.ControlModifier)
    assert done == ["new_project", "open_project", "save_project", "produtos"]
    done.clear()
    window.mode.setCurrentIndex(1)
    app.processEvents()
    for key in keys:
        QTest.keyClick(window.mode, key, Qt.ControlModifier)
    assert done == ["energia"]


def test_barra_alcanca_se_por_teclado_e_tudo_tem_nome(window):
    bar = window.top_bar
    buttons = [bar.widgetForAction(a) for a in bar.actions()]
    buttons = [b for b in buttons if isinstance(b, QToolButton)]
    assert len(buttons) == 6                   # Novo, Abrir, Guardar, Exportar, Atalhos, Definições
    assert all(b.focusPolicy() & Qt.TabFocus and b.accessibleName() for b in buttons)
    for widget in (window.name, window.theme_box, window.mode, window.scale_box,
                   window.options.widgets["belt"], window.graph, window.plant):
        assert widget.accessibleName()


def test_remover_e_mudar_recurso_nao_perdem_o_foco(window):
    window.inputs.set_nodes([Node("Desc_OreIron_C"), Node("Desc_OreIron_C")])
    tabs = window.inputs.parentWidget().parentWidget()
    tabs.setCurrentWidget(window.inputs)
    app.processEvents()
    box = window.inputs.slots[(0, "resource")]
    box.setFocus()
    box.setCurrentIndex((box.currentIndex() + 1) % box.count())
    assert window.focusWidget() is window.inputs.slots[(0, "resource")]
    window.inputs.slots[(1, "remove")].setFocus()
    QTest.keyClick(window.inputs.slots[(1, "remove")], Qt.Key_Return)
    assert window.focusWidget() is window.inputs.slots[(0, "remove")]
    window.outputs.set_targets([Target("Desc_IronPlate_C")], False)
    assert "Iron Plate" in window.outputs.removers[0].accessibleName()


@pytest.mark.parametrize("scale", theme.SCALES)
def test_texto_maior_cabe_a_1280(window, scale):
    window.change_text_size(scale)
    app.processEvents()
    assert window.minimumSizeHint().width() <= 1280 and window.minimumSizeHint().height() <= 680
    assert (window.width(), window.height()) == (1280, 680)
    extension = window.top_bar.findChild(QToolButton, "qt_toolbar_ext_button")
    assert extension is None or not extension.isVisible()
    info = window.options.findChild(QToolButton, "info_tier")
    assert info.width() == theme.px(24) >= 24


@pytest.mark.parametrize("name", list(theme.NAMES))
def test_contrastes_minimos(name):
    theme.apply(name)
    for background in (theme.BG, theme.PANEL, theme.CARD):
        for colour in (theme.TEXT, theme.MUTED, theme.PARTIAL, theme.ERROR):
            assert theme.contrast(colour, background) >= 4.5
        for colour in (theme.FOCUS, theme.EDGE):
            assert theme.contrast(colour, background) >= 3
    theme.apply(theme.DEFAULT)


def test_definicoes_fica_a_esquerda_do_nome(window):
    """Com espaço à direita, os submenus abrem para esse lado."""
    assert window.settings_button.geometry().right() < window.name.geometry().left()
    assert window.settings_button.geometry().left() < window.width() // 2


def test_definicoes_mudam_tema_e_texto(window):
    window._fill_settings()
    assert window.theme_menu.title().endswith(": " + window.theme_box.currentText())
    window.scale_menu.actions()[1].trigger()
    assert theme.text_scale == theme.SCALES[1]
    window.theme_menu.actions()[2].trigger()
    assert theme.current == window.theme_box.itemData(2)


def test_definicoes_ficam_a_esquerda_do_nome(window):
    """Junto à margem direita, os submenus abriam para a esquerda."""
    bar = window.top_bar
    widgets = [bar.widgetForAction(a) for a in bar.actions()]
    assert widgets.index(window.settings_button) < widgets.index(window.name)
