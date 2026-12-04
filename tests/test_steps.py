import unittest

from plantar_pressure_viewer import steps
from tests.helpers import one_side, pulse


def run(values, **kw):
    fr, lay = one_side(values)
    return steps.detect(fr, lay, **kw)


class StepTests(unittest.TestCase):
    def test_threshold_edge_inclusive(self):
        # 200 kPa x 100 mm2 = exactly 20.0 N
        st = run([0.0] * 3 + [200.0] * 25 + [0.0] * 3)
        self.assertEqual(len(st), 1)
        self.assertEqual(st[0].status, "ok")
        st = run([0.0] * 3 + [199.9] * 25 + [0.0] * 3)
        self.assertEqual(st, [])

    def test_contact_time_formula(self):
        st = run(pulse(25))
        self.assertEqual(st[0].start_ms, 30)
        self.assertEqual(st[0].end_ms, 270)
        self.assertEqual(st[0].ct_ms, 250.0)  # (270 - 30) + 10

    def test_contact_time_uses_rate(self):
        fr, lay = one_side(pulse(25))
        st = steps.detect(fr, lay, rate=50.0)
        self.assertEqual(st[0].ct_ms, 260.0)  # 240 + 20

    def test_clipped_at_start(self):
        st = run([300.0] * 10 + [0.0] * 3)
        self.assertEqual(st[0].status, "clipped")
        self.assertIsNone(st[0].number)

    def test_clipped_at_end(self):
        st = run([0.0] * 3 + [300.0] * 10)
        self.assertEqual(st[0].status, "clipped")

    def test_short(self):
        st = run(pulse(12))  # CT 120 ms
        self.assertEqual(st[0].status, "short")
        st = run(pulse(20))  # CT 200 ms is not short
        self.assertEqual(st[0].status, "ok")

    def test_long(self):
        st = run(pulse(201))  # CT 2010 ms
        self.assertEqual(st[0].status, "long")
        st = run(pulse(200))  # CT 2000 ms is not long
        self.assertEqual(st[0].status, "ok")

    def test_numbering_skips_excluded(self):
        vals = pulse(25) + pulse(12) + pulse(25)
        st = run(vals)
        self.assertEqual([s.status for s in st], ["ok", "short", "ok"])
        self.assertEqual([s.number for s in st], [1, None, 2])
        self.assertEqual(len(steps.complete(st)), 2)

    def test_force_unit_conversion(self):
        fr, lay = one_side([100.0, 50.0], area=100.0)
        self.assertEqual(steps.side_force(fr, lay), [10.0, 5.0])  # kPa x mm2 / 1000 = N

    def test_peak_force(self):
        st = run([0.0] * 3 + [300.0] * 12 + [600.0] + [300.0] * 12 + [0.0] * 3)
        self.assertEqual(st[0].peak_n, 60.0)


if __name__ == "__main__":
    unittest.main()
