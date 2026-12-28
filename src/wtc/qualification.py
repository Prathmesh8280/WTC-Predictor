"""Qualification status for the WTC final (top two after the Round Stage).

Methods, chosen automatically (or forced with `method=`):

  * ``final``  - every fixture has a result: the table decides (ties flagged if
                 unresolved).
  * ``series`` - the default. Every combination of remaining results is enumerated,
                 aggregated per series as (home wins, away wins, draws). Aggregating
                 is exact: points, points percentage, away points percentage and
                 series wins all depend on those counts alone and not on which Test
                 produced which result. Each aggregate therefore carries the number
                 of match-level orderings it stands for (a multinomial coefficient),
                 so the reported combination counts equal those of a full match-level
                 enumeration.
  * ``match``  - the same question answered by enumerating every Test separately and
                 re-running the full table machinery for each combination. Far slower
                 and used as the reference implementation that ``series`` is checked
                 against.
  * ``bounds`` - fallback when there are more aggregates than `max_combinations`:
                 each team's best and worst possible points percentage is compared.
                 Sound but conservative. ``qualified`` and ``eliminated`` are certain;
                 ``in_contention`` may include teams that are in fact already out.

Every status assumes **no further over-rate deductions**: the enumeration covers home
win / away win / draw, not ties and not future Penalty Overs. A team reported as
eliminated could in principle survive if its rivals were docked enough points, and a
qualified team could in principle be caught (validation report, AUD-05).
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from enum import Enum
from fractions import Fraction
from math import factorial, lcm

from .models import TEAMS, Match, Outcome, Series
from .rules import (
    FINALISTS,
    MAX_POINTS_PER_MATCH,
    POINTS_DRAW,
    POINTS_WIN,
    points_percentage,
)
from .standings import compute_records
from .tiebreak import TableRow, rank_teams, team_pct

# Largest number of series-level combinations that is enumerated exhaustively.
# The 17 fixtures outstanding on 26 Dec 2026 give 979,776 (about 6 seconds).
DEFAULT_MAX_COMBINATIONS = 2_000_000

NO_FUTURE_PENALTIES = "no further over-rate deductions"

_NO_MATCHES = Fraction(-1)  # sorts below any real PCT (team with no Tests)
_NEG = -(1 << 62)  # integer sentinel for "no Tests played", sorts last


class Status(str, Enum):
    QUALIFIED = "qualified"
    ELIMINATED = "eliminated"
    IN_CONTENTION = "in_contention"
    UNRESOLVED_TIE = "unresolved_tie"


@dataclass
class TeamOutlook:
    team: str
    status: Status
    remaining: int
    min_pct: Fraction | None
    max_pct: Fraction | None
    note: str = ""
    # Combination counts, in units of match-level combinations (see module docstring).
    # Zero when the method does not enumerate. These are counts of outcome
    # combinations, NOT probabilities: a draw is not as likely as a win.
    combinations_top_two: int = 0
    combinations_unresolved: int = 0
    combinations_total: int = 0


@dataclass
class Evaluation:
    table: list[TableRow]
    outlook: dict[str, TeamOutlook]
    remaining: list[Match]
    method: str
    notes: list[str] = field(default_factory=list)
    combinations: int = 0  # match-level combinations covered (3 ** len(remaining))
    series_combinations: int = 0  # aggregates actually enumerated


def _top_two_from_table(table: Sequence[TableRow]) -> tuple[set[str], set[str]]:
    """Return (certain finalists, teams in an unresolved tie straddling 2nd/3rd)."""
    certain: set[str] = set()
    straddling: set[str] = set()
    for row in table:
        group_size = len(row.tied_with) + 1
        last_pos = row.position + group_size - 1
        if row.unresolved and row.position <= FINALISTS < last_pos:
            straddling.add(row.team)
        elif row.position <= FINALISTS:
            certain.add(row.team)
    return certain, straddling


def _pct_bounds(
    records, remaining: Sequence[Match]
) -> dict[str, tuple[Fraction | None, Fraction | None, int]]:
    left = {t: 0 for t in TEAMS}
    for m in remaining:
        for t in m.teams():
            left[t] += 1
    out = {}
    for t, r in records.items():
        n = r.played + left[t]
        lo = points_percentage(r.net_points, n)
        hi = points_percentage(r.net_points + MAX_POINTS_PER_MATCH * left[t], n)
        out[t] = (lo, hi, left[t])
    return out


def series_outcomes(n: int) -> list[tuple[int, int, int, int]]:
    """Aggregated outcomes of `n` Tests: (home wins, away wins, draws, orderings).

    The last element is the multinomial coefficient n! / (h! a! d!), i.e. how many
    match-level outcome combinations the aggregate stands for. It is what keeps the
    combination counts usable for probability work later: the aggregates are *not*
    equally likely, even if every match-level combination were.
    """
    out = []
    for hw in range(n + 1):
        for aw in range(n + 1 - hw):
            d = n - hw - aw
            out.append(
                (hw, aw, d, factorial(n) // (factorial(hw) * factorial(aw) * factorial(d)))
            )
    return out


def _bounds_statuses(bounds) -> dict[str, tuple[Status, str]]:
    """Statuses that follow from independent best/worst-case PCT alone (always sound)."""

    def num(x: Fraction | None) -> Fraction:
        return _NO_MATCHES if x is None else x

    res = {}
    for t in TEAMS:
        lo, hi = num(bounds[t][0]), num(bounds[t][1])
        others = [u for u in TEAMS if u != t]
        surely_above = sum(1 for u in others if num(bounds[u][0]) > hi)
        could_reach = sum(1 for u in others if num(bounds[u][1]) >= lo)
        if surely_above >= FINALISTS:
            res[t] = (Status.ELIMINATED, "two or more teams are certain to finish above")
        elif could_reach <= FINALISTS - 1:
            res[t] = (Status.QUALIFIED, "at most one team can reach its minimum PCT")
        else:
            res[t] = (Status.IN_CONTENTION, "")
    return res


def evaluate(
    series: Sequence[Series],
    matches: Sequence[Match],
    test_rankings: Mapping[str, int] | None = None,
    max_combinations: int = DEFAULT_MAX_COMBINATIONS,
    method: str | None = None,
) -> Evaluation:
    """Current table plus each team's qualification status.

    `method` forces one of "series", "match" or "bounds"; the default picks "series"
    when the number of aggregates is at most `max_combinations`, and "bounds"
    otherwise. With no fixture left the method is always "final".
    """
    if method not in (None, "series", "match", "bounds"):
        raise ValueError(f"unknown method {method!r}")
    records = compute_records(series, matches)
    table = rank_teams(records, test_rankings)
    remaining = [m for m in matches if not m.is_played]
    bounds = _pct_bounds(records, remaining)
    total_combinations = 3 ** len(remaining)

    def outlook(team: str, status: Status, note: str = "", **counts) -> TeamOutlook:
        lo, hi, n = bounds[team]
        return TeamOutlook(team, status, n, lo, hi, note, **counts)

    if not remaining:
        certain, straddling = _top_two_from_table(table)
        res = {}
        for t in TEAMS:
            if t in straddling:
                res[t] = outlook(
                    t, Status.UNRESOLVED_TIE, next(r.note for r in table if r.team == t)
                )
            elif t in certain:
                res[t] = outlook(t, Status.QUALIFIED)
            else:
                res[t] = outlook(t, Status.ELIMINATED)
        return Evaluation(table, res, remaining, "final", [], 1, 1)

    plan = _plan(series, matches, remaining)
    n_aggregates = 1
    for _, _, opts in plan.series_plans:
        n_aggregates *= len(opts)

    chosen = method
    if chosen is None:
        chosen = "series" if n_aggregates <= max_combinations else "bounds"

    notes = [f"all statuses assume {NO_FUTURE_PENALTIES}"]

    if chosen == "bounds":
        pre = _bounds_statuses(bounds)
        res = {}
        for t in TEAMS:
            status, note = pre[t]
            res[t] = outlook(t, status, note, combinations_total=total_combinations)
        notes.insert(
            0,
            f"{len(remaining)} fixtures remain, giving {n_aggregates:,} series-level "
            f"combinations (> limit {max_combinations:,}); statuses use independent "
            "best/worst-case bounds and 'in_contention' is conservative",
        )
        return Evaluation(
            table, res, remaining, "bounds", notes, total_combinations, n_aggregates
        )

    if chosen == "match":
        res = _enumerate_by_match(series, matches, remaining, test_rankings, outlook)
        return Evaluation(
            table, res, remaining, "match", notes, total_combinations, total_combinations
        )

    res = _enumerate_by_series(plan, test_rankings, bounds, outlook)
    notes.append(
        f"{n_aggregates:,} series-level combinations enumerated exactly, standing for "
        f"{total_combinations:,} match-level combinations"
    )
    return Evaluation(
        table, res, remaining, "series", notes, total_combinations, n_aggregates
    )


# ---------------------------------------------------------------------------------
# Series-level enumeration
# ---------------------------------------------------------------------------------


@dataclass
class _Plan:
    """Everything about the enumeration that does not depend on the outcomes."""

    teams: list[str]
    index: dict[str, int]
    base_key: list[int]  # scaled net points after completed Tests
    base_away_key: list[int]  # scaled net away points after completed Tests
    base_series_wins: list[int]
    away_ok: list[bool]  # False when a team plays no away Test in the whole cycle
    series_plans: list[tuple[int, int, list[tuple[int, int, int, int, int]]]]
    remaining: list[Match]


def _plan(series: Sequence[Series], matches: Sequence[Match], remaining: Sequence[Match]) -> _Plan:
    """Pre-compute per-series outcome contributions.

    Points percentages are compared as integers. Every remaining Test is played in
    every combination, so each team's final number of Tests - and therefore the
    denominator of its points percentage - is fixed in advance. Scaling each team's
    net points by lcm(denominators)/denominator turns the comparison into one between
    plain integers, with no loss of exactness.
    """
    played = [m for m in matches if m.is_played]
    base = compute_records(series, played)
    by_no = {s.series_no: s for s in series}

    teams = list(TEAMS)
    index = {t: i for i, t in enumerate(teams)}

    final_played = [base[t].played for t in teams]
    final_away = [base[t].away_played for t in teams]
    for m in remaining:
        final_played[index[m.home]] += 1
        final_played[index[m.away]] += 1
        final_away[index[m.away]] += 1

    def scales(counts: list[int]) -> list[int]:
        dens = [MAX_POINTS_PER_MATCH * c for c in counts if c]
        common = lcm(*dens) if dens else 1
        return [common // (MAX_POINTS_PER_MATCH * c) if c else 0 for c in counts]

    scale = scales(final_played)
    away_scale = scales(final_away)

    base_key = [
        base[t].net_points * scale[i] if final_played[i] else _NEG
        for i, t in enumerate(teams)
    ]
    base_away_key = [
        (base[t].away_points - base[t].away_deductions) * away_scale[i]
        if final_away[i]
        else _NEG
        for i, t in enumerate(teams)
    ]
    base_series_wins = [base[t].series_won for t in teams]
    away_ok = [c > 0 for c in final_away]

    open_series: dict[int, list[Match]] = {}
    for m in remaining:
        open_series.setdefault(m.series_no, []).append(m)

    series_plans = []
    for no, left in sorted(open_series.items()):
        s = by_no[no]
        listed = [m for m in matches if m.series_no == no]
        # `standings.series_winner` awards nothing unless every scheduled Test is
        # present and has an outcome; mirror that exactly.
        complete = len(listed) >= s.num_matches
        won_home = sum(1 for m in listed if m.is_played and m.winner() == s.home)
        won_away = sum(1 for m in listed if m.is_played and m.winner() == s.away)
        hi, ai = index[s.home], index[s.away]
        opts = []
        for hw, aw, draws, weight in series_outcomes(len(left)):
            total_home = won_home + hw
            total_away = won_away + aw
            winner = -1
            if complete and total_home != total_away:
                winner = hi if total_home > total_away else ai
            home_points = POINTS_WIN * hw + POINTS_DRAW * draws
            away_points = POINTS_WIN * aw + POINTS_DRAW * draws
            opts.append(
                (
                    home_points * scale[hi],
                    away_points * scale[ai],
                    away_points * away_scale[ai],
                    winner,
                    weight,
                )
            )
        series_plans.append((hi, ai, opts))

    # Largest branching factor innermost: fewest intermediate nodes in the walk.
    series_plans.sort(key=lambda p: len(p[2]))
    return _Plan(
        teams, index, base_key, base_away_key, base_series_wins, away_ok,
        series_plans, list(remaining),
    )


def _enumerate_by_series(
    plan: _Plan,
    test_rankings: Mapping[str, int] | None,
    bounds,
    outlook,
    on_leaf=None,
) -> dict[str, TeamOutlook]:
    """Walk every series-level aggregate in `plan`.

    `on_leaf(tops, ties)`, if given, is called once per aggregate, in walk order
    (mixed radix over `plan.series_plans`, first plan most significant), with the
    team indices that finish in the top two outright and those left in an unresolved
    tie across the 2nd/3rd boundary. It observes the walk and changes nothing.
    """
    teams = plan.teams
    key = list(plan.base_key)
    away_key = list(plan.base_away_key)
    wins = list(plan.base_series_wins)
    away_ok = plan.away_ok

    # A team with two rivals whose worst case still beats its best case can never be in
    # the top two, and those two rivals are above it in every combination, so dropping
    # it changes nobody else's top-two membership. Shrinking the field this way is the
    # single biggest saving in the inner loop.
    pre = _bounds_statuses(bounds)
    hopeless = {t for t in teams if pre[t][0] is Status.ELIMINATED}
    candidates = [i for i, t in enumerate(teams) if t not in hopeless]

    ranks = None
    if test_rankings:
        ranks = {plan.index[t]: r for t, r in test_rankings.items() if t in plan.index}

    top_w = [0] * len(teams)
    tie_w = [0] * len(teams)
    out_w = [0] * len(teams)

    def split(block: list[int], level: int) -> list[list[int]]:
        """Order a group level on points percentage, mirroring tiebreak._resolve."""
        if len(block) == 1:
            return [block]
        if level == 0:
            keyf = wins.__getitem__
        elif level == 1:
            if any(not away_ok[i] for i in block):
                return split(block, 2)  # criterion undefined: skip to the rankings
            keyf = away_key.__getitem__
        elif level == 2:
            if ranks is None or any(i not in ranks for i in block):
                return [block]  # unresolved
            keyf = lambda i: -ranks[i]  # noqa: E731  (lower position = ranked higher)
        else:
            return [block]  # unresolved
        out: list[list[int]] = []
        current: list[int] = []
        for i in sorted(block, key=keyf, reverse=True):
            if current and keyf(current[-1]) != keyf(i):
                out.extend(split(current, level + 1))
                current = []
            current.append(i)
        out.extend(split(current, level + 1))
        return out

    def leaf(weight: int) -> None:
        order = sorted(candidates, key=key.__getitem__, reverse=True)
        if len(order) <= FINALISTS:
            for i in order:
                top_w[i] += weight
            if on_leaf is not None:
                on_leaf(order, ())
            return
        boundary = key[order[FINALISTS - 1]]
        if key[order[FINALISTS]] != boundary:
            for i in order[:FINALISTS]:
                top_w[i] += weight
            for i in order[FINALISTS:]:
                out_w[i] += weight
            if on_leaf is not None:
                on_leaf(order[:FINALISTS], ())
            return
        # Teams level on points percentage across the 2nd/3rd line: break the tie.
        above = [i for i in order if key[i] > boundary]
        group = [i for i in order if key[i] == boundary]
        for i in order:
            if key[i] < boundary:
                out_w[i] += weight
        for i in above:
            top_w[i] += weight
        position = len(above) + 1
        tops, ties = list(above), []
        for blk in split(group, 0):
            last = position + len(blk) - 1
            if len(blk) > 1 and position <= FINALISTS < last:
                for i in blk:
                    tie_w[i] += weight
                ties.extend(blk)
            elif position <= FINALISTS:
                for i in blk:
                    top_w[i] += weight
                tops.extend(blk)
            else:
                for i in blk:
                    out_w[i] += weight
            position += len(blk)
        if on_leaf is not None:
            on_leaf(tops, ties)

    plans = plan.series_plans
    deepest = len(plans) - 1

    def walk(level: int, weight: int) -> None:
        hi, ai, opts = plans[level]
        if level == deepest:
            for dh, da, daa, winner, w in opts:
                key[hi] += dh
                key[ai] += da
                away_key[ai] += daa
                if winner >= 0:
                    wins[winner] += 1
                leaf(weight * w)
                key[hi] -= dh
                key[ai] -= da
                away_key[ai] -= daa
                if winner >= 0:
                    wins[winner] -= 1
        else:
            for dh, da, daa, winner, w in opts:
                key[hi] += dh
                key[ai] += da
                away_key[ai] += daa
                if winner >= 0:
                    wins[winner] += 1
                walk(level + 1, weight * w)
                key[hi] -= dh
                key[ai] -= da
                away_key[ai] -= daa
                if winner >= 0:
                    wins[winner] -= 1

    walk(0, 1)

    total = top_w[candidates[0]] + tie_w[candidates[0]] + out_w[candidates[0]] if candidates else 0
    res = {}
    for i, t in enumerate(teams):
        counts = dict(
            combinations_top_two=top_w[i],
            combinations_unresolved=tie_w[i],
            combinations_total=total,
        )
        if t in hopeless:
            res[t] = outlook(t, Status.ELIMINATED, pre[t][1], **counts)
        else:
            res[t] = outlook(t, *_status_from_counts(top_w[i], tie_w[i], out_w[i]), **counts)
    return res


def _status_from_counts(top: int, tie: int, out: int) -> tuple[Status, str]:
    if top and not out and not tie:
        return Status.QUALIFIED, f"top two in every combination, assuming {NO_FUTURE_PENALTIES}"
    if not top and not tie:
        return (Status.ELIMINATED,
                f"outside top two in every combination, assuming {NO_FUTURE_PENALTIES}")
    if not top:
        return Status.IN_CONTENTION, "can only reach the final via an unresolved tie"
    return Status.IN_CONTENTION, ""


# ---------------------------------------------------------------------------------
# Match-level enumeration: the slow reference implementation
# ---------------------------------------------------------------------------------


def _enumerate_by_match(
    series, matches, remaining, test_rankings, outlook
) -> dict[str, TeamOutlook]:
    """Enumerate every Test separately, rebuilding the whole table each time.

    Deliberately naive: it reuses `compute_records` and `rank_teams` rather than any
    of the fast path's arithmetic, so agreement between the two is real evidence.
    """
    played = [m for m in matches if m.is_played]
    top = {t: 0 for t in TEAMS}
    tie = {t: 0 for t in TEAMS}
    out = {t: 0 for t in TEAMS}
    choices = (Outcome.HOME_WIN, Outcome.AWAY_WIN, Outcome.DRAW)

    for combo in itertools.product(choices, repeat=len(remaining)):
        resolved = [replace(m, outcome=o) for m, o in zip(remaining, combo)]
        recs = compute_records(series, played + resolved)
        in_final, straddling = _top_two_from_table(rank_teams(recs, test_rankings))
        for t in TEAMS:
            if t in straddling:
                tie[t] += 1
            elif t in in_final:
                top[t] += 1
            else:
                out[t] += 1

    total = 3 ** len(remaining)
    return {
        t: outlook(
            t,
            *_status_from_counts(top[t], tie[t], out[t]),
            combinations_top_two=top[t],
            combinations_unresolved=tie[t],
            combinations_total=total,
        )
        for t in TEAMS
    }


__all__ = [
    "Status",
    "TeamOutlook",
    "Evaluation",
    "evaluate",
    "series_outcomes",
    "team_pct",
    "DEFAULT_MAX_COMBINATIONS",
    "NO_FUTURE_PENALTIES",
]
