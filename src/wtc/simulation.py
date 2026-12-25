"""Qualification probabilities: Monte Carlo simulation and exact weighted enumeration.

Both reuse the validated Phase 1 machinery:

* `monte_carlo` draws a result for every remaining Test from its (home, away, draw)
  probabilities and settles each simulated season with `standings.compute_records`,
  `tiebreak.rank_teams` and `qualification._top_two_from_table` - exactly the code
  that produces the Phase 1 table and statuses. Because points, PCT, away PCT and
  series wins depend only on each series' (home wins, away wins, draws), seasons are
  cached by that aggregate; the cache changes speed, never results.
* `exact_probabilities` runs the Phase 1 series-level enumerator over all 979,776
  aggregates, with each aggregate weighted by its probability (a product of
  multinomial terms) instead of its match-level count. It is the reference the
  simulation is checked against.

A "tie" outcome means an unresolved tie across the 2nd/3rd boundary: the ICC's third
criterion (Test rankings at the end of the window) is not known in advance, so such
seasons are counted separately and never assigned to a team.
"""

from __future__ import annotations

import math
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace

from .models import TEAMS, Match, Outcome, Series
from .qualification import (
    _bounds_statuses,
    _enumerate_by_series,
    _pct_bounds,
    _plan,
    _top_two_from_table,
    series_outcomes,
)
from .standings import compute_records
from .tiebreak import rank_teams

Probs = Mapping[str, tuple[float, float, float]]  # match id -> (home, away, draw)
_ORDER = (Outcome.HOME_WIN, Outcome.AWAY_WIN, Outcome.DRAW)


@dataclass
class SimResult:
    n: int
    seed: int | None
    top_two: dict[str, int]  # outright top two (positions 1-2 decided)
    tie: dict[str, int]  # in an unresolved tie straddling 2nd/3rd
    positions: dict[str, list[int]]  # [count at position 1..9] (shared positions for ties)
    open_slots: int = 0  # sum over seasons of final places left to unresolved ties
    checkpoints: list[dict] = field(default_factory=list)

    def p(self, team: str) -> float:
        return self.top_two[team] / self.n

    def p_tie(self, team: str) -> float:
        return self.tie[team] / self.n

    def stderr(self, team: str) -> float:
        p = self.p(team)
        return math.sqrt(p * (1 - p) / self.n)


@dataclass
class ExactResult:
    top_two: dict[str, float]
    tie: dict[str, float]
    total: float  # total probability mass enumerated (should be 1)


def _resolve(m: Match, o: Outcome) -> Match:
    return replace(m, outcome=o)


def _season_key(remaining: Sequence[Match], idx: Sequence[int]) -> tuple:
    """Per-series (home wins, away wins, draws) of one simulated set of results."""
    agg: dict[int, list[int]] = {}
    for m, k in zip(remaining, idx):
        agg.setdefault(m.series_no, [0, 0, 0])[k] += 1
    return tuple(sorted((no, *v) for no, v in agg.items()))


def _settle(series, played, remaining, key, test_rankings):
    """Build one season from an aggregate key and rank it with the Phase 1 code."""
    counts = {no: [hw, aw, d] for no, hw, aw, d in key}
    resolved = []
    for m in remaining:
        c = counts[m.series_no]
        k = 0 if c[0] else (1 if c[1] else 2)
        c[k] -= 1
        resolved.append(_resolve(m, _ORDER[k]))
    table = rank_teams(compute_records(series, list(played) + resolved), test_rankings)
    certain, straddling = _top_two_from_table(table)
    pos = {r.team: r.position for r in table}
    return frozenset(certain), frozenset(straddling), pos


