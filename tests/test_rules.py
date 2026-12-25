from decimal import Decimal
from fractions import Fraction

import pytest

from helpers import match, series
from wtc.rules import points_for, points_percentage, to_percent_2dp
from wtc.standings import compute_records, series_winner


def test_points_table():
    s = series(1, "IND", "AUS", 4)
    win, loss = match(s, 1, "IND"), match(s, 2, "AUS")
    draw, tie = match(s, 3, "draw"), match(s, 4, "tie")
    assert points_for(win, "IND") == 12 and points_for(win, "AUS") == 0
    assert points_for(loss, "AUS") == 12 and points_for(loss, "IND") == 0
    assert points_for(draw, "IND") == points_for(draw, "AUS") == 4
    assert points_for(tie, "IND") == points_for(tie, "AUS") == 6


def test_points_percentage_formula_and_rounding():
    # Reg. 9.4: (points - deductions) / (12 x matches)
    assert points_percentage(136, 18) == Fraction(17, 27)
    assert to_percent_2dp(points_percentage(136, 18)) == Decimal("62.96")
    assert to_percent_2dp(points_percentage(13, 7)) == Decimal("15.48")  # 15.476 -> half-up
    assert points_percentage(0, 0) is None


def test_deductions_reduce_points_and_away_points():
    s = series(1, "ENG", "IND", 2)
    ms = [match(s, 1, "IND", {"IND": 3, "ENG": 2}), match(s, 2, "draw")]
    r = compute_records([s], ms)
    assert (r["IND"].points, r["IND"].deductions, r["IND"].net_points) == (16, 3, 13)
    assert (r["IND"].away_points, r["IND"].away_deductions) == (16, 3)
    assert (r["ENG"].net_points, r["ENG"].away_played) == (2, 0)


def test_excluded_match_not_counted():
    s = series(1, "SL", "BAN", 2)
    r = compute_records([s], [match(s, 1, "SL"), match(s, 2, "excluded")])
    assert r["SL"].played == 1 and r["BAN"].played == 1
    assert r["SL"].series_won == 1  # complete (both Tests have an outcome), SL won 1-0


def test_series_winner_requires_complete_series():
    s = series(1, "AUS", "NZ", 4)
    ms = [match(s, 1, "draw"), match(s, 2, "NZ"), match(s, 3, None), match(s, 4, None)]
    assert series_winner(s, ms) is None
    done = ms[:2] + [match(s, 3, "AUS"), match(s, 4, "draw")]
    assert series_winner(s, done) is None  # 1-1: drawn series, nobody wins
    done[3] = match(s, 4, "NZ")
    assert series_winner(s, done) == "NZ"


def test_match_validation_rejects_wrong_teams():
    s = series(1, "IND", "AUS", 2)
    other = series(2, "AUS", "IND", 2)
    with pytest.raises(ValueError):
        compute_records([s], [match(other, 1, "IND")])
