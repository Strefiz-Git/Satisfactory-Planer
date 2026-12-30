"""Exporta o plano e a checklist em texto simples."""
from . import formatting


def summary_lines(data, plan, checklist) -> list:
    lines = [f"Energia: {formatting.number(plan.power, 1)} MW",
             f"Power shards: {checklist.shards}    Somersloops: {checklist.sloops}",
             f"Cruzamentos de belts na planta: {checklist.plant.crossings}", "", "Recursos:"]
    for item, value in plan.production.raw.items():
        lines.append(f"  {data.item_name(item)}: {formatting.rate(value, data.is_fluid(item))}")
    lines.append("Produção:")
    for item, value in plan.production.targets.items():
        lines.append(f"  {data.item_name(item)}: {formatting.rate(value, data.is_fluid(item))}")
    lines.append("Máquinas:")
    for group in plan.groups:
        clocks = ", ".join(sorted({formatting.percent(c) for c in group.clocks}))
        lines.append(f"  {group.count} x {data.building_name(group.building)} "
                     f"({data.recipes[group.recipe].name}) a {clocks}")
    lines.append("Materiais de construção (aproximados):")
    for item, amount in sorted(checklist.materials.items(), key=lambda p: data.item_name(p[0])):
        lines.append(f"  {data.item_name(item)}: {amount}")
    warnings = plan.warnings + checklist.plant.warnings
    if warnings:
        lines += ["", "Avisos:", *(f"  {w}" for w in warnings)]
    return lines


def as_text(data, project, plan, checklist) -> str:
    lines = [project.name, "", *summary_lines(data, plan, checklist)]
    section = None
    for key, title, text in checklist.steps:
        if title != section:
            section = title
            lines += ["", title]
        lines.append(f"  [{'x' if key in project.checked else ' '}] {text}")
    return "\n".join(lines) + "\n"
