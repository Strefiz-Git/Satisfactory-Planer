"""Painel «i»: conteúdo, teclado, rato, foco e posição."""
import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPoint, QRect, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QDialog, QTabWidget  # noqa: E402

from app import i18n, paths, rules  # noqa: E402
from app.core import simplex  # noqa: E402
from app.core.production import solve  # noqa: E402
from app.locales import help as texts  # noqa: E402
from app.settings import Node, Options  # noqa: E402
from app.ui import option_help  # noqa: E402
from app.ui.option_help import HelpPanel, InfoButton  # noqa: E402

app = QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def clean(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "base_dir", lambda: tmp_path)
    yield
    if option_help._open:
        option_help._open.dismiss()
    i18n.set_language("pt")


def _window(data, width=1280, height=680):
    from app.ui.main_window import MainWindow

    window = MainWindow(data)
    window.resize(width, height)
    window.show()
    window.activateWindow()
    app.processEvents()
    return window


@pytest.fixture
def window(real_data):
    found = _window(real_data)
    yield found
    found.mark_saved()
    found.close()


def _buttons(window):
    return {b.name: b for b in window.findChildren(InfoButton)}


def _reveal(window, button):
    """Mostra o separador (ou o modo) onde o «i» está."""
    energy = window.energy.isAncestorOf(button)
    window.mode.setCurrentIndex(window.mode.findData("energy" if energy else "products"))
    for tabs in window.findChildren(QTabWidget):
        for index in range(tabs.count()):
            if tabs.widget(index).isAncestorOf(button):
                tabs.setCurrentIndex(index)
    if button.name == "energy_purity":
        window.energy.generator.setCurrentIndex(window.energy.generator.count() - 1)
    elif button.name in ("energy_fuel", "energy_clock"):
        window.energy.generator.setCurrentIndex(0)
    app.processEvents()
    parent = button.parentWidget()
    while parent is not None:                       # deslocar até o «i» estar à vista
        if hasattr(parent, "ensureWidgetVisible"):
            parent.ensureWidgetVisible(button)
        parent = parent.parentWidget()
    app.processEvents()


def _open(window, name, key=Qt.Key_Space):
    button = _buttons(window)[name]
    _reveal(window, button)
    button.setFocus()
    QTest.keyClick(button, key)
    app.processEvents()
    return button


def test_todos_os_campos_tem_i_e_conteudo_completo(window):
    assert set(_buttons(window)) == set(texts.T["pt"])
    for language in texts.T.values():
        assert set(language) == set(texts.T["pt"])
        assert all(len(row) == 4 and all(row) for row in language.values())


@pytest.mark.parametrize("key", [Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter])
def test_abre_por_teclado_sem_ser_modal_e_esc_devolve_o_foco(window, key):
    button = _open(window, "layout", key)
    panel = option_help._open
    assert panel.isVisible() and not panel.isWindow()
    assert QApplication.activeModalWidget() is None
    assert panel.area.hasFocus() and "Balancer exato" in panel.area.accessibleDescription()
    QTest.keyClick(panel.area, Qt.Key_Escape)
    assert option_help._open is None and button.hasFocus()


def test_abre_com_clique(window):
    button = _buttons(window)["output_rate"]
    _reveal(window, button)
    QTest.mouseClick(button, Qt.LeftButton)
    assert option_help._open.button is button


def test_clique_dentro_nao_fecha_e_clique_fora_fecha(window):
    button = _open(window, "tier")
    panel = option_help._open
    QTest.mouseClick(panel.body, Qt.LeftButton, pos=QPoint(5, 5))
    assert option_help._open is panel
    QTest.mouseClick(window.summary, Qt.LeftButton)
    app.processEvents()
    assert option_help._open is None and button.hasFocus()


def test_clique_num_campo_fecha_e_deixa_o_foco_no_campo(window):
    _open(window, "tier")
    QTest.mouseClick(window.name, Qt.LeftButton)
    app.processEvents()
    assert option_help._open is None and window.name.hasFocus()


def test_segundo_clique_fecha_e_so_ha_um_painel(window):
    button = _open(window, "tier")
    button.click()
    assert option_help._open is None and button.hasFocus()
    button.click()
    _buttons(window)["shards"].click()
    app.processEvents()
    assert option_help._open.button.name == "shards"
    assert len([p for p in window.findChildren(HelpPanel) if p.isVisible()]) == 1


