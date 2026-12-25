"""Ranking and tie-breaking (Competition Regulations 9.6 / Playing Conditions 16.12.2-16.12.4).

Order of criteria for teams level on points percentage (exact fractions):
  1. higher number of Series wins
  2. higher Away Points Percentage (same formula, away Tests only)
  3. higher position in the ICC Men's Test Team Rankings at the end of the
     competition window -- 1 April 2027 per Reg. 9.6, 30 April 2027 per PC 16.12.4
     (the official documents conflict; see README).

If the data for a criterion is unavailable, the tie is left unresolved and
flagged instead of being broken arbitrarily.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction

from .models import TeamRecord
from .rules import points_percentage

PCT = "points_percentage"
SERIES_WINS = "series_wins"
AWAY_PCT = "away_points_percentage"
TEST_RANKING = "icc_test_ranking"
UNRESOLVED = "unresolved"

_CRITERIA = (SERIES_WINS, AWAY_PCT, TEST_RANKING)


@dataclass
class TableRow:
    position: int
    record: TeamRecord
    pct: Fraction | None
    away_pct: Fraction | None
    decided_by: str
    tied_with: tuple[str, ...] = ()
    note: str = ""

    @property
    def team(self) -> str:
        return self.record.team

    @property
    def unresolved(self) -> bool:
        return self.decided_by == UNRESOLVED


def team_pct(r: TeamRecord) -> Fraction | None:
    return points_percentage(r.net_points, r.played)


def team_away_pct(r: TeamRecord) -> Fraction | None:
    return points_percentage(r.away_points - r.away_deductions, r.away_played)


def _sort_key_desc(value):
    # None sorts last.
    return (value is None, -(value if value is not None else 0))


def _group_by(items, keyfunc):
    groups: list[list] = []
    for item in sorted(items, key=lambda x: _sort_key_desc(keyfunc(x))):
        if groups and keyfunc(groups[-1][0]) == keyfunc(item):
            groups[-1].append(item)
        else:
            groups.append([item])
    return groups


def _resolve(
    teams: list[TeamRecord],
    level: int,
    rankings: Mapping[str, int] | None,
    notes: list[str],
) -> list[tuple[list[TeamRecord], str, str]]:
    """Order a block of teams level on PCT. Returns (block, decided_by, note) items."""
    if len(teams) == 1:
        return [(teams, PCT if level == 0 else _CRITERIA[level - 1], "; ".join(notes))]
    if level == len(_CRITERIA):
        return [(teams, UNRESOLVED, "; ".join(notes))]

    crit = _CRITERIA[level]
    if crit == SERIES_WINS:
        key = lambda r: r.series_won  # noqa: E731
    elif crit == AWAY_PCT:
        if any(team_away_pct(r) is None for r in teams):
            # Undefined for a team with no away Tests: criterion cannot be applied.
            return _resolve(
                teams, level + 1, rankings, notes + ["away PCT undefined (no away Tests)"]
            )
        key = team_away_pct
    else:  # TEST_RANKING: lower number = higher ranked
        missing = [r.team for r in teams if not rankings or r.team not in rankings]
        if missing:
            return [
                (
                    teams,
                    UNRESOLVED,
                    "; ".join(
                        notes
                        + [
                            "level on PCT, series wins and away PCT; needs ICC Men's "
                            "Test Team Rankings at end of competition window "
                            f"(not supplied for {', '.join(sorted(missing))})"
                        ]
                    ),
                )
            ]
        key = lambda r: -rankings[r.team]  # noqa: E731

    out = []
    for grp in _group_by(teams, key):
        out.extend(_resolve(grp, level + 1, rankings, notes))
    return out


def rank_teams(
    records: Mapping[str, TeamRecord], test_rankings: Mapping[str, int] | None = None
) -> list[TableRow]:
    """Rank all teams. `test_rankings` maps team code -> ICC Test ranking position."""
    rows: list[TableRow] = []
    position = 1
    for pct_group in _group_by(list(records.values()), team_pct):
        for block, decided_by, note in _resolve(pct_group, 0, test_rankings, []):
            block = sorted(block, key=lambda r: r.team)  # deterministic order
            tied = tuple(r.team for r in block) if len(block) > 1 else ()
            for r in block:
                rows.append(
                    TableRow(
                        position=position,  # shared position for an unresolved tie
                        record=r,
                        pct=team_pct(r),
                        away_pct=team_away_pct(r),
                        decided_by=decided_by,
                        tied_with=tuple(t for t in tied if t != r.team),
                        note=note,
                    )
                )
            position += len(block)
    return rows
