"""Series-level enumeration checked against match-level enumeration (AUD-03).

`method="series"` aggregates the remaining Tests of each series into (home wins,
away wins, draws) counts. `method="match"` enumerates every Test separately and
rebuilds the whole table with `compute_records` and `rank_teams` for each
combination. The two share no arithmetic, so agreement is real evidence that
aggregating loses nothing.
"""

from __future__ import annotations

from math import comb

import pytest

from helpers import match, series
from wtc.qualification import Status, evaluate, series_outcomes
from wtc.scenario import Scenario, apply_scenario

RANKINGS = {"AUS": 1, "SA": 2, "IND": 3, "ENG": 4, "NZ": 5, "SL": 6, "PAK": 7, "WI": 8, "BAN": 9}


def _compare(ss, ms, rankings=None):
    """Both methods must agree on status and on every combination count."""
    a = evaluate(ss, ms, rankings, method="series")
    b = evaluate(ss, ms, rankings, method="match")
    assert a.method == "series" and b.method == "match"
    assert a.combinations == b.combinations
    for t in a.outlook:
        x, y = a.outlook[t], b.outlook[t]
        assert x.status is y.status, f"{t}: {x.status} vs {y.status}"
        assert x.combinations_top_two == y.combinations_top_two, t
        assert x.combinations_unresolved == y.combinations_unresolved, t
        assert x.combinations_total == y.combinations_total, t
    return a


# ---------------------------------------------------------------------------
# Multiplicities
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("n", [0, 1, 2, 3, 4, 5])
def test_series_outcome_weights_are_multinomial(n):
    outs = series_outcomes(n)
    # One aggregate per (home wins, away wins) pair with home + away <= n.
    assert len(outs) == comb(n + 2, 2)
    assert sum(w for *_, w in outs) == 3**n
    for hw, aw, d, w in outs:
        assert hw + aw + d == n
        # n choose hw, then (n - hw) choose aw
        assert w == comb(n, hw) * comb(n - hw, aw)


def test_aggregates_are_not_equally_likely():
    """A 1-1 split of two Tests covers twice as many orderings as a 2-0 sweep."""
    by_counts = {(hw, aw, d): w for hw, aw, d, w in series_outcomes(2)}
    assert by_counts[(1, 1, 0)] == 2
    assert by_counts[(2, 0, 0)] == 1
    assert by_counts[(1, 0, 1)] == 2


def test_counts_are_match_level_not_aggregate_level(ds, live):
    assert live.combinations == 3 ** len(live.remaining) == 129_140_163
    assert live.series_combinations == 979_776
    for o in live.outlook.values():
        assert o.combinations_total == live.combinations
    # Exactly two teams reach the final in every combination.
    assert sum(o.combinations_top_two for o in live.outlook.values()) == 2 * live.combinations
    assert sum(o.combinations_unresolved for o in live.outlook.values()) == 0


# ---------------------------------------------------------------------------
# Synthetic leagues: every status and tie-break path
# ---------------------------------------------------------------------------

def _league(results):
    """Four 2-Test series between six teams; `results` fills them in order."""
    ss = [series(1, "IND", "ENG", 2), series(2, "AUS", "NZ", 2),
          series(3, "SA", "WI", 2), series(4, "IND", "AUS", 2)]
    ms = []
    for s, pair in zip(ss, results):
        ms += [match(s, i + 1, r) for i, r in enumerate(pair)]
    return ss, ms


def test_agreement_with_all_fixtures_open():
    ss, ms = _league([[None, None]] * 4)
    ev = _compare(ss, ms)
    assert ev.combinations == 3**8


def test_agreement_with_a_partly_played_series():
    # The last series has one Test played, so the enumeration has to carry the
    # already-won Test into the series-win comparison.
    ss, ms = _league([["IND", "IND"], ["AUS", "draw"], ["SA", None], ["IND", None]])
    ev = _compare(ss, ms)
    assert ev.combinations == 3**2  # one Test left in each of two series
    assert ev.series_combinations == 3 * 3
    assert ev.outlook["ENG"].status is Status.ELIMINATED


