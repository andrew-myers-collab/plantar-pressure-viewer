import os
import tempfile
from pathlib import Path

from plantar_pressure_viewer.io import Frames
from plantar_pressure_viewer.layout import Sensor

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
LAYOUT = str(SAMPLES / "layout.csv")
EVEN = str(SAMPLES / "walk_even.csv")
ASYM = str(SAMPLES / "walk_asym.csv")
DEF_LAYOUT = str(SAMPLES / "defects" / "layout.csv")
DEF_FRAMES = str(SAMPLES / "defects" / "frames.csv")


def write_tmp(text):
    """Write text to a temp file and return its path. The caller need not delete it."""
    fd, path = tempfile.mkstemp(suffix=".csv")
    with os.fdopen(fd, "w", newline="\n") as fh:
        fh.write(text)
    return path


def one_side(values, area=100.0, side="L", region="heel"):
    """One sensor, 10 ms frames. `values` is the pressure list in kPa."""
    sensors = [Sensor("S1", side, region, 10.0, 10.0, area)]
    frames = Frames(list(range(0, 10 * len(values), 10)), ["S1"], {"S1": list(values)})
    return frames, sensors


def pulse(n_loaded, p=300.0, lead=3, tail=3):
    """Zeros, then n_loaded frames at p kPa (30 N on 100 mm2), then zeros."""
    return [0.0] * lead + [p] * n_loaded + [0.0] * tail
