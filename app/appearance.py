"""O tema e a língua escolhidos, guardados em config.json (são da aplicação, não de cada projeto)."""
from . import paths

KEY = "theme"
LANGUAGE_KEY = "language"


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
