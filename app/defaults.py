"""Valores por omissão das Options, guardados em config.json (chave default_options)."""
from dataclasses import asdict

from . import paths
from .settings import Options, depth_value

KEY = "default_options"


def load() -> Options:
    """Os defaults guardados; o que faltar ou tiver o tipo errado fica o de origem."""
    saved = paths.load_config().get(KEY)
    result = Options()
    if isinstance(saved, dict):
        for name, value in asdict(result).items():
            if type(saved.get(name)) is type(value):
                setattr(result, name, saved[name])
    result.max_depth = depth_value(result.max_depth)
    return result


def save(options: Options) -> None:
    config = paths.load_config()
    config[KEY] = asdict(options)
    paths.save_config(config)
