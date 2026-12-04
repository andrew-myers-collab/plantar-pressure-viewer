"""Sensor layout model."""
from dataclasses import dataclass

SIDES = ("L", "R")
REGIONS = ("heel", "midfoot", "met1", "met2_3", "met4_5", "hallux", "toes2_5")


@dataclass(frozen=True)
class Sensor:
    sensor: str
    side: str
    region: str
    x_mm: float
    y_mm: float
    area_mm2: float


def unique(sensors):
    """Return sensors without repeated IDs. The first one wins."""
    seen = set()
    out = []
    for s in sensors:
        if s.sensor not in seen:
            seen.add(s.sensor)
            out.append(s)
    return out


def side_sensors(sensors, side, columns=None):
    """Sensors of one side. Keep only IDs in `columns` when given."""
    return [s for s in unique(sensors)
            if s.side == side and (columns is None or s.sensor in columns)]
