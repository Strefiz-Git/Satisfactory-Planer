import json
import os

import pytest

from app import defaults, paths, projects
from app.settings import Options, Project


@pytest.fixture(autouse=True)
def config_folder(tmp_path, monkeypatch):
    monkeypatch.setattr(paths, "base_dir", lambda: tmp_path)
    return tmp_path


def custom():
    return Options(tier=4, belt=3, pipe=1, mam=False, max_depth=20, cost_multiplier="1,5")


def test_save_and_load_keep_other_keys(config_folder):
    (config_folder / "config.json").write_text(json.dumps({"projects_dir": "meus"}))
    assert defaults.load() == Options()
    defaults.save(custom())
    assert defaults.load() == custom()
    assert paths.load_config()["projects_dir"] == "meus"
    assert paths.load_config()["data_dir"] == "data"


def test_invalid_values_are_ignored(config_folder):
    saved = {"default_options": {"tier": "9", "mam": 0, "belt": 2, "desconhecido": 1}}
    (config_folder / "config.json").write_text(json.dumps(saved))
    assert defaults.load() == Options(belt=2)
    (config_folder / "config.json").write_text(json.dumps({"default_options": [1]}))
    assert defaults.load() == Options()


def test_project_options_override_defaults(config_folder):
    defaults.save(custom())
    own = Project(options=Options(tier=7))
    path = projects.save(own, config_folder / "own.json")
    assert projects.load(path) == own
    partial = {"schema_version": 1, "options": {"tier": 2}}
    path.write_text(json.dumps(partial))
    loaded = projects.load(path).options
    assert (loaded.tier, loaded.belt, loaded.max_depth) == (2, 3, 20)


def test_window_uses_defaults(data):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    widgets = pytest.importorskip("PySide6.QtWidgets")
    from app.ui.main_window import MainWindow

    application = widgets.QApplication.instance() or widgets.QApplication([])
    defaults.save(custom())
    window = MainWindow(data)
    assert window.current_project().options == custom()
    # projeto novo sem alterações acompanha os novos defaults
    window.apply_defaults(custom(), Options(tier=5))
    assert window.current_project().options == Options(tier=5)
    # com alterações próprias, mantém-nas
    window.options.widgets["tier"].setValue(8)
    window.apply_defaults(Options(tier=5), Options(tier=1))
    assert window.current_project().options.tier == 8
    window._ask_unsaved = lambda: "discard"    # sem isto abria a pergunta
    window.new_project()
    assert window.current_project().options == Options(tier=1)
    window.load_into_ui(Project(options=Options(tier=6)))
    assert window.current_project().options.tier == 6
    application.processEvents()
