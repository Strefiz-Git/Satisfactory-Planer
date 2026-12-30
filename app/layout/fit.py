"""Planta dentro de limites: máximo de andares e largura × comprimento (sem Qt).

Experimenta primeiro a largura normal, depois outras. Se nenhuma couber, respeita o
máximo de andares alongando-os e diz o que seria preciso.
"""
from math import ceil

from .. import rules
from ..i18n import tr

F = rules.FOUNDATION_M
WIDER, NARROWER = (1.5, 2, 3), (0.85, 0.7, 0.55)


def widths(auto: float, widest: float, max_width: float, max_floors: int) -> list:
    """Larguras a experimentar, em metros, da preferida para a última."""
    base = min(auto, max_width) if max_width else auto
    found = [base]
    if max_width:
        found += [max_width, *(max_width * f for f in NARROWER)]
    elif max_floors:                 # mais largo: menos filas partidas, menos fundo
        found += [auto * f for f in WIDER]
    return list(dict.fromkeys(max(w, widest) for w in found))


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
    return result, [tr(
        "A planta não coube em {asked}. O mais pequeno que consegui foi {floors} andar(es) de {wide} × {deep} foundations (largura × comprimento). Aumenta os limites em Options ou reduz a produção.",
        asked=", ".join(asked), floors=floors, wide=wide, deep=deep)]