def monte_carlo(
    series: Sequence[Series],
    matches: Sequence[Match],
    probs: Probs,
    n: int = 100_000,
    seed: int = 20261226,
    test_rankings: Mapping[str, int] | None = None,
    cache: dict | None = None,
    checkpoints: Sequence[int] = (1_000, 10_000, 50_000),
) -> SimResult:
    played = [m for m in matches if m.is_played]
    remaining = [m for m in matches if not m.is_played]
    missing = [m.match_id for m in remaining if m.match_id not in probs]
    if missing:
        raise KeyError(f"no probabilities for {', '.join(missing)}")
    cum = []
    for m in remaining:
        ph, pa, pd = probs[m.match_id]
        if min(ph, pa, pd) < 0 or abs(ph + pa + pd - 1) > 1e-9:
            raise ValueError(f"{m.match_id}: probabilities {ph, pa, pd} do not sum to 1")
        cum.append((ph, ph + pa))

    rng = random.Random(seed)
    # One sub-cache per set of fixed results: a season is identified by its played
    # matches *with their outcomes and deductions* plus the simulated aggregates.
    # (Keying on match ids alone would let two scenarios that fix the same Tests to
    # different results share entries.)
    shared = {} if cache is None else cache
    cache = shared.setdefault(tuple(sorted(played, key=lambda m: m.match_id)), {})
    top = {t: 0 for t in TEAMS}
    tie = {t: 0 for t in TEAMS}
    positions = {t: [0] * len(TEAMS) for t in TEAMS}
    open_slots = 0
    marks = []
    for i in range(1, n + 1):
        idx = []
        for a, b in cum:
            r = rng.random()
            idx.append(0 if r < a else (1 if r < b else 2))
        key = _season_key(remaining, idx)
        hit = cache.get(key)
        if hit is None:
            hit = cache[key] = _settle(series, played, remaining, key, test_rankings)
        certain, straddling, pos = hit
        for t in certain:
            top[t] += 1
        for t in straddling:
            tie[t] += 1
        open_slots += 2 - len(certain)
        for t, p in pos.items():
            positions[t][p - 1] += 1
        if i in checkpoints:
            marks.append({"n": i, **{t: top[t] / i for t in TEAMS}})
    return SimResult(n, seed, top, tie, positions, open_slots, marks)


def _aggregate_probabilities(ms: Sequence[Match], probs: Probs) -> dict[tuple[int, int, int], float]:
    """P(series' remaining Tests end with (hw, aw, d)), allowing per-Test probabilities."""
    dist = {(0, 0, 0): 1.0}
    for m in ms:
        ph, pa, pd = probs[m.match_id]
        nxt: dict[tuple[int, int, int], float] = {}
        for (h, a, d), p in dist.items():
            for key, q in (((h + 1, a, d), ph), ((h, a + 1, d), pa), ((h, a, d + 1), pd)):
                nxt[key] = nxt.get(key, 0.0) + p * q
        dist = nxt
    return dist


def exact_probabilities(
    series: Sequence[Series],
    matches: Sequence[Match],
    probs: Probs,
    test_rankings: Mapping[str, int] | None = None,
) -> ExactResult:
    """Probability-weighted exhaustive enumeration with the Phase 1 enumerator."""
    remaining = [m for m in matches if not m.is_played]
    if not remaining:
        table = rank_teams(compute_records(series, matches), test_rankings)
        certain, straddling = _top_two_from_table(table)
        return ExactResult(
            {t: float(t in certain) for t in TEAMS}, {t: float(t in straddling) for t in TEAMS}, 1.0
        )
    plan = _plan(series, matches, remaining)
    by_pair: dict[tuple[str, str], list[Match]] = {}
    for m in remaining:
        by_pair.setdefault((m.home, m.away), []).append(m)
    teams = plan.teams
    new_plans = []
    for hi, ai, opts in plan.series_plans:
        ms = by_pair[(teams[hi], teams[ai])]
        agg = _aggregate_probabilities(ms, probs)
        weighted = []
        for (dh, da, daa, winner, _), (hw, aw, d, _) in zip(opts, series_outcomes(len(ms))):
            weighted.append((dh, da, daa, winner, agg[(hw, aw, d)]))
        new_plans.append((hi, ai, weighted))
    plan = replace(plan, series_plans=new_plans)

    records = compute_records(series, matches)
    bounds = _pct_bounds(records, remaining)
    captured = {}

    def outlook(team, status, note="", **counts):
        captured[team] = counts
        return None

    _enumerate_by_series(plan, test_rankings, bounds, outlook)
    pre = _bounds_statuses(bounds)
    top = {t: float(captured[t]["combinations_top_two"]) for t in TEAMS}
    tie = {t: float(captured[t]["combinations_unresolved"]) for t in TEAMS}
    total = max(float(captured[t]["combinations_total"]) for t in TEAMS)
    for t in TEAMS:
        if pre[t][0].value == "eliminated":
            top[t], tie[t] = 0.0, 0.0
    return ExactResult(top, tie, total)


def fixture_probabilities(model, fixtures: Sequence[Match]) -> dict[str, tuple[float, float, float]]:
    """Model probabilities for each fixture. No fixture in the data is at a neutral venue."""
    return {m.match_id: model.probabilities(m.home, m.away, neutral=False) for m in fixtures}


__all__ = [
    "SimResult", "ExactResult", "monte_carlo", "exact_probabilities", "fixture_probabilities",
]
