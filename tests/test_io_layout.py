import unittest

from plantar_pressure_viewer import checks, io
from tests.helpers import LAYOUT, EVEN, write_tmp
from plantar_pressure_viewer.layout import Sensor

HEAD = "sensor,side,region,x_mm,y_mm,area_mm2\n"


class IoLayoutTests(unittest.TestCase):
    def test_layout_reads(self):
        lay = io.read_layout(LAYOUT)
        self.assertEqual(len(lay), 24)
        self.assertEqual(lay[4].region, "met1")
        self.assertEqual(lay[4].area_mm2, 100.0)

    def test_frames_read(self):
        fr = io.read_frames(EVEN)
        self.assertEqual(fr.times[0], 0)
        self.assertEqual(len(fr.names), 24)
        self.assertEqual(len(fr.columns["R05"]), len(fr.times))
        self.assertEqual(max(fr.columns["R05"]), 400.0)

    def test_bad_number(self):
        p = write_tmp("t_ms,S1\n0,1.0\n10,abc\n")
        with self.assertRaises(ValueError):
            io.read_frames(p)

    def test_missing_t_ms_column(self):
        p = write_tmp("time,S1\n0,1.0\n")
        with self.assertRaises(ValueError):
            io.read_frames(p)

    def test_lay001_duplicate(self):
        lay = [Sensor("A", "L", "heel", 0, 0, 100.0), Sensor("A", "L", "met1", 5, 5, 100.0)]
        self.assertEqual([f.id for f in checks.check_layout(lay)], ["LAY001"])

    def test_lay002_area(self):
        p = write_tmp(HEAD + "A,L,heel,0,0,0.0\n")
        ids = [f.id for f in checks.check_layout(io.read_layout(p))]
        self.assertEqual(ids, ["LAY002"])

    def test_lay003_side_and_region(self):
        p = write_tmp(HEAD + "A,X,heel,0,0,100\nB,L,ankle,0,0,100\n")
        ids = [f.id for f in checks.check_layout(io.read_layout(p))]
        self.assertEqual(ids, ["LAY003", "LAY003"])

    def test_sample_layout_clean(self):
        self.assertEqual(checks.check_layout(io.read_layout(LAYOUT)), [])


if __name__ == "__main__":
    unittest.main()
