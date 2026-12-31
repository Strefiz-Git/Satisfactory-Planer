"""Fase 5: índice do Codex, bloqueios, janela, links e integração com a app."""
import os
from collections import Counter

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt  # noqa: E402
from PySide6.QtGui import QImage  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication, QMenu, QPushButton  # noqa: E402

from app import i18n, paths  # noqa: E402
from app.codex import CATEGORIES, CodexIndex, description  # noqa: E402
from app.settings import Options, Target  # noqa: E402
from app.ui import theme  # noqa: E402
from app.ui.codex_link import menu  # noqa: E402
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


def test_categorias_e_contagens_dos_dados_reais(real_data):
    index = CodexIndex.of(real_data)
    assert CodexIndex.of(real_data) is index
    assert len(index.entries) == 497
    assert Counter(e.category for e in index.entries.values()) == {
        "parts": 175, "equipment": 22, "buildings": 292, "vehicles": 8}
    assert len(index.hidden) == 6
    assert len(index.builds) == 516
    assert len(real_data.raw_recipes) == 872
    assert len(real_data.recipes) == 291
    assert "Desc_OreIron_C" in index.entries          # recursos também têm entrada
    assert "Desc_HardDrive_C" in index.entries        # Virtual incluído nas peças


def test_bloqueios_seguem_as_options_do_modo_produtos(real_data):
    index = CodexIndex.of(real_data)
    low, high = Options(tier=0, mam=False), Options(tier=9, mam=True)
    locked = lambda options, key: index.locked(index.entries[index.entry_of[key]], options)
    assert locked(high, "Desc_IronPlate_C") is False
    assert locked(low, "Desc_IronPlate_C") is True       # EST_Custom segue `mam`
    resource = next(k for k in real_data.resources() if k in index.entries)
    assert locked(low, resource) is False                 # recurso = neutro
    assert locked(Options(), "Desc_HardDrive_C") is False  # sem receitas = neutro
    alt = next(r for found in index.producers.values() for r in found if r.alternate)
    options = Options()
    assert index.recipe_locked(alt, options) is True
    options.alternates = [alt.key]
    assert index.recipe_locked(alt, options) is False
    # um item só fica bloqueado se TODAS as receitas relevantes estiverem bloqueadas
    assert locked(Options(tier=0, mam=True), "Desc_IronPlate_C") is False


def test_geradores_nao_entram_em_usado_em_de_combustiveis(real_data):
    index = CodexIndex.of(real_data)
    for recipes in index.consumers.values():
        for recipe in recipes:
            assert not recipe.key.startswith("Recipe_Generator")


def test_receitas_sem_maquina_nao_tem_taxa_por_minuto(real_data):
    index = CodexIndex.of(real_data)
    for recipes in (*index.producers.values(), *index.consumers.values()):
        for recipe in recipes:
            if recipe.kind != "machine":
                assert recipe.per_min(1) is None
            else:
                assert recipe.per_min(1) > 0


def test_ctrl_k_abre_e_esc_fecha(window):
    assert window.codex is None
    QTest.keyClick(window, Qt.Key_K, Qt.ControlModifier)
    app.processEvents()
    assert window.codex is not None and window.codex.isVisible()
    assert not window.codex.isModal()
    QTest.keyClick(window.codex, Qt.Key_Escape)
    app.processEvents()
    assert not window.codex.isVisible()


def test_pesquisa_categorias_e_filtro_desbloqueadas(window):
    window.open_codex()
    codex = window.codex
    assert codex.categories.count() == len(CATEGORIES)
    codex.search.setText("Iron Plate")
    found = [e.name for e in codex.model.rows if e is not None]
    assert any("Iron Plate" in name for name in found)
    codex.only.setChecked(True)
    assert all(e.key not in codex.model.locked for e in codex.model.rows if e is not None)
    codex.only.setChecked(False)
    assert codex.model.rowCount() >= len(found)


def test_detalhe_adiciona_aos_outputs_e_nao_duplica(window):
    items = set(window.data.producible_items()) & set(CodexIndex.of(window.data).entries)
    item = next(iter(sorted(items)))
    window.open_codex(item)
    codex = window.codex
    assert codex.detail is not None
    assert codex.detail.add_button is not None
    codex.detail.add_button.click()
    assert [t.item for t in window.outputs.targets] == [item]
    assert window.outputs.rates[-1].hasFocus()
    codex.add_requested.emit(item)
    assert [t.item for t in window.outputs.targets] == [item]


def test_da_modo_energia_nao_apaga_nada(window):
    item = next(iter(sorted(set(window.data.producible_items())
                            & set(CodexIndex.of(window.data).entries))))
    window.outputs.set_targets([Target(item)], False)
    window.mode.setCurrentIndex(window.mode.findData("energy"))
    window.add_to_outputs(item)
    assert window.mode.currentData() == "products"
    assert [t.item for t in window.outputs.targets] == [item]
    # durante a importação a UI está bloqueada: o pedido é ignorado
    window._lock(True)
    window.add_to_outputs(item)
    assert [t.item for t in window.outputs.targets] == [item]
    window._lock(False)


