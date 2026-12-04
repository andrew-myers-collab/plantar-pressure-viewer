"""Read layout and frame CSV files. Parsing is lenient so that checks can report defects."""
import csv
from dataclasses import dataclass

from .layout import Sensor

LAYOUT_HEADER = ["sensor", "side", "region", "x_mm", "y_mm", "area_mm2"]


@dataclass
class Frames:
    times: list      # int ms, one per row
    names: list      # sensor column names in file order
    columns: dict    # name -> list of float kPa


def _num(text, conv, path, line, what):
    try:
        return conv(text.strip())
    except ValueError:
        raise ValueError(f"{path}: line {line}: bad number in {what}: {text!r}") from None


def read_layout(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        header = next(reader, None)
        if header is None or [h.strip() for h in header] != LAYOUT_HEADER:
            raise ValueError(f"{path}: layout header must be {','.join(LAYOUT_HEADER)}")
        out = []
        for row in reader:
            line = reader.line_num
            if not row:
                continue
            if len(row) != 6:
                raise ValueError(f"{path}: line {line}: expected 6 fields")
            out.append(Sensor(row[0].strip(), row[1].strip(), row[2].strip(),
                              _num(row[3], float, path, line, "x_mm"),
                              _num(row[4], float, path, line, "y_mm"),
                              _num(row[5], float, path, line, "area_mm2")))
        return out


def read_frames(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        header = next(reader, None)
        if not header or header[0].strip() != "t_ms":
            raise ValueError(f"{path}: first column must be t_ms")
        names = [h.strip() for h in header[1:]]
        times = []
        cols = {n: [] for n in names}
        for row in reader:
            line = reader.line_num
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(f"{path}: line {line}: expected {len(header)} fields")
            times.append(_num(row[0], int, path, line, "t_ms"))
            for n, v in zip(names, row[1:]):
                cols[n].append(_num(v, float, path, line, n))
        return Frames(times, names, cols)
