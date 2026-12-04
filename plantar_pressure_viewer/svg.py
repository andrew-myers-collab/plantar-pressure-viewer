"""SVG 1.1 heat map written as text. No timestamps; output is deterministic."""
from math import floor, sqrt
from xml.sax.saxutils import escape

STOPS = ["#440154", "#472d7b", "#3b528b", "#2c728e", "#21918c",
         "#28ae80", "#5ec962", "#addc30", "#fde725"]
WIDTH, HEIGHT = 400, 300
NOTICE = "Synthetic data. Not for clinical use."


def color(value, vmax):
    if value <= 0 or vmax <= 0:
        return "#ffffff"
    return STOPS[min(8, floor(value / vmax * 9))]


def render(sensors, values, metric_name, units):
    """`values` maps sensor ID to a number. Missing IDs count as 0."""
    vmax = max([values.get(s.sensor, 0.0) for s in sensors] + [0.0])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" '
           f'viewBox="0 0 {WIDTH} {HEIGHT}" font-family="sans-serif">']
    for side in ("L", "R"):
        group = [s for s in sensors if s.side == side]
        if not group:
            continue
        out.append(f'<g id="foot-{side}">')
        cx = sum(s.x_mm for s in group) / len(group)
        top = min(s.y_mm - sqrt(s.area_mm2) / 2 for s in group)
        out.append(f'<text x="{cx:.1f}" y="{top - 12:.1f}" font-size="14" text-anchor="middle">{side}</text>')
        for s in group:
            v = values.get(s.sensor, 0.0)
            side_mm = sqrt(s.area_mm2)
            stroke = ' stroke="#888888" stroke-width="0.5"' if v <= 0 else ""
            out.append(f'<rect x="{s.x_mm - side_mm / 2:.1f}" y="{s.y_mm - side_mm / 2:.1f}" '
                       f'width="{side_mm:.1f}" height="{side_mm:.1f}" fill="{color(v, vmax)}"{stroke}/>')
        out.append("</g>")
    out.append('<g id="legend">')
    for i, c in enumerate(STOPS):
        x = 10 + i * 30
        out.append(f'<rect x="{x:.1f}" y="250.0" width="30.0" height="10.0" fill="{c}"/>')
        out.append(f'<text x="{x:.1f}" y="272.0" font-size="7">{i * vmax / 9:.1f}</text>')
    out.append(f'<text x="10.0" y="284.0" font-size="8">{escape(metric_name)} ({escape(units)}), '
               f'scale max {vmax:.1f}</text>')
    out.append(f'<text x="10.0" y="296.0" font-size="8">{NOTICE}</text>')
    out.append("</g>")
    out.append("</svg>")
    return "\n".join(out) + "\n"
