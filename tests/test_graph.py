"""Geometria do grafo: colunas por receita, manifolds alinhados, belts e etiquetas."""
import os
from collections import defaultdict

import pytest

from app import checklist, planner
from app.layout.graph_layout import layout
from app.layout.spatial import Grid
from app.planner import plan
from app.settings import Options, Project, Target


def frames_plan(data, **options):
    return plan(data, Project(targets=[Target("Desc_ModularFrame_C", "10")],
                              options=Options(belt=2, **options)))


def card_rects(graph):
    """[(esquerda, topo, largura, altura)] de todos os cartões."""
    return [(x - w / 2, y - h / 2, w, h) for x, y, w, h in
            (graph.card_box(c) for c in graph.cards.values())]


def overlaps(a, b, margin=1):
    return (a[0] < b[0] + b[2] - margin and b[0] < a[0] + a[2] - margin
            and a[1] < b[1] + b[3] - margin and b[1] < a[1] + a[3] - margin)


def assert_clean(graph):
    """Belts em ângulos retos, sem passar por cartões; etiquetas sem sobreposição."""
    rects = card_rects(graph)
    for link in graph.links:
        points = graph.points(link)
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            assert abs(x1 - x2) < 1e-6 or abs(y1 - y2) < 1e-6, link
            segment = (min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1))
            for rect in rects:
                assert not overlaps(segment, rect), (link, segment, rect)
    labels = [graph.label_box(link) for link in graph.links]
    for i, a in enumerate(labels):
        for b in labels[i + 1:]:
            assert not overlaps(a, b, margin=0), (a, b)
        for rect in rects:
            assert not overlaps(a, rect, margin=0), (a, rect)


@pytest.mark.parametrize("downwards", [False, True])
def test_frames_realistic(real_data, downwards):
    """10 Modular Frames/min: máquinas alinhadas, manifold reto, rotas limpas."""
    graph = layout(real_data, frames_plan(real_data), downwards=downwards)
    by_recipe = defaultdict(list)
    for card in graph.cards.values():
        if card.kind == "machine":
            by_recipe[card.column].append(card)
    for cards in by_recipe.values():
        assert len({c.u for c in cards}) == 1  # eixo do fluxo
        ys = sorted(c.v for c in cards)        # eixo transversal
        steps = {round(b - a, 3) for a, b in zip(ys, ys[1:])}
        assert len(steps) <= 1, steps
        assert next(iter(steps)) == (150 if downwards else 130)

    # O manifold de Iron Rod: cada splitter à altura da sua máquina, numa coluna só
    splitters = [49, 50, 51, 52, 53, 54]
    machines = [7, 8, 9, 10, 11, 12]
    assert len({graph.cards[k].u for k in splitters}) == 1
    for splitter, machine in zip(splitters, machines):
        assert graph.cards[splitter].v == pytest.approx(graph.cards[machine].v, abs=25)
    assert_clean(graph)
    for link in graph.links:  # cada etiqueta fica junto da sua belt
        x, y, w, h = graph.label_box(link)
        cx, cy = x + w / 2, y + h / 2
        points = graph.points(link)
        gap = min(max(min(a[0], b[0]) - cx, 0, cx - max(a[0], b[0]))
                  + max(min(a[1], b[1]) - cy, 0, cy - max(a[1], b[1]))
                  for a, b in zip(points, points[1:]))
        assert gap < 180, (link.item, link.caption, gap)


@pytest.mark.parametrize("downwards", [False, True])
def test_frames_simple(real_data, downwards):
    """Vista simples: um cartão por receita, sem splitters nem mergers."""
    p = frames_plan(real_data)
    graph = layout(real_data, p, downwards=downwards, simple=True)
    expected = len(p.groups) + len(p.production.raw) + len(p.production.targets)
    expected += len(p.production.surplus)
    assert len(graph.cards) == expected
    assert not any(c.kind in ("splitter", "merger") for c in graph.cards.values())
    assert any("x8 Smelter" in c.title for c in graph.cards.values())
    totals = defaultdict(float)
    for link in graph.links:
        totals[link.item] += float(link.rate)
    assert totals["Desc_OreIron_C"] == 240
    assert totals["Desc_ModularFrame_C"] == 10
    assert_clean(graph)


def test_balancer_and_both_views(real_data):
    """A opção balancer e as duas vistas mantêm as garantias geométricas."""
    p = frames_plan(real_data, layout="balancer")
    for simple in (False, True):
        assert_clean(layout(real_data, p, simple=simple))


