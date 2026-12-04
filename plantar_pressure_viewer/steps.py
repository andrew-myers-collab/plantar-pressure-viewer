"""Step detection from total force per side."""
from dataclasses import dataclass

from .layout import SIDES, side_sensors

SHORT_MS = 200.0
LONG_MS = 2000.0


@dataclass
class Step:
    side: str
    number: object   # int for complete steps, None for excluded steps
    first: int       # first loaded frame index
    last: int        # last loaded frame index
    start_ms: int
    end_ms: int
    ct_ms: float
    peak_n: float
    status: str      # ok, clipped, short, long


def side_force(frames, sensors):
    """Total force in N per frame. F_i = p_i * a_i * 0.001 (kPa * mm2 = mN)."""
    cols = [(frames.columns[s.sensor], s.area_mm2) for s in sensors]
    return [sum(c[i] * a for c, a in cols) / 1000.0 for i in range(len(frames.times))]


def detect(frames, layout, rate=100.0, threshold=20.0):
    steps = []
    n = len(frames.times)
    frame_ms = 1000.0 / rate
    for side in SIDES:
        force = side_force(frames, side_sensors(layout, side, frames.columns))
        runs = []
        i = 0
        while i < n:
            if force[i] >= threshold:
                j = i
                while j + 1 < n and force[j + 1] >= threshold:
                    j += 1
                runs.append((i, j))
                i = j + 1
            else:
                i += 1
        number = 0
        for first, last in runs:
            t0, t1 = frames.times[first], frames.times[last]
            ct = (t1 - t0) + frame_ms
            if first == 0 or last == n - 1:
                status = "clipped"
            elif ct < SHORT_MS:
                status = "short"
            elif ct > LONG_MS:
                status = "long"
            else:
                status = "ok"
            num = None
            if status == "ok":
                number += 1
                num = number
            steps.append(Step(side, num, first, last, t0, t1, ct,
                              max(force[first:last + 1]), status))
    return steps


def complete(steps, side=None):
    return [s for s in steps if s.status == "ok" and (side is None or s.side == side)]


def text(steps):
    lines = []
    for s in steps:
        num = "-" if s.number is None else str(s.number)
        lines.append(f"{s.side}  step {num}  start {s.start_ms} ms  end {s.end_ms} ms  "
                     f"CT {s.ct_ms:.1f} ms  peak {s.peak_n:.1f} N  {s.status}")
    return "\n".join(lines)


def csv_rows(steps):
    return [{"side": s.side, "step": "" if s.number is None else s.number,
             "start_ms": s.start_ms, "end_ms": s.end_ms, "ct_ms": f"{s.ct_ms:.1f}",
             "peak_n": f"{s.peak_n:.1f}", "status": s.status} for s in steps]


def json_rows(steps):
    return [{"side": s.side, "step": s.number, "start_ms": s.start_ms, "end_ms": s.end_ms,
             "ct_ms": s.ct_ms, "peak_n": s.peak_n, "status": s.status} for s in steps]
