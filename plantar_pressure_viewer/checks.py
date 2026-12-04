"""Data checks. Each finding has an ID, a severity, and a message."""
from dataclasses import dataclass

from .layout import REGIONS, SIDES

SATURATION_KPA = 1200.0
INTERVAL_TOL = 0.10


@dataclass(frozen=True)
class Finding:
    id: str
    severity: str  # error, warning, info
    message: str


def check_layout(layout):
    out = []
    seen = set()
    dup = set()
    for s in layout:
        if s.sensor in seen and s.sensor not in dup:
            dup.add(s.sensor)
            out.append(Finding("LAY001", "error", f"duplicate sensor ID {s.sensor}"))
        seen.add(s.sensor)
        if s.area_mm2 <= 0:
            out.append(Finding("LAY002", "error", f"sensor {s.sensor}: area_mm2 {s.area_mm2} is not positive"))
        if s.side not in SIDES:
            out.append(Finding("LAY003", "error", f"sensor {s.sensor}: unknown side {s.side!r}"))
        if s.region not in REGIONS:
            out.append(Finding("LAY003", "error", f"sensor {s.sensor}: unknown region {s.region!r}"))
    return out


def check_frames(frames, layout, rate=100.0):
    out = []
    t = frames.times
    expect = 1000.0 / rate
    for i in range(1, len(t)):
        d = t[i] - t[i - 1]
        if d <= 0:
            out.append(Finding("LOG001", "error", f"row {i + 2}: t_ms {t[i]} does not increase after {t[i - 1]}"))
        elif abs(d - expect) > INTERVAL_TOL * expect:
            out.append(Finding("LOG002", "error", f"row {i + 2}: interval {d} ms, expected {expect:g} ms"))
    ids = {s.sensor for s in layout}
    for name in frames.names:
        col = frames.columns[name]
        for i, v in enumerate(col):
            if v < 0:
                out.append(Finding("LOG003", "error", f"row {i + 2}: sensor {name} has negative pressure {v}"))
            elif v > SATURATION_KPA:
                out.append(Finding("LOG004", "warning", f"row {i + 2}: sensor {name} pressure {v} kPa above {SATURATION_KPA:g} (kept)"))
        if name not in ids:
            out.append(Finding("LOG005", "error", f"frame column {name} has no layout sensor"))
    names = set(frames.names)
    for s in layout:
        if s.sensor not in names:
            out.append(Finding("LOG005", "error", f"layout sensor {s.sensor} has no frame column"))
    return out


def check_steps(steps):
    out = []
    for s in steps:
        where = f"side {s.side}, {s.start_ms}-{s.end_ms} ms"
        if s.status == "clipped":
            out.append(Finding("STP001", "info", f"{where}: step touches the file edge, left out"))
        elif s.status == "short":
            out.append(Finding("STP002", "warning", f"{where}: contact time {s.ct_ms:.1f} ms is below 200 ms, left out"))
        elif s.status == "long":
            out.append(Finding("STP003", "warning", f"{where}: contact time {s.ct_ms:.1f} ms is above 2000 ms, left out"))
    return out


def stp004(n_left, n_right):
    if n_left == n_right:
        return []
    extra = abs(n_left - n_right)
    side = "R" if n_right > n_left else "L"
    return [Finding("STP004", "warning", f"{extra} extra {side} step(s) dropped (L {n_left}, R {n_right})")]


def run_all(layout, frames, steps, rate=100.0):
    from .steps import complete
    return (check_layout(layout) + check_frames(frames, layout, rate) + check_steps(steps)
            + stp004(len(complete(steps, "L")), len(complete(steps, "R"))))


def has_error(findings):
    return any(f.severity == "error" for f in findings)


def text(findings):
    return "\n".join(f"{f.id}  {f.severity}  {f.message}" for f in findings)
