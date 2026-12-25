"""Aggregate match results into team records."""

from __future__ import annotations

from collections.abc import Iterable

from .models import TEAMS, Match, Series, TeamRecord
from .rules import points_for


def validate_matches(series: Iterable[Series], matches: Iterable[Match]) -> None:
    """Check that every match belongs to a known series and fits its definition."""
    by_no = {s.series_no: s for s in series}
    seen_ids: set[str] = set()
    seen_slots: set[tuple[int, int]] = set()
    counts: dict[int, int] = {}
    for m in matches:
        if m.match_id in seen_ids:
            raise ValueError(f"Duplicate match id {m.match_id}")
        seen_ids.add(m.match_id)
        s = by_no.get(m.series_no)
        if s is None:
            raise ValueError(f"{m.match_id}: unknown series {m.series_no}")
        if (m.home, m.away) != (s.home, s.away):
            raise ValueError(
                f"{m.match_id}: teams {m.home} v {m.away} do not match series "
                f"{s.series_no} ({s.home} v {s.away})"
            )
        if not 1 <= m.test_no <= s.num_matches:
            raise ValueError(f"{m.match_id}: Test number {m.test_no} out of range")
        slot = (m.series_no, m.test_no)
        if slot in seen_slots:
            raise ValueError(f"{m.match_id}: duplicate Test {slot}")
        seen_slots.add(slot)
        counts[m.series_no] = counts.get(m.series_no, 0) + 1
    for no, n in counts.items():
        if n > by_no[no].num_matches:
            raise ValueError(f"Series {no} has more matches than scheduled")


def series_winner(s: Series, matches: Iterable[Match]) -> str | None:
    """Winner of a *completed* series (more Test wins than the opponent).

    Returns None if the series is incomplete or drawn. A series is complete when
    every scheduled Test has an outcome (including excluded/not-played Tests).
    """
    ms = [m for m in matches if m.series_no == s.series_no]
    if len(ms) < s.num_matches or any(not m.is_played for m in ms):
        return None
    home_w = sum(1 for m in ms if m.winner() == s.home)
    away_w = sum(1 for m in ms if m.winner() == s.away)
    if home_w > away_w:
        return s.home
    if away_w > home_w:
        return s.away
    return None


def compute_records(
    series: Iterable[Series], matches: Iterable[Match]
) -> dict[str, TeamRecord]:
    """Build each team's WTC record from completed matches."""
    series = list(series)
    matches = list(matches)
    validate_matches(series, matches)

    recs = {t: TeamRecord(team=t) for t in TEAMS}
    for m in matches:
        if not m.counts_for_points:
            continue
        for team in m.teams():
            r = recs[team]
            pts = points_for(m, team)
            ded = sum(d.points for d in m.deductions if d.team == team)
            r.played += 1
            r.points += pts
            r.deductions += ded
            if m.winner() == team:
                r.won += 1
            elif m.winner() is not None:
                r.lost += 1
            elif m.outcome.value == "draw":
                r.drawn += 1
            else:
                r.tied += 1
            if team == m.away:
                r.away_played += 1
                r.away_points += pts
                r.away_deductions += ded

    for s in series:
        w = series_winner(s, matches)
        if w is not None:
            recs[w].series_won += 1
            recs[w].series_won_ids.append(s.series_no)
    return recs
