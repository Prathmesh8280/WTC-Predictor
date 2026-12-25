"""Independent audit tests (Phase 1 validation, 26 Dec 2026).

Every expected value in this file was calculated by hand by the auditor (derivations in
comments) or taken from an official source listed in VALIDATION_REPORT.md. None was
copied from the engine's output or from earlier tests.

Tests marked `xfail(strict=True)` document a confirmed defect (AUD-nn in the report).
They are expected to fail until the defect is fixed; when that happens, strict xfail
turns them into failures so the marker gets removed.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path

import pytest
import yaml

from helpers import match, series
from wtc.data_loader import find_data_dir
from wtc.qualification import Status, evaluate
from wtc.rules import points_percentage, to_percent_2dp
from wtc.scenario import HypotheticalDeduction, Scenario, apply_scenario, load_scenario
from wtc.yamlio import DuplicateKeyError
from wtc.standings import compute_records
from wtc.tiebreak import AWAY_PCT, SERIES_WINS, rank_teams

IND_AUS = [f"IND-AUS-T{i}" for i in range(1, 6)]


def _raw(name):
    return yaml.safe_load((find_data_dir() / name).read_text(encoding="utf-8"))


def _row(table, team):
    return next(r for r in table if r.team == team)


def _full_season(ds, **outcomes):
    """Every remaining fixture must be given; returns the final evaluation."""
    assert set(outcomes) == {m.match_id.replace("-", "_") for m in ds.fixtures}
    sc = Scenario(outcomes={k.replace("_", "-"): v for k, v in outcomes.items()})
    return evaluate(ds.series, apply_scenario(ds.matches, sc))


# --------------------------------------------------------------------------------------
# 1. Data: Schedule 1 transcribed independently from the ICC Competition Regulations PDF
# --------------------------------------------------------------------------------------

SCHEDULE_1 = [  # (home, away, Tests) in ICC order; read from the PDF on 26 Dec 2026
    ("ENG", "IND", 5), ("SL", "BAN", 2), ("WI", "AUS", 3), ("IND", "WI", 2), ("PAK", "SA", 2),
    ("IND", "SA", 2), ("NZ", "WI", 3), ("AUS", "ENG", 5), ("BAN", "PAK", 2), ("ENG", "NZ", 3),
    ("WI", "SL", 2), ("WI", "PAK", 2), ("SL", "IND", 2), ("ENG", "PAK", 3), ("AUS", "BAN", 2),
    ("SA", "AUS", 3), ("BAN", "WI", 2), ("NZ", "IND", 2), ("SA", "BAN", 2), ("PAK", "SL", 2),
    ("AUS", "NZ", 4), ("SA", "ENG", 3), ("NZ", "SL", 2), ("IND", "AUS", 5), ("BAN", "ENG", 2),
    ("SL", "SA", 2), ("PAK", "NZ", 2),
]


def test_series_list_matches_schedule_1(ds):
    got = [(s.home, s.away, s.num_matches) for s in sorted(ds.series, key=lambda s: s.series_no)]
    assert got == SCHEDULE_1


def test_tests_per_team_match_icc_release(ds):
    # ICC media release 17 Jun 2025 / Schedule 1 tally: AUS 22, ENG 21, IND 18, NZ 16, ...
    n = defaultdict(int)
    for s in ds.series:
        n[s.home] += s.num_matches
        n[s.away] += s.num_matches
    assert dict(n) == {"AUS": 22, "ENG": 21, "IND": 18, "NZ": 16, "SA": 14, "WI": 14,
                       "PAK": 13, "BAN": 12, "SL": 12}


# --------------------------------------------------------------------------------------
# 2. Independent reconstruction of the table before the Boxing Day Tests
# --------------------------------------------------------------------------------------

# (played, wins, losses, draws, deductions, net points) derived by the auditor from the
# 54 results verified against Cricsheet + ICC/board pages, and the 7 ICC penalty releases.
EXPECTED_26_DEC = {
    "SA": (10, 7, 3, 0, 0, 84),     # PAK 1-1, IND 2-0, AUS 2-1, BAN 2-0, ENG 0-1
    "NZ": (10, 5, 1, 4, 0, 76),     # WI 2-0 (1D), ENG 2-1, IND 0-0 (2D), AUS 1-0 (1D)
    "AUS": (15, 9, 5, 1, 0, 112),   # WI 3-0, ENG 4-1, BAN 1-1, SA 1-2, NZ 0-1 (1D)
    "IND": (13, 5, 4, 4, 0, 76),    # ENG 2-2 (1D), WI 2-0, SA 0-2, SL 1-0 (1D), NZ 0-0 (2D)
    "ENG": (17, 8, 8, 1, 14, 86),   # IND 2-2 (1D,-2), AUS 1-4, NZ 1-2 (-12), PAK 3-0, SA 1-0
    "BAN": (10, 3, 5, 2, 0, 44),    # SL 0-1 (1D), PAK 2-0, AUS 1-1, WI 0-1 (1D), SA 0-2
    "WI": (14, 3, 8, 3, 2, 46),     # AUS 0-3, IND 0-2, NZ 0-2 (1D), SL 1-0 (1D,-2), PAK 1-1, BAN 1-0 (1D)
    "SL": (8, 1, 3, 4, 15, 13),     # BAN 1-0 (1D), WI 0-1 (1D), IND 0-1 (1D), PAK 0-1 (1D,-15)
    "PAK": (11, 3, 7, 1, 24, 16),   # SA 1-1, BAN 0-2 (-8), WI 1-1, ENG 0-3 (-11), SL 1-0 (1D,-5)
}

# ICC-published PCTs: State of Play 21 Dec 2026 and ICC article of 21 Dec 2026
# (WI from the ICC 17 Nov 2026 table; WI have played no Test since).
ICC_PCT_21_DEC = {"SA": "70.00", "NZ": "63.33", "AUS": "62.22", "IND": "48.72", "ENG": "42.16",
                  "BAN": "36.67", "WI": "27.38", "SL": "13.54", "PAK": "12.12"}


def _independent_table():
    """Table rebuilt from the raw YAML without any wtc code."""
    t = {k: [0, 0, 0, 0, 0, 0] for k in EXPECTED_26_DEC}  # P W L D ded gross
    for m in _raw("results.yaml")["matches"]:
        h, a, r = m["home"], m["away"], str(m["result"])
        for team in (h, a):
            row = t[team]
            row[0] += 1
            if r == team:
                row[1] += 1; row[5] += 12
            elif r == "draw":
                row[3] += 1; row[5] += 4
            else:
                assert r in (h, a), m["id"]
                row[2] += 1
            row[4] += sum(d["points"] for d in m.get("deductions") or [] if d["team"] == team)
    return {k: (p, w, l, d, ded, gross - ded) for k, (p, w, l, d, ded, gross) in t.items()}


def test_independent_reconstruction_matches_hand_table():
    assert _independent_table() == EXPECTED_26_DEC


def test_engine_matches_independent_reconstruction(ds):
    recs = compute_records(ds.series, ds.completed)
    for team, (p, w, l, d, ded, net) in EXPECTED_26_DEC.items():
        r = recs[team]
        assert (r.played, r.won, r.lost, r.drawn, r.tied, r.deductions, r.net_points) == (
            p, w, l, d, 0, ded, net), team


def test_reconstruction_reproduces_icc_published_pct():
    for team, (p, *_, net) in EXPECTED_26_DEC.items():
        assert str(to_percent_2dp(Fraction(net, 12 * p))) == ICC_PCT_21_DEC[team], team


def test_total_deductions_equal_sum_of_seven_icc_penalties():
    # ENG 2 + PAK 8 + ENG 12 + WI 2 + PAK 11 + PAK 5 + SL 15 = 55, each recorded once.
    entries = [(m["id"], d["team"], d["points"]) for m in _raw("results.yaml")["matches"]
               for d in m.get("deductions") or []]
    assert sorted(entries) == sorted([
        ("ENG-IND-T3", "ENG", 2), ("BAN-PAK-T1", "PAK", 8), ("ENG-NZ-T2", "ENG", 12),
        ("WI-SL-T2", "WI", 2), ("ENG-PAK-T3", "PAK", 11), ("PAK-SL-T1", "PAK", 5),
        ("PAK-SL-T1", "SL", 15)])
    assert len({(mid, team) for mid, team, _ in entries}) == len(entries)  # no double entry


def test_match_dates_are_consistent():
    snapshot = date(2026, 12, 26)
    played = _raw("results.yaml")["matches"]
    fixtures = _raw("fixtures.yaml")["matches"]
    for m in played:
        assert m["start"] < snapshot, m["id"]
        # AUD-07 regression: `end` is the scheduled last day, never the actual finish.
        assert m["end"] - m["start"] == timedelta(days=4), m["id"]
    for m in fixtures:
        assert m["start"] >= snapshot, m["id"]
    # Tests within a series are in chronological order.
    by_series = defaultdict(list)
    for m in played + fixtures:
        if m.get("date_status") != "tbc":
            by_series[m["series"]].append((m["test"], m["start"]))
    for no, tests in by_series.items():
        starts = [d for _, d in sorted(tests)]
        assert starts == sorted(starts), no


def test_no_team_plays_two_overlapping_tests():
    ms = [m for m in _raw("results.yaml")["matches"] + _raw("fixtures.yaml")["matches"]
          if m.get("date_status") != "tbc"]
    per_team = defaultdict(list)
    for m in ms:
        span = (m["start"], m["end"] or m["start"] + timedelta(days=4))
        per_team[m["home"]].append((span, m["id"]))
        per_team[m["away"]].append((span, m["id"]))
    for team, spans in per_team.items():
        spans.sort()
        for (s1, id1), (s2, id2) in zip(spans, spans[1:]):
            assert s2[0] > s1[1], f"{team}: {id1} overlaps {id2}"


# --------------------------------------------------------------------------------------
# 3. Rules
# --------------------------------------------------------------------------------------

def test_tie_points_and_deduction_larger_than_points():
    s = series(1, "PAK", "SL", 2)
    ms = [match(s, 1, "tie", {"SL": 15}), match(s, 2, "draw")]
    r = compute_records([s], ms)
    # SL: tie 6 + draw 4 - 15 = -5 over 2 Tests -> -5/24 (negative PCT is allowed by Reg. 9.4)
    assert r["SL"].net_points == -5 and r["SL"].tied == 1 and r["SL"].drawn == 1
    assert points_percentage(r["SL"].net_points, r["SL"].played) == Fraction(-5, 24)
    assert r["PAK"].net_points == 10


def test_display_rounding_is_half_up():
    # 38/144 = 26.3888...: the engine shows 26.39. (ICC printed 26.38 on 21 Jun 2026,
    # i.e. truncated, while other ICC figures such as 76/156 -> 48.72 are rounded.)
    assert str(to_percent_2dp(Fraction(38, 144))) == "26.39"
    assert str(to_percent_2dp(Fraction(76, 156))) == "48.72"
    assert str(to_percent_2dp(Fraction(1, 8))) == "12.50"


# --------------------------------------------------------------------------------------
# 4. Scenario tests: expected values computed by hand
# --------------------------------------------------------------------------------------
# India before the series: 13 Tests, 76 points. After 5 more: 18 Tests, max 216.
# Remaining Tests per team: SA 4, NZ 6, AUS 7, ENG 4, BAN 2, SL 4, PAK 2, IND 5, WI 0.

@pytest.mark.parametrize("results, net, pct", [
    (["IND"] * 5, 136, "62.96"),                  # 76 + 60
    (["IND"] * 4 + ["draw"], 128, "59.26"),       # 76 + 48 + 4
    (["IND"] * 4 + ["AUS"], 124, "57.41"),        # 76 + 48
    (["AUS"] * 5, 76, "35.19"),                   # 76 + 0
    (["draw"] * 5, 96, "44.44"),                  # 76 + 20
])
def test_india_series_outcomes(ds, results, net, pct):
    ev = evaluate(ds.series, apply_scenario(ds.matches, Scenario(dict(zip(IND_AUS, results)))))
    ind = _row(ev.table, "IND")
    assert (ind.record.played, ind.record.net_points) == (18, net)
    assert str(to_percent_2dp(ind.pct)) == pct


def test_india_5_0_is_not_enough_on_its_own(ds):
    # SA beat ENG twice and draw in SL: 84+24+8 = 116/168 = 69.05%.
    # NZ beat AUS twice and SL twice, draw twice in PAK: 76+48+8 = 132/192 = 68.75%.
    # India 136/216 = 62.96% finish third.
    ev = _full_season(ds, IND_AUS_T1="IND", IND_AUS_T2="IND", IND_AUS_T3="IND",
                      IND_AUS_T4="IND", IND_AUS_T5="IND", SA_ENG_T2="SA", SA_ENG_T3="SA",
                      SL_SA_T1="draw", SL_SA_T2="draw", AUS_NZ_T3="NZ", AUS_NZ_T4="NZ",
                      NZ_SL_T1="NZ", NZ_SL_T2="NZ", PAK_NZ_T1="draw", PAK_NZ_T2="draw",
                      BAN_ENG_T1="draw", BAN_ENG_T2="draw")
    assert [r.team for r in ev.table[:3]] == ["SA", "NZ", "IND"]
    assert ev.table[0].pct == Fraction(116, 168) and ev.table[1].pct == Fraction(132, 192)
    assert ev.outlook["IND"].status is Status.ELIMINATED


def test_india_5_0_with_everything_else_drawn_tops_the_table(ds):
    # IND 136/216 = 62.96; SA 100/168 = 59.52; NZ 100/192 = 52.08; AUS 120/264 = 45.45
    others = {m.match_id.replace("-", "_"): "draw" for m in ds.fixtures}
    others.update({mid.replace("-", "_"): "IND" for mid in IND_AUS})
    ev = _full_season(ds, **others)
    assert [r.team for r in ev.table[:3]] == ["IND", "SA", "NZ"]
    assert _row(ev.table, "AUS").pct == Fraction(120, 264)
    assert {t for t, o in ev.outlook.items() if o.status is Status.QUALIFIED} == {"IND", "SA"}


def test_india_four_wins_one_loss_bounds(ds):
    # AUS: 112 + 12 + max 24 v NZ = 148/264 = 56.06 < IND 57.41, so AUS can no longer pass IND.
    sc = Scenario(dict(zip(IND_AUS, ["IND"] * 4 + ["AUS"])))
    ev = evaluate(ds.series, apply_scenario(ds.matches, sc))
    assert ev.outlook["AUS"].max_pct == Fraction(148, 264)
    assert ev.outlook["AUS"].min_pct == Fraction(124, 264)
    assert ev.outlook["IND"].status is Status.IN_CONTENTION  # SA and NZ can both pass 57.41


def test_india_loses_all_five_is_eliminated(ds):
    # IND 76/216 = 35.19; SA min 84/168 = 50.00 and AUS min (112+60)/264 = 65.15 are above.
    ev = evaluate(ds.series, apply_scenario(ds.matches, Scenario(dict(zip(IND_AUS, ["AUS"] * 5)))))
    assert ev.outlook["IND"].status is Status.ELIMINATED
    assert ev.outlook["AUS"].min_pct == Fraction(172, 264)


ALL_DRAWN = {  # final net points / Tests when all 17 remaining Tests are drawn
    "SA": (100, 14), "AUS": (140, 22), "NZ": (100, 16), "IND": (96, 18), "ENG": (102, 21),
    "BAN": (52, 12), "WI": (46, 14), "SL": (29, 12), "PAK": (24, 13),
}


def test_all_remaining_matches_drawn(ds):
    ev = _full_season(ds, **{m.match_id.replace("-", "_"): "draw" for m in ds.fixtures})
    assert ev.method == "final"
    for team, (net, n) in ALL_DRAWN.items():
        r = _row(ev.table, team)
        assert (r.record.net_points, r.record.played) == (net, n), team
    # 59.52, 53.03, 52.08, 44.44, 40.48, 36.11, 27.38, 20.14, 15.38
    assert [r.team for r in ev.table] == ["SA", "AUS", "NZ", "IND", "ENG", "BAN", "WI", "SL", "PAK"]
    assert {t for t, o in ev.outlook.items() if o.status is Status.QUALIFIED} == {"SA", "AUS"}


@pytest.mark.parametrize("points, finalists", [
    (2, {"SA", "AUS"}),   # AUS 138/264 = 52.27% > NZ 100/192 = 52.08%
    (3, {"SA", "NZ"}),    # AUS 137/264 = 51.89% < NZ 52.08%
])
def test_hypothetical_penalty_changes_finalists(ds, points, finalists):
    sc = Scenario(outcomes={m.match_id: "draw" for m in ds.fixtures},
                  deductions=[HypotheticalDeduction("AUS-NZ-T3", "AUS", points)])
    ev = evaluate(ds.series, apply_scenario(ds.matches, sc))
    assert {t for t, o in ev.outlook.items() if o.status is Status.QUALIFIED} == finalists


def test_one_penalty_point_decides_a_final_place(ds):
    # All drawn except ENG beat SA twice and BAN twice: ENG 86+48 = 134/252 = 53.17%,
    # just above AUS 140/264 = 53.03%. One more penalty point (133/252 = 52.78%) puts AUS
    # in the final instead.
    outs = {m.match_id: "draw" for m in ds.fixtures}
    outs.update({"SA-ENG-T2": "ENG", "SA-ENG-T3": "ENG", "BAN-ENG-T1": "ENG", "BAN-ENG-T2": "ENG"})
    ev = evaluate(ds.series, apply_scenario(ds.matches, Scenario(outs)))
    assert _row(ev.table, "ENG").pct == Fraction(134, 252)
    assert [r.team for r in ev.table[:3]] == ["SA", "ENG", "AUS"]   # SA 92/168 = 54.76
    sc = Scenario(outs, deductions=[HypotheticalDeduction("BAN-ENG-T2", "ENG", 1)])
    ev = evaluate(ds.series, apply_scenario(ds.matches, sc))
    assert [r.team for r in ev.table[:3]] == ["SA", "AUS", "ENG"]


# Real-data PCT ties at the qualification line (found by the auditor's exhaustive search).
def _tie_away():
    # AUS 140/264 = 53.03 first. NZ 96/192 = SA 84/168 = 1/2. Series wins 3 each.
    # Away PCT: SA 36/72 = 1/2 > NZ 52/108 = 13/27, so SA second.
    return dict(AUS_NZ_T3="draw", AUS_NZ_T4="draw", SA_ENG_T2="ENG", SA_ENG_T3="ENG",
                NZ_SL_T1="draw", NZ_SL_T2="draw", IND_AUS_T1="draw", IND_AUS_T2="draw",
                IND_AUS_T3="draw", IND_AUS_T4="draw", IND_AUS_T5="draw", BAN_ENG_T1="draw",
                BAN_ENG_T2="draw", SL_SA_T1="SL", SL_SA_T2="SL", PAK_NZ_T1="PAK",
                PAK_NZ_T2="draw")


def test_identical_pct_decided_by_away_pct(ds):
    ev = _full_season(ds, **_tie_away())
    sa, nz = _row(ev.table, "SA"), _row(ev.table, "NZ")
    assert sa.pct == nz.pct == Fraction(1, 2)
    assert sa.record.series_won == nz.record.series_won == 3
    assert (sa.away_pct, nz.away_pct) == (Fraction(1, 2), Fraction(13, 27))
    assert (sa.position, nz.position) == (2, 3) and sa.decided_by == AWAY_PCT
    assert ev.outlook["SA"].status is Status.QUALIFIED
    assert ev.outlook["NZ"].status is Status.ELIMINATED


def test_identical_pct_decided_by_series_wins(ds):
    # IND win 2 and draw 3 v AUS: IND 112/216 = 51.85 first.
    # AUS 132/264 = SA 84/168 = 1/2 (NZ lose both in PAK: 92/192). AUS 2 series wins, SA 3.
    o = _tie_away()
    o.update(IND_AUS_T1="IND", IND_AUS_T2="IND", PAK_NZ_T2="PAK")
    ev = _full_season(ds, **o)
    aus, sa = _row(ev.table, "AUS"), _row(ev.table, "SA")
    assert aus.pct == sa.pct == Fraction(1, 2)
    assert (sa.record.series_won, aus.record.series_won) == (3, 2)
    assert ev.table[0].team == "IND" and sa.position == 2 and sa.decided_by == SERIES_WINS
    assert ev.outlook["AUS"].status is Status.ELIMINATED


def test_three_way_tie_at_the_top(ds):
    # AUS 176/264 = NZ 128/192 = SA 112/168 = 2/3. Series wins NZ 4, SA 4, AUS 3 -> AUS 3rd.
    o = dict(AUS_NZ_T3="NZ", AUS_NZ_T4="draw", SA_ENG_T2="ENG", SA_ENG_T3="draw",
             NZ_SL_T1="NZ", NZ_SL_T2="SL", BAN_ENG_T1="draw", BAN_ENG_T2="draw",
             SL_SA_T1="SA", SL_SA_T2="SA", PAK_NZ_T1="NZ", PAK_NZ_T2="NZ",
             **{mid.replace("-", "_"): "AUS" for mid in IND_AUS})
    ev = _full_season(ds, **o)
    assert {_row(ev.table, t).pct for t in ("AUS", "NZ", "SA")} == {Fraction(2, 3)}
    assert _row(ev.table, "AUS").position == 3
    assert {t for t, o in ev.outlook.items() if o.status is Status.QUALIFIED} == {"NZ", "SA"}


def test_unresolved_tie_on_the_line_gives_unresolved_status():
    # Synthetic: SA clear first; IND and AUS identical on PCT, series wins and away PCT.
    s = [series(1, "SA", "ENG", 2), series(2, "IND", "ENG", 2), series(3, "WI", "IND", 2),
         series(4, "AUS", "NZ", 2), series(5, "WI", "AUS", 2)]
    ms = [match(s[0], 1, "SA"), match(s[0], 2, "SA"),
          match(s[1], 1, "IND"), match(s[1], 2, "IND"), match(s[2], 1, "WI"), match(s[2], 2, "WI"),
          match(s[3], 1, "AUS"), match(s[3], 2, "AUS"), match(s[4], 1, "WI"), match(s[4], 2, "WI")]
    # WI 48/48 and SA 24/24 are both on 100%; IND and AUS are on 24/48 = 1/2 with one
    # series win each and away PCT 0/24 each.
    ev = evaluate(s, ms)
    assert ev.method == "final"
    assert ev.outlook["IND"].status is Status.ELIMINATED  # two teams on 100% above
    ev2 = evaluate(s[1:], ms[2:])  # without SA: WI first, IND/AUS tied for 2nd
    assert ev2.outlook["IND"].status is ev2.outlook["AUS"].status is Status.UNRESOLVED_TIE
    ev3 = evaluate(s[1:], ms[2:], test_rankings={"AUS": 1, "IND": 4, "WI": 7})
    assert ev3.outlook["AUS"].status is Status.QUALIFIED
    assert ev3.outlook["IND"].status is Status.ELIMINATED


# --------------------------------------------------------------------------------------
# 5. Duplicate or invalid input
# --------------------------------------------------------------------------------------

def test_invalid_scenario_inputs_are_rejected(ds):
    for outcomes in ({"IND-AUS-T1": "ENG"}, {"IND-AUS-T1": ""}, {"IND-AUS-T9": "IND"},
                     {"ENG-IND-T1": "IND"}):
        with pytest.raises((ValueError, KeyError)):
            apply_scenario(ds.matches, Scenario(outcomes))
    for ded in (HypotheticalDeduction("IND-AUS-T1", "ENG", 2),
                HypotheticalDeduction("IND-AUS-T1", "IND", -1),
                HypotheticalDeduction("IND-AUS-T2", "IND", 1)):  # T2 has no result
        with pytest.raises(ValueError):
            apply_scenario(ds.matches, Scenario({"IND-AUS-T1": "IND"}, [ded]))


def test_duplicate_match_in_data_is_rejected(ds):
    dup = ds.completed + [ds.completed[0]]
    with pytest.raises(ValueError, match="Duplicate"):
        compute_records(ds.series, dup)
    moved = ds.completed + ds.fixtures + [ds.completed[0].__class__(
        **{**ds.completed[0].__dict__, "match_id": "ENG-IND-T1b"})]
    with pytest.raises(ValueError, match="duplicate Test"):
        compute_records(ds.series, moved)


def test_duplicate_outcome_in_scenario_file_is_rejected(tmp_path: Path):
    """AUD-01 regression: a repeated match id must not silently win."""
    f = tmp_path / "dup.yaml"
    f.write_text("outcomes:\n  IND-AUS-T1: IND\n  IND-AUS-T1: AUS\n", encoding="utf-8")
    with pytest.raises(DuplicateKeyError, match="IND-AUS-T1"):
        load_scenario(f)
    # A file without duplicates still loads.
    ok = tmp_path / "ok.yaml"
    ok.write_text("outcomes:\n  IND-AUS-T1: IND\n  IND-AUS-T2: AUS\n", encoding="utf-8")
    assert load_scenario(ok).outcomes == {"IND-AUS-T1": "IND", "IND-AUS-T2": "AUS"}


def test_recorded_penalty_cannot_be_added_twice(ds):
    """AUD-02 regression: England's recorded -2 at Lord's must not be doubled."""
    dup = Scenario(deductions=[HypotheticalDeduction("ENG-IND-T3", "ENG", 2)])
    with pytest.raises(ValueError, match="already has a recorded deduction"):
        apply_scenario(ds.matches, dup)
    # The recorded total is unchanged by the failed attempt.
    assert compute_records(ds.series, ds.completed)["ENG"].deductions == 14
    # An explicit override replaces the recorded deduction instead of adding to it.
    changed = apply_scenario(ds.matches, dup, allow_override=True)
    assert compute_records(ds.series, [m for m in changed if m.is_played])["ENG"].deductions == 14
    bigger = Scenario(deductions=[HypotheticalDeduction("ENG-IND-T3", "ENG", 5)])
    changed = apply_scenario(ds.matches, bigger, allow_override=True)
    assert compute_records(ds.series, [m for m in changed if m.is_played])["ENG"].deductions == 17
    # Two hypothetical deductions for the same team in one match are rejected outright.
    twice = Scenario(outcomes={"IND-AUS-T1": "IND"}, deductions=[
        HypotheticalDeduction("IND-AUS-T1", "IND", 1),
        HypotheticalDeduction("IND-AUS-T1", "IND", 2)])
    with pytest.raises(ValueError, match="more than one hypothetical deduction"):
        apply_scenario(ds.matches, twice)


# --------------------------------------------------------------------------------------
# 6. Qualification status before the Boxing Day Tests
# --------------------------------------------------------------------------------------

def test_status_before_boxing_day(ds, live):
    ev = live
    # Independent exhaustive enumeration (audit/independent_exact.py, 979,776 combinations)
    for t in ("SA", "NZ", "AUS", "IND", "ENG"):
        assert ev.outlook[t].status is Status.IN_CONTENTION, t
    for t in ("WI", "SL", "PAK"):
        assert ev.outlook[t].status is Status.ELIMINATED, t


def test_bangladesh_is_eliminated_before_boxing_day(ds, live):
    # BAN max 68/144 = 47.22 needs SA, AUS, IND, NZ all below it or SA above and the rest
    # below. AUS (< 124.67 pts) and IND (< 102 pts) cannot both stay below 47.22: their
    # five Tests against each other give them at least 40 points combined, but they can
    # take at most 12 + 24 = 36 between them.
    assert live.method == "series"
    assert live.outlook["BAN"].status is Status.ELIMINATED
    assert live.outlook["BAN"].combinations_top_two == 0
    # The conservative fallback cannot see this and still says "in contention".
    bounds = evaluate(ds.series, ds.matches, method="bounds")
    assert bounds.outlook["BAN"].status is Status.IN_CONTENTION
