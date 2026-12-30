"""O tema e a língua escolhidos, guardados em config.json (são da aplicação, não de cada projeto)."""
from . import paths

KEY = "theme"
LANGUAGE_KEY = "language"
MODE_KEY = "mode"
MODES = ("products", "energy")


def load() -> str | None:
    saved = paths.load_config().get(KEY)
    return saved if isinstance(saved, str) else None


def save(name: str) -> None:
    _write(KEY, name)


def load_language() -> str | None:
    saved = paths.load_config().get(LANGUAGE_KEY)
    return saved if isinstance(saved, str) else None


def save_language(code: str) -> None:
    _write(LANGUAGE_KEY, code)


def _write(key: str, value: str) -> None:
    config = paths.load_config()
    config[key] = value
    paths.save_config(config)


def load_mode() -> str:
    saved = paths.load_config().get(MODE_KEY)
    return saved if saved in MODES else MODES[0]


def save_mode(mode: str) -> None:
    _write(MODE_KEY, mode)
