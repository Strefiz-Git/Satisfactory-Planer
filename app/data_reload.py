"""Depois de importar dados novos: o que o projeto aberto usa e deixou de existir (sem Qt)."""
from .i18n import tr


def prune(data, project) -> list:
    """Tira do projeto o que os dados já não têm e diz o quê."""
    removed = []
    items, resources = set(data.producible_items()), set(data.resources())
    alternates = {recipe.key for recipe in data.alternates()}

    def keep(values, known, what, key):
        for value in values:
            if key(value) not in known:
                removed.append(f"{what}: {key(value)}")
        return [value for value in values if key(value) in known]

    project.targets = keep(project.targets, items, tr("Produto"), lambda t: t.item)
    project.nodes = keep(project.nodes, resources, tr("Node"), lambda n: n.resource)
    project.options.alternates = keep(project.options.alternates, alternates,
                                      tr("Receita alternativa"), lambda key: key)
    return removed
