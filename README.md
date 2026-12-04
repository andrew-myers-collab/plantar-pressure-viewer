# plantar-pressure-viewer

[![ci](https://github.com/andrew-myers-collab/plantar-pressure-viewer/actions/workflows/ci.yml/badge.svg)](https://github.com/andrew-myers-collab/plantar-pressure-viewer/actions/workflows/ci.yml)

> **Not a medical device.** This is a signal-processing demonstration. It gives no diagnosis, no risk score, and no clinical thresholds. It makes no health claims (see the FDA general wellness guidance in the references).

In-shoe pressure insoles write long frame logs that are hard to read without vendor software, and the common step metrics (peak pressure, pressure-time integral) are computed in different ways by different tools. This tool reads a synthetic frame log and a sensor layout, finds each step, computes peak pressure, two stated pressure-time integrals, contact area, and a left/right symmetry index per step and foot region, and draws an SVG heat map. Python standard library only.

## Quick start

```
python -m unittest discover -s tests -t .
python -m plantar_pressure_viewer metrics --frames samples/walk_asym.csv --layout samples/layout.csv
python -m plantar_pressure_viewer heatmap --metric pp --step mean --frames samples/walk_asym.csv --layout samples/layout.csv --out demo/heatmap_pp.svg
```

Commands (all take `--frames`, `--layout`, `--rate` (default 100 Hz), `--force-threshold` (default 20.0 N), `--format text|csv|json`, `--out FILE`):

- `steps`: one row per detected step with status `ok`, `clipped`, `short`, or `long`.
- `metrics [--by step|region|sensor]`: PP, PTI, PTI_fa, contact area per complete step. Text output ends with the mean SI block.
- `symmetry [--metric pp|pti|pti_fa] [--si-limit PCT]`: SI per region and step pair, mean SI, ASY001 flags.
- `heatmap --metric pp|pti --step N|mean --out FILE.svg`: one SVG, both feet.
- `check`: findings only.

Exit codes: 0 no error, 1 any finding of severity error, 2 usage or file error. When a file has error findings, the other commands print the findings to stderr and exit 1 without computing.

## Input formats

Layout CSV: `sensor,side,region,x_mm,y_mm,area_mm2`. `side` is `L` or `R`. `region` is one of `heel`, `midfoot`, `met1`, `met2_3`, `met4_5`, `hallux`, `toes2_5`. The x and y values are drawing coordinates of the sensor center (origin top left, y down), already placed for each foot. The tool does not mirror.

Frames CSV: `t_ms,<sensor>,<sensor>,...`. One column per layout sensor, values in kPa, one row per sample.

## Formulas

| Name | Formula | Unit |
|---|---|---|
| Sensor force F_i | p_i x a_i x 0.001 | N (kPa x mm2 = mN) |
| Contact time CT | (last t_ms - first t_ms) + 1000 / rate | ms |
| Peak pressure PP_i | max over step frames of p_i(k) | kPa |
| Region PP | max of PP_i over the region sensors | kPa |
| PTI_i | sum over step frames of p_i(k) x dt, dt = 1 / rate | kPa*s |
| Region PTI | max of PTI_i over the region sensors | kPa*s |
| Contact area A_r | sum of a_i where PP_i >= 10.0 kPa | mm2 (printed as cm2) |
| FTI_r | sum_k (sum_i p_i(k) x a_i) x dt | kPa*mm2*s |
| PTI_fa | FTI_r / A_r (n/a when A_r = 0) | kPa*s |
| SI | (X_R - X_L) / (0.5 x (X_R + X_L)) x 100 | % |

A step is a maximal run of frames where the total force of one foot is at least the threshold. A step that touches the first or last frame is `clipped`. CT below 200 ms is `short`. CT above 2000 ms is `long`. These three are left out of all metrics. Steps are numbered per side, counting complete steps only. Left step k pairs with right step k.

## Why two PTI values

PTI (sensor sum) takes the largest per-sensor integral of pressure over time. It is one sensor's value. PTI_fa integrates force over the whole region and divides by the contact area, so it is an area-weighted average over the region. The two answer different questions and differ when the load is spread unevenly. A sum of peak pressure x time is not a true integral; the PTI_fa concept follows Melai et al. (2011).

## Checks

| ID | Severity | Meaning |
|---|---|---|
| LAY001 | error | duplicate sensor ID |
| LAY002 | error | area_mm2 <= 0 |
| LAY003 | error | unknown side or region |
| LOG001 | error | t_ms not strictly increasing |
| LOG002 | error | sample interval differs from 1000 / rate by more than 10% |
| LOG003 | error | negative pressure |
| LOG004 | warning | pressure above 1200.0 kPa (value kept) |
| LOG005 | error | frame column with no layout sensor, or layout sensor with no column |
| STP001 | info | clipped step, left out |
| STP002 | warning | contact time below 200 ms, left out |
| STP003 | warning | contact time above 2000 ms, left out |
| STP004 | warning | unequal complete-step counts, extra steps dropped |
| ASY001 | warning | mean SI beyond `--si-limit` for a region |

The default SI limit of 10.0% has no clinical meaning. It is a plain display limit.

## Sample output

`python -m plantar_pressure_viewer metrics --frames samples/walk_asym.csv --layout samples/layout.csv` prints 56 rows (4 steps x 2 feet x 7 regions) and the mean SI block. First rows and the end:

```
L  step 1  region heel      PP  350.0 kPa  PTI  65.7 kPa*s  PTI_fa  62.9 kPa*s  area  2.00 cm2
L  step 1  region midfoot   PP  150.0 kPa  PTI  28.6 kPa*s  PTI_fa  25.8 kPa*s  area  2.00 cm2
L  step 1  region met1      PP  520.0 kPa  PTI  99.2 kPa*s  PTI_fa  99.2 kPa*s  area  1.00 cm2
...
R  step 1  region met1      PP  400.0 kPa  PTI  76.3 kPa*s  PTI_fa  76.3 kPa*s  area  1.00 cm2
...
Mean SI, metric pp
heel  mean SI +0.0%
midfoot  mean SI +0.0%
met1  mean SI -26.1%  ASY001
met2_3  mean SI +0.0%
met4_5  mean SI +0.0%
hallux  mean SI +0.0%
toes2_5  mean SI +0.0%
```

Heat map of mean PP from `walk_asym.csv` (left met1 is the largest value):

![Mean peak pressure heat map](demo/heatmap_pp.svg)

## Design notes

- Rectangle rule: PTI sums p x dt over the step frames. The expected reference value (R step 1, met1, 400 kPa half-sine at 100 Hz) is 76.32 kPa*s from the discrete sum, not 76.39 from the continuous integral.
- No interpolation between sensors and no smoothing.
- 10 kPa contact rule: a sensor counts as in contact when its PP is at least 10.0 kPa. This is this tool's own choice.
- Steps are paired by order, not by time.
- Fixed color stops: nine viridis-like stops, index = min(8, floor(v / v_max x 9)), v_max taken over both feet. Zero sensors are white with a grey stroke. SVG output has no timestamps and fixed number format, so it is reproducible.
- SVG uses only SVG 1.1 elements (`svg`, `rect`, `text`, `g`).
- `tools/gen_samples.py` writes all samples without random numbers. `samples/defects/` plants one case of each check ID except LAY002, LAY003, STP003 (those are covered by unit tests).

## Limits

- One sampling rate per file.
- No calibration: input must already be in kPa.
- No center-of-pressure path and no gait events other than foot contact and foot off.
- Pairing is by step order, not by time.
- No live capture and no vendor file formats.

## References

- Melai T. et al., "Calculation of plantar pressure time integral, an alternative approach", Gait & Posture 34(3):379-383, 2011, doi:10.1016/j.gaitpost.2011.06.005.
- Robinson R.O., Herzog W., Nigg B.M., "Use of force platform variables to quantify the effects of chiropractic manipulation on gait symmetry", J Manipulative Physiol Ther 10:172-176, 1987.
- Cavanagh P.R., Ulbrecht J.S., "Clinical plantar pressure measurement in diabetes: rationale and methodology", The Foot 4:123-135, 1994. Background on PP and regional masks; the region names here are generic.
- W3C, Scalable Vector Graphics (SVG) 1.1 (Second Edition). SVG 2 is a Candidate Recommendation Snapshot dated 06 October 2026.
- U.S. FDA, "General Wellness: Policy for Low Risk Devices", final guidance, January 2026 (docket FDA-2014-N-1039). Cited only to explain why the tool makes no health claims. The tool claims no regulatory status.

All data is synthetic.
