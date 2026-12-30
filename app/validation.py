"""Regras das entradas escritas pelo utilizador, com mensagens em português (sem Qt).

Cada `*_problem` devolve a explicação do que está mal, ou None.
"""
import re
from fractions import Fraction

from . import rules

_NUMBER = re.compile(r"\s*[+-]?(\d+([.,]\d*)?|[.,]\d+)\s*")   # sem «1e9», «1/2», «nan»


def number(text) -> Fraction | None:
    text = str(text)
    if not _NUMBER.fullmatch(text):
        return None
    return Fraction(text.strip().replace(",", "."))


def _not_number(text) -> str:
    if not str(text).strip():
        return "está vazio; escreve um número."
    return f"«{str(text).strip()}» não é um número. Escreve, por exemplo, 10 ou 2,5."


def rate_problem(text) -> str | None:
    value = number(text)
    if value is None:
        return _not_number(text)
    if value < 0:
        return "a quantidade não pode ser negativa."
    if value > rules.MAX_RATE:
        return f"o máximo é {rules.MAX_RATE} por minuto."
    return None


def clock_problem(text) -> str | None:
    value = number(text)
    if value is None:
        return _not_number(text)
    if not rules.MIN_CLOCK <= value <= rules.MAX_CLOCK:
        return f"o clock tem de estar entre {rules.MIN_CLOCK} % e {rules.MAX_CLOCK} %."
    return None


def multiplier_problem(text) -> str | None:
    value = number(text)
    if value is None or value <= 0:
        return "escreve um número maior que 0, por exemplo 1 ou 1,5."
    return None


def problems(data, project) -> list:
    """Tudo o que impede o cálculo, cada linha a dizer onde está."""
    found = []
    for target in project.targets:
        if problem := rate_problem(target.rate):
            found.append(f"Produto {data.item_name(target.item)}: {problem}")
    for index, node in enumerate(project.nodes, 1):
        where = f"Node {index} ({data.item_name(node.resource)})"
        if problem := clock_problem(node.clock):
            found.append(f"{where}: {problem}")
        if node.purity not in rules.PURITY or node.miner not in rules.MINER_TIER:
            found.append(f"{where}: pureza ou miner desconhecido; escolhe de novo.")
    for name, text in (("custo", project.options.cost_multiplier),
                       ("energia", project.options.energy_multiplier)):
        if problem := multiplier_problem(text):
            found.append(f"Multiplicador de {name} inválido («{text}»): {problem}")
    return found
