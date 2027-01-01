"""Exporta o plano e a checklist em texto simples."""
from . import checklist as lists
from . import formatting
from .i18n import tr


def summary_lines(data, plan, checklist) -> list:
    lines = [tr("Energia: {power} MW", power=formatting.number(plan.power, 1)),
             f"Power shards: {checklist.shards}    Somersloops: {checklist.sloops}",
             tr("Cruzamentos de belts na planta: {count}", count=checklist.plant.crossings),
             "", tr("Recursos") + ":"]
    for item, value in plan.production.raw.items():
        lines.append(f"  {data.item_name(item)}: {formatting.rate(value, data.is_fluid(item))}")
    lines.append(tr("Produção") + ":")
    for item, value in plan.production.targets.items():
        lines.append(f"  {data.item_name(item)}: {formatting.rate(value, data.is_fluid(item))}")
    lines.append(tr("Máquinas") + ":")
    for group in plan.groups:
        clocks = ", ".join(sorted({formatting.percent(c) for c in group.clocks}))
        lines.append(tr("  {count} x {building} ({recipe}) a {clocks}", count=group.count,
                        building=data.building_name(group.building),
                        recipe=data.recipes[group.recipe].name, clocks=clocks))
    lines.append(tr("Materiais de construção (aproximados)") + ":")
    for item, amount in sorted(checklist.materials.items(), key=lambda p: data.item_name(p[0])):
        lines.append(f"  {data.item_name(item)}: {amount}")
    warnings = plan.warnings + checklist.plant.warnings
    if warnings:
        lines += ["", tr("Avisos") + ":", *(f"  {w}" for w in warnings)]
    return lines


def as_text(data, project, plan, checklist) -> str:
    lines = [project.name, "", *summary_lines(data, plan, checklist)]
    for floor, sections in lists.tree(checklist):
        lines += ["", tr("Andar {n}", n=floor + 1)]
        for section, groups in sections:
            lines.append(f"  {tr(section)}")
            for group, steps in groups:
                indent = "    "
                if group is not None:
                    lines.append(indent + lists.group_title(checklist, section, steps))
                    indent += "  "
                lines += [f"{indent}[{'x' if key in project.checked else ' '}] {text}"
                          for key, text in steps]
    return "\n".join(lines) + "\n"
