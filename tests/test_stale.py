"""Aviso de resultados desatualizados."""
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

import pytest

from app.settings import Target
from app.ui.main_window import MainWindow


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def _calculate(window):
    window.calculate()
    for _ in range(300):
        QTest.qWait(50)
        if not window.computing and window.plan is not None:
            return
    raise AssertionError("o cálculo não acabou")


def test_aviso_quando_o_pedido_muda(app, real_data):
    window = MainWindow(real_data)
    window.mode.setCurrentIndex(window.mode.findData("products"))
    window.outputs.set_targets([Target("Desc_IronPlate_C", "10")], False)
    window.check_stale()
    assert window.stale.isHidden()                  # ainda não há resultados
    _calculate(window)
    window.check_stale()
    assert window.stale.isHidden()
    window.outputs.rates[0].setText("60")
    window.check_stale()
    assert not window.stale.isHidden()
    window.outputs.rates[0].setText("10")           # voltou ao que foi calculado
    window.check_stale()
    assert window.stale.isHidden()
    window.options.widgets["no_overclock"].toggle()
    window.check_stale()
    assert not window.stale.isHidden()
    _calculate(window)
    window.check_stale()
    assert window.stale.isHidden()
    window.name.setText("outro nome")               # o nome não entra no cálculo
    window.check_stale()
    assert window.stale.isHidden()
    window.confirm_discard = lambda: True
    window.close()
