"""Peak pressure, pressure-time integrals, and contact area per complete step."""
from .layout import REGIONS, SIDES, side_sensors
from .steps import complete

CONTACT_KPA = 10.0
LABEL = {"step": "foot", "region": "region", "sensor": "sensor"}


def group_stats(frames, sensors, first, last, dt):
    """Metrics for one group of sensors over frames first..last (inclusive)."""
    pp = pti = 0.0
    area = 0.0
    fti = 0.0  # kPa*mm2*s
    for s in sensors:
        col = frames.columns[s.sensor][first:last + 1]
        pp_i = max(col)
        pp = max(pp, pp_i)
        pti = max(pti, sum(col) * dt)
        if pp_i >= CONTACT_KPA:
            area += s.area_mm2
        fti += sum(p * s.area_mm2 for p in col) * dt
    pti_fa = fti / area if area > 0 else None
    return {"pp": pp, "pti": pti, "pti_fa": pti_fa, "area_mm2": area}


def _groups(sensors, by):
    if by == "step":
        return [("all", sensors)]
    if by == "sensor":
        return [(s.sensor, [s]) for s in sensors]
    out = []
    for r in REGIONS:
        members = [s for s in sensors if s.region == r]
        if members:
            out.append((r, members))
    return out


def compute(frames, layout, steps, rate=100.0, by="region"):
    dt = 1.0 / rate
    rows = []
    for side in SIDES:
        sensors = side_sensors(layout, side, frames.columns)
        for st in complete(steps, side):
            for name, members in _groups(sensors, by):
                r = group_stats(frames, members, st.first, st.last, dt)
                r.update(side=side, step=st.number, by=by, group=name)
                rows.append(r)
    return rows


def sensor_values(frames, layout, steps, rate=100.0):
    """{side: {step: {sensor: (pp, pti)}}} for complete steps."""
    dt = 1.0 / rate
    out = {}
    for side in SIDES:
        sensors = side_sensors(layout, side, frames.columns)
        out[side] = {}
        for st in complete(steps, side):
            vals = {}
            for s in sensors:
                col = frames.columns[s.sensor][st.first:st.last + 1]
                vals[s.sensor] = (max(col), sum(col) * dt)
            out[side][st.number] = vals
    return out


def _f(v, nd):
    return "n/a" if v is None else f"{v:.{nd}f}"


def text(rows):
    lines = []
    for r in rows:
        lines.append(f"{r['side']}  step {r['step']}  {LABEL[r['by']]} {r['group']:<8}  "
                     f"PP  {r['pp']:.1f} kPa  PTI  {r['pti']:.1f} kPa*s  "
                     f"PTI_fa  {_f(r['pti_fa'], 1)} kPa*s  area  {r['area_mm2'] / 100:.2f} cm2")
    return "\n".join(lines)


CSV_FIELDS = ["side", "step", "by", "group", "pp_kpa", "pti_kpas", "pti_fa_kpas", "area_cm2"]


def csv_rows(rows):
    return [{"side": r["side"], "step": r["step"], "by": r["by"], "group": r["group"],
             "pp_kpa": f"{r['pp']:.1f}", "pti_kpas": f"{r['pti']:.1f}",
             "pti_fa_kpas": _f(r["pti_fa"], 1), "area_cm2": f"{r['area_mm2'] / 100:.2f}"}
            for r in rows]


def json_rows(rows):
    return [{"side": r["side"], "step": r["step"], "by": r["by"], "group": r["group"],
             "pp_kpa": r["pp"], "pti_kpas": r["pti"], "pti_fa_kpas": r["pti_fa"],
             "area_cm2": r["area_mm2"] / 100} for r in rows]
