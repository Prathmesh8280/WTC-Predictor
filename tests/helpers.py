"""Small builders for synthetic test data."""

from __future__ import annotations

from datetime import date

from wtc.models import Deduction, Match, Outcome, Series

_counter = {"n": 0}


def series(no: int, home: str, away: str, n: int) -> Series:
    return Series(series_no=no, home=home, away=away, num_matches=n)


def match(
    s: Series,
    test_no: int,
    result: str | None,
    deductions: dict[str, int] | None = None,
) -> Match:
    """result: winning team code, 'draw', 'tie', 'excluded' or None (unplayed)."""
    if result is None:
        outcome = None
    elif result == s.home:
        outcome = Outcome.HOME_WIN
    elif result == s.away:
        outcome = Outcome.AWAY_WIN
    else:
        outcome = Outcome(result)
    deds = tuple(Deduction(team=t, points=p) for t, p in (deductions or {}).items())
    return Match(
        match_id=f"{s.home}-{s.away}-T{test_no}",
        series_no=s.series_no,
        test_no=test_no,
        home=s.home,
        away=s.away,
        venue="Test venue",
        start=date(2026, 1, test_no),
        outcome=outcome,
        deductions=deds,
    )
