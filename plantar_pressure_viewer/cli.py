"""Command line interface. Exit codes: 0 ok, 1 error finding, 2 usage or file error."""
import argparse
import csv
import io as stdio
import json
import sys

from . import checks, io, metrics, steps as steps_mod, svg, symmetry
from .layout import unique


def _common():
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("--frames", required=True, help="frame log CSV")
    p.add_argument("--layout", required=True, help="sensor layout CSV")
    p.add_argument("--rate", type=float, default=100.0, help="sample rate in Hz (default 100)")
    p.add_argument("--force-threshold", type=float, default=20.0, help="loaded threshold in N (default 20.0)")
    p.add_argument("--format", choices=["text", "csv", "json"], default="text")
    p.add_argument("--out", help="write output to this file")
    return p


def _parser():
    parser = argparse.ArgumentParser(prog="plantar_pressure_viewer",
                                     description="Step metrics, symmetry, and heat maps from synthetic insole logs. Not a medical device.")
    sub = parser.add_subparsers(dest="command", required=True)
    c = _common()
    sub.add_parser("steps", parents=[c], help="list detected steps")
    m = sub.add_parser("metrics", parents=[c], help="PP, PTI, PTI_fa, contact area per step")
    m.add_argument("--by", choices=["step", "region", "sensor"], default="region")
    s = sub.add_parser("symmetry", parents=[c], help="left/right symmetry index")
    s.add_argument("--metric", choices=["pp", "pti", "pti_fa"], default="pp")
    s.add_argument("--si-limit", type=float, default=10.0)
    h = sub.add_parser("heatmap", parents=[c], help="write an SVG heat map")
    h.add_argument("--metric", choices=["pp", "pti"], default="pp")
    h.add_argument("--step", default="mean", help="step number or mean")
    sub.add_parser("check", parents=[c], help="print data findings only")
    return parser


def _emit(args, content):
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content if content.endswith("\n") or not content else content + "\n")
    elif content:
        print(content)


def _csv(fields, rows):
    buf = stdio.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue().rstrip("\n")


def _format(args, text, csv_fields, csv_rows, json_rows):
    if args.format == "csv":
        return _csv(csv_fields, csv_rows)
    if args.format == "json":
        return json.dumps(json_rows, indent=2)
    return text


def _findings_out(args, findings):
    if args.format == "json":
        return json.dumps([f.__dict__ for f in findings], indent=2)
    if args.format == "csv":
        return _csv(["id", "severity", "message"], [f.__dict__ for f in findings])
    return checks.text(findings)


def _heat_values(args, frames, layout, steps):
    vals = metrics.sensor_values(frames, layout, steps, args.rate)
    idx = 0 if args.metric == "pp" else 1
    out = {}
    for side in ("L", "R"):
        per_step = vals[side]
        if args.step == "mean":
            chosen = list(per_step.values())
        else:
            try:
                n = int(args.step)
            except ValueError:
                raise ValueError(f"--step must be a number or mean, not {args.step!r}") from None
            if n not in per_step:
                raise ValueError(f"side {side} has no complete step {n}")
            chosen = [per_step[n]]
        if not chosen:
            raise ValueError(f"side {side} has no complete step")
        for sensor in chosen[0]:
            out[sensor] = sum(c[sensor][idx] for c in chosen) / len(chosen)
    return out


def run(args):
    layout = io.read_layout(args.layout)
    frames = io.read_frames(args.frames)
    steps = steps_mod.detect(frames, layout, args.rate, args.force_threshold)
    findings = checks.run_all(layout, frames, steps, args.rate)
    bad = checks.has_error(findings)

    if args.command == "check":
        _emit(args, _findings_out(args, findings))
        return 1 if bad else 0
    if bad:
        print(checks.text(findings), file=sys.stderr)
        print("Errors found. Fix the input files or run the check command.", file=sys.stderr)
        return 1
    if findings:
        print(checks.text(findings), file=sys.stderr)

    if args.command == "steps":
        _emit(args, _format(args, steps_mod.text(steps), list(steps_mod.csv_rows(steps)[0]) if steps else ["side"],
                            steps_mod.csv_rows(steps), steps_mod.json_rows(steps)))
    elif args.command == "metrics":
        rows = metrics.compute(frames, layout, steps, args.rate, args.by)
        text = metrics.text(rows)
        if args.format == "text":
            region_rows = rows if args.by == "region" else metrics.compute(frames, layout, steps, args.rate, "region")
            si_rows, _ = symmetry.compute(region_rows, "pp", 10.0)
            text += "\n\n" + symmetry.mean_text(si_rows, "pp")
        _emit(args, _format(args, text, metrics.CSV_FIELDS, metrics.csv_rows(rows), metrics.json_rows(rows)))
    elif args.command == "symmetry":
        region_rows = metrics.compute(frames, layout, steps, args.rate, "region")
        rows, sym_findings = symmetry.compute(region_rows, args.metric, args.si_limit)
        text = symmetry.text(rows, args.metric)
        extra = [f for f in sym_findings if f.id != "ASY001"]
        if extra:
            print(checks.text(extra), file=sys.stderr)
        _emit(args, _format(args, text, symmetry.CSV_FIELDS, symmetry.csv_rows(rows), symmetry.json_rows(rows)))
    elif args.command == "heatmap":
        if not args.out:
            raise ValueError("heatmap needs --out FILE.svg")
        values = _heat_values(args, frames, layout, steps)
        name, units = ("PP", "kPa") if args.metric == "pp" else ("PTI", "kPa*s")
        _emit(args, svg.render(unique(layout), values, name, units))
    return 0


def main(argv=None):
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else 2
    try:
        return run(args)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
