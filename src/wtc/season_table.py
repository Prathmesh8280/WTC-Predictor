"""Every possible end of the season, settled once, then reweighted for any question.

The Phase 1 series-level enumerator walks all 979,776 combinations of series
aggregates (home wins, away wins, draws per remaining series) and settles each one
with the ICC points, PCT and tie-break rules. `SeasonTable.build` runs that same
walk once and records, for every aggregate, which teams finish in the top two and
which are left in an unresolved tie. Nothing about who qualifies depends on the
match probabilities, so any probability question - a different model, a Test fixed
to a result, a whole India series outcome - is a reweighting of the same table:

    P(event) = sum over aggregates of P(aggregate) * [event holds in aggregate]

with P(aggregate) a product of per-series multinomial terms. That is exactly the
calculation `simulation.exact_probabilities` performs, and the tests check that the
two agree; the table only avoids repeating the walk for every query.

Points gained by each team in each aggregate are recorded too, so questions such as
"South Africa gain at most 20 more points" are just masks over the same rows.
"""

from __future__ import annotations

from array import array
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction

import numpy as np

from .models import TEAMS, Match, Outcome, Series
from .qualification import _enumerate_by_series, _pct_bounds, _plan, series_outcomes
from .rules import POINTS_DRAW, POINTS_WIN
from .simulation import _aggregate_probabilities
from .standings import compute_records

Probs = Mapping[str, tuple[float, float, float]]  # match id -> (home, away, draw)
_K = {Outcome.HOME_WIN: 0, Outcome.AWAY_WIN: 1, Outcome.DRAW: 2}


