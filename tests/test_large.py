"""Redes grandes: o cálculo termina depressa e a janela nunca fica presa."""
import os
import threading
from fractions import Fraction
from random import Random
from time import monotonic

import pytest

from app.layout import arrows
from app.layout.graph_routing import finish
from app.layout.graph_layout import Card, Link
from app.layout.lanes import assign_lanes
from app.layout.routing import route
from app.layout.spatial import Intervals, Ranges, nearest_free
from app.network.model import Network
from app.settings import Project, Target

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# limites folgados: o algoritmo antigo demorava vários minutos nestes tamanhos


def test_nearest_free_igual_a_procura_passo_a_passo():
    random = Random(1)
    for _ in range(300):
        blocked, taken = [], Ranges(8)
        for _ in range(random.randrange(1, 25)):
            low = random.randrange(-40, 40) * 0.5
            high, row = low + random.randrange(1, 9) * 0.5, random.randrange(8)
            blocked.append((row, low, high))
            taken.add(row, low, high)
        first, last = sorted((random.randrange(8), random.randrange(8)))
        ideal = random.randrange(-40, 40) * 0.5
        rows = [(a, b) for r, a, b in blocked if first <= r <= last]
        offset = 0.0
        while True:
            free = [x for x in (ideal - offset, ideal + offset)
                    if not any(a < x < b for a, b in rows)]
            if free:
                break
            offset += 0.5
        assert nearest_free(ideal, taken.sets(first, last), 0.5) == free[0]


def test_intervalos_tocam_sem_se_juntar():
    found = Intervals()
    found.add(0, 1)
    found.add(1, 2)
    assert found.hit(1) is None and found.hit(0.5) == (0, 1)


def test_faixas_de_um_corredor_enorme():
    random = Random(2)
    segments = [(random.uniform(0, 500), random.uniform(0, 500), (k, "a")) for k in range(6000)]
    start = monotonic()
    lanes = assign_lanes(segments)
    assert monotonic() - start < 30 and len(lanes) == 6000


