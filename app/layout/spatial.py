"""Índices para não comparar tudo com tudo (sem Qt)."""
from bisect import bisect_left, bisect_right
from math import ceil

CELL = 128


def overlaps(a, b) -> bool:
    return (a[0] < b[0] + b[2] and b[0] < a[0] + a[2]
            and a[1] < b[1] + b[3] and b[1] < a[1] + a[3])


class Grid:
    """Retângulos (x, y, w, h) indexados por células."""

    def __init__(self, rects=()):
        self.cells = {}
        for rect in rects:
            self.add(rect)

    @staticmethod
    def _keys(x, y, w, h):
        return ((i, j) for i in range(int(x // CELL), int((x + w) // CELL) + 1)
                for j in range(int(y // CELL), int((y + h) // CELL) + 1))

    def add(self, rect, tag=None):
        for key in self._keys(*rect):
            self.cells.setdefault(key, []).append((rect, tag))

    def hits(self, rect, item=None) -> bool:
        """Sobrepõe algum retângulo cuja etiqueta não seja `item`?"""
        for key in self._keys(*rect):
            for other, tag in self.cells.get(key, ()):
                if (item is None or tag != item) and overlaps(rect, other):
                    return True
        return False


class Intervals:
    """União de intervalos abertos proibidos, disjuntos e ordenados."""

    def __init__(self):
        self.starts, self.ends = [], []

    def add(self, low: float, high: float) -> None:
        first = bisect_right(self.ends, low)
        last = bisect_left(self.starts, high)
        if first < last:                     # junta os que se sobrepõem
            low, high = min(low, self.starts[first]), max(high, self.ends[last - 1])
        self.starts[first:last] = [low]
        self.ends[first:last] = [high]

    def hit(self, x: float):
        """O intervalo que contém x, ou None."""
        i = bisect_left(self.starts, x) - 1
        return (self.starts[i], self.ends[i]) if i >= 0 and x < self.ends[i] else None


class Ranges:
    """Intervals por fila, com a união de qualquer gama de filas em O(log n) conjuntos."""

    def __init__(self, size: int):
        self.base = 1
        while self.base < size:
            self.base *= 2
        self.nodes = {}

    def add(self, index: int, low: float, high: float) -> None:
        node = self.base + index
        while node:
            self.nodes.setdefault(node, Intervals()).add(low, high)
            node //= 2

    def sets(self, first: int, last: int) -> list:
        """Conjuntos cuja união é a das filas first..last (inclusive)."""
        found, a, b = [], self.base + first, self.base + last + 1
        while a < b:
            if a & 1:
                found.append(a)
                a += 1
            if b & 1:
                b -= 1
                found.append(b)
            a, b = a // 2, b // 2
        return [self.nodes[n] for n in found if n in self.nodes]


def _walk_free(ideal: float, sets: list, sign: int, step: float) -> float:
    x, steps = ideal, 0
    while True:
        for found in sets:
            inside = found.hit(x)
            if inside:                       # salta o intervalo inteiro
                bound = inside[0] if sign < 0 else inside[1]
                steps = max(steps + 1, ceil(abs(bound - ideal) / step))
                x = ideal + sign * steps * step
                break
        else:
            return x


def nearest_free(ideal: float, sets: list, step: float) -> float:
    """ideal ± n*step mais próximo fora de todos os conjuntos; no empate, o da esquerda."""
    left = _walk_free(ideal, sets, -1, step)
    right = _walk_free(ideal, sets, 1, step)
    return left if ideal - left <= right - ideal else right
