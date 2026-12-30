"""Power Shards dos extratores (os das máquinas vêm nos grupos de produção)."""
from math import ceil

from . import rules

# Nos poços o overclock faz-se no Pressurizer, que a app não modela.
WELL = "Build_FrackingExtractor_C"


def needed(clock) -> int:
    """Shards para um clock (1 = 100 %): um por cada 50 pontos acima de 100."""
    return max(0, ceil((clock - 1) * 2))


def extractors(net) -> int:
    return sum(needed(n.clock) for n in net.nodes.values()
               if n.kind == "source" and n.building and n.building != WELL)


def well_overclocked(net) -> bool:
    return any(n.building == WELL and n.clock > 1 for n in net.nodes.values())
