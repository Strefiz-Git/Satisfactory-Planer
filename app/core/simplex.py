"""Programação linear exata: minimizar c.x sujeito a A.x >= b, x >= 0, com c >= 0.

Como os custos não são negativos, a base de folgas é dual-viável e basta o
simplex dual (regra de Bland para não ciclar).
"""
from fractions import Fraction
from ..i18n import tr


class Infeasible(ValueError):
    pass


def solve(costs: list, rows: list, bounds: list) -> list:
    """rows: lista de dicts {coluna: coeficiente}; bounds: lado direito (>=)."""
    n, m = len(costs), len(rows)
    table = []
    for i, row in enumerate(rows):
        line = {j: -Fraction(v) for j, v in row.items() if v}
        line[n + i] = Fraction(1)
        table.append(line)
    rhs = [-Fraction(b) for b in bounds]
    reduced = {j: Fraction(c) for j, c in enumerate(costs) if c}
    basis = [n + i for i in range(m)]
    for _ in range(20000):
        negative = [i for i in range(m) if rhs[i] < 0]
        if not negative:
            result = [Fraction(0)] * n
            for i, var in enumerate(basis):
                if var < n:
                    result[var] = rhs[i]
            return result
        r = min(negative, key=lambda i: basis[i])
        candidates = [(reduced.get(j, 0) / -v, j) for j, v in table[r].items() if v < 0]
        if not candidates:
            raise Infeasible(tr("Não há solução com as receitas e os limites atuais."))
        col = min(candidates)[1]
        pivot = table[r][col]
        table[r] = {j: v / pivot for j, v in table[r].items()}
        rhs[r] /= pivot
        for i in range(m):
            factor = table[i].get(col)
            if i != r and factor:
                _eliminate(table[i], table[r], factor)
                rhs[i] -= factor * rhs[r]
        if reduced.get(col):
            _eliminate(reduced, table[r], reduced[col])
        basis[r] = col
    raise Infeasible(tr("O cálculo não convergiu."))


def _eliminate(target: dict, source: dict, factor) -> None:
    for j, v in source.items():
        value = target.get(j, 0) - factor * v
        if value:
            target[j] = value
        else:
            target.pop(j, None)