def test_links_nos_cartoes_e_opcoes_do_codex(window):
    item = window.data.producible_items()[0]
    window.outputs.set_targets([Target(item)], False)
    card = window.outputs.cards.itemAt(0).widget()
    button = next(w for w in card.findChildren(QPushButton) if w.text() == "Codex")
    assert button.property("codex_key") == item
    button.click()
    assert window.codex is not None and window.codex.detail is not None
    # os sinais das Options são ligados sem AttributeError
    window.options.widgets["tier"].setValue(3)
    window.options.widgets["mam"].setChecked(False)
    app.processEvents()
    window.codex.refresh()
    assert window.codex.options == window.options.options()
    assert isinstance(menu(button, button.mapToGlobal(button.rect().center()), item, True), QMenu)
    menu_widget = app.activeWindow()
    if isinstance(menu_widget, QMenu):
        menu_widget.close()


def test_traducoes_pt_en_es_do_codex():
    for key in ("Abrir no Codex", "Adicionar aos Outputs", "Procurar…", "Só desbloqueadas",
                "Categorias", "Entradas do Codex", "Peças", "Equipamento", "Edifícios",
                "Veículos", "Bloqueado", "Receitas", "Usado em", "Variante",
                "Custo de construção", "Desbloqueio: {name}", "Produzido em: {name}",
                "Taxa de produção: {rate}", "Tempo de ciclo: {time}"):
        from app.locales import ui
        assert key in ui.T
        for code in ("en-US", "es"):
            assert i18n.translate(key, code)
            assert i18n.tr(key, **({"name": "x"} if "{name}" in key else
                                   {"rate": "x"} if "{rate}" in key else
                                   {"time": "x"} if "{time}" in key else {}))


def test_todas_as_entradas_tem_icone_real(real_data):
    """Nenhuma entrada nem variante fica com iniciais ou com PNG vazio/branco."""
    index = CodexIndex.of(real_data)
    seen = {}
    for entry in index.entries.values():
        for key in entry.variants or (entry.key,):
            path = real_data.image_path(key)
            assert path is not None, key
            if path in seen:
                assert seen[path]
                continue
            image = QImage(str(path)).convertToFormat(QImage.Format_RGBA8888)
            raw = bytes(image.constBits())
            opaque = [raw[i:i + 4] for i in range(0, len(raw), 4 * 32) if raw[i + 3] > 8]
            white = sum(min(px[:3]) > 230 for px in opaque)
            ok = (image.width() >= 64 and image.height() >= 64 and len(opaque) > 0
                  and white / len(opaque) < 0.97)
            seen[path] = ok
            assert ok, f"{key} -> {path.name}"


def test_descricoes_corrigidas_sem_alterar_dados(real_data):
    """Hard Drive, FICSIT Coupon e Pillar Top têm descrições corretas em PT/EN/ES."""
    assert "nao e um item fisico" not in description(real_data, "Desc_HardDrive_C")
    assert "nao e um item fisico" not in description(real_data, "Desc_ResourceSinkCoupon_C")
    assert description(real_data, "Build_PillarTop_C") != "Pillar Top"
    for key in ("Desc_HardDrive_C", "Desc_ResourceSinkCoupon_C", "Build_PillarTop_C"):
        text = description(real_data, key)
        assert text in i18n._TABLE
        for code in ("en-US", "es"):
            translated = i18n.translate(text, code)
            assert translated and translated != text


_MOVIDOS = (
    "Cluster Nobelisk", "Explosive Rebar", "Fancy Fireworks", "Gas Nobelisk",
    "Homing Rifle Ammo", "Iron Rebar", "Nobelisk", "Nuke Nobelisk", "Pulse Nobelisk",
    "Rifle Ammo", "Shatter Rebar", "Snowball", "Sparkly Fireworks", "Stun Rebar",
    "Sweet Fireworks", "Turbo Rifle Ammo",
)


def test_municoes_nas_pecas_e_ordem_alfabetica(real_data, window):
    """As 16 munições passam para Peças; não há grupo «Munições» e tudo é A-Z sem acentos/caixa."""
    index = CodexIndex.of(real_data)
    by_name = {e.name: e for e in index.entries.values()}
    assert len(_MOVIDOS) == 16
    for name in _MOVIDOS:
        assert by_name[name].category == "parts"
    assert index.entries["Desc_ResourceSinkCoupon_C"].name == "FICSIT Coupon"
    window.open_codex()
    codex = window.codex
    assert all(entry is not None for entry in codex.model.rows)
    for category in ("parts", "equipment"):
        codex.categories.setCurrentRow(CATEGORIES.index(category))
        app.processEvents()
        names = [e.name for e in codex.model.rows]
        assert names == sorted(names, key=str.casefold)