def test_planta_de_rede_grande():
    """4000 ligações que atravessam muitas filas (o caso do routing._column)."""
    net, size = Network(), 4000
    for _ in range(2 * size):
        net.add("splitter", "s")
    floors = [[[(row * 50 + i, i * 6.0, 4, 4) for i in range(50)] for row in range(2 * size // 50)]]
    for k in range(size):
        net.link(k, 2 * size - 1 - k, "x", Fraction(1))
    start = monotonic()
    result = route(net, floors, 300)
    assert monotonic() - start < 40 and len(result.paths) == size


def test_grafo_de_rede_grande():
    """Etiquetas e setas em 1200 ligações que saem quase todas do mesmo sítio."""
    size = 1200
    cards = {i: Card(i, "splitter", i % 2, float(i // 2 % 100), 46, 46,
                     u=200.0 * (i % 2), v=80 + 130.0 * (i // 2 % 100)) for i in range(200)}
    links = [Link(2 * (k % 100), 2 * (k * 7 % 100) + 1, "x", Fraction(1), "Item\n1/min")
             for k in range(size)]
    start = monotonic()
    finish(cards, links, {0: 100.0, 1: 300.0}, 130, 80)
    arrows.place([link.points for link in links], [link.label for link in links])
    assert monotonic() - start < 60 and all(link.label for link in links)


def pump(application, done, limit=60):
    """Processa eventos até `done()`, e devolve a maior paragem."""
    start = last = monotonic()
    worst = 0
    while not done():
        application.processEvents()
        now = monotonic()
        worst, last = max(worst, now - last), now
        assert now - start < limit
    return worst


def test_janela_responde_e_pode_cancelar(real_data):
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow

    application = widgets.QApplication.instance() or widgets.QApplication([])
    window = MainWindow(real_data)
    threads = []
    show = window._show
    window._show = lambda result: (threads.append(threading.current_thread()), show(result))
    window.load_into_ui(Project(targets=[Target("Desc_ModularFrameHeavy_C", "10")]))
    window.calculate()
    assert not window.button.isEnabled() and not window.cancel_button.isHidden()
    done = lambda: window.plan and not (window.graph.building or window.plant.building)
    assert pump(application, done) < 2
    assert threads == [threading.main_thread()]
    assert window.button.isEnabled() and window.cancel_button.isHidden()
    items = len(window.graph.scene().items())
    assert items > 10000

    window._direction(1)                     # redesenho: disposição em segundo plano
    assert window.computing
    window.cancel()
    pump(application, lambda: not any(w.isRunning() for w in window.workers))
    application.processEvents()
    assert window.button.isEnabled() and not window.graph.building
    assert len(window.graph.scene().items()) == items     # o pedido cancelado não desenha
    window.redraw_graph()
    pump(application, lambda: not (window.computing or window.graph.building))
    assert len(window.graph.scene().items()) > 10000
    window.close()


def test_fases_e_cancelamento_param_o_trabalho(real_data):
    from app import checklist, planner, progress

    project = Project(targets=[Target("Desc_ModularFrame_C", "10")])
    seen = []
    with progress.listener(lambda phase, percent: seen.append((phase, percent))):
        plan = planner.plan(real_data, project)
        checklist.build(real_data, plan, project.options)
    phases = list(dict.fromkeys(phase for phase, _ in seen))
    assert phases == [progress.SOLVE, progress.NETWORK, progress.SIMULATE,
                      progress.PLANT, progress.COMPARE,
                      progress.CHECKLIST]
    assert all(0 <= percent <= 100 for _, percent in seen if percent is not None)

    def stop(phase, percent):
        if phase == progress.PLANT:
            raise progress.Cancelled

    with progress.listener(stop), pytest.raises(progress.Cancelled):
        checklist.build(real_data, plan, project.options)
    progress.report(progress.PLANT)              # sem ouvinte não faz nada


def test_barra_de_estado_por_fase(real_data):
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app import progress
    from app.ui.main_window import MainWindow

    application = widgets.QApplication.instance() or widgets.QApplication([])
    window = MainWindow(real_data)
    shown = []
    phase = window._phase
    window._phase = lambda *found: (phase(*found), shown.append(
        (window.statusBar().currentMessage(), window.phase.text())))
    window.load_into_ui(Project(targets=[Target("Desc_ModularFrame_C", "10")]))
    window.calculate()
    pump(application, lambda: window.plan and not (window.computing or window.graph.building))
    assert {left for left, _ in shown} == {"A calcular..."}
    assert {progress.SOLVE, progress.GRAPH} <= {right for _, right in shown}
    assert window.phase.text() == ""

    window.calculate()
    window.cancel()
    assert window.phase.text() == "" and window.worker.cancelled
    assert window.worker.wait(5000)
    window.close()


def test_grelha_da_planta_e_um_so_item(real_data):
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow

    application = widgets.QApplication.instance() or widgets.QApplication([])
    window = MainWindow(real_data)
    window.load_into_ui(Project(targets=[Target("Desc_ModularFrame_C", "10")]))
    window.calculate()
    pump(application, lambda: window.plan and not (window.computing or window.plant.building))
    grids = [i for i in window.plant.scene().items() if i.data(0) == "foundations"]
    wide, deep = window.checklist.plant.floors[0]
    assert [(g.wide, g.deep) for g in grids] == [(wide, deep)]
    window.close()


def test_acima_do_limite_abre_em_simples(real_data, monkeypatch):
    from app import planner
    from app.ui import graph_view

    plan = planner.plan(real_data, Project(targets=[Target("Desc_ModularFrame_C", "10")]))
    monkeypatch.setattr(graph_view, "REALISTIC_LIMIT", 10)
    graph, heads, bridges = graph_view.prepare(real_data, plan)
    assert len(graph.cards) < len(plan.network.nodes) and len(heads) == len(graph.links)
    assert len(bridges[0]) == len(graph.links)
