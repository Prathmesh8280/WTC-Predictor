"""Command-line interface.

    python -m wtc standings                     # table as of the data snapshot
    python -m wtc fixtures                      # remaining fixtures
    python -m wtc scenario scenarios/india_5_0.yaml
    python -m wtc scenario FILE --rankings rankings.yaml --exact-limit 12 --json
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

from .data_loader import DATA_DIR, load_dataset
from .qualification import DEFAULT_EXACT_LIMIT, evaluate
from .report import render_fixtures, render_text, to_json
from .scenario import apply_scenario, load_scenario


def _load_rankings(path: str | None) -> dict[str, int] | None:
    if not path:
        return None
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    return {str(k).upper(): int(v) for k, v in (raw.get("rankings") or raw).items()}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="wtc", description="WTC 2025-27 qualification engine")
    p.add_argument("--data", default=str(DATA_DIR), help="data directory")
    sub = p.add_subparsers(dest="cmd", required=True)

    for name in ("standings", "scenario"):
        sp = sub.add_parser(name)
        if name == "scenario":
            sp.add_argument("file", help="scenario YAML file")
        sp.add_argument("--rankings", help="YAML of ICC Test ranking positions (tie-break 3)")
        sp.add_argument("--exact-limit", type=int, default=DEFAULT_EXACT_LIMIT)
        sp.add_argument("--json", action="store_true")
    sub.add_parser("fixtures")

    a = p.parse_args(argv)
    ds = load_dataset(Path(a.data))

    if a.cmd == "fixtures":
        print(render_fixtures(ds.fixtures))
        return 0

    matches = ds.matches
    title = f"WTC 2025-27 standings - {ds.standings_meta.get('as_of', '')}"
    if a.cmd == "scenario":
        sc = load_scenario(a.file)
        matches = apply_scenario(matches, sc)
        title = f"WTC 2025-27 standings - scenario: {sc.name}"

    ev = evaluate(ds.series, matches, _load_rankings(a.rankings), a.exact_limit)
    print(to_json(ev) if a.json else render_text(ev, title))
    return 0


if __name__ == "__main__":
    sys.exit(main())