@dataclass
class SeasonTable:
    teams: list[str]
    series_nos: list[int]  # one per level, in walk order
    level_matches: list[list[Match]]  # remaining Tests of each level's series
    options: list[list[tuple[int, int, int]]]  # (home wins, away wins, draws) per option
    choice: np.ndarray  # (levels, aggregates) option index of each series
    top: np.ndarray  # (aggregates,) bitmask of outright top-two teams
    tie: np.ndarray  # (aggregates,) bitmask of teams in an unresolved 2nd/3rd tie
    base_points: dict[str, int]  # net points after completed Tests
    final_played: dict[str, int]
    gained: dict[str, np.ndarray]  # points each team gains in each aggregate

    @property
    def n(self) -> int:
        return self.top.shape[0]

    # ------------------------------------------------------------------ build

    @classmethod
    def build(cls, series: Sequence[Series], matches: Sequence[Match]) -> "SeasonTable":
        remaining = [m for m in matches if not m.is_played]
        plan = _plan(series, matches, remaining)
        records = compute_records(series, matches)
        bounds = _pct_bounds(records, remaining)
        teams = plan.teams
        bit = [1 << i for i in range(len(teams))]
        tops, ties = array("H"), array("H")

        def on_leaf(t, u):
            tops.append(sum(bit[i] for i in t))
            ties.append(sum(bit[i] for i in u))

        _enumerate_by_series(plan, None, bounds, lambda *a, **k: None, on_leaf)

        by_pair: dict[tuple[str, str], list[Match]] = {}
        for m in remaining:
            by_pair.setdefault((m.home, m.away), []).append(m)
        level_matches, options, series_nos = [], [], []
        for hi, ai, opts in plan.series_plans:
            ms = sorted(by_pair[(teams[hi], teams[ai])], key=lambda m: m.test_no)
            level_matches.append(ms)
            series_nos.append(ms[0].series_no)
            options.append([(hw, aw, d) for hw, aw, d, _ in series_outcomes(len(ms))])
            assert len(options[-1]) == len(opts)

        shape = tuple(len(o) for o in options)
        n = int(np.prod(shape))
        if len(tops) != n:
            raise AssertionError(f"walk produced {len(tops)} leaves, expected {n}")
        choice = np.stack(np.unravel_index(np.arange(n), shape)).astype(np.int8)

        gained = {t: np.zeros(n, dtype=np.int16) for t in teams}
        for lvl, (ms, opts) in enumerate(zip(level_matches, options)):
            hp = np.array([POINTS_WIN * hw + POINTS_DRAW * d for hw, aw, d in opts], np.int16)
            ap = np.array([POINTS_WIN * aw + POINTS_DRAW * d for hw, aw, d in opts], np.int16)
            gained[ms[0].home] += hp[choice[lvl]]
            gained[ms[0].away] += ap[choice[lvl]]

        final_played = {t: records[t].played for t in teams}
        for m in remaining:
            final_played[m.home] += 1
            final_played[m.away] += 1
        return cls(
            teams, series_nos, level_matches, options, choice,
            np.frombuffer(tops, dtype=np.uint16).copy(), np.frombuffer(ties, dtype=np.uint16).copy(),
            {t: records[t].net_points for t in teams}, final_played, gained,
        )

    # ------------------------------------------------------------- probability

    def level_of(self, match_id: str) -> int:
        for lvl, ms in enumerate(self.level_matches):
            if any(m.match_id == match_id for m in ms):
                return lvl
        raise KeyError(match_id)

    def level_weights(self, probs: Probs, fixed: Mapping[str, Outcome] | None = None) -> list[np.ndarray]:
        """P(each option of each series), given some remaining Tests fixed to results."""
        fixed = fixed or {}
        out = []
        for ms, opts in zip(self.level_matches, self.options):
            f = [0, 0, 0]
            free = []
            for m in ms:
                if m.match_id in fixed:
                    f[_K[fixed[m.match_id]]] += 1
                else:
                    free.append(m)
            dist = _aggregate_probabilities(free, probs)
            out.append(np.array([dist.get((h - f[0], a - f[1], d - f[2]), 0.0) for h, a, d in opts]))
        return out

    def weights(
        self,
        probs: Probs,
        fixed: Mapping[str, Outcome] | None = None,
        level_override: Mapping[int, np.ndarray] | None = None,
    ) -> np.ndarray:
        """P(aggregate) for every row. `level_override` replaces whole series weights."""
        lw = self.level_weights(probs, fixed)
        for lvl, w in (level_override or {}).items():
            lw[lvl] = w
        p = np.ones(self.n)
        for lvl, w in enumerate(lw):
            p *= w[self.choice[lvl]]
        return p

    # ---------------------------------------------------------------- queries

    def bit(self, team: str) -> int:
        return 1 << self.teams.index(team)

    def in_top(self, team: str) -> np.ndarray:
        return (self.top & self.bit(team)) != 0

    def in_tie(self, team: str) -> np.ndarray:
        return (self.tie & self.bit(team)) != 0

    def pct(self, team: str) -> np.ndarray:
        """Final points percentage (0-100) of `team` in every aggregate."""
        return 100.0 * (self.base_points[team] + self.gained[team]) / (12 * self.final_played[team])

    def exact_pct(self, team: str, gained: int) -> Fraction:
        """Final points percentage as an exact fraction of 1 (format with rules.to_percent_2dp)."""
        return Fraction(self.base_points[team] + gained, 12 * self.final_played[team])

    def probability(self, team: str, w: np.ndarray) -> float:
        return float(w[self.in_top(team)].sum())

    def describe(self, row: int) -> list[dict]:
        """The series results of one aggregate, in schedule order."""
        out = []
        for lvl in sorted(range(len(self.series_nos)), key=lambda l: self.level_matches[l][0].start):
            ms = self.level_matches[lvl]
            hw, aw, d = self.options[lvl][self.choice[lvl, row]]
            out.append({"series": ms[0].series_no, "home": ms[0].home, "away": ms[0].away,
                        "tests": len(ms), "homeWins": hw, "awayWins": aw, "draws": d})
        return out


__all__ = ["SeasonTable"]
