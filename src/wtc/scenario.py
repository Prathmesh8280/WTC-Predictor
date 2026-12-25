"""Hypothetical outcomes for remaining fixtures."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from pathlib import Path

from .models import Deduction, Match, Outcome
from .yamlio import load_yaml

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


def _scalar(value, key: str) -> str:
    """Reject YAML values that are not plain scalars.

    YAML 1.1 reads bare `no`, `yes`, `on` and `off` as booleans, which would otherwise
    surface as a confusing outcome of 'False' (validation report, AUD-12).
    """
    if isinstance(value, bool):
        raise ValueError(
            f"{key}: {str(value).lower()!r} was read as a YAML boolean; quote the "
            f"outcome (for example \"NZ\") if you meant a team code"
        )
    if value is None or isinstance(value, (list, dict)):
        raise ValueError(f"{key}: expected a single outcome, got {value!r}")
    return str(value)


def load_scenario(path: str | Path) -> Scenario:
    raw = load_yaml(path) or {}
    outcomes = {
        str(k): _scalar(v, str(k)) for k, v in (raw.get("outcomes") or {}).items()
    }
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

    A hypothetical deduction may be attached to any match that has (or is given) a
    result, but the ICC imposes at most one over-rate sanction per team per match. A
    deduction for a team that already has a recorded one is therefore rejected, unless
    `allow_override` is True, in which case it *replaces* the recorded deduction rather
    than adding to it (validation report, AUD-02).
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

    seen: set[tuple[str, str]] = set()
    for d in scenario.deductions:
        m = updated[d.match_id]
        if not m.is_played:
            raise ValueError(f"Deduction on {d.match_id}, which has no result in this scenario")
        if d.team not in m.teams():
            raise ValueError(
                f"{d.match_id}: deduction for {d.team}, who did not play this match"
            )
        if (d.match_id, d.team) in seen:
            raise ValueError(
                f"{d.match_id}: more than one hypothetical deduction for {d.team}; the ICC "
                "imposes one over-rate sanction per team per match"
            )
        seen.add((d.match_id, d.team))
        existing = [x for x in m.deductions if x.team == d.team]
        if existing and not allow_override:
            total = sum(x.points for x in existing)
            raise ValueError(
                f"{d.match_id}: {d.team} already has a recorded deduction of {total} "
                f"point(s); adding another would count the same sanction twice. Use "
                f"allow_override=True to replace it."
            )
        kept = tuple(x for x in m.deductions if x.team != d.team)
        extra = Deduction(team=d.team, points=d.points, reason="hypothetical", verified=False)
        updated[d.match_id] = replace(m, deductions=kept + (extra,))
    return [updated[m.match_id] for m in matches]