def test_agreement_when_a_tie_needs_the_rankings():
    # Mirror-image records for IND and AUS: level on PCT, series wins and away PCT.
    ss = [series(1, "IND", "ENG", 2), series(2, "SA", "IND", 2),
          series(3, "AUS", "NZ", 2), series(4, "WI", "AUS", 2),
          series(5, "ENG", "WI", 2)]
    ms = [match(ss[0], 1, "IND"), match(ss[0], 2, "IND"),
          match(ss[1], 1, "SA"), match(ss[1], 2, "SA"),
          match(ss[2], 1, "AUS"), match(ss[2], 2, "AUS"),
          match(ss[3], 1, "WI"), match(ss[3], 2, "WI"),
          match(ss[4], 1, None), match(ss[4], 2, None)]
    without = _compare(ss, ms)
    assert without.outlook["IND"].combinations_unresolved > 0
    assert without.outlook["IND"].status is Status.IN_CONTENTION
    # Supplying the rankings resolves the tie, in both methods identically.
    with_ranks = _compare(ss, ms, RANKINGS)
    assert with_ranks.outlook["IND"].combinations_unresolved == 0
    assert with_ranks.outlook["AUS"].combinations_unresolved == 0


def test_agreement_when_a_team_has_no_away_tests():
    # SA play only at home, so away PCT is undefined for them and the criterion is
    # skipped for any block containing SA. Both methods must do the same thing.
    ss = [series(1, "SA", "IND", 2), series(2, "SA", "ENG", 2), series(3, "IND", "ENG", 2)]
    ms = [match(ss[0], 1, "SA"), match(ss[0], 2, "IND"),
          match(ss[1], 1, "SA"), match(ss[1], 2, "ENG"),
          match(ss[2], 1, None), match(ss[2], 2, None)]
    _compare(ss, ms)
    _compare(ss, ms, RANKINGS)


def test_agreement_with_deductions_and_an_excluded_test():
    ss = [series(1, "PAK", "SL", 2), series(2, "ENG", "NZ", 2), series(3, "PAK", "ENG", 2)]
    ms = [match(ss[0], 1, "draw", {"PAK": 5, "SL": 15}), match(ss[0], 2, "excluded"),
          match(ss[1], 1, "NZ"), match(ss[1], 2, "draw"),
          match(ss[2], 1, None), match(ss[2], 2, None)]
    ev = _compare(ss, ms)
    # The excluded Test is outside the points percentage, so PAK have played 1.
    assert ev.table[0].record.played >= 1


# ---------------------------------------------------------------------------
# Real data
# ---------------------------------------------------------------------------

def test_agreement_on_real_data_with_seven_fixtures_open(ds):
    """Resolve 10 of the 17 fixtures, then check both methods on the rest.

    3**7 = 2,187 match-level combinations is small enough for the slow reference.
    One Test of the Pakistan v New Zealand series is resolved and one left open, so
    a partly played series feeds the series-win tie-break.
    """
    open_ids = {"AUS-NZ-T3", "AUS-NZ-T4", "SA-ENG-T2", "SA-ENG-T3",
                "NZ-SL-T1", "NZ-SL-T2", "PAK-NZ-T1"}
    fixed = {m.match_id: "draw" for m in ds.fixtures if m.match_id not in open_ids}
    ms = apply_scenario(ds.matches, Scenario(outcomes=fixed))
    ev = _compare(ds.series, ms)
    assert ev.combinations == 3**7
    assert ev.series_combinations == 6 * 6 * 6 * 3
    # India drew all five against Australia: 96/216 = 44.44%, behind SA's floor.
    assert ev.outlook["IND"].status is Status.ELIMINATED


