"""Fase do cálculo em curso, para a barra de estado, e cancelamento cooperativo.

O cálculo chama `report` sem saber da interface. Quem ouve (só na própria thread)
pode levantar `Cancelled` para parar o trabalho no ponto seguinte.
"""
import threading
from contextlib import contextmanager

SOLVE = "a resolver a produção"
NETWORK = "a construir a rede"
SIMULATE = "a verificar os caudais"
PLANT = "a gerar a planta"
COMPARE = "a comparar os dois layouts da planta"
CHECKLIST = "a montar a checklist"
GRAPH = "a calcular o layout do grafo"
LABELS = "a colocar as etiquetas do grafo"
ARROWS = "a colocar as setas do grafo"
BRIDGES = "a marcar os cruzamentos do grafo"

_local = threading.local()


class Cancelled(Exception):
    """O pedido foi cancelado; não é um erro a mostrar."""


def report(phase: str, done: int = None, total: int = None) -> None:
    """`done`/`total` só quando a percentagem é fiável."""
    hook = getattr(_local, "hook", None)
    if hook:
        hook(phase, None if total is None else 100 * done // max(1, total))


@contextmanager
def renamed(phase: str, new: str):
    """Mostra `new` onde o cálculo anunciaria `phase`; o cancelamento mantém-se."""
    outer = getattr(_local, "hook", None)
    hook = outer and (lambda found, percent: outer(new if found == phase else found, percent))
    with listener(hook):
        yield


@contextmanager
def listener(hook):
    previous = getattr(_local, "hook", None)
    _local.hook = hook
    try:
        yield
    finally:
        _local.hook = previous
