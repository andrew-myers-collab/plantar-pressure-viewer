import io as stdio
import os
import tempfile
import unittest
import xml.etree.ElementTree as ET
from contextlib import redirect_stderr, redirect_stdout

from plantar_pressure_viewer import cli, io, svg
from tests.helpers import ASYM, DEF_FRAMES, DEF_LAYOUT, EVEN, LAYOUT

NS = "{http://www.w3.org/2000/svg}"


def heatmap(frames=ASYM, metric="pp", step="mean"):
    path = os.path.join(tempfile.mkdtemp(), "h.svg")
    code = cli.main(["heatmap", "--frames", frames, "--layout", LAYOUT, "--metric", metric,
                     "--step", step, "--out", path])
    with open(path, encoding="utf-8") as fh:
        return code, fh.read()


def quiet(argv):
    with redirect_stdout(stdio.StringIO()) as out, redirect_stderr(stdio.StringIO()):
        code = cli.main(argv)
    return code, out.getvalue()


class SvgCliTests(unittest.TestCase):
    def test_svg_parses(self):
        code, text = heatmap()
        self.assertEqual(code, 0)
        root = ET.fromstring(text)
        self.assertEqual(root.tag, NS + "svg")
        self.assertIn("Synthetic data. Not for clinical use.", text)

    def test_rect_count(self):
        _, text = heatmap()
        rects = ET.fromstring(text).findall(f".//{NS}rect")
        self.assertEqual(len(rects), 24 + 9)

    def test_max_sensor_top_color(self):
        _, text = heatmap(step="1")
        fills = [r.get("fill") for r in ET.fromstring(text).iter(NS + "rect")]
        self.assertIn("#fde725", fills[:24])
        # L05 is the max in the asym trial (520 kPa)
        first = ET.fromstring(text).findall(f".//{NS}rect")[4]
        self.assertEqual(first.get("fill"), "#fde725")

    def test_zero_sensor_white_with_stroke(self):
        lay = io.read_layout(LAYOUT)
        out = svg.render(lay, {"L01": 10.0}, "PP", "kPa")
        rects = ET.fromstring(out).findall(f".//{NS}rect")
        self.assertEqual(rects[1].get("fill"), "#ffffff")
        self.assertIsNotNone(rects[1].get("stroke"))

    def test_color_index_bins(self):
        self.assertEqual(svg.color(355.0, 400.0), svg.STOPS[7])
        self.assertEqual(svg.color(400.0, 400.0), svg.STOPS[8])

    def test_identical_output_two_runs(self):
        self.assertEqual(heatmap()[1], heatmap()[1])

    def test_no_timestamp_or_foreign_elements(self):
        _, text = heatmap()
        tags = {e.tag.replace(NS, "") for e in ET.fromstring(text).iter()}
        self.assertLessEqual(tags, {"svg", "g", "rect", "text"})

    def test_exit_0_on_even(self):
        code, out = quiet(["metrics", "--frames", EVEN, "--layout", LAYOUT])
        self.assertEqual(code, 0)
        self.assertEqual(len([ln for ln in out.splitlines() if "region" in ln]), 56)

    def test_exit_1_on_defects(self):
        code, _ = quiet(["check", "--frames", DEF_FRAMES, "--layout", DEF_LAYOUT])
        self.assertEqual(code, 1)
        code, _ = quiet(["metrics", "--frames", DEF_FRAMES, "--layout", DEF_LAYOUT])
        self.assertEqual(code, 1)

    def test_exit_0_check_even(self):
        self.assertEqual(quiet(["check", "--frames", EVEN, "--layout", LAYOUT])[0], 0)

    def test_exit_2_missing_file_and_usage(self):
        self.assertEqual(quiet(["steps", "--frames", "nope.csv", "--layout", LAYOUT])[0], 2)
        self.assertEqual(quiet(["steps"])[0], 2)
        self.assertEqual(quiet(["heatmap", "--frames", EVEN, "--layout", LAYOUT])[0], 2)
        self.assertEqual(quiet(["heatmap", "--frames", EVEN, "--layout", LAYOUT, "--step", "9",
                                "--out", os.path.join(tempfile.mkdtemp(), "x.svg")])[0], 2)

    def test_demo_exit_0_with_asy001(self):
        code, out = quiet(["metrics", "--frames", ASYM, "--layout", LAYOUT])
        self.assertEqual(code, 0)
        self.assertIn("met1  mean SI -26.1%  ASY001", out)
        self.assertIn("PP  400.0 kPa  PTI  76.3 kPa*s", out)

    def test_symmetry_command_exit_0(self):
        code, out = quiet(["symmetry", "--frames", ASYM, "--layout", LAYOUT])
        self.assertEqual(code, 0)
        self.assertEqual(out.count("ASY001"), 1)

    def test_steps_command_rows(self):
        code, out = quiet(["steps", "--frames", EVEN, "--layout", LAYOUT])
        self.assertEqual(code, 0)
        self.assertEqual(len(out.splitlines()), 8)

    def test_json_format(self):
        import json
        code, out = quiet(["symmetry", "--frames", EVEN, "--layout", LAYOUT, "--format", "json"])
        self.assertEqual(code, 0)
        self.assertTrue(json.loads(out))


if __name__ == "__main__":
    unittest.main()
