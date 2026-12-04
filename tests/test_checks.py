import unittest

from plantar_pressure_viewer import checks, io
from plantar_pressure_viewer.io import Frames
from plantar_pressure_viewer.layout import Sensor

LAY = [Sensor("A", "L", "heel", 0, 0, 100.0)]


def ids(findings):
    return [f.id for f in findings]


class CheckTests(unittest.TestCase):
    def test_log001(self):
        fr = Frames([0, 10, 10, 20], ["A"], {"A": [0.0] * 4})
        self.assertEqual(ids(checks.check_frames(fr, LAY)), ["LOG001"])

    def test_log002(self):
        fr = Frames([0, 10, 40, 50], ["A"], {"A": [0.0] * 4})
        self.assertEqual(ids(checks.check_frames(fr, LAY)), ["LOG002"])
        fr = Frames([0, 10, 21, 30], ["A"], {"A": [0.0] * 4})  # 10% tolerance
        self.assertEqual(checks.check_frames(fr, LAY), [])

    def test_log003(self):
        fr = Frames([0, 10], ["A"], {"A": [0.0, -5.0]})
        f = checks.check_frames(fr, LAY)
        self.assertEqual(ids(f), ["LOG003"])
        self.assertEqual(f[0].severity, "error")

    def test_log004_keeps_value(self):
        fr = Frames([0, 10], ["A"], {"A": [0.0, 1500.0]})
        f = checks.check_frames(fr, LAY)
        self.assertEqual(ids(f), ["LOG004"])
        self.assertEqual(f[0].severity, "warning")
        self.assertEqual(fr.columns["A"], [0.0, 1500.0])

    def test_log005(self):
        fr = Frames([0, 10], ["A", "Z"], {"A": [0.0, 0.0], "Z": [0.0, 0.0]})
        self.assertEqual(ids(checks.check_frames(fr, LAY)), ["LOG005"])
        fr = Frames([0, 10], [], {})
        self.assertEqual(ids(checks.check_frames(fr, LAY)), ["LOG005"])

    def test_defect_files_list_every_id(self):
        from tests.helpers import DEF_FRAMES, DEF_LAYOUT
        from plantar_pressure_viewer import steps
        lay = io.read_layout(DEF_LAYOUT)
        fr = io.read_frames(DEF_FRAMES)
        found = set(ids(checks.run_all(lay, fr, steps.detect(fr, lay))))
        want = {"LAY001", "LOG001", "LOG002", "LOG003", "LOG004", "LOG005", "STP001", "STP002", "STP004"}
        self.assertEqual(found, want)


if __name__ == "__main__":
    unittest.main()
