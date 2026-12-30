"""Porque não há solução: que recurso falta nos nodes e quanto (sem Qt)."""
from .. import formatting
from ..i18n import tr
from .production import solve, supply_limits

WATER = "Desc_Water_C"


def explain(data, targets: dict, options, nodes: list, inverse: bool) -> str | None:
    """Mensagem com o que falta, ou None se o problema não for dos nodes."""
    if not nodes:
        return None
    limits = supply_limits(data, nodes)
    try:
        if inverse:
            return _missing_nodes(data, targets, options, limits)
        # o mesmo cálculo, mas deixando ir buscar o mínimo possível além dos nodes
        found = solve(data, targets, options, nodes, relax=True)
    except ValueError:
        return None                      # mesmo sem limites não há solução
    lines = []
    for item, limit in limits.items():
        needed = found.raw.get(item, 0)
        if needed > limit:
            fluid = data.is_fluid(item)
            lines.append(tr("- {item}: precisas de {needed}, os nodes dão {limit}, faltam {missing}.",
                            item=data.item_name(item), needed=formatting.rate(needed, fluid),
                            limit=formatting.rate(limit, fluid),
                            missing=formatting.rate(needed - limit, fluid)))
    if not lines:
        return None
    return "\n".join([tr("Os nodes não chegam para o que pediste:"), *lines,
                      tr("Acrescenta nodes, sobe o clock ou o miner, ou reduz a quantidade.")])


def _missing_nodes(data, targets, options, limits) -> str | None:
    """No modo inverso as quantidades são proporções: só interessa o que não tem node."""
    raw = solve(data, targets, options).raw
    names = [data.item_name(i) for i, amount in raw.items()
             if amount > 0 and i not in limits and i != WATER]
    if not names:
        return None
    return tr("No modo inverso só se usa o que vem dos nodes, e falta um node de: {names}.",
              names=", ".join(sorted(names)))
