"""Descola traços do mesmo material que se tocam sem cruzar (sem Qt).

Um canto encostado a outra belt, ou dois troços um por cima do outro, leem-se como
uma ligação. Aí um salto não chega: afasta-se o troço. Nos troços das pontas isso
desliza a porta ao longo da face do cartão.
"""
from collections import Counter

from .spatial import Grid, overlaps

NEAR = 3                                  # píxeis: mais perto do que isto, tocam-se
SHIFTS = (6, -6, 10, -10, 14, -14, 18, -18)
PORT_EDGE, PORT_GAP = 5, 8                # folga da porta ao canto e a outra porta
ROUNDS = 2                                # um desvio pode libertar o de outra ligação
MAX_SAME = 400         # acima disto (por material) não há espaço e demoraria minutos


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
            box = _box(a, b)
            for key in grid._keys(*box):
                for rect, (other, n) in grid.cells.get(key, ()):
                    if other == k or not overlaps(rect, box):
                        continue
                    path = self.links[other].points
                    if n + 1 < len(path) and meets(a, b, path[n], path[n + 1]):
                        found.add((i, other, n))
        return len(found)


class _Faces:
    """As portas de cada face de cartão: até onde uma pode deslizar."""

    def __init__(self, links, cards):
        self.links, self.cards, self.ports = links, cards, {}
        for k, link in enumerate(links):
            self.ports.setdefault((link.src, 0), []).append(k)
            self.ports.setdefault((link.dst, -1), []).append(k)

    def fits(self, k, end, new) -> bool:
        link = self.links[k]
        key = link.src if end == 0 else link.dst
        card = self.cards[key]
        if abs(new - card[1] - card[3] / 2) > card[3] / 2 - PORT_EDGE:
            return False
        return all(abs(new - self.links[o].points[end][1]) >= PORT_GAP
                   for o in self.ports[key, end] if o != k)


def _shifted(points, i, axis, new) -> list:
    trial = list(points)
    for j in (i, i + 1):
        trial[j] = (new, trial[j][1]) if axis == 0 else (trial[j][0], new)
    return trial


def _clear(link, trial, around, cards, grid) -> bool:
    """Os troços mexidos não passam por cima de cartões (além das próprias portas)."""
    for n in around:
        (x1, y1), (x2, y2) = trial[n], trial[n + 1]
        rect = (min(x1, x2), min(y1, y2), abs(x1 - x2), abs(y1 - y2))
        own = [cards[link.src]] if n == 0 else []
        own += [cards[link.dst]] if n == len(trial) - 2 else []
        for key in grid._keys(*rect):
            for box, _ in grid.cells.get(key, ()):
                wide = (box[0] - 4, box[1] - 4, box[2] + 8, box[3] + 8)
                if box not in own and overlaps(rect, wide):
                    return False
    return True


def untouch(links, cards) -> None:
    """Desloca troços enquanto isso reduzir os toques.

    `cards` é {chave: (u, v, du, dv)} com o canto e o tamanho de cada cartão.
    """
    index, faces, grid = _Index(links), _Faces(links, cards), Grid(cards.values())
    same = Counter(link.item for link in links)
    for _ in range(ROUNDS):
        changed = False
        for k, link in enumerate(links):
            if same[link.item] > MAX_SAME:
                continue
            i = 0
            while i < len(link.points) - 1:
                changed |= _free(index, faces, grid, cards, k, i)
                i += 1
        if not changed:
            break


def _free(index, faces, grid, cards, k, i) -> bool:
    link = index.links[k]
    points, last = link.points, len(link.points) - 2
    around = [n for n in (i - 1, i, i + 1) if 0 <= n <= last]
    now = index.count(k, points, around)
    if not now:
        return False
    a, b = points[i], points[i + 1]
    axis = 0 if abs(a[0] - b[0]) < 1e-6 else 1
    pos = a[axis]
    ends = [end for end, n in ((0, 0), (-1, last)) if i == n]
    if ends and axis == 0:                 # a porta só desliza ao longo da face
        return False
    beside = [points[j][axis] for j, ok in ((i - 1, i > 0), (i + 2, i < last)) if ok]
    for shift in SHIFTS:
        new = pos + shift
        if any((new - q) * (pos - q) <= 0 for q in beside):
            continue
        if not all(faces.fits(k, end, new) for end in ends):
            continue
        trial = _shifted(points, i, axis, new)
        if index.count(k, trial, around) < now and _clear(link, trial, around, cards, grid):
            link.points = trial
            index.add(k)
            return True
    return False
