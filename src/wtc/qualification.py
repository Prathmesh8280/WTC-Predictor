"""Qualification status for the WTC final (top two after the Round Stage).

Three methods, chosen automatically:
  * final  - every fixture has a result: the table decides (ties flagged if unresolved).
  * exact  - few fixtures remain: every combination of home win / away win / draw
             for the remaining Tests is enumerated (ties and future deductions are
             not enumerated; see README).
  * bounds - many fixtures remain: each team's best and worst possible PCT is
             compared. Sound but conservative: "qualified" and "eliminated" are
             certain, while "in contention" may include teams that are in fact
             out once shared fixtures are taken into account.
"""

from __future__ import annotations

import itertools
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from enum import Enum
from fractions import Fraction

from .models import TEAMS, Match, Outcome, Series
from .rules import FINALISTS, MAX_POINTS_PER_MATCH, points_percentage
from .standings import compute_records
from .tiebreak import TableRow, rank_teams, team_pct

DEFAULT_EXACT_LIMIT = 10  # 3**10 = 59,049 combinations
_NO_MATCHES = Fraction(-1)  # sorts below any real PCT (team with no Tests)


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


@dataclass
class Evaluation:
    table: list[TableRow]
    outlook: dict[str, TeamOutlook]
    remaining: list[Match]
    method: str
    notes: list[str] = field(default_factory=list)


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


def evaluate(
    series: Sequence[Series],
    matches: Sequence[Match],
    test_rankings: Mapping[str, int] | None = None,
    exact_limit: int = DEFAULT_EXACT_LIMIT,
) -> Evaluation:
    """Current table plus each team's qualification status."""
    records = compute_records(series, matches)
    table = rank_teams(records, test_rankings)
    remaining = [m for m in matches if not m.is_played]
    bounds = _pct_bounds(records, remaining)

    def outlook(team: str, status: Status, note: str = "") -> TeamOutlook:
        lo, hi, n = bounds[team]
        return TeamOutlook(team, status, n, lo, hi, note)

    if not remaining:
        certain, straddling = _top_two_from_table(table)
        res = {}
        for t in TEAMS:
            if t in straddling:
                res[t] = outlook(t, Status.UNRESOLVED_TIE, next(r.note for r in table if r.team == t))
            elif t in certain:
                res[t] = outlook(t, Status.QUALIFIED)
            else:
                res[t] = outlook(t, Status.ELIMINATED)
        return Evaluation(table, res, remaining, "final")

    if len(remaining) <= exact_limit:
        return Evaluation(
            table, _exact(series, matches, remaining, test_rankings, outlook), remaining, "exact"
        )

    def num(x: Fraction | None) -> Fraction:
        return _NO_MATCHES if x is None else x

    res = {}
    for t in TEAMS:
        lo, hi = num(bounds[t][0]), num(bounds[t][1])
        others = [u for u in TEAMS if u != t]
        surely_above = sum(1 for u in others if num(bounds[u][0]) > hi)
        could_reach = sum(1 for u in others if num(bounds[u][1]) >= lo)
        if surely_above >= FINALISTS:
            res[t] = outlook(t, Status.ELIMINATED, "two or more teams are certain to finish above")
        elif could_reach <= FINALISTS - 1:
            res[t] = outlook(t, Status.QUALIFIED, "at most one team can reach its minimum PCT")
        else:
            res[t] = outlook(t, Status.IN_CONTENTION)
    note = (
        f"{len(remaining)} fixtures remain (> exact limit {exact_limit}); statuses use "
        "independent best/worst-case bounds"
    )
    return Evaluation(table, res, remaining, "bounds", [note])


def _exact(series, matches, remaining, test_rankings, outlook) -> dict[str, TeamOutlook]:
    played = [m for m in matches if m.is_played]
    base = compute_records(series, played)
    base_net = {t: base[t].net_points for t in TEAMS}
    base_n = {t: base[t].played for t in TEAMS}
    for m in remaining:
        for t in m.teams():
            base_n[t] += 1

    can_in = {t: False for t in TEAMS}
    can_out = {t: False for t in TEAMS}
    can_tie = {t: False for t in TEAMS}
    choices = (Outcome.HOME_WIN, Outcome.AWAY_WIN, Outcome.DRAW)
    gain = {
        Outcome.HOME_WIN: (12, 0),
        Outcome.AWAY_WIN: (0, 12),
        Outcome.DRAW: (4, 4),
    }

    for combo in itertools.product(choices, repeat=len(remaining)):
        net = dict(base_net)
        for m, o in zip(remaining, combo):
            h, a = gain[o]
            net[m.home] += h
            net[m.away] += a
        pcts = sorted(
            (
                (Fraction(net[t], 12 * base_n[t]) if base_n[t] else _NO_MATCHES, t)
                for t in TEAMS
            ),
            reverse=True,
        )
        if pcts[FINALISTS - 1][0] != pcts[FINALISTS][0]:
            top = {t for _, t in pcts[:FINALISTS]}
            tie = set()
        else:
            # PCT tie at the boundary: apply full tie-break rules for this combination.
            resolved = [replace(m, outcome=o) for m, o in zip(remaining, combo)]
            recs = compute_records(series, played + resolved)
            top, tie = _top_two_from_table(rank_teams(recs, test_rankings))
        for t in TEAMS:
            if t in tie:
                can_tie[t] = True
            elif t in top:
                can_in[t] = True
            else:
                can_out[t] = True

    res = {}
    for t in TEAMS:
        if can_in[t] and not can_out[t] and not can_tie[t]:
            res[t] = outlook(t, Status.QUALIFIED, "top two in every combination")
        elif not can_in[t] and not can_tie[t]:
            res[t] = outlook(t, Status.ELIMINATED, "outside top two in every combination")
        elif not can_in[t]:
            res[t] = outlook(
                t, Status.IN_CONTENTION, "can only reach the final via an unresolved tie"
            )
        else:
            res[t] = outlook(t, Status.IN_CONTENTION)
    return res


# Re-export for convenience
__all__ = ["Status", "TeamOutlook", "Evaluation", "evaluate", "team_pct"]
