"""Distribuição dos troços horizontais de um corredor por faixas."""

NEAR = 0.7          # verticais mais próximos do que isto não se podem sobrepor
APART = 1           # folga entre dois troços na mesma faixa


def _order(segments) -> list:
    """Ordem de cima para baixo que evita cruzamentos entre troços paralelos."""
    def key(segment):
        top, bottom, name = segment
        return (0, -top, name) if bottom > top else (1, top, name)
    return sorted(segments, key=key)


def assign_lanes(segments) -> dict:
    """[(x que sobe, x que desce, nome)] -> {nome: faixa}, 0 é a de cima.

    Quando o vertical que sobe de um troço coincide com o que desce de outro,
    o primeiro tem de ficar numa faixa acima, senão os verticais sobrepõem-se.
    """
    ordered = _order(segments)
    above = {name: {other for top2, bottom2, other in ordered
                    if other != name and abs(top2 - bottom) < NEAR}
             for top, bottom, name in ordered}     # nomes que têm de ficar abaixo
    waiting = {name: set() for _, _, name in ordered}
    for name, below in above.items():
        for other in below:
            waiting[other].add(name)
    lanes, used, pending = {}, [], list(ordered)
    while pending:
        ready = next((s for s in pending if not waiting[s[2]] - set(lanes)), pending[0])
        pending.remove(ready)
        top, bottom, name = ready
        low, high = sorted((top, bottom))
        first = max((lanes[n] + 1 for n in waiting[name] if n in lanes), default=0)
        index = first
        while index < len(used) and any(low < b + APART and a < high + APART
                                        for a, b in used[index]):
            index += 1
        while len(used) <= index:
            used.append([])
        used[index].append((low, high))
        lanes[name] = index
    return lanes
