from helpers import match, series
from wtc.standings import compute_records
from wtc.tiebreak import AWAY_PCT, SERIES_WINS, TEST_RANKING, UNRESOLVED, rank_teams


def _row(table, team):
    return next(r for r in table if r.team == team)


def test_series_wins_break_pct_tie():
    # IND and AUS both 24/48 = 50%, IND won a series, AUS did not.
    s1 = series(1, "IND", "ENG", 2)  # IND win 2-0 at home
    s2 = series(2, "SA", "IND", 2)  # IND lose 0-2 away
    s3 = series(3, "AUS", "NZ", 4)  # AUS 2-2 drawn series at home
    ms = [match(s1, 1, "IND"), match(s1, 2, "IND"), match(s2, 1, "SA"), match(s2, 2, "SA")]
    ms += [match(s3, 1, "AUS"), match(s3, 2, "NZ"), match(s3, 3, "AUS"), match(s3, 4, "NZ")]
    table = rank_teams(compute_records([s1, s2, s3], ms))
    ind, aus = _row(table, "IND"), _row(table, "AUS")
    assert ind.pct == aus.pct
    assert ind.position < aus.position
    assert ind.decided_by == SERIES_WINS


def test_away_pct_breaks_tie_after_series_wins():
    # IND and AUS both 50% overall and both 1 series win; IND did better away.
    s1 = series(1, "ENG", "IND", 2)  # IND win 2-0 away
    s2 = series(2, "IND", "SA", 2)  # IND lose 0-2 at home
    s3 = series(3, "AUS", "NZ", 2)  # AUS win 2-0 at home
    s4 = series(4, "WI", "AUS", 2)  # AUS lose 0-2 away
    ms = [match(s1, 1, "IND"), match(s1, 2, "IND"), match(s2, 1, "SA"), match(s2, 2, "SA")]
    ms += [match(s3, 1, "AUS"), match(s3, 2, "AUS"), match(s4, 1, "WI"), match(s4, 2, "WI")]
    table = rank_teams(compute_records([s1, s2, s3, s4], ms))
    ind, aus = _row(table, "IND"), _row(table, "AUS")
    assert ind.pct == aus.pct and ind.record.series_won == aus.record.series_won == 1
    assert ind.position < aus.position and ind.decided_by == AWAY_PCT


def _mirror_tie():
    # IND and AUS identical: 1 home series won 2-0, 1 away series lost 0-2.
    s1 = series(1, "IND", "ENG", 2)
    s2 = series(2, "SA", "IND", 2)
    s3 = series(3, "AUS", "NZ", 2)
    s4 = series(4, "WI", "AUS", 2)
    ms = [match(s1, 1, "IND"), match(s1, 2, "IND"), match(s2, 1, "SA"), match(s2, 2, "SA")]
    ms += [match(s3, 1, "AUS"), match(s3, 2, "AUS"), match(s4, 1, "WI"), match(s4, 2, "WI")]
    return compute_records([s1, s2, s3, s4], ms)


def test_unresolved_tie_is_flagged_without_rankings():
    table = rank_teams(_mirror_tie())
    ind, aus = _row(table, "IND"), _row(table, "AUS")
    assert ind.decided_by == aus.decided_by == UNRESOLVED
    assert ind.position == aus.position
    assert "AUS" in ind.tied_with and "Rankings" in ind.note


def test_icc_rankings_resolve_final_tie():
    table = rank_teams(_mirror_tie(), test_rankings={"AUS": 1, "IND": 3})
    ind, aus = _row(table, "IND"), _row(table, "AUS")
    assert aus.position < ind.position and aus.decided_by == TEST_RANKING


def test_pct_comparison_is_exact():
    # Both teams: one win + one draw = 16/24 = 2/3 exactly (66.666...%).
    # Comparison uses exact fractions, not rounded percentages.
    s1 = series(1, "IND", "ENG", 2)
    s2 = series(2, "AUS", "NZ", 2)
    ms = [match(s1, 1, "IND"), match(s1, 2, "draw"), match(s2, 1, "AUS"), match(s2, 2, "draw")]
    table = rank_teams(compute_records([s1, s2], ms))
    assert _row(table, "IND").pct == _row(table, "AUS").pct
