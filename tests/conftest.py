import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.data_loader import GameData  # noqa: E402


@pytest.fixture(scope="session")
def data():
    return GameData(ROOT / "tests" / "fixtures" / "data", ROOT / "images")


@pytest.fixture(scope="session")
def real_data():
    if not (ROOT / "data" / "recipes" / "index.json").exists():
        pytest.skip("data/ não está disponível")
    return GameData(ROOT / "data", ROOT / "images")
