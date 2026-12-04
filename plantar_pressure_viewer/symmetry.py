"""Left/right symmetry index per region and step pair."""
from .checks import Finding, stp004
from .layout import REGIONS

KEY = {"pp": "pp", "pti": "pti", "pti_fa": "pti_fa"}
UNIT = {"pp": "kPa", "pti": "kPa*s", "pti_fa": "kPa*s"}


def si(x_left, x_right):
    """SI % = (XR - XL) / (0.5 * (XR + XL)) * 100. None when undefined."""
    if x_left is None or x_right is None:
        return None
    total = x_right + x_left
    if total == 0:
        return None
    return (x_right - x_left) / (0.5 * total) * 100.0


def compute(region_rows, metric="pp", limit=10.0):
    """Return (rows, findings). `region_rows` come from metrics.compute(by='region')."""
    key = KEY[metric]
    val = {(r["side"], r["step"], r["group"]): r[key] for r in region_rows}
    n_left = len({r["step"] for r in region_rows if r["side"] == "L"})
    n_right = len({r["step"] for r in region_rows if r["side"] == "R"})
    findings = stp004(n_left, n_right)
    regions = [g for g in REGIONS if any(r["group"] == g for r in region_rows)]
    rows = []
    for g in regions:
        sis = []
        for k in range(1, min(n_left, n_right) + 1):
            xl, xr = val.get(("L", k, g)), val.get(("R", k, g))
            v = si(xl, xr)
            rows.append({"kind": "pair", "region": g, "pair": k, "x_left": xl,
                         "x_right": xr, "si_pct": v, "flag": ""})
            if v is not None:
                sis.append(v)
        mean = sum(sis) / len(sis) if sis else None
        flag = "ASY001" if mean is not None and abs(mean) > limit else ""
        rows.append({"kind": "mean", "region": g, "pair": "", "x_left": None,
                     "x_right": None, "si_pct": mean, "flag": flag})
        if flag:
            findings.append(Finding("ASY001", "warning",
                                    f"region {g}: mean SI {mean:+.1f}% is beyond the limit of {limit:.1f}%"))
    return rows, findings


def _f(v, nd=1):
    return "n/a" if v is None else f"{v:.{nd}f}"


def _si(v):
    return "n/a" if v is None else f"{v + 0.0:+.1f}%"


def mean_text(rows, metric="pp"):
    lines = [f"Mean SI, metric {metric}"]
    for r in rows:
        if r["kind"] == "mean":
            line = f"{r['region']}  mean SI {_si(r['si_pct'])}"
            if r["flag"]:
                line += f"  {r['flag']}"
            lines.append(line)
    return "\n".join(lines)


def text(rows, metric="pp"):
    unit = UNIT[metric]
    lines = [f"SI per step pair, metric {metric} (positive = right larger)"]
    for r in rows:
        if r["kind"] == "pair":
            lines.append(f"{r['region']:<8}  pair {r['pair']}  L {_f(r['x_left'])} {unit}  "
                         f"R {_f(r['x_right'])} {unit}  SI {_si(r['si_pct'])}")
    lines.append(mean_text(rows, metric))
    return "\n".join(lines)


CSV_FIELDS = ["kind", "region", "pair", "x_left", "x_right", "si_pct", "flag"]


def csv_rows(rows):
    return [{"kind": r["kind"], "region": r["region"], "pair": r["pair"],
             "x_left": _f(r["x_left"]) if r["x_left"] is not None else "n/a" if r["kind"] == "pair" else "",
             "x_right": _f(r["x_right"]) if r["x_right"] is not None else "n/a" if r["kind"] == "pair" else "",
             "si_pct": _f(r["si_pct"]), "flag": r["flag"]} for r in rows]


def json_rows(rows):
    return [dict(r) for r in rows]