def test_nome_ficsit_coupon_nao_parte_ids_nem_receitas(real_data):
    """Só o nome apresentado muda; chaves, receitas e desbloqueios mantêm-se."""
    key = "Desc_ResourceSinkCoupon_C"
    assert real_data.items[key]["name"] == "AWESOME Coupon"
    assert real_data.item_name(key) == "FICSIT Coupon"
    index = CodexIndex.of(real_data)
    assert index.entries[key].name == "FICSIT Coupon"
    assert index.entry_of[key] == key
    for recipe in real_data.raw_recipes.values():
        for entry in recipe.get("ingredients", ()) + recipe.get("products", ()):
            assert entry["item"] != "FICSIT Coupon"
    for schematic in real_data.schematics.values():
        assert "FICSIT Coupon" not in str(schematic)


_NOVOS = {
    "Hypertube Entrance": "Desc_PipeHyperStart_C",
    "Explorer Vehicle Path": "Desc_VehiclePath_Explorer_C",
    "Factory Cart Vehicle Path": "Desc_VehiclePath_FactoryCart_C",
    "Tractor Vehicle Path": "Desc_VehiclePath_Tractor_C",
    "Truck Vehicle Path": "Desc_VehiclePath_Truck_C",
    "Universal Vehicle Path": "Desc_VehiclePath_Universal_C",
}
_ANTIGOS = {
    "Old Jump Pad": "Build_JumpPad_C",
    "Old Tilted Jump Pad": "Build_JumpPadTilted_C",
    "Perpendicular Wall Conveyor": "Build_Wall_Conveyor_8x4_04_C",
    "Pillar Top": "Build_PillarTop_C",
    "Stairs Left": "Build_Stairs_Left_01_C",
    "Stairs Right": "Build_Stairs_Right_01_C",
}


def test_edificios_do_jogo_e_antigos_no_indice(real_data):
    """Os 6 edifícios novos entram; os 6 antigos mantêm-se nos dados e em entry_of."""
    index = CodexIndex.of(real_data)
    for name, key in _NOVOS.items():
        entry = index.entries[key]
        assert entry.name == name and entry.category == "buildings"
        assert entry.variants == (key,)          # uma única variante nos dados
        assert index.builds[key].unlocked_by     # desbloqueio real de data/recipes
        assert description(real_data, key)
        assert real_data.image_path(key) is not None
        assert real_data.item_name(key) == name
    assert index.builds["Desc_PipeHyperStart_C"].inputs   # custo real de data/recipes
    assert all(key in index.entries for key in _ANTIGOS.values())
    assert all(index.entries[key].variants for key in _ANTIGOS.values())
    assert index.entry_of["Build_Wall_Conveyor_8x4_04_Steel_C"] == "Build_Wall_Conveyor_8x4_04_C"


def test_lista_de_edificios_igual_ao_jogo(real_data, tmp_path, monkeypatch):
    """Lista/pesquisa mostram 286 edifícios do jogo; os 6 antigos ficam escondidos."""
    monkeypatch.setattr(paths, "base_dir", lambda: tmp_path)
    found = MainWindow(real_data)
    found.resize(1280, 680)
    found.show()
    app.processEvents()
    try:
        found.open_codex()
        codex = found.codex
        codex.categories.setCurrentRow(CATEGORIES.index("buildings"))
        app.processEvents()
        names = [e.name for e in codex.model.rows]
        assert len(names) == 286
        assert names == sorted(names, key=str.casefold)
        assert all(e is not None for e in codex.model.rows)
        for name in _NOVOS:
            assert name in names
        for name in _ANTIGOS:
            assert name not in names
            codex.search.setText(name)
            app.processEvents()
            assert codex.model.rowCount() == 0
        codex.search.clear()
        app.processEvents()
        # referência a um edifício antigo continua a abrir o detalhe
        codex.show_entry("Build_Stairs_Left_01_C")
        app.processEvents()
        assert codex.detail.title.text() == "Stairs Left"
    finally:
        theme.set_scale(1.0)
        theme.apply(theme.DEFAULT)
        app.setStyleSheet("")
        found.mark_saved()
        found.close()


def test_todas_as_variantes_de_edificios_estao_presentes(real_data):
    """Cada entrada agrupa todas as variantes com o mesmo nome em data/buildings."""
    index = CodexIndex.of(real_data)
    groups = {}
    for key, building in real_data.buildings.items():
        groups.setdefault(building.get("name") or key, []).append(key)
    for entry in index.entries.values():
        if entry.category != "buildings":
            continue
        expected = set(groups.get(entry.name, ())) or {entry.key}
        assert set(entry.variants) == expected
        for key in entry.variants:
            assert index.entry_of[key] == entry.key
