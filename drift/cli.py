"""Command line: compare two snapshots of the same dataset."""

import argparse
import json
import sys

from .report import build_report


def load(path):
    with open(path, encoding="utf-8") as handle:
        raw = json.load(handle)
    if not isinstance(raw, list):
        raise SystemExit("%s must hold a JSON list of records" % path)
    return raw


def cmd_report(args):
    report = build_report(
        load(args.before),
        load(args.after),
        null_jump=args.null_jump,
        distinct_jump=args.distinct_jump,
    )
    print(report.describe())
    return 1 if report.of("breaking") else 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="schema-drift-report",
        description="Report what changed about a dataset's shape between two snapshots.",
    )
    subs = parser.add_subparsers(dest="command", required=True)
    report = subs.add_parser("report", help="compare two snapshots")
    report.add_argument("--before", required=True)
    report.add_argument("--after", required=True)
    report.add_argument("--null-jump", type=float, default=0.2)
    report.add_argument("--distinct-jump", type=float, default=3.0)
    report.set_defaults(func=cmd_report)
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
