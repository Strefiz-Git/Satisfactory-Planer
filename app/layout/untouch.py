"""Descola traços do mesmo material que se tocam sem cruzar (sem Qt).

Um canto encostado a outra belt, ou dois troços um por cima do outro, leem-se como
uma ligação. Aí um salto não chega: afasta-se um troço interior.
"""
from .spatial import Grid, overlaps

NEAR = 3                                  # píxeis: mais perto do que isto, tocam-se
SHIFTS = (6, -6, 10, -10, 14, -14)


def _box(a, b) -> tuple:
    return (min(a[0], b[0]) - NEAR, min(a[1], b[1]) - NEAR,
            abs(a[0] - b[0]) + 2 * NEAR, abs(a[1] - b[1]) + 2 * NEAR)


def meets(a, b, c, d) -> bool:
    """Os troços ortogonais ab e cd encostam sem ser um cruzamento limpo?"""
    ax, cx = int(abs(a[0] - b[0]) < 1e-6), int(abs(c[0] - d[0]) < 1e-6)  # 0 deitado, 1 ao alto
    low1, high1 = sorted((a[ax], b[ax]))
    low2, high2 = sorted((c[cx], d[cx]))
    if ax == cx:
        return abs(a[1 - ax] - c[1 - ax]) < NEAR and min(high1, high2) - max(low1, low2) > -NEAR
    u, v = c[ax], a[cx]                    # onde as duas retas se encontram
    if not (low1 - NEAR < u < high1 + NEAR and low2 - NEAR < v < high2 + NEAR):
        return False
    return not (low1 + NEAR <= u <= high1 - NEAR and low2 + NEAR <= v <= high2 - NEAR)


class _Index:
    def __init__(self, links):
        self.links, self.grids = links, {}
        for k in range(len(links)):
            self.add(k)

    def add(self, k):
        grid = self.grids.setdefault(self.links[k].item, Grid())
        for n, (a, b) in enumerate(zip(self.links[k].points, self.links[k].points[1:])):
            grid.add(_box(a, b), (k, n))

    def count(self, k, points, around) -> int:
        """Toques dos troços `around` de uma ligação com as outras do mesmo material."""
        grid, found = self.grids[self.links[k].item], set()
        for i in around:
            a, b = points[i], points[i + 1]
            for key in grid._keys(*_box(a, b)):
                for rect, (other, n) in grid.cells.get(key, ()):
                    path = self.links[other].points
                    if (other != k and n + 1 < len(path) and overlaps(rect, _box(a, b))
                            and meets(a, b, path[n], path[n + 1])):
                        found.add((i, other, n))
        return len(found)


def untouch(links, boxes) -> None:
    """Desloca troços interiores enquanto isso reduzir os toques; `boxes` são os cartões."""
    index = _Index(links)
    for k, link in enumerate(links):
        for i in range(1, len(link.points) - 2):
            points = link.points
            around = (i - 1, i, i + 1)
            now = index.count(k, points, around)
            if not now:
                continue
            a, b = points[i], points[i + 1]
            axis = 0 if abs(a[0] - b[0]) < 1e-6 else 1
            before, after, pos = points[i - 1][axis], points[i + 2][axis], a[axis]
            for shift in SHIFTS:
                new = pos + shift
                if (new - before) * (pos - before) <= 0 or (new - after) * (pos - after) <= 0:
                    continue
                trial = list(points)
                for j in (i, i + 1):
                    trial[j] = (new, trial[j][1]) if axis == 0 else (trial[j][0], new)
                moved = [(min(p[0], q[0]), min(p[1], q[1]), abs(p[0] - q[0]), abs(p[1] - q[1]))
                         for p, q in zip(trial[i - 1:i + 2], trial[i:i + 3])]
                if (index.count(k, trial, around) < now
                        and not any(overlaps(r, box) for r in moved for box in boxes)):
                    link.points = trial
                    index.add(k)
                    break
