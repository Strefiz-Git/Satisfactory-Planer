"""Planta dentro de limites: máximo de andares e largura × comprimento (sem Qt).

Experimenta primeiro a largura normal, depois outras. Se nenhuma couber, respeita o
máximo de andares alongando-os e diz o que seria preciso.
"""
from fractions import Fraction
from math import ceil

from .. import rules
from ..i18n import tr

F = rules.FOUNDATION_M
WIDER, NARROWER = (1.5, 2, 3), (0.85, 0.7, 0.55)
# comprimento automático: larguras a experimentar, em múltiplos da largura normal
SQUARE, SQUARE_LARGE = (1, *NARROWER, *WIDER), (1, 2, 0.7)
MAX_RATIO = Fraction(3, 2)       # até aqui um andar conta como aproximadamente quadrado


def widths(auto: float, widest: float, max_width: float, max_floors: int) -> list:
    """Larguras a experimentar, em metros, da preferida para a última."""
    base = min(auto, max_width) if max_width else auto
    found = [base]
    if max_width:
        found += [max_width, *(max_width * f for f in NARROWER)]
    elif max_floors:                 # mais largo: menos filas partidas, menos fundo
        found += [auto * f for f in WIDER]
    return list(dict.fromkeys(max(w, widest) for w in found))


def square_widths(auto: float, widest: float, max_width: float, factors: tuple) -> list:
    """Larguras, em foundations inteiras (devolvidas em metros), sem repetições."""
    found = []
    for factor in factors:
        width = min(auto * factor, max_width) if max_width else auto * factor
        found.append(max(ceil(width / F) * F, widest))
    if max_width:
        found.append(max(max_width, widest))
    return list(dict.fromkeys(found))


def fit_square(arrange, candidates: list, max_floors: int, max_width: int) -> tuple:
    """(disposição, avisos) com andares aproximadamente quadrados.

    Cada andar tem, no máximo, o comprimento igual à largura experimentada. Ganha, por
    ordem: cumprir a largura, cumprir os andares, proporção (lado maior / lado menor do
    andar mais comprido) até MAX_RATIO, menos andares, menor área total, menor proporção,
    menor largura.
    """
    def score(result):
        wide = ceil(result.width / F)
        deep = [max(1, ceil(d / F)) for d in result.depths]
        ratio = Fraction(max(wide, *deep), min(wide, max(deep)))
        return (max(0, wide - max_width) if max_width else 0,
                max(0, len(deep) - max_floors) if max_floors else 0,
                ratio > MAX_RATIO, len(deep), wide * sum(deep), ratio, wide)

    tried = []
    for width in candidates:
        result = arrange(width, width)
        if max_floors and len(result.depths) > max_floors:
            result = arrange(width, width, max_floors)
        tried.append(result)
    result = min(tried, key=score)
    if not any(score(result)[:2]):
        return result, []
    asked = []
    if max_floors:
        asked.append(tr("{andares} andar(es)", andares=max_floors))
    if max_width:
        asked.append(tr("{wide} foundations de largura", wide=max_width))
    return result, [_missed(asked, ceil(result.width / F),
                            max(ceil(d / F) for d in result.depths), len(result.depths))]


def _missed(asked: list, wide: int, deep: int, floors: int) -> str:
    return tr(
        "A planta não coube em {asked}. O mais pequeno que consegui foi {floors} andar(es) de {wide} × {deep} foundations (largura × comprimento). Aumenta os limites em Options ou reduz a produção.",
        asked=", ".join(asked), floors=floors, wide=wide, deep=deep)


def fit(arrange, candidates: list, max_depth: int, max_floors: int, max_width: int) -> tuple:
    """(disposição, avisos).

    `arrange(largura_m, comprimento_m, andares=0)` encaminha a planta.
    """
    def size(result):
        return (ceil(result.width / F), max(ceil(d / F) for d in result.depths),
                len(result.depths))

    def excess(result):
        wide, deep, floors = size(result)
        return (max(0, wide - max_width) if max_width else 0,
                max(0, floors - max_floors) if max_floors else 0,
                max(0, deep - max_depth))

    tried = []
    for width in candidates:
        result = arrange(width, max_depth * F)
        if max_floors and len(result.depths) > max_floors:     # repartir pelos andares
            result = arrange(width, max_depth * F, max_floors)
        if not any(excess(result)):
            return result, []
        tried.append(result)
    result = min(tried, key=lambda r: (*excess(r)[:2], size(r)[1] * size(r)[0]))
    wide, deep, floors = size(result)
    asked = []
    if max_floors:
        asked.append(tr("{andares} andar(es)", andares=max_floors))
    asked.append(tr("{wide} × {deep} foundations", wide=max_width, deep=max_depth) if max_width
                 else tr("{deep} foundations de comprimento", deep=max_depth))
    return result, [_missed(asked, wide, deep, floors)]