def test_tab_vai_ao_fechar_e_depois_sai(window):
    button = _open(window, "tier")
    panel = option_help._open
    QTest.keyClick(panel.area, Qt.Key_Tab)
    assert panel.close_button.hasFocus()
    QTest.keyClick(panel.close_button, Qt.Key_Backtab)
    assert panel.area.hasFocus()
    QTest.keyClick(panel.area, Qt.Key_Tab)
    QTest.keyClick(panel.close_button, Qt.Key_Tab)
    assert option_help._open is None and button.hasFocus()


def test_shift_tab_no_texto_sai(window):
    button = _open(window, "tier")
    QTest.keyClick(option_help._open.area, Qt.Key_Backtab)
    assert option_help._open is None and button.hasFocus()


def test_enter_no_fechar_fecha(window):
    button = _open(window, "tier")
    panel = option_help._open
    QTest.keyClick(panel.area, Qt.Key_Tab)
    QTest.keyClick(panel.close_button, Qt.Key_Return)
    assert option_help._open is None and button.hasFocus()


def test_mudar_o_tamanho_da_janela_ou_de_separador_fecha(window):
    button = _open(window, "tier")
    window.resize(1400, 900)
    app.processEvents()
    assert option_help._open is None and button.hasFocus()
    _open(window, "tier")
    window.mode.setCurrentIndex(window.mode.findData("energy"))
    app.processEvents()
    assert option_help._open is None


def test_do_i_passa_se_para_o_campo(window):
    """A ordem do Tab é «i» e depois o seu campo."""
    for name, field in (("tier", window.options.widgets["tier"]),
                        ("energy_count", window.energy.count),
                        ("output_inverse", window.outputs.inverse)):
        button = _buttons(window)[name]
        _reveal(window, button)
        button.setFocus()
        QTest.keyClick(button, Qt.Key_Tab)
        assert field.hasFocus(), name


@pytest.mark.parametrize("language", ["pt", "en-US", "es"])
@pytest.mark.parametrize("size", [(1280, 680), (1400, 900)])
def test_cabe_na_janela_sem_tapar_o_i(real_data, language, size):
    i18n.set_language(language)
    window = _window(real_data, *size)
    for name, button in _buttons(window).items():
        _reveal(window, button)
        button.toggle_help()
        panel = option_help._open
        anchor = QRect(button.mapTo(window, QPoint(0, 0)), button.size())
        assert window.rect().contains(panel.geometry()), name
        assert not panel.geometry().intersects(anchor), name
        panel.dismiss()
    window.mark_saved()
    window.close()


def test_no_dialogo_esc_fecha_primeiro_o_painel_e_enter_nao_guarda(data):
    from app.ui.defaults_dialog import DefaultsDialog

    dialog = DefaultsDialog(data, Options())
    dialog.show()
    dialog.activateWindow()
    app.processEvents()
    button = dialog.findChild(InfoButton, "info_tier")
    button.setFocus()
    QTest.keyClick(button, Qt.Key_Return)
    panel = option_help._open
    assert panel.parentWidget() is dialog and dialog.rect().contains(panel.geometry())
    QTest.keyClick(panel.area, Qt.Key_Return)
    assert option_help._open is panel and dialog.isVisible()
    QTest.keyClick(panel.area, Qt.Key_Escape)
    assert option_help._open is None and dialog.isVisible() and button.hasFocus()
    QTest.keyClick(button, Qt.Key_Escape)
    assert not dialog.isVisible() and dialog.result() == QDialog.Rejected


def test_fechar_o_dialogo_com_o_painel_aberto(data):
    from app.ui.defaults_dialog import DefaultsDialog

    dialog = DefaultsDialog(data, Options())
    dialog.show()
    dialog.findChild(InfoButton, "info_tier").click()
    dialog.reject()
    assert option_help._open is None


def test_comparacoes_usam_os_valores_do_codigo(real_data):
    assert option_help.belts()[0] == ("Mk1", "60/min · tier 0")
    assert len(option_help.belts()) == len(rules.BELT_CAPACITY)
    assert option_help.miners(real_data)[0][1].startswith("60/min")
    assert "45 m³/min de água" in option_help.fuels(real_data, "Build_GeneratorCoal_C")[0][1]


def test_modo_inverso_so_a_agua_e_livre(real_data):
    """A ajuda de «Recurso» diz isto: confirma no cálculo."""
    nodes = [Node("Desc_Coal_C")]
    with pytest.raises(simplex.Infeasible):
        solve(real_data, {"Desc_IronIngot_C": 1}, Options(), nodes, inverse=True)
    assert solve(real_data, {"Desc_IronIngot_C": 1}, Options(), nodes).raw
