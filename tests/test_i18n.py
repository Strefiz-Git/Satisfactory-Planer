"""Línguas: lookup, fallback, persistência, cobertura e checklist."""
import ast
import json
import string
from pathlib import Path

import pytest

from app import appearance, checklist, formatting, i18n, paths, planner, progress, rules
from app.locales import help as help_texts
from app.locales import messages, ui
from app.settings import Project, Target

APP = Path(__file__).resolve().parent.parent / "app"
TABLE = {**ui.T, **messages.T}


@pytest.fixture(autouse=True)
def portuguese():
    i18n.set_language("pt")
    yield
    i18n.set_language("pt")


def _fields(text):
    return sorted(name for _, name, _, _ in string.Formatter().parse(text) if name)


def test_lookup_e_fallback():
    assert i18n.tr("Calcular") == "Calcular"
    i18n.set_language("en-US")
    assert i18n.tr("Calcular") == "Calculate" and i18n.tr("Calcular").pt == "Calcular"
    assert i18n.tr("sem tradução") == "sem tradução"
    i18n.set_language("es")
    assert i18n.tr("Guardado em {path}", path="x") == "Guardado en x"
    assert i18n.set_language("fr") == "pt" and i18n.set_language(None) == "pt"


def test_ponto_decimal_e_espacos_de_milhar_em_todas_as_linguas():
    assert formatting.rate(2.5) == "2.5/min"
    assert formatting.rate(6522.826) == "6 522.826/min"
    assert formatting.rate(1234567.5, fluid=True) == "1 234 567.5 m³/min"
    assert formatting.number(1200) == "1 200"
    assert formatting.number(-12345.678) == "-12 345.678"
    for code in ("en-US", "es"):
        i18n.set_language(code)
        assert formatting.rate(6522.826) == "6 522.826/min"
        assert formatting.rate(6522.826).pt == "6 522.826/min"


def test_todas_as_chaves_tem_as_duas_linguas_e_os_mesmos_campos():
    for key, values in TABLE.items():
        assert len(values) == 2 and all(values), key
        assert all(_fields(v) == _fields(key) for v in values), key


def test_todo_o_texto_do_codigo_esta_na_tabela():
    missing = []
    for path in APP.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            if (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "tr"
                    and node.args and isinstance(node.args[0], ast.Constant)
                    and node.args[0].value not in TABLE):
                missing.append(f"{path.name}: {node.args[0].value!r}")
    assert not missing


def test_textos_vindos_de_constantes():
    from app import custom_themes
    from app.ui import options_tab, theme

    keys = [t for t, _, _ in options_tab.SPINS.values()] + list(options_tab.ZERO.values())
    keys += list(options_tab.CHECKS.values()) + list(options_tab.TEXTS.values())
    keys += [title for title, _ in options_tab.COMBOS.values()]
    keys += [text for name in ("optimise", "layout", "plant_priority") for text, _ in options_tab.COMBOS[name][1]]
    keys += list(rules.PURITY_LABEL.values()) + list(custom_themes.FIELDS.values())
    keys += [name for key, name in theme.NAMES.items() if not key.startswith("custom:")]
    keys += [getattr(progress, name) for name in dir(progress) if name.isupper()]
    assert not [k for k in keys if k not in TABLE]
    for code in ("en-US", "es"):
        assert set(help_texts.T[code]) == set(help_texts.T["pt"])
        assert {k: len(v) for k, v in help_texts.COMPARE[code].items()} == {
            k: len(v) for k, v in help_texts.COMPARE["pt"].items()}


def test_escolha_persistida_na_config(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "base_dir", lambda: tmp_path)
    appearance.save("azul")
    appearance.save_language("es")
    saved = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert saved["language"] == "es" and saved["theme"] == "azul"
    assert appearance.load_language() == "es"


def _build(data, code):
    i18n.set_language(code)
    project = Project(targets=[Target("Desc_IronPlate_C", "25")])
    plan = planner.plan(data, project)
    return checklist.build(data, plan, project.options)


def test_checklist_tem_os_mesmos_ids_em_todas_as_linguas(data):
    original = _build(data, "pt")
    for code in ("en-US", "es"):
        translated = _build(data, code)
        assert [s[:2] for s in translated.steps] == [s[:2] for s in original.steps]
        assert translated.legacy == original.legacy      # projetos antigos continuam a migrar
        assert translated.steps != original.steps


def test_janela_em_ingles(data):
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow

    app = widgets.QApplication.instance() or widgets.QApplication([])
    i18n.set_language("en-US")
    window = MainWindow(data)
    assert [window.results.tabText(i) for i in range(4)] == [
        "Summary", "Graph", "Floor plan", "Checklist"]
    assert window.button.text() == "Calculate" and window.name.text() == "Untitled"
    assert not window.dirty()
    window.close()
    app.processEvents()
