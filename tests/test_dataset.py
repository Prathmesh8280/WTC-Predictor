"""Tests against the real, source-verified data in data/."""

from collections import Counter
from decimal import Decimal

import pytest

from wtc.models import TEAMS
from wtc.qualification import Status, evaluate
from wtc.rules import to_percent_2dp
from wtc.scenario import Scenario, apply_scenario
from wtc.standings import compute_records
from wtc.tiebreak import rank_teams, team_pct

IND_AUS = [f"IND-AUS-T{i}" for i in range(1, 6)]


def test_counts(ds):
    assert len(ds.series) == 27
    assert sum(s.num_matches for s in ds.series) == 71
    assert len(ds.completed) == 54
    assert len(ds.fixtures) == 17
    assert len({m.match_id for m in ds.fixtures}) == 17  # unique


def test_every_scheduled_test_is_present_exactly_once(ds):
    per_series = Counter(m.series_no for m in ds.matches)
    for s in ds.series:
        assert per_series[s.series_no] == s.num_matches, s


def test_each_team_plays_three_home_and_three_away_series(ds):
    # Playing Conditions 16.9.3
    for t in TEAMS:
        assert sum(s.home == t for s in ds.series) == 3, t
        assert sum(s.away == t for s in ds.series) == 3, t


def test_every_match_and_deduction_cites_an_official_source(ds):
    for m in ds.matches:
        assert m.source_ids, m.match_id
        assert all(ds.sources[s]["status"] == "official" for s in m.source_ids), m.match_id
        for d in m.deductions:
            assert d.source_ids and all(ds.sources[s]["status"] == "official" for s in d.source_ids)


def test_recomputed_table_matches_published_standings(ds):
    recs = compute_records(ds.series, ds.completed)
    for row in ds.published:
        r = recs[row.team]
        assert (r.played, r.won, r.lost, r.drawn, r.tied) == (
            row.played, row.won, row.lost, row.drawn, row.tied), row.team
        assert r.deductions == row.deductions, row.team
        assert r.net_points == row.points, row.team
        assert to_percent_2dp(team_pct(r)) == row.pct, row.team


def test_published_order_before_boxing_day(ds):
    table = rank_teams(compute_records(ds.series, ds.completed))
    assert [r.team for r in table] == ["SA", "NZ", "AUS", "IND", "ENG", "BAN", "WI", "SL", "PAK"]
    assert not any(r.unresolved for r in table)


@pytest.mark.parametrize("idx", range(4))
def test_official_checkpoints(ds, idx):
    cp = ds.standings_meta["checkpoints"][idx]
    subset = [m for m in ds.completed if m.start <= cp["cutoff"]]
    recs = compute_records(ds.series, subset)
    for team, pct in cp["pct"].items():
        assert to_percent_2dp(team_pct(recs[team])) == Decimal(str(pct)).quantize(Decimal("0.01")), (
            cp["label"], team)
    for team, pts in (cp.get("points") or {}).items():
        assert recs[team].net_points == pts, (cp["label"], team)


def test_india_five_wins_against_australia_is_62_96(ds):
    """India sweep Australia 5-0, no further deductions: 136 / 216 = 62.96%."""
    sc = Scenario(outcomes={mid: "IND" for mid in IND_AUS})
    ev = evaluate(ds.series, apply_scenario(ds.matches, sc))
    ind = next(r for r in ev.table if r.team == "IND")
    assert (ind.record.played, ind.record.won, ind.record.net_points) == (18, 10, 136)
    assert to_percent_2dp(ind.pct) == Decimal("62.96")
    # India's ceiling and series are now complete.
    assert ev.outlook["IND"].remaining == 0
    assert to_percent_2dp(ev.outlook["IND"].max_pct) == Decimal("62.96")
    assert ind.record.series_won == 3  # WI 2-0, SL 1-0, AUS 5-0


def test_india_ceiling_before_boxing_day(ds, live):
    ev = live
    # The 17 remaining fixtures give 979,776 series-level combinations, well inside
    # the default limit, so the default method is now exact (validation report, AUD-03).
    assert ev.method == "series"
    assert to_percent_2dp(ev.outlook["IND"].max_pct) == Decimal("62.96")
    assert to_percent_2dp(ev.outlook["IND"].min_pct) == Decimal("35.19")  # 76/216
    assert ev.outlook["IND"].status is Status.IN_CONTENTION


def test_full_season_scenario_gives_final_statuses(ds):
    # Arbitrary complete scenario: every remaining home side wins.
    sc = Scenario(outcomes={m.match_id: "home" for m in ds.fixtures})
    ev = evaluate(ds.series, apply_scenario(ds.matches, sc))
    assert ev.method == "final" and not ev.remaining
    statuses = Counter(o.status for o in ev.outlook.values())
    assert statuses[Status.QUALIFIED] + statuses[Status.UNRESOLVED_TIE] >= 2
    assert statuses[Status.QUALIFIED] <= 2
