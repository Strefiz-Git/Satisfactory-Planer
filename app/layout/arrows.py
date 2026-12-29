"""Onde pôr a seta de sentido de cada ligação, sem tapar cartões nem etiquetas."""

SIZE = 8                  # comprimento e largura da seta


def _overlaps(a, b) -> bool:
    return (a[0] < b[0] + b[2] and b[0] < a[0] + a[2]
            and a[1] < b[1] + b[3] and b[1] < a[1] + a[3])


def triangle(tip: tuple, direction: tuple, size: float) -> list:
    """Vértices: a ponta primeiro, depois os dois cantos de trás."""
    (x, y), (dx, dy) = tip, direction
    bx, by, half = x - dx * size, y - dy * size, size / 2
    return [(x, y), (bx - dy * half, by + dx * half), (bx + dy * half, by - dx * half)]


def _bounds(points: list) -> tuple:
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return (min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))


def _candidates(path: list, size: float):
    """Primeiro à chegada ao destino; depois ao longo dos outros troços."""
    segments = []
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        length = abs(x2 - x1) + abs(y2 - y1)
        if length >= size:
            direction = ((x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1))
            segments.append((length, (x1, y1), (x2, y2), direction))
    if segments and segments[-1][2] == path[-1]:
        yield segments[-1][2], segments[-1][3]
    for length, (x1, y1), _, (dx, dy) in sorted(segments, key=lambda s: -s[0]):
        for t in (1, 0.75, 0.5, 0.25, 0.9, 0.6, 0.4, 0.1, 0):
            along = size + (length - size) * t
            yield (x1 + dx * along, y1 + dy * along), (dx, dy)


def place(paths: list, obstacles: list) -> list:
    """Um triângulo por caminho (ou None), fora dos obstáculos e das outras setas."""
    taken, result = list(obstacles), []
    for path in paths:
        found = None
        for size in (SIZE, SIZE * 0.7):
            for tip, direction in _candidates(path, size):
                shape = triangle(tip, direction, size)
                if not any(_overlaps(_bounds(shape), r) for r in taken):
                    found = shape
                    break
            if found:
                taken.append(_bounds(found))
                break
        result.append(found)
    return result
