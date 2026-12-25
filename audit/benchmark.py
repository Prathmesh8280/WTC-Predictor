"""Timings for the qualification methods (validation report, section 7).

    python audit/benchmark.py            # the live data, plus smaller cut-downs
    python audit/benchmark.py --full     # also time the match-level reference

The match-level reference rebuilds the whole table for every combination, so it is
only timed on cut-down datasets unless --full is given.
"""

from __future__ import annotations

import argparse
import time

from wtc.data_loader import load_dataset
from wtc.qualification import evaluate
from wtc.scenario import Scenario, apply_scenario


def timed(fn):
    t = time.perf_counter()
    out = fn()
    return out, time.perf_counter() - t


def cut_down(ds, keep: int):
    """Leave only the first `keep` fixtures open; draw the rest."""
    fixtures = sorted(ds.fixtures, key=lambda m: (m.start, m.match_id))
    fixed = {m.match_id: "draw" for m in fixtures[keep:]}
    return apply_scenario(ds.matches, Scenario(outcomes=fixed))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--full", action="store_true", help="also time match-level on all 17")
    a = p.parse_args()

    ds = load_dataset()
    print(f"{'open':>5}{'series combos':>15}{'match combos':>16}{'series (s)':>12}{'match (s)':>12}")
    for keep in (4, 6, 8, 10, 17):
        ms = cut_down(ds, keep) if keep < 17 else ds.matches
        ev, t_series = timed(lambda: evaluate(ds.series, ms, method="series"))
        t_match = None
        if keep <= 8 or a.full:
            _, t_match = timed(lambda: evaluate(ds.series, ms, method="match"))
        print(
            f"{keep:>5}{ev.series_combinations:>15,}{ev.combinations:>16,}"
            f"{t_series:>12.2f}{('%.2f' % t_match) if t_match else '-':>12}"
        )


if __name__ == "__main__":
    main()