def test_agreement_on_real_data_with_rankings_supplied(ds):
    open_ids = {"IND-AUS-T4", "IND-AUS-T5", "SL-SA-T1", "SL-SA-T2", "PAK-NZ-T2"}
    fixed = {m.match_id: "draw" for m in ds.fixtures if m.match_id not in open_ids}
    ms = apply_scenario(ds.matches, Scenario(outcomes=fixed))
    ev = _compare(ds.series, ms, RANKINGS)
    assert ev.combinations == 3**5


def test_forced_methods_agree_with_the_automatic_choice(ds):
    open_ids = {"BAN-ENG-T1", "BAN-ENG-T2", "NZ-SL-T1"}
    fixed = {m.match_id: "draw" for m in ds.fixtures if m.match_id not in open_ids}
    ms = apply_scenario(ds.matches, Scenario(outcomes=fixed))
    auto = evaluate(ds.series, ms)
    assert auto.method == "series"
    forced = evaluate(ds.series, ms, method="series")
    assert {t: o.status for t, o in auto.outlook.items()} == {
        t: o.status for t, o in forced.outlook.items()
    }
    # Bounds never contradicts the exact answer, it is only less decisive.
    bounds = evaluate(ds.series, ms, method="bounds")
    for t, o in bounds.outlook.items():
        if o.status in (Status.QUALIFIED, Status.ELIMINATED):
            assert auto.outlook[t].status is o.status


def test_order_of_results_within_a_series_does_not_matter(ds):
    """The assumption that makes aggregation exact, tested directly.

    India beat Australia four times and draw once. Which of the five Tests is drawn
    cannot change any points total, any away points total or the series winner, so
    every team's status and combination counts must be identical. The independent
    enumerator in audit/ agrees: its count for the aggregate (4 wins, 0 losses, 1
    draw) is exactly five times the count below, five being the number of orderings.
    """
    ids = [f"IND-AUS-T{i}" for i in range(1, 6)]
    seen = []
    for drawn in range(5):
        outcomes = {mid: ("draw" if i == drawn else "IND") for i, mid in enumerate(ids)}
        ev = evaluate(ds.series, apply_scenario(ds.matches, Scenario(outcomes)))
        ind = next(r for r in ev.table if r.team == "IND")
        seen.append(
            (ind.record.net_points, ind.record.series_won, ind.away_pct, ind.pct)
            + tuple(ev.outlook[t].combinations_top_two for t in sorted(ev.outlook))
        )
    assert len(set(seen)) == 1, "aggregating by series changed the answer"


def test_india_five_nil_combination_counts(ds):
    """Counts cross-checked against audit/independent_exact.py (IND-AUS=5-0-0)."""
    sc = Scenario({f"IND-AUS-T{i}": "IND" for i in range(1, 6)})
    ev = evaluate(ds.series, apply_scenario(ds.matches, sc))
    assert ev.combinations == 3**12 == 531_441
    counts = {t: o.combinations_top_two for t, o in ev.outlook.items()}
    assert counts == {"IND": 500_472, "SA": 419_968, "NZ": 141_179, "AUS": 352,
                      "ENG": 911, "BAN": 0, "WI": 0, "SL": 0, "PAK": 0}
    assert sum(counts.values()) == 2 * ev.combinations
    # A 5-0 sweep leaves India short in 30,969 of the 531,441 combinations.
    assert ev.combinations - counts["IND"] == 30_969
    assert ev.outlook["IND"].status is Status.IN_CONTENTION


def test_bounds_fallback_when_over_the_limit(ds):
    ev = evaluate(ds.series, ds.matches, max_combinations=1000)
    assert ev.method == "bounds"
    assert any("best/worst-case bounds" in n for n in ev.notes)
    assert ev.outlook["WI"].status is Status.ELIMINATED


def test_unknown_method_is_rejected(ds):
    with pytest.raises(ValueError, match="unknown method"):
        evaluate(ds.series, ds.matches, method="exact")
