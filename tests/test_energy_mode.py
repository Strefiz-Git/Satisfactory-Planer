import json
from pathlib import Path

import pytest

from app import appearance, paths
from app.data_loader import GameData
from app.ui.main_window import MainWindow

ROOT = Path(__file__).parent.parent


@pytest.fixture
def config(tmp_path, monkeypatch):
    real = GameData(ROOT / "data")
    monkeypatch.setattr(paths, "base_dir", lambda: tmp_path)
    return real, tmp_path / "config.json"


def test_default_persistencia_e_exclusividade(config):
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    data, file = config
    window = MainWindow(data)
    assert appearance.load_mode() == "products" and window.pages.currentIndex() == 0
    window.mode.setCurrentIndex(1)
    assert window.pages.currentIndex() == 1 and window.plan is None
    assert not any(a.isEnabled() for a in window.project_actions)
    assert json.loads(file.read_text(encoding="utf-8"))["mode"] == "energy"
    assert MainWindow(data).pages.currentIndex() == 1


def test_json_igual_a_referencia():
    used = ROOT / "app" / "resources" / "energy_data.json"
    assert used.read_bytes() == (ROOT / "docs" / "planeamento" / "energy_data.json").read_bytes()
