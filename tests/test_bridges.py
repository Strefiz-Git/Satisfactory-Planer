"""Saltos e toques entre traços (geometria, sem Qt)."""
from fractions import Fraction

from app.layout.bridges import bridge
from app.layout.graph_layout import Link
from app.layout.untouch import PORT_GAP, meets, untouch
from app.settings import Project, Target


def _link(src, dst, points):
    link = Link(src, dst, "x", Fraction(1), "x")
    link.points = points
    return link


def _touches(links) -> int:
    parts = [(k, a, b) for k, link in enumerate(links) if isinstance(link, Link)
             for a, b in zip(link.points, link.points[1:])]
    return sum(meets(a, b, c, d) for n, (k, a, b) in enumerate(parts)
               for j, c, d in parts[n + 1:] if j != k and links[j].item == links[k].item)


def test_cruzamento_salta_o_vertical():
    paths = [[(0, 50), (100, 50)], [(50, 0), (50, 100)]]
    drawn, hops = bridge(paths, [6, 6])
    assert drawn[0] == paths[0] and not hops[0]
    assert len(hops[1]) == 1 and max(x for x, _ in drawn[1]) == 56
    assert drawn[1][0] == paths[1][0] and drawn[1][-1] == paths[1][-1]


def test_materiais_diferentes_tambem_se_descolam():
    cards = {0: (0, 40, 40, 40), 1: (200, 40, 40, 40), 2: (0, 140, 40, 40), 3: (200, 0, 40, 100)}
    links = [_link(0, 1, [(40, 60), (120, 60), (120, 70), (200, 70)]),
             _link(2, 3, [(40, 160), (100, 160), (100, 61), (200, 61)])]
    links[1].item = "y"
    untouch(links, cards)
    links[1].item = "x"
    assert not _touches(links)


def test_porta_desliza_quando_entrada_e_saida_ficam_a_mesma_altura():
    cards = {0: (0, 40, 40, 40), 1: (200, 40, 40, 40), 2: (0, 140, 40, 40), 3: (200, 0, 40, 100)}
    links = [_link(0, 1, [(40, 60), (120, 60), (120, 70), (200, 70)]),
             _link(2, 3, [(40, 160), (100, 160), (100, 61), (200, 61)])]
    assert _touches(links)
    untouch(links, cards)
    assert not _touches(links)
    for link in links:
        for point, key in ((link.points[0], link.src), (link.points[-1], link.dst)):
            _, top, _, high = cards[key]
            assert top < point[1] < top + high


def test_porta_nao_encosta_a_outra_do_mesmo_cartao():
    cards = {0: (0, 0, 40, 60), 1: (200, 0, 40, 60), 2: (0, 100, 40, 40)}
    links = [_link(0, 1, [(40, 20), (200, 20)]), _link(0, 1, [(40, 30), (200, 30)]),
             _link(2, 1, [(40, 120), (100, 120), (100, 21), (200, 21)])]
    untouch(links, cards)
    ends = sorted(link.points[-1][1] for link in links)
    assert all(b - a >= PORT_GAP for a, b in zip(ends, ends[1:]))


def test_modular_frame_sem_toques_no_grafo(real_data):
    from app import planner
    from app.layout.graph_layout import layout

    plan = planner.plan(real_data, Project(targets=[Target("Desc_ModularFrame_C", "10")]))
    for downwards in (False, True):
        graph = layout(real_data, plan, downwards, False)
        links = [_link(k.src, k.dst, graph.points(k)) for k in graph.links]
        for copy, original in zip(links, graph.links):
            copy.item = original.item
        assert _touches(links) == 0
