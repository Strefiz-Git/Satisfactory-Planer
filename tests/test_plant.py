"""Corredores e lifts da planta, e recorte dos ícones."""
import os

import pytest

from app import checklist
from app.layout.plant import build_plant
from app.layout.routing import count_crossings, floor_paths
from test_fluids import PLANS, make

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def segments(plant, floor):
    for belt, points, _ in floor_paths(plant, floor):
        for (x1, y1), (x2, y2) in zip(points, points[1:]):
            assert x1 == x2 or y1 == y2
            yield belt.edge, (min(x1, x2), max(x1, x2)), (min(y1, y2), max(y1, y2))


def inside(x, y, piece):
    return piece.x < x < piece.x + piece.w and piece.y < y < piece.y + piece.h


@pytest.mark.parametrize("item,alternates", PLANS)
def test_corredores_e_lifts(real_data, item, alternates):
    plan = make(real_data, item, alternates)
    plant = build_plant(real_data, plan)
    pieces = list(plant.pieces.values())
    for i, a in enumerate(pieces):
        for b in pieces[i + 1:]:
            assert a.floor != b.floor or not (a.x < b.x + b.w and b.x < a.x + a.w
                                              and a.y < b.y + b.h and b.y < a.y + a.h)
    for floor, (wide, deep) in enumerate(plant.floors):
        assert deep <= 12 and all(p.x + p.w <= wide * 8 for p in pieces if p.floor == floor)
        found = list(segments(plant, floor))
        for edge, (x1, x2), (y1, y2) in found:
            assert 0 <= x1 and x2 <= wide * 8
            for p in (p for p in pieces if p.floor == floor):  # nada passa sob peças
                assert not (x1 < p.x + p.w and x2 > p.x and y1 < p.y + p.h and y2 > p.y)
        for i, (edge, xs, ys) in enumerate(found):     # nada colado nem sobreposto
            for other, ox, oy in found[i + 1:]:
                for same, along, a, b in ((0, 1, (xs, ys), (ox, oy)), (1, 0, (xs, ys), (ox, oy))):
                    if (edge != other and a[same][0] == a[same][1] and b[same][0] == b[same][1]
                            and abs(a[same][0] - b[same][0]) < 0.5):
                        assert min(a[along][1], b[along][1]) - max(a[along][0], b[along][0]) <= 0.3
    for belt in plant.belts:
        if not belt.lift:
            assert not belt.arrival
            continue
        assert belt.points[-1] == belt.arrival[0]       # mesmo (x, y) nos dois andares
        low, high = sorted((belt.floor, belt.floor + belt.lift))
        for p in pieces:                                # o lift não atravessa peças
            assert not (low <= p.floor <= high and inside(*belt.points[-1], p))


def test_cruzamentos_e_checklist(real_data):
    plan = make(real_data, "Desc_ModularFrame_C", False)
    result = checklist.build(real_data, plan, make_options())
    plant = result.plant
    assert plant.crossings == count_crossings(plant) <= 120
    belts = [text for _, section, text in result.steps if section == "Belts e pipes"]
    assert len(belts) == len(plan.network.edges)
    assert sum(", lift do andar" in t for t in belts) == sum(bool(b.lift) for b in plant.belts)
    assert all(b.length > 0 for b in plant.belts)


def make_options():
    from app.settings import Options
    return Options(tier=9, mam=True)


def test_recorte_dos_icones():
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QColor, QPainter, QPixmap
    from PySide6.QtWidgets import QApplication
    from app.ui.icons import trim

    app = QApplication.instance() or QApplication([])
    image = QPixmap(64, 64)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    painter.fillRect(10, 20, 30, 16, QColor("red"))
    painter.end()
    assert (trim(image).width(), trim(image).height()) == (30, 16)
    empty = QPixmap(8, 8)
    empty.fill(Qt.transparent)
    assert trim(empty).width() == 8
    app.processEvents()


def test_splitter_de_rods_junto_ao_merger(real_data):
    """Modular Frame 2/min: o splitter das Iron Rods fica antes do consumidor mais próximo."""
    from app.planner import plan as make_plan
    from app.settings import Options, Project, Target

    plan = make_plan(real_data, Project(targets=[Target("Desc_ModularFrame_C", "2")],
                                        options=Options(max_depth=0, max_floors=1)))
    net = plan.network
    plant = build_plant(real_data, plan, 0, 1)

    def only(kind):
        return next(k for k, n in net.nodes.items()
                    if n.kind == kind and n.item == "Desc_IronRod_C")

    splitter, merger = only("splitter"), only("merger")
    screws = next(e.dst for e in net.outgoing(splitter)
                  if "Screw" in net.nodes[e.dst].recipe)
    assert plant.pieces[merger].y < plant.pieces[splitter].y < plant.pieces[screws].y
    assert sorted(e.rate for e in net.outgoing(splitter)) == [9, 12]
