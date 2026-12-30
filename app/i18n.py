"""Línguas da interface (sem Qt). O português é a chave e o texto por omissão.

`tr` devolve um `Text`: uma string na língua atual que se lembra do original em
português (`.pt`), de que dependem os ids antigos da checklist. Os nomes vindos
dos dados do jogo não passam por aqui.
"""
from .locales import help as help_texts
from .locales import messages, ui

DEFAULT = "pt"
LANGUAGES = {"pt": "Português (PT)", "en-US": "English (US)", "es": "Español"}
_TABLE = {**ui.T, **messages.T}          # pt -> (en-US, es)
_COLUMN = {"en-US": 0, "es": 1}
current = DEFAULT


class Text(str):
    def __new__(cls, value: str, pt: str = None):
        text = super().__new__(cls, value)
        text.pt = str(value) if pt is None else pt
        return text


def set_language(code) -> str:
    """Um código desconhecido volta ao português."""
    global current
    current = code if code in LANGUAGES else DEFAULT
    return current


def source(value):
    """O original em português (valores sem tradução ficam como estão)."""
    return getattr(value, "pt", value)


def translate(template: str, code: str) -> str:
    found = _TABLE.get(template)
    return found[_COLUMN[code]] if found and code in _COLUMN else template


def fmt(template: str, **values) -> Text:
    """Compõe peças já traduzidas sem consultar a tabela."""
    return Text(template.format(**values),
                template.format(**{k: source(v) for k, v in values.items()}))


def tr(template: str, **values) -> Text:
    """Sem `values` o texto não é formatado (pode ter chavetas)."""
    found = translate(template, current)
    if not values:
        return Text(found, template)
    return Text(found.format(**values),
                template.format(**{k: source(v) for k, v in values.items()}))


def help_text(name: str, portuguese: str) -> str:
    return help_texts.T.get(current, {}).get(name, portuguese)
