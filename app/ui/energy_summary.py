"""Resumo do modo Energia, com os mesmos cartões e painéis do modo Produtos."""
from .. import formatting
from ..i18n import tr
from .summary_view import SummaryView
from .widgets import append, clear, label


class EnergySummary(SummaryView):
    def empty(self):
        clear(self.body)          # o EnergyPanel preenche-o logo com os valores dos geradores

    def show_energy(self, power, grid, inputs: dict, waste: dict, shards: int, notes: list,
                    plan=None, built=None):
        """power/grid em MW; sem plan e built (antes de Calcular) só há os geradores."""
        clear(self.body)
        mw = lambda value: f"{formatting.number(value, 1)} MW"
        totals = [(tr("Produção dos geradores"), mw(power)), (tr("Produção na rede"), mw(grid))]
        if plan:
            totals += [(tr("Consumo da cadeia de combustível"), mw(plan.power)),
                       (tr("Saldo para a rede"), mw(float(grid) - plan.power))]
        elif shards:
            totals.append((tr("Power shards"), str(shards)))
        self._stats(totals)
        if plan:
            net = plan.network
            self._stats([(tr("Máquinas"), str(net.count("machine"))),
                         (tr("Andares"), str(len(built.plant.floors))),
                         (tr("Splitters"), str(net.count("splitter"))),
                         (tr("Mergers"), str(net.count("merger"))),
                         (tr("Pipeline Junctions"), str(net.count("pipe_junction"))),
                         (tr("Power shards"), str(built.shards))])
            warnings = plan.warnings + built.plant.warnings
            if warnings:
                self._panel(tr("Avisos"), [(None, w, "") for w in warnings])
        if inputs:
            self._panel(tr("Consumo"), self._items(inputs))
        if waste:
            self._panel(tr("Resíduos"), self._items(waste))
        if plan:
            self._factory(plan, built)
        for note in notes:
            append(self.body, label(note, "muted"))

    def _factory(self, plan, built):
        data, production = self.data, plan.production
        if production.raw:
            self._panel(tr("Entradas da fábrica"), self._items(production.raw))
        waste = {i for g in plan.groups if not g.recipe for i in g.outputs}   # já têm painel
        surplus = {i: v for i, v in production.surplus.items() if i not in waste}
        if surplus:
            self._panel(tr("Excedentes"), self._items(surplus))
        rows = []
        for group in plan.groups:
            name = f"{group.count} x {data.building_name(group.building)}"
            if group.recipe:
                name += f" ({data.recipes[group.recipe].name})"
            clocks = " / ".join(sorted({formatting.percent(c) for c in group.clocks}))
            rows.append((group.building, name, clocks))
        self._panel(tr("Máquinas"), rows)
        self._panel(tr("Materiais de construção (aproximados)"),
                    [(i, data.item_name(i), str(a)) for i, a in built.materials.items()])
