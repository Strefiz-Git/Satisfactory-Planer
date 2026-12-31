"""Escolha entre os dois layouts da planta: o atual e o dos splitters mais cedo.

Ordem: 1) só um cumpre os limites; 2) um não é pior em nada e é melhor em algo;
3) a «Prioridade da planta»; 4) continua empatado: fica o atual.
"""
CRITERIA = ("belts", "crossings", "depth", "lifts")    # em todos, menos é melhor


def metrics(plant) -> dict:
    return {"belts": round(sum(b.length for b in plant.belts), 1),
            "crossings": plant.crossings,
            "depth": sum(deep for _, deep in plant.floors),
            "lifts": sum(1 for b in plant.belts if b.lift)}


def within(plant, max_depth: int, max_floors: int, max_width: int) -> bool:
    """Cumpre os limites pedidos (0: sem limite)."""
    return ((max_floors <= 0 or len(plant.floors) <= max_floors)
            and all((max_width <= 0 or wide <= max_width) and (max_depth <= 0 or deep <= max_depth)
                    for wide, deep in plant.floors))


def prefers_early(current: dict, early: dict, priority: str, current_ok=True,
                  early_ok=True) -> bool:
    """True se o layout dos splitters mais cedo deve substituir o atual."""
    if current_ok != early_ok:
        return early_ok
    better = any(early[c] < current[c] for c in CRITERIA)
    worse = any(early[c] > current[c] for c in CRITERIA)
    if not (better and worse):
        return better
    return priority in CRITERIA and early[priority] < current[priority]
