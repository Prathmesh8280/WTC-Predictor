"""Command-line interface.

    python -m wtc standings                     # table as of the data snapshot
    python -m wtc fixtures                      # remaining fixtures
    python -m wtc scenario scenarios/india_5_0.yaml
    python -m wtc scenario FILE --rankings rankings.yaml --method match --json

The data directory is found automatically in a source checkout or an editable
install; otherwise pass --data or set $WTC_DATA_DIR.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .data_loader import find_data_dir, load_dataset
from .qualification import DEFAULT_MAX_COMBINATIONS, evaluate
from .report import render_fixtures, render_text, to_json
from .scenario import apply_scenario, load_scenario
from .yamlio import load_yaml


def _load_rankings(path: str | None) -> dict[str, int] | None:
    if not path:
        return None
    raw = load_yaml(path) or {}
    return {str(k).upper(): int(v) for k, v in (raw.get("rankings") or raw).items()}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="wtc", description="WTC 2025-27 qualification engine")
    p.add_argument("--data", default=None, help="data directory (default: $WTC_DATA_DIR or ./data)")
    sub = p.add_subparsers(dest="cmd", required=True)

    for name in ("standings", "scenario"):
        sp = sub.add_parser(name)
        if name == "scenario":
            sp.add_argument("file", help="scenario YAML file")
        sp.add_argument("--rankings", help="YAML of ICC Test ranking positions (tie-break 3)")
        sp.add_argument(
            "--max-combinations",
            type=int,
            default=DEFAULT_MAX_COMBINATIONS,
            help="largest number of series-level combinations enumerated exactly "
            f"(default {DEFAULT_MAX_COMBINATIONS:,}); above it, conservative bounds are used",
        )
        sp.add_argument(
            "--method",
            choices=("series", "match", "bounds"),
            help="force a qualification method instead of choosing automatically",
        )
        sp.add_argument("--json", action="store_true")
    sub.add_parser("fixtures")
    sim = sub.add_parser("simulate", help="Phase 2 probability forecast and JSON export")
    sim.add_argument("--n", type=int, default=100_000, help="Monte Carlo seasons (default 100,000)")
    sim.add_argument("--seed", type=int, default=20261226)
    sim.add_argument("--out", default="results", help="output directory (default results/)")
    sim.add_argument("--repo-url", default="github.com/Prathmesh8280/WTC-Predictor")
    ph3 = sub.add_parser("phase3", help="Phase 3: match impact, pathways, rivals, rooting guide, benchmark")
    ph3.add_argument("--original", default="results/forecast_2026-12-26.json",
                     help="preserved pre-Boxing Day forecast to compare against")
    ph3.add_argument("--out", default="results/phase3-analysis.json")
    ph3.add_argument("--mc", type=int, default=100_000, help="Monte Carlo seasons per cross-check")
    ph3.add_argument("--boot", type=int, default=100, help="bootstrap refits for parameter uncertainty")
    st = sub.add_parser("story", help="Phase 4: data for the roadmap video and LinkedIn post")
    st.add_argument("--phase3", default="results/phase3-analysis.json")
    st.add_argument("--repo-url", default="github.com/Prathmesh8280/WTC-Predictor")
    vid = sub.add_parser("video-data", help="write the video's JSON from a saved forecast")
    vid.add_argument("forecast", help="e.g. results/forecast_2026-12-26.json")
    vid.add_argument("--out", default="video/data/simulation-results.json")
    vid.add_argument("--repo-url", default="github.com/Prathmesh8280/WTC-Predictor")

    a = p.parse_args(argv)
    if a.cmd == "video-data":  # needs no dataset: everything is in the saved forecast
        import json

        from .forecast import write_video

        full = json.loads(Path(a.forecast).read_text(encoding="utf-8"))
        print(f"wrote {write_video(full, Path(a.out), a.repo_url)}")
        return 0

    try:
        ds = load_dataset(Path(a.data) if a.data else find_data_dir())
    except FileNotFoundError as e:
        print(str(e), file=sys.stderr)
        return 2

    if a.cmd == "fixtures":
        print(render_fixtures(ds.fixtures))
        return 0

    if a.cmd == "simulate":
        from .forecast import default_history, run, write  # needs numpy/scipy

        hist = (Path(a.data) / "historical" / "tests.csv") if a.data else default_history()
        full = run(ds, hist, n=a.n, seed=a.seed)
        for path in write(full, Path(a.out), a.repo_url):
            print(f"wrote {path}")
        return 0

    if a.cmd == "phase3":
        from . import phase3
        from .forecast import default_history

        hist = (Path(a.data) / "historical" / "tests.csv") if a.data else default_history()
        full = phase3.run(ds, hist, Path(a.original), mc_n=a.mc, n_boot=a.boot)
        print(f"wrote {phase3.write(full, Path(a.out))}")
        return 0

    if a.cmd == "story":
        from . import story
        from .forecast import default_history

        hist = (Path(a.data) / "historical" / "tests.csv") if a.data else default_history()
        data = story.build(ds, hist, Path(a.phase3), a.repo_url)
        for p in story.write(data, Path("results/phase4-story.json"), Path("video/data/roadmap.json")):
            print(f"wrote {p}")
        return 0

    matches = ds.matches
    title = f"WTC 2025-27 standings - {ds.standings_meta.get('as_of', '')}"
    if a.cmd == "scenario":
        sc = load_scenario(a.file)
        matches = apply_scenario(matches, sc)
        title = f"WTC 2025-27 standings - scenario: {sc.name}"

    ev = evaluate(
        ds.series,
        matches,
        _load_rankings(a.rankings),
        max_combinations=a.max_combinations,
        method=a.method,
    )
    if a.json:
        print(to_json(ev, ds.warnings))
    else:
        print(render_text(ev, title))
        for w in ds.warnings:
            print(f"Data note: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
