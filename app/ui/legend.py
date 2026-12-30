"""Legenda da planta: material (cor e ícone) e tipo de ligação."""
from ..i18n import tr
from . import draw, theme
from .icons import pixmap


def legend(scene, data, items, colours, x, y) -> None:
    for row, item in enumerate(sorted(items, key=data.item_name)):
        line, fluid = y + 24 * row, data.is_fluid(item)
        path = [(x, line), (x + 30, line)]
        if fluid:
            draw.pipe(scene, path, colours[item])
        else:
            draw.polyline(scene, path, colours[item])
        draw.icon(scene, pixmap(data, item, 22), x + 46, line)
        label = f"{data.item_name(item)} ({'pipe' if fluid else 'belt'})"
        text = draw.text(scene, label, x + 160, line, 11)
        text.setPos(x + 62, text.y())
    end = y + 24 * len(items)
    draw.polyline(scene, [(x, end), (x + 30, end)], theme.MUTED, True)
    note = draw.text(scene, tr("Tracejado: lift entre andares"), x + 160, end, 11)
    note.setPos(x + 62, note.y())
    draw.box(scene, x + 10, end + 19, 10, 10, theme.MUTED, theme.BG, 2, 2)
    marks = tr("Lift: ▲/▼ e andar de destino; «de N»: chega do andar N; sem texto: só passa")
    text = draw.text(scene, marks, x + 160, end + 24, 11)
    text.setPos(x + 62, text.y())
