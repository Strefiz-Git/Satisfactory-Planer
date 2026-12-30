"""Regras das entradas escritas pelo utilizador, com mensagens na língua da app (sem Qt).

Cada `*_problem` devolve a explicação do que está mal, ou None.
"""
import re
from fractions import Fraction

from . import rules
from .i18n import tr

_NUMBER = re.compile(r"\s*[+-]?(\d+([.,]\d*)?|[.,]\d+)\s*")   # sem «1e9», «1/2», «nan»


def number(text) -> Fraction | None:
    text = str(text)
    if not _NUMBER.fullmatch(text):
        return None
    return Fraction(text.strip().replace(",", "."))


def _not_number(text) -> str:
    if not str(text).strip():
        return tr("está vazio; escreve um número.")
    return tr("«{text}» não é um número. Escreve, por exemplo, 10 ou 2,5.",
              text=str(text).strip())


def rate_problem(text) -> str | None:
    value = number(text)
    if value is None:
        return _not_number(text)
    if value < 0:
        return tr("a quantidade não pode ser negativa.")
    if value > rules.MAX_RATE:
        return tr("o máximo é {max} por minuto.", max=rules.MAX_RATE)
    return None


def clock_problem(text) -> str | None:
    value = number(text)
    if value is None:
        return _not_number(text)
    if not rules.MIN_CLOCK <= value <= rules.MAX_CLOCK:
        return tr("o clock tem de estar entre {low} % e {high} %.",
                  low=rules.MIN_CLOCK, high=rules.MAX_CLOCK)
    return None


def multiplier_problem(text) -> str | None:
    value = number(text)
    if value is None or value <= 0:
        return tr("escreve um número maior que 0, por exemplo 1 ou 1,5.")
    return None


def problems(data, project) -> list:
    """Tudo o que impede o cálculo, cada linha a dizer onde está."""
    found = []
    for target in project.targets:
        if problem := rate_problem(target.rate):
            found.append(f"{tr('Produto')} {data.item_name(target.item)}: {problem}")
    for index, node in enumerate(project.nodes, 1):
        where = f"{tr('Node')} {index} ({data.item_name(node.resource)})"
        if problem := clock_problem(node.clock):
            found.append(f"{where}: {problem}")
        if node.purity not in rules.PURITY or node.miner not in rules.MINER_TIER:
            found.append(f"{where}: " + tr("pureza ou miner desconhecido; escolhe de novo."))
    for name, text in ((tr("custo"), project.options.cost_multiplier),
                       (tr("energia"), project.options.energy_multiplier)):
        if problem := multiplier_problem(text):
            found.append(tr("Multiplicador de {name} inválido («{text}»): {problem}",
                            name=name, text=text, problem=problem))
    return found
