import unittest

from plantar_pressure_viewer import io, metrics, steps, symmetry
from tests.helpers import ASYM, EVEN, LAYOUT


def region_rows(path):
    lay = io.read_layout(LAYOUT)
    fr = io.read_frames(path)
    st = steps.detect(fr, lay)
    return metrics.compute(fr, lay, st, 100.0, "region")


def mean_of(rows, region):
    return [r for r in rows if r["kind"] == "mean" and r["region"] == region][0]


class SymmetryTests(unittest.TestCase):
    def test_si_sign(self):
        self.assertGreater(symmetry.si(100.0, 110.0), 0)  # right larger
        self.assertLess(symmetry.si(110.0, 100.0), 0)

    def test_si_even_trial(self):
        rows, _ = symmetry.compute(region_rows(EVEN))
        self.assertAlmostEqual(mean_of(rows, "met1")["si_pct"], 2.53, places=2)

    def test_si_asym_trial(self):
        rows, _ = symmetry.compute(region_rows(ASYM))
        self.assertAlmostEqual(mean_of(rows, "met1")["si_pct"], -26.09, places=2)

    def test_zero_sum_gives_na(self):
        self.assertIsNone(symmetry.si(0.0, 0.0))
        self.assertIsNone(symmetry.si(None, 3.0))

    def test_unequal_step_counts_stp004(self):
        rr = [r for r in region_rows(EVEN) if not (r["side"] == "R" and r["step"] == 4)]
        rows, findings = symmetry.compute(rr)
        self.assertIn("STP004", [f.id for f in findings])
        self.assertEqual(len([r for r in rows if r["kind"] == "pair" and r["region"] == "met1"]), 3)

    def test_asy001_only_above_limit(self):
        rows, findings = symmetry.compute(region_rows(ASYM), "pp", 10.0)
        self.assertEqual([r["region"] for r in rows if r["flag"]], ["met1"])
        self.assertEqual([f.id for f in findings], ["ASY001"])
        _, findings = symmetry.compute(region_rows(ASYM), "pp", 30.0)
        self.assertEqual(findings, [])
        _, findings = symmetry.compute(region_rows(EVEN), "pp", 10.0)
        self.assertEqual(findings, [])

    def test_mean_text_line(self):
        rows, _ = symmetry.compute(region_rows(ASYM))
        self.assertIn("met1  mean SI -26.1%  ASY001", symmetry.mean_text(rows))

    def test_pti_fa_metric_runs(self):
        rows, _ = symmetry.compute(region_rows(EVEN), "pti_fa")
        self.assertTrue(all(r["si_pct"] is not None for r in rows if r["kind"] == "mean"))


if __name__ == "__main__":
    unittest.main()
