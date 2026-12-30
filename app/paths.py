"""Localização das pastas da app (em desenvolvimento e no .exe)."""
import json
import sys
from pathlib import Path


def base_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def load_config() -> dict:
    config = {"data_dir": "data", "images_dir": "images", "projects_dir": "projects",
              "themes_dir": "themes"}
    path = base_dir() / "config.json"
    if path.exists():
        try:
            config.update(json.loads(path.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
    return config


def save_config(config: dict) -> None:
    text = json.dumps(config, indent=2, ensure_ascii=False)
    (base_dir() / "config.json").write_text(text, encoding="utf-8")


def resolve(key: str) -> Path:
    path = Path(load_config()[key])
    return path if path.is_absolute() else base_dir() / path