@pytest.mark.parametrize("downwards", [False, True])
@pytest.mark.parametrize("simple", [False, True])
def test_drawing_matches_layout(real_data, downwards, simple):
    """Cartões desenhados onde o layout os pôs, deitados, com o texto lá dentro."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.graph_view import GraphView

    application = widgets.QApplication.instance() or widgets.QApplication([])
    view = GraphView(real_data)
    view.downwards, view.simple = downwards, simple
    p = frames_plan(real_data)
    view.show_plan(p)
    graph = layout(real_data, p, downwards=downwards, simple=simple)
    items = view.scene().items()
    boxes = [i.path().boundingRect() for i in items
             if isinstance(i, widgets.QGraphicsPathItem) and i.zValue() == 0]
    drawn = sorted((round(r.x()), round(r.y()), round(r.width()), round(r.height()))
                   for r in boxes)
    assert drawn == sorted(tuple(map(round, r)) for r in card_rects(graph))
    assert all(r.width() >= r.height() for r in boxes)  # junções quadradas
    for text in (i for i in items if isinstance(i, widgets.QGraphicsSimpleTextItem)):
        bounds = text.sceneBoundingRect()
        for box in boxes:
            if box.contains(bounds.center()):
                assert box.contains(bounds), text.text()
    for link in graph.links:
        _, _, w, h = graph.label_box(link)
        assert w > h  # reserva horizontal, como o texto
    application.processEvents()


def test_window_view_controls(data, tmp_path):
    """Os seletores de direção e vista redesenham o grafo sem erros."""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow

    application = widgets.QApplication.instance() or widgets.QApplication([])
    window = MainWindow(data)
    project = Project(name="Teste", targets=[Target("Desc_ModularFrame_C", "10")],
                      options=Options(belt=2))
    window.load_into_ui(project)
    plan_result = planner.plan(data, window.current_project())
    window._show((plan_result, checklist.build(data, plan_result, project.options)))
    for downward in (0, 1):
        for simple in (0, 1):
            window._direction(downward)
            window._view_mode(simple)
            assert window.graph.export_png(str(tmp_path / f"g{downward}{simple}.png"))
    application.processEvents()


def test_mergers_em_cascata_ficam_na_mesma_coluna(real_data):
    from app.layout.graph_layout import layout
    from test_fluids import make

    cards = (graph := layout(real_data, make(real_data, "Desc_ModularFrame_C", False))).cards
    assert any(cards[l.src].column == cards[l.dst].column for l in graph.links
               if cards[l.src].kind == "merger" == cards[l.dst].kind)


@pytest.mark.parametrize("item", ["Desc_ModularFrame_C", "Desc_ModularFrameHeavy_C"])
def test_todas_as_ligacoes_entram_pela_esquerda(real_data, item):
    from app.layout.graph_layout import layout
    from test_fluids import make

    graph = layout(real_data, make(real_data, item, False))
    for link in graph.links:
        (x0, _), (x1, _) = graph.points(link)[-2:]
        assert x1 > x0, link


def test_ligacao_para_tras_nao_atravessa_o_corredor_de_saida(real_data):
    """O cabo de Iron Rod que recua (84->85) corre na fila junto à origem."""
    graph = layout(real_data, frames_plan(real_data))
    backwards = [link for link in graph.links
                 if graph.cards[link.dst].column < graph.cards[link.src].column]
    assert backwards
    for link in backwards:
        start, row = link.points[0][1], link.points[2][1]
        assert abs(row - start) <= 130, (link.src, link.dst, start, row)


def test_pipes_nao_raspam_pipeline_junctions(real_data):
    """Fused Modular Frame: os corredores passavam pela aresta das junções."""
    p = planner.plan(real_data, Project(targets=[Target("Desc_ModularFrameFused_C", "10")]))
    graph = layout(real_data, p)
    boxes = Grid((x - w / 2, y - h / 2, w, h)
                 for x, y, w, h in map(graph.card_box, graph.cards.values()))
    for link in graph.links:
        for (x1, y1), (x2, y2) in zip(link.points, link.points[1:]):
            inside = (min(x1, x2) + .5, min(y1, y2) + .5,
                      max(abs(x2 - x1) - 1, 0), max(abs(y2 - y1) - 1, 0))
            assert not boxes.hits(inside), (link.src, link.dst, link.item)
