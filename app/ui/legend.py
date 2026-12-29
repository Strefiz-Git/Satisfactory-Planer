"""Legenda da planta: material (cor e ícone) e tipo de ligação."""
from . import draw, theme
from .icons import pixmap


def legend(scene, data, items, colours, x, y) -> None:
    for row, item in enumerate(sorted(items, key=data.item_name)):
        line, fluid = y + 22 * row, data.is_fluid(item)
        path = [(x, line), (x + 30, line)]
        if fluid:
            draw.pipe(scene, path, colours[item])
        else:
            draw.polyline(scene, path, colours[item])
        draw.icon(scene, pixmap(data, item, 16), x + 44, line)
        label = f"{data.item_name(item)} ({'pipe' if fluid else 'belt'})"
        text = draw.text(scene, label, x + 160, line, 11)
        text.setPos(x + 58, text.y())
    end = y + 22 * len(items)
    draw.polyline(scene, [(x, end), (x + 30, end)], theme.MUTED, True)
    note = draw.text(scene, "Tracejado: lift entre andares", x + 160, end, 11)
    note.setPos(x + 58, note.y())
