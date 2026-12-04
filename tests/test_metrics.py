import csv
import io as stdio
import json
import unittest
from contextlib import redirect_stdout

from plantar_pressure_viewer import cli, io, metrics, steps
from plantar_pressure_viewer.io import Frames
from plantar_pressure_viewer.layout import Sensor
from tests.helpers import EVEN, LAYOUT, one_side, pulse


def sample_rows(by="region"):
    lay = io.read_layout(LAYOUT)
    fr = io.read_frames(EVEN)
    st = steps.detect(fr, lay)
    return metrics.compute(fr, lay, st, 100.0, by)


def pick(rows, side, step, group):
    return [r for r in rows if r["side"] == side and r["step"] == step and r["group"] == group][0]


class MetricsTests(unittest.TestCase):
    def test_reference_pp(self):
        self.assertEqual(pick(sample_rows(), "R", 1, "met1")["pp"], 400.0)

    def test_reference_pti(self):
        # discrete sum 0.01 * sum_{k=0..30} 400 sin(pi k / 30)
        self.assertAlmostEqual(pick(sample_rows(), "R", 1, "met1")["pti"], 76.32, places=2)

    def test_region_pp_is_max_of_sensors(self):
        r = pick(sample_rows(), "R", 1, "heel")
        s = {x["group"]: x for x in sample_rows("sensor") if x["side"] == "R" and x["step"] == 1}
        self.assertEqual(r["pp"], max(s["R01"]["pp"], s["R02"]["pp"]))
        self.assertGreater(s["R01"]["pp"], s["R02"]["pp"])

    def test_region_pti_is_max_of_sensor_pti(self):
        rows = sample_rows("sensor")
        s = {x["group"]: x for x in rows if x["side"] == "R" and x["step"] == 1}
        r = pick(sample_rows(), "R", 1, "heel")
        self.assertEqual(r["pti"], max(s["R01"]["pti"], s["R02"]["pti"]))

    def test_contact_area_rule_at_10_kpa(self):
        fr = Frames([0, 10], ["A", "B", "C"], {"A": [10.0, 0.0], "B": [9.9, 0.0], "C": [10.1, 0.0]})
        sens = [Sensor("A", "L", "heel", 0, 0, 100.0), Sensor("B", "L", "heel", 0, 0, 50.0),
                Sensor("C", "L", "heel", 0, 0, 25.0)]
        g = metrics.group_stats(fr, sens, 0, 1, 0.01)
        self.assertEqual(g["area_mm2"], 125.0)  # A and C count, B does not

    def test_pti_fa_hand_value(self):
        fr = Frames([0, 10, 20], ["A", "B"], {"A": [100.0, 200.0, 100.0], "B": [40.0, 20.0, 5.0]})
        sens = [Sensor("A", "L", "heel", 0, 0, 100.0), Sensor("B", "L", "heel", 0, 0, 50.0)]
        g = metrics.group_stats(fr, sens, 0, 2, 0.01)
        # FTI = (12000 + 21000 + 10250) * 0.01 = 432.5 kPa*mm2*s; A = 150 mm2
        self.assertAlmostEqual(g["pti_fa"], 432.5 / 150.0, places=9)

    def test_pti_fa_na_at_zero_area(self):
        fr, sens = one_side([5.0, 5.0, 5.0])
        g = metrics.group_stats(fr, sens, 0, 2, 0.01)
        self.assertIsNone(g["pti_fa"])
        row = {"side": "L", "step": 1, "by": "region", "group": "heel", **g}
        self.assertIn("PTI_fa  n/a kPa*s", metrics.text([row]))

    def test_frames_outside_step_ignored(self):
        vals = [5000.0] + pulse(25, p=300.0, lead=3) + [0.0]
        fr, sens = one_side(vals)
        st = steps.detect(fr, sens)
        rows = metrics.compute(fr, sens, st)
        self.assertEqual(rows[0]["pp"], 300.0)  # the 5000 kPa frame is before the step

    def test_json_numbers_unrounded(self):
        data = metrics.json_rows(sample_rows())
        r = [x for x in data if x["side"] == "R" and x["step"] == 1 and x["group"] == "met1"][0]
        self.assertNotEqual(r["pti_kpas"], round(r["pti_kpas"], 1))
        self.assertNotEqual(r["pti_kpas"], round(r["pti_kpas"], 2))
        json.dumps(data)

    def test_csv_header(self):
        buf = stdio.StringIO()
        with redirect_stdout(buf):
            code = cli.main(["metrics", "--frames", EVEN, "--layout", LAYOUT, "--format", "csv"])
        self.assertEqual(code, 0)
        lines = buf.getvalue().splitlines()
        self.assertEqual(lines[0], "side,step,by,group,pp_kpa,pti_kpas,pti_fa_kpas,area_cm2")
        self.assertEqual(len(lines), 57)

    def test_by_step_and_sensor_counts(self):
        self.assertEqual(len(sample_rows("step")), 8)
        self.assertEqual(len(sample_rows("sensor")), 8 * 12)

    def test_text_row_form(self):
        line = metrics.text([pick(sample_rows(), "R", 1, "met1")])
        self.assertEqual(line, "R  step 1  region met1      PP  400.0 kPa  PTI  76.3 kPa*s  "
                               "PTI_fa  76.3 kPa*s  area  1.00 cm2")


if __name__ == "__main__":
    unittest.main()
