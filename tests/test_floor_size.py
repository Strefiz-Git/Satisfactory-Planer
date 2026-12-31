"""Comprimento «Automática», compatibilidade e o separador Options em grupos."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from app import defaults, paths, planner, projects
from app.layout.fit import fit_square, square_widths
from app.layout.plant import build_plant
from app.settings import Options, Project, Target

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def config_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "base_dir", lambda: tmp_path)
    return tmp_path


@pytest.fixture(scope="module")
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    return widgets.QApplication.instance() or widgets.QApplication([])


def _plan(data, item="Desc_ModularFrame_C", rate="10"):
    return planner.plan(data, Project(targets=[Target(item, rate)]))


def _ratio(plant):
    wide, deep = plant.floors[0][0], max(d for _, d in plant.floors)
    return max(wide, deep) / min(wide, deep)


def _no_overlaps(plant):
    pieces = list(plant.pieces.values())
    return not any(a.floor == b.floor and a.x < b.x + b.w - 1e-6 and b.x < a.x + a.w - 1e-6
                   and a.y < b.y + b.h - 1e-6 and b.y < a.y + a.h - 1e-6
                   for i, a in enumerate(pieces) for b in pieces[i + 1:])


@pytest.mark.parametrize("item", ["Desc_ModularFrame_C", "Desc_Computer_C"])
def test_automatico_da_andares_aproximadamente_quadrados(real_data, item):
    plan = _plan(real_data, item)
    plant = build_plant(real_data, plan, max_depth=0)
    assert _ratio(plant) <= 1.5
    assert not plant.warnings and _no_overlaps(plant)
    assert len(plant.pieces) == len(plan.network.nodes)
    assert plant == build_plant(real_data, plan, max_depth=0)


def test_automatico_nao_parte_uma_fabrica_pequena(real_data):
    plan = _plan(real_data, "Desc_IronPlate_C", "40")
    plant = build_plant(real_data, plan, max_depth=0)
    assert len(plant.floors) == 1 and _ratio(plant) <= 1.5 and not plant.warnings


class _Fake:
    def __init__(self, width, depths):
        self.width, self.depths = width * 8, [d * 8 for d in depths]


@pytest.mark.parametrize("options, winner", [
    ([(4, [4, 4, 4]), (10, [8])], 1),            # ambos até 1,5: menos andares
    ([(30, [8]), (10, [10, 10])], 1),            # acima de 1,5 perde, mesmo com menos andares
    ([(12, [10]), (10, [10])], 1),               # mesmos andares: menor área
    ([(12, [10]), (10, [12])], 1),               # mesma área e proporção: menor largura
    ([(30, [8, 8]), (40, [8])], 1),              # nenhum até 1,5: menos andares
])
def test_ordem_dos_candidatos(options, winner):
    found = fit_square(lambda width, limit, count=0: _Fake(*options[width]),
                       list(range(len(options))), 0, 0)[0]
    assert (found.width / 8, [d / 8 for d in found.depths]) == options[winner]


def test_modo_energia_usa_as_predefinicoes(app, real_data, config_folder):
    from app import checklist, energy_plan
    from app.ui.energy_panel import EnergyPanel

    defaults.save(Options(max_depth=0))
    panel = EnergyPanel(real_data)
    panel.count.setValue(8)
    panel.calculate()
    for worker in panel.workers:
        worker.wait()
    app.processEvents()
    assert panel.options.max_depth == 0 and panel.checklist is not None
    expected = build_plant(real_data, panel.plan, max_depth=0)
    assert panel.checklist.plant == expected and len(expected.pieces) == len(panel.plan.network.nodes)
    panel.shutdown()

    # com o comprimento de origem, o esquema de Energia é o mesmo de antes
    request = energy_plan.Request(panel.generator.currentData(), panel.fuel.currentData(), 8)
    plan = energy_plan.plan(real_data, request, Options())
    assert checklist.build(real_data, plan, Options()).plant == build_plant(real_data, plan)


def test_automatico_respeita_largura_e_andares(real_data):
    plant = build_plant(real_data, _plan(real_data), max_depth=0, max_floors=2, max_width=30)
    assert len(plant.floors) <= 2 and plant.floors[0][0] <= 30 and not plant.warnings


def test_automatico_impossivel_avisa(real_data):
    plant = build_plant(real_data, _plan(real_data), max_depth=0, max_floors=1, max_width=4)
    assert "4 foundations de largura" in plant.warnings[0]


def test_automatico_e_igual_noutro_processo():
    code = ("from pathlib import Path\n"
            "from app import planner\n"
            "from app.data_loader import GameData\n"
            "from app.layout.plant import build_plant\n"
            "from app.settings import Project, Target\n"
            "data = GameData(Path('data'), Path('images'))\n"
            "plan = planner.plan(data, Project(targets=[Target('Desc_ModularFrame_C', '10')]))\n"
            "print(repr(build_plant(data, plan, max_depth=0)))\n")
    if not (ROOT / "data" / "recipes" / "index.json").exists():
        pytest.skip("data/ não está disponível")
    found = {subprocess.run([sys.executable, "-B", "-c", code], cwd=ROOT, check=True,
                            capture_output=True, env={**os.environ, "PYTHONHASHSEED": seed}).stdout
             for seed in ("1", "2")}
    assert len(found) == 1


def test_larguras_sao_fixas_e_sem_repeticoes():
    assert square_widths(80, 16, 0, (1, 1, 0.5, 2)) == [80, 40, 160]
    assert square_widths(80, 16, 48, (1, 2)) == [48]


def test_valores_invalidos_nunca_passam_a_automatico(config_folder):
    for value, expected in ((0, 0), (1, 4), (3, 4), (-5, 4), (4, 4), (30, 30)):
        found = Project.from_dict({"schema_version": 1, "options": {"max_depth": value}})
        assert found.options.max_depth == expected


def test_projeto_antigo_nao_herda_automatico(config_folder):
    path = config_folder / "antigo.json"
    path.write_text(json.dumps({"schema_version": 1, "options": {"tier": 2}}))
    defaults.save(Options(max_depth=0))
    assert projects.load(path).options.max_depth == 12
    projects.save(Project(options=Options(max_depth=0)), path)      # escolhido: mantém-se
    assert projects.load(path).options.max_depth == 0


def test_campo_de_comprimento(app, data):
    from app.ui.options_tab import OptionsTab

    tab = OptionsTab(data)
    spin = tab.widgets["max_depth"]
    assert tab.options().max_depth == 12
    spin.setValue(4)
    spin.stepBy(-1)
    assert spin.value() == 0 and spin.text() == "Automática"
    spin.stepBy(1)
    assert spin.value() == 4
    for typed, expected in (("2", 4), ("12", 12), ("0", 0)):
        spin.lineEdit().setText(typed)
        spin.interpretText()
        assert spin.value() == expected, typed
    tab.set_options(Options(max_depth=-1))
    assert spin.value() == 4


def test_roda_sem_foco_nao_altera(app, data):
    from PySide6.QtCore import QPoint, QPointF, Qt
    from PySide6.QtGui import QWheelEvent

    from app.ui.options_tab import OptionsTab

    tab = OptionsTab(data)
    for name in ("max_depth", "tier", "belt"):
        widget = tab.widgets[name]
        before = tab.options()
        app.sendEvent(widget, QWheelEvent(QPointF(5, 5), QPointF(5, 5), QPoint(), QPoint(0, -120),
                                          Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False))
        assert tab.options() == before, name


def test_grupos_e_dialogo_que_cabe_em_680(app, data):
    from PySide6.QtWidgets import QGroupBox

    from app.ui.defaults_dialog import DefaultsDialog, dialog_size

    dialog = DefaultsDialog(data, Options())
    titles = [box.title() for box in dialog.findChildren(QGroupBox)]
    assert titles == ["Progresso", "Produção", "Planta", "Jogo", "Receitas alternativas"]
    assert dialog_size(1280, 640) == (480, 592)
    assert dialog.minimumSizeHint().height() <= 592
