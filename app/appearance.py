"""O tema escolhido, guardado em config.json (é da aplicação, não de cada projeto)."""
from . import paths

KEY = "theme"


def load() -> str | None:
    saved = paths.load_config().get(KEY)
    return saved if isinstance(saved, str) else None


def save(name: str) -> None:
    config = paths.load_config()
    config[KEY] = name
    paths.save_config(config)
