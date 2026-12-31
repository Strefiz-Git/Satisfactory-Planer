"""Separador Options: botões «i» e validação dos multiplicadores."""
import pytest
from PySide6.QtWidgets import QApplication, QToolButton

from app.planner import plan
from test_fluids import Options, Project, Target

app = QApplication.instance() or QApplication([])


def test_cada_campo_tem_explicacao(real_data):
    from app.locales import help as texts
    from app.ui.options_tab import OptionsTab

    tab = OptionsTab(real_data)
    names = {b.objectName()[5:] for b in tab.findChildren(QToolButton)
             if b.objectName().startswith("info_")}
    fields = set(tab.widgets) - {"max_width", "max_depth"} | {"floor_size"}   # uma linha, um «i»
    assert names == fields | {"alternates", "import"}
    assert names <= set(texts.T["pt"])


@pytest.mark.parametrize("field", ["cost_multiplier", "energy_multiplier"])
@pytest.mark.parametrize("value", ["abc", "0", "-1", "1/0"])
def test_multiplicador_invalido(real_data, field, value):
    options = Options(tier=9, mam=True, **{field: value})
    with pytest.raises(ValueError, match="Multiplicador"):
        plan(real_data, Project(targets=[Target("Desc_IronRod_C", "10")], options=options))


def test_aviso_de_nao_desbloqueado(real_data):
    from app.ui.options_tab import OptionsTab

    tab = OptionsTab(real_data)
    shown = lambda name: not tab.notes[name].isHidden()
    assert not shown("belt") and not shown("pipe")
    tab.widgets["tier"].setValue(4)
    assert shown("belt") and shown("pipe")
    assert tab.options().belt == 6          # continua a poder escolher-se
    tab.widgets["belt"].setCurrentIndex(tab.widgets["belt"].findData(3))
    assert not shown("belt")
