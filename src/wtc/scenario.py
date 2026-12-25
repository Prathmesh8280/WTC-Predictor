"""Hypothetical outcomes for remaining fixtures."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

import yaml

from .models import Deduction, Match, Outcome

_ALIASES = {
    "home": Outcome.HOME_WIN,
    "home_win": Outcome.HOME_WIN,
    "away": Outcome.AWAY_WIN,
    "away_win": Outcome.AWAY_WIN,
    "draw": Outcome.DRAW,
    "d": Outcome.DRAW,
    "tie": Outcome.TIE,
    "t": Outcome.TIE,
    "excluded": Outcome.EXCLUDED,
}


def parse_outcome(match: Match, value: str) -> Outcome:
    """Accept a winning team code (e.g. 'IND'), or home/away/draw/tie/excluded."""
    v = str(value).strip()
    if v.upper() == match.home:
        return Outcome.HOME_WIN
    if v.upper() == match.away:
        return Outcome.AWAY_WIN
    try:
        return _ALIASES[v.lower()]
    except KeyError:
        raise ValueError(
            f"{match.match_id}: cannot interpret outcome {value!r}; use "
            f"{match.home}, {match.away}, draw, tie, home, away or excluded"
        ) from None


@dataclass
class HypotheticalDeduction:
    match_id: str
    team: str
    points: int


@dataclass
class Scenario:
    """Outcomes keyed by match id (raw strings, interpreted against each match)."""

    outcomes: dict[str, str] = field(default_factory=dict)
    deductions: list[HypotheticalDeduction] = field(default_factory=list)
    name: str = "scenario"


def load_scenario(path: str | Path) -> Scenario:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    outcomes = {str(k): str(v) for k, v in (raw.get("outcomes") or {}).items()}
    deds = [
        HypotheticalDeduction(str(d["match"]), str(d["team"]).upper(), int(d["points"]))
        for d in (raw.get("deductions") or [])
    ]
    return Scenario(outcomes=outcomes, deductions=deds, name=raw.get("name", Path(path).stem))


def apply_scenario(
    matches: list[Match], scenario: Scenario, allow_override: bool = False
) -> list[Match]:
    """Return a new match list with the scenario's outcomes and deductions applied.

    Outcomes may only be set for unplayed fixtures unless `allow_override` is True.
    Hypothetical deductions may be attached to any match that has (or is given) a result.
    """
    by_id = {m.match_id: m for m in matches}
    unknown = [mid for mid in scenario.outcomes if mid not in by_id]
    unknown += [d.match_id for d in scenario.deductions if d.match_id not in by_id]
    if unknown:
        raise KeyError(f"Unknown match id(s) in scenario: {', '.join(sorted(set(unknown)))}")

    updated = dict(by_id)
    for mid, value in scenario.outcomes.items():
        m = by_id[mid]
        if m.is_played and not allow_override:
            raise ValueError(f"{mid} already has a result; use allow_override to change it")
        updated[mid] = replace(m, outcome=parse_outcome(m, value))

    for d in scenario.deductions:
        m = updated[d.match_id]
        if not m.is_played:
            raise ValueError(f"Deduction on {d.match_id}, which has no result in this scenario")
        extra = Deduction(team=d.team, points=d.points, reason="hypothetical", verified=False)
        updated[d.match_id] = replace(m, deductions=m.deductions + (extra,))
    return [updated[m.match_id] for m in matches]
