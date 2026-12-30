"""Temas do utilizador: gravar, ler, apagar e usar."""
import json

import pytest

from app import appearance, custom_themes, paths
from app.ui import theme


@pytest.fixture(autouse=True)
def folder(tmp_path, monkeypatch):
    real = paths.resolve
    monkeypatch.setattr(paths, "resolve",
                        lambda key: tmp_path if key == "themes_dir" else real(key))
    yield tmp_path
    for path in tmp_path.glob("*.json"):
        path.unlink()
    custom_themes.load_all()
    theme.apply(theme.DEFAULT)


def _colours(base="azul"):
    return {key: theme.PALETTES[base][key] for key in custom_themes.FIELDS}


def test_guardar_usar_e_apagar(folder):
    key = custom_themes.save("Meu tema", _colours("rosa_claro"))
    assert (folder / "Meu tema.json").is_file() and theme.NAMES[key] == "Meu tema"
    assert theme.apply(key) == key and theme.LIGHT and theme.BG == "#fbe0ec"
    assert theme.style()
    custom_themes.delete(key)
    assert key not in theme.NAMES and not list(folder.iterdir())


def test_ficheiros_estragados_sao_ignorados(folder):
    (folder / "lixo.json").write_text("não é json", encoding="utf-8")
    bad = {**_colours(), "BG": "red; } QWidget {"}
    (folder / "mau.json").write_text(json.dumps({"name": "Mau", "colors": bad}), encoding="utf-8")
    (folder / "lista.json").write_text("[]", encoding="utf-8")
    custom_themes.load_all()
    assert not [k for k in theme.NAMES if k.startswith("custom:")]


def test_nomes_recusados():
    assert custom_themes.name_problem("  ")
    assert custom_themes.name_problem("rosa CLARO")
    assert not custom_themes.name_problem("Verde")


def test_criar_na_janela(data, folder, monkeypatch):
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow
    from app.ui.theme_editor import ThemeEditor

    app = widgets.QApplication.instance() or widgets.QApplication([])
    saved = []
    monkeypatch.setattr(appearance, "save", saved.append)

    def fill(dialog):
        dialog.base.setCurrentIndex(dialog.base.findData("claro"))
        dialog.name.setText("Verde")
        dialog.colours["BG"] = "#e2f4e2"
        dialog._refresh()
        dialog._save()

    monkeypatch.setattr(ThemeEditor, "exec", fill)
    window = MainWindow(data)
    window.edit_themes()
    assert saved == ["custom:Verde"] and theme.BG == "#e2f4e2"
    assert window.theme_box.currentText() == "Verde" and not window.dirty()
    app.setStyleSheet("")
    window.close()
