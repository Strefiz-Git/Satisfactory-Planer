"""O que o rato apanha e que cadeia se destaca (sem Qt).

`links` é uma sequência de (origem, destino, material) pela ordem do desenho;
`junctions` são os nós que se atravessam (splitters, mergers, pipe junctions).
"""


def _walk(links, junctions, start: int, forward: bool) -> set:
    """De uma ligação até à máquina/armazém seguinte (ou anterior)."""
    near = {}
    for i, (src, dst, item) in enumerate(links):
        near.setdefault((src if forward else dst, item), []).append(i)
    found, queue = {start}, [start]
    while queue:
        src, dst, item = links[queue.pop()]
        node = dst if forward else src
        if node in junctions:
            for i in near.get((node, item), []):
                if i not in found:
                    found.add(i)
                    queue.append(i)
    return found


def link_chain(links, junctions, index: int) -> set:
    """Ligações do mesmo percurso: para a frente e para trás, sem voltar para o lado.

    Ao recuar, um splitter não arrasta as outras saídas; ao avançar, um merger
    não arrasta as outras entradas.
    """
    return _walk(links, junctions, index, True) | _walk(links, junctions, index, False)


def card_chain(links, junctions, card) -> set:
    """O que chega a um cartão (até à origem) e o que sai dele (até ao destino)."""
    found = set()
    for i, (src, dst, _) in enumerate(links):
        if dst == card:
            found |= _walk(links, junctions, i, False)
        if src == card:
            found |= _walk(links, junctions, i, True)
    return found


def cards_of(links, chain) -> set:
    return {end for i in chain for end in links[i][:2]}


def _inside(x, y, rect) -> bool:
    left, top, width, height = rect
    return left <= x <= left + width and top <= y <= top + height


def _distance(x, y, path) -> float:
    return min(max(min(x1, x2) - x, 0, x - max(x1, x2)) + max(min(y1, y2) - y, 0, y - max(y1, y2))
               for (x1, y1), (x2, y2) in zip(path, path[1:]))


def hit(x, y, cards, labels, paths, tolerance) -> tuple:
    """("card", chave) | ("link", índice) | None.

    `cards` e `labels` são (retângulo, chave); `paths` são (pontos, índice) de
    troços ortogonais, apanhados só perto do traço (não no interior do "L").
    """
    for kind, areas in (("link", labels), ("card", cards)):
        for rect, key in areas:
            if _inside(x, y, rect):
                return kind, key
    near = min(((_distance(x, y, path), key) for path, key in paths if len(path) > 1),
               key=lambda found: found[0], default=None)
    return ("link", near[1]) if near and near[0] <= tolerance else None


def along(path, distance: float):
    """Ponto a `distance` do início de um caminho; None depois do fim."""
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        length = abs(x2 - x1) + abs(y2 - y1)
        if length and distance <= length:
            t = distance / length
            return x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        distance -= length
    return None
