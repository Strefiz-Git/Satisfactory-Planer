"""O filtro da Planta esconde belts/pipes sem tocar nas máquinas."""
from app.ui.plant_filter import PlantFilter


class Data:
    def is_fluid(self, item):
        return item == "agua"


class View:
    data = Data()
    plan = None


def test_filtro_por_tipo_e_material(monkeypatch):
    monkeypatch.setattr(PlantFilter, "__init__", lambda self, view: None)
    filtro = PlantFilter(View())
    filtro.view, filtro.off, filtro.items = View(), set(), {"ferro"}
    assert filtro.hides("ferro") and not filtro.hides("cobre") and not filtro.hides("agua")
    filtro.off = {"pipe"}
    assert filtro.hides("agua") and not filtro.hides("cobre")
