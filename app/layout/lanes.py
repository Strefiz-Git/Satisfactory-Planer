"""Distribuição dos troços horizontais de um corredor por faixas."""
from bisect import bisect_left, bisect_right, insort
from heapq import heappop, heappush


NEAR = 0.7          # verticais mais próximos do que isto não se podem sobrepor
APART = 1           # folga entre dois troços na mesma faixa


def _order(segments) -> list:
    """Ordem de cima para baixo que evita cruzamentos entre troços paralelos."""
    def key(segment):
        top, bottom, name = segment
        return (0, -top, name) if bottom > top else (1, top, name)
    return sorted(segments, key=key)


def _constraints(ordered) -> tuple:
    """(índice -> os que têm de ficar abaixo, índice -> os que têm de ficar acima)."""
    tops = sorted((top, i) for i, (top, _, _) in enumerate(ordered))
    below, above = [[] for _ in ordered], [[] for _ in ordered]
    for i, (_, bottom, _) in enumerate(ordered):
        first = bisect_left(tops, (bottom - NEAR, -1))
        last = bisect_right(tops, (bottom + NEAR, len(ordered)))
        for top, other in tops[first:last]:
            if other != i and abs(top - bottom) < NEAR:
                below[i].append(other)
                above[other].append(i)
    return below, above


def _fits(lane, low, high) -> bool:
    """lane: (inícios, fins) ordenados de troços que não se tocam."""
    starts, ends = lane
    i = bisect_left(starts, high + APART) - 1
    return i < 0 or not low < ends[i] + APART


def assign_lanes(segments) -> dict:
    """[(x que sobe, x que desce, nome)] -> {nome: faixa}, 0 é a de cima.

    Quando o vertical que sobe de um troço coincide com o que desce de outro,
    o primeiro tem de ficar numa faixa acima, senão os verticais sobrepõem-se.
    """
    ordered = _order(segments)
    below, above = _constraints(ordered)
    waiting = [len(found) for found in above]
    ready = [i for i, n in enumerate(waiting) if not n]     # heap: já por ordem
    lanes, used, placed, pointer = {}, [], [False] * len(ordered), 0
    for _ in ordered:
        while ready and placed[ready[0]]:
            heappop(ready)
        if ready:
            i = heappop(ready)
        else:                       # ciclo: avança o primeiro por colocar
            while placed[pointer]:
                pointer += 1
            i = pointer
        placed[i] = True
        top, bottom, name = ordered[i]
        low, high = sorted((top, bottom))
        index = max((lanes[ordered[n][2]] + 1 for n in above[i] if placed[n] and n != i), default=0)
        while index < len(used) and not _fits(used[index], low, high):
            index += 1
        while len(used) <= index:
            used.append(([], []))
        insort(used[index][0], low)
        insort(used[index][1], high)
        lanes[name] = index
        for other in below[i]:
            waiting[other] -= 1
            if not waiting[other] and not placed[other]:
                heappush(ready, other)
    return lanes
