"""Write the synthetic sample files. Stdlib only. No random numbers: output is reproducible."""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "samples")

# (region, x_mm, y_mm) for the left foot. The right foot is placed by x = 400 - x.
LEFT = [("heel", 90, 240), ("heel", 110, 240), ("midfoot", 75, 170), ("midfoot", 75, 195),
        ("met1", 130, 110), ("met2_3", 110, 100), ("met2_3", 90, 105),
        ("met4_5", 70, 115), ("met4_5", 55, 125), ("hallux", 135, 70),
        ("toes2_5", 110, 65), ("toes2_5", 90, 75)]
# (t0, D, P) per sensor index, relative to the start of the stance
SIGNAL = [(0, 300, 350), (0, 300, 320), (100, 300, 150), (100, 300, 120),
          (200, 300, 400), (200, 300, 250), (200, 300, 230),
          (200, 300, 200), (200, 300, 180), (350, 250, 300),
          (350, 250, 200), (350, 250, 160)]
NAMES = [f"{side}{i:02d}" for side in "LR" for i in range(1, 13)]


def layout_rows():
    rows = []
    for side in "LR":
        for i, (region, x, y) in enumerate(LEFT):
            xx = x if side == "L" else 400 - x
            rows.append(f"{side}{i + 1:02d},{side},{region},{xx:.1f},{y:.1f},100.0")
    return rows


def pressure(i, t_rel, left_met1):
    t0, d, p = SIGNAL[i]
    if i == 4 and left_met1 is not None:
        p = left_met1
    if t0 <= t_rel <= t0 + d:
        return p * math.sin(math.pi * (t_rel - t0) / d)
    return 0.0


def fmt(v):
    return repr(round(v, 4) + 0.0)


def frame_rows(stances, t_end, left_met1=None, extra=None):
    """stances: list of (side, start_ms). Returns list of [t, 24 values]."""
    rows = []
    for t in range(0, t_end + 1, 10):
        vals = [0.0] * 24
        for side, start in stances:
            base = 0 if side == "L" else 12
            for i in range(12):
                vals[base + i] += pressure(i, t - start, left_met1 if side == "L" else None)
        rows.append([t] + vals)
    return rows


def write(path, header, lines):
    with open(path, "w", newline="\n") as fh:
        fh.write(header + "\n")
        for ln in lines:
            fh.write(ln + "\n")


def trial(left_met1):
    stances = []
    for j in range(4):
        stances.append(("L", 500 + 1000 * j))
        stances.append(("R", 1000 + 1000 * j))
    return frame_rows(stances, 5100, left_met1)


def csv_line(row):
    return str(row[0]) + "," + ",".join(fmt(v) for v in row[1:])


def main():
    os.makedirs(os.path.join(OUT, "defects"), exist_ok=True)
    lay = layout_rows()
    write(os.path.join(OUT, "layout.csv"), "sensor,side,region,x_mm,y_mm,area_mm2", lay)
    hdr = "t_ms," + ",".join(NAMES)
    write(os.path.join(OUT, "walk_even.csv"), hdr, [csv_line(r) for r in trial(390.0)])
    write(os.path.join(OUT, "walk_asym.csv"), hdr, [csv_line(r) for r in trial(520.0)])

    # Defect files: layout with a repeated ID, frames with planted faults.
    write(os.path.join(OUT, "defects", "layout.csv"), "sensor,side,region,x_mm,y_mm,area_mm2",
          lay + ["L01,L,heel,90.0,240.0,100.0"])
    stances = [("L", -150), ("R", 400), ("L", 1500), ("R", 1900), ("L", 2500), ("R", 2900)]
    rows = frame_rows(stances, 4000, 390.0)
    for r in rows:
        if 1200 <= r[0] <= 1310:
            r[5] = 300.0                      # L05 pulse: 12 frames, 120 ms contact (STP002)
        if r[0] == 750:
            r[17] = 1500.0                    # R05 saturated (LOG004)
        if r[0] == 700:
            r[12] = -5.0                      # L12 negative (LOG003)
    # R12 is column 24; L12 is column 12.
    out = []
    for r in rows:
        if r[0] in (3810, 3820):
            continue                          # 30 ms gap (LOG002)
        out.append(csv_line(r) + ",0.0")      # extra column R99 (LOG005)
        if r[0] == 3700:
            out.append(csv_line(r) + ",0.0")  # repeated t_ms (LOG001)
    write(os.path.join(OUT, "defects", "frames.csv"), hdr + ",R99", out)


if __name__ == "__main__":
    main()
