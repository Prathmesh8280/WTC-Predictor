"""Independent exhaustive qualification analysis (audit tool; does NOT import the wtc package).

Reads data/*.yaml with PyYAML only, rebuilds the table from raw results with its own
arithmetic, and enumerates every combination of remaining results aggregated per series
(home wins, away wins, draws). Aggregation is exact for points, PCT, series wins and away
PCT, so the enumeration is exhaustive for W/D/L outcomes (ties and future deductions are
excluded, as in the engine's exact mode).

Usage:
    python audit/independent_exact.py                 # current state (26 Dec 2026)
    python audit/independent_exact.py IND-AUS=5-0-0   # constrain a series: home-away-draws
"""
from __future__ import annotations

import itertools
import sys
from math import factorial
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import yaml

DATA = Path(__file__).resolve().parents[1] / "data"
TEAMS = ["AUS", "BAN", "ENG", "IND", "NZ", "PAK", "SA", "SL", "WI"]


def load():
    rd = lambda f: yaml.safe_load((DATA / f).read_text(encoding="utf-8"))  # noqa: E731
    return rd("series.yaml")["series"], rd("results.yaml")["matches"], rd("fixtures.yaml")["matches"]


def base_table(series, results):
    t = {k: dict(p=0, pts=0, ded=0, ap=0, apts=0, aded=0, sw=0) for k in TEAMS}
    per_series = defaultdict(lambda: [0, 0, 0])  # home wins, away wins, played
    for m in results:
        h, a, r = m["home"], m["away"], str(m["result"])
        ph, pa = {h: (12, 0), a: (0, 12), "draw": (4, 4), "tie": (6, 6)}[r]
        dh = sum(d["points"] for d in m.get("deductions") or [] if d["team"] == h)
        da = sum(d["points"] for d in m.get("deductions") or [] if d["team"] == a)
        for team, pts, ded, away in ((h, ph, dh, False), (a, pa, da, True)):
            t[team]["p"] += 1; t[team]["pts"] += pts; t[team]["ded"] += ded
            if away:
                t[team]["ap"] += 1; t[team]["apts"] += pts; t[team]["aded"] += ded
        s = per_series[m["series"]]
        s[0] += r == h; s[1] += r == a; s[2] += 1
    return t, per_series


def pct(net, n):
    return Fraction(net, 12 * n) if n else None


def main(argv):
    series, results, fixtures = load()
    base, per_series = base_table(series, results)
    constraints = {}
    for arg in argv:
        key, val = arg.split("=")
        constraints[key] = tuple(int(x) for x in val.split("-"))
    left = defaultdict(int)
    for f in fixtures:
        left[f["series"]] += 1
    open_series = [s for s in series if left[s["number"]]]
    options = []
    for s in open_series:
        n = left[s["number"]]
        key = f"{s['home']}-{s['away']}"
        combos = [
            (hw, aw, n - hw - aw,
             factorial(n) // (factorial(hw) * factorial(aw) * factorial(n - hw - aw)))
            for hw in range(n + 1)
            for aw in range(n + 1 - hw)
        ]
        if key in constraints:
            combos = [c for c in combos if c[:3] == constraints[key]]
            assert combos, f"bad constraint {key}"
        options.append(combos)
    can_in, can_out, tie_hits = defaultdict(int), defaultdict(int), defaultdict(int)
    total = 0
    weighted_total = 0
    pct_range = {k: [None, None] for k in TEAMS}
    for combo in itertools.product(*options):
        total += 1
        # Each series aggregate stands for this many match-level orderings.
        weight = 1
        for c in combo:
            weight *= c[3]
        weighted_total += weight
        t = {k: dict(v) for k, v in base.items()}
        sw = defaultdict(int)
        for s in series:  # completed series wins
            if not left[s["number"]] and per_series[s["number"]][2] == s["matches"]:
                hw, aw, _ = per_series[s["number"]]
                if hw != aw:
                    sw[s["home"] if hw > aw else s["away"]] += 1
        for s, (hw, aw, d, _w) in zip(open_series, combo):
            h, a = s["home"], s["away"]
            n = hw + aw + d
            t[h]["p"] += n; t[h]["pts"] += 12 * hw + 4 * d
            t[a]["p"] += n; t[a]["pts"] += 12 * aw + 4 * d
            t[a]["ap"] += n; t[a]["apts"] += 12 * aw + 4 * d
            ph, pa, _ = per_series[s["number"]]
            th, ta = ph + hw, pa + aw
            if th != ta:
                sw[h if th > ta else a] += 1
        key = {}
        for k in TEAMS:
            v = t[k]
            P = pct(v["pts"] - v["ded"], v["p"])
            A = pct(v["apts"] - v["aded"], v["ap"])
            key[k] = (P, sw[k], A if A is not None else Fraction(-10**9))
            lo, hi = pct_range[k]
            pct_range[k] = [P if lo is None or P < lo else lo, P if hi is None or P > hi else hi]
        order = sorted(TEAMS, key=lambda k: key[k], reverse=True)
        second, third = key[order[1]], key[order[2]]
        if second == third:  # tie survives PCT, series wins and away PCT -> rankings needed
            tied = {k for k in TEAMS if key[k] == second}
            for k in TEAMS:
                if k in tied:
                    tie_hits[k] += weight
                elif key[k] > second:
                    can_in[k] += weight
                else:
                    can_out[k] += weight
            continue
        for k in order[:2]:
            can_in[k] += weight
        for k in order[2:]:
            can_out[k] += weight
    print(f"series-level combinations: {total:,}   match-level: {weighted_total:,}"
          f"   constraints: {constraints or 'none'}")
    print(f"{'team':<5}{'min%':>8}{'max%':>8}{'top2':>14}{'out':>14}{'tie':>8}  status")
    for k in TEAMS:
        if can_in[k] and not can_out[k] and not tie_hits[k]:
            st = "qualified"
        elif not can_in[k] and not tie_hits[k]:
            st = "eliminated"
        else:
            st = "in_contention"
        lo, hi = pct_range[k]
        print(f"{k:<5}{float(lo)*100:8.2f}{float(hi)*100:8.2f}"
              f"{can_in[k]:>14,}{can_out[k]:>14,}{tie_hits[k]:>8,}  {st}")


if __name__ == "__main__":
    main(sys.argv[1:])
