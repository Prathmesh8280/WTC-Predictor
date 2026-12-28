"""Phase 3: season table, match impact, pathways and the exported analysis."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("scipy")

from wtc.benchmark import metrics  # noqa: E402
from wtc.data_loader import find_data_dir  # noqa: E402
from wtc.forecast import _fix  # noqa: E402
from wtc.model import VARIANTS, fit, load_history  # noqa: E402
from wtc.models import TEAMS, Outcome  # noqa: E402
from wtc.phase3 import Analysis  # noqa: E402
from wtc.qualification import evaluate  # noqa: E402
from wtc.season_table import SeasonTable  # noqa: E402
from wtc.simulation import exact_probabilities, fixture_probabilities  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
ANALYSIS = ROOT / "results" / "phase3-analysis.json"
ORIGINAL = ROOT / "results" / "forecast_2026-12-26.json"
AS_OF = date(2026, 12, 26)


@pytest.fixture(scope="module")
def history():
    return load_history(find_data_dir() / "historical" / "tests.csv")


@pytest.fixture(scope="module")
def probs(ds, history):
    return fixture_probabilities(fit(history, AS_OF, 4.0, "global_home"), ds.fixtures)


@pytest.fixture(scope="module")
def table(ds):
    return SeasonTable.build(ds.series, ds.matches)


@pytest.fixture(scope="module")
def an(ds, probs, table):
    return Analysis(ds, probs, table)


@pytest.fixture(scope="module")
def saved():
    return json.loads(ANALYSIS.read_text(encoding="utf-8"))


# ------------------------------------------------------------ season table ----------


def test_table_reproduces_exact_enumeration(ds, probs, table):
    ex = exact_probabilities(ds.series, ds.matches, probs)
    w = table.weights(probs)
    assert w.sum() == pytest.approx(1.0, abs=1e-12)
    for t in TEAMS:
        assert table.probability(t, w) == pytest.approx(ex.top_two[t], abs=1e-12)
        assert float(w[table.in_tie(t)].sum()) == pytest.approx(ex.tie[t], abs=1e-12)


@pytest.mark.parametrize("fixed", [
    {"AUS-NZ-T3": Outcome.AWAY_WIN},
    {"PAK-NZ-T2": Outcome.HOME_WIN, "SA-ENG-T3": Outcome.DRAW},
    {f"IND-AUS-T{i}": o for i, o in zip(range(1, 6), [Outcome.HOME_WIN] * 3 + [Outcome.DRAW, Outcome.AWAY_WIN])},
])
def test_reweighting_equals_re_enumeration(ds, probs, table, fixed):
    """Fixing Tests by reweighting must equal running the enumerator with them played."""
    ex = exact_probabilities(ds.series, _fix(ds.matches, fixed), probs)
    w = table.weights(probs, fixed)
    for t in ("SA", "NZ", "AUS", "IND", "ENG"):
        assert table.probability(t, w) == pytest.approx(ex.top_two[t], abs=1e-12)


def test_table_matches_preserved_original_forecast(probs, table):
    original = json.loads(ORIGINAL.read_text(encoding="utf-8"))
    w = table.weights(probs)
    for row in original["qualification"]:
        assert round(table.probability(row["code"], w), 6) == row["exact"]
    five = {f"IND-AUS-T{i}": Outcome.HOME_WIN for i in range(1, 6)}
    assert round(table.probability("IND", table.weights(probs, five)), 6) == original["india"]["scenarios"][0]["exact"]


def test_gained_points_match_recomputed_records(ds, table):
    """Points recorded per aggregate equal a from-scratch recomputation for sample rows."""
    from wtc.standings import compute_records

    rng = np.random.default_rng(1)
    for row in rng.integers(0, table.n, size=25):
        fixed = {}
        for lvl, ms in enumerate(table.level_matches):
            hw, aw, d = table.options[lvl][table.choice[lvl, row]]
            seq = [Outcome.HOME_WIN] * hw + [Outcome.AWAY_WIN] * aw + [Outcome.DRAW] * d
            fixed.update({m.match_id: o for m, o in zip(ms, seq)})
        rec = compute_records(ds.series, _fix(ds.matches, fixed))
        for t in TEAMS:
            assert rec[t].net_points == table.base_points[t] + int(table.gained[t][row])
        ev = evaluate(ds.series, _fix(ds.matches, fixed))
        top = {t for t, o in ev.outlook.items() if o.status.value == "qualified"}
        assert top == {t for t in TEAMS if table.top[row] & table.bit(t)}


# -------------------------------------------------------------- analysis ------------


def test_law_of_total_probability_per_match(an, probs):
    for m in an.fixtures:
        p = dict(zip(("home", "away", "draw"), probs[m.match_id]))
        total = 0.0
        for k, o in (("home", Outcome.HOME_WIN), ("away", Outcome.AWAY_WIN), ("draw", Outcome.DRAW)):
            total += p[k] * an.tb.probability("IND", an.tb.weights(probs, {m.match_id: o}))
        assert total == pytest.approx(an.p0, abs=1e-12)


def test_tests_in_one_series_are_exchangeable(an, probs):
    a = an.tb.probability("IND", an.tb.weights(probs, {"AUS-NZ-T3": Outcome.HOME_WIN}))
    b = an.tb.probability("IND", an.tb.weights(probs, {"AUS-NZ-T4": Outcome.HOME_WIN}))
    assert a == pytest.approx(b, abs=1e-15)


def test_sweep_thresholds_match_closed_form(an):
    """After 5-0 India finish on 136/216; SA (on 84/10, 14 Tests) and NZ (76/10, 16 Tests)."""
    paths = {p["id"]: p for p in an.pathways(["SA", "NZ", "AUS", "IND", "ENG"])}
    sweep = paths["5W"]
    assert sweep["indiaFinalPct"] == 62.96
    assert sweep["rivals"]["SA"]["minGainToFinishAbove"] == 24  # 108/168 = 64.29% > 62.96%
    assert sweep["rivals"]["SA"]["maxGainStayingBelow"] == 20  # 104/168 = 61.90%
    assert sweep["rivals"]["NZ"]["minGainToFinishAbove"] == 48  # 124/192 = 64.58%
    assert sweep["rivals"]["NZ"]["maxGainStayingBelow"] == 44  # 120/192 = 62.50%
    assert not sweep["rivals"]["AUS"]["canFinishAboveIndia"]
    assert not sweep["guaranteed"] and sweep["mathematicallyPossible"]


def test_rule_at_most_one_team_above(an):
    """India reach the final iff at most one team finishes above them on PCT, whenever no
    team is level with India (level cases go to the tie-breaks)."""
    assert an.rule_check(["SA", "NZ", "AUS", "IND", "ENG"])["ruleMismatches"] == 0


# ---------------------------------------------------------- benchmark & model --------


def test_strength_only_is_benchmark_not_candidate(history):
    assert "strength_only" not in VARIANTS
    m = fit(history, AS_OF, 4.0, "strength_only")
    assert all(v == 0 for v in m.home_adv.values())


def test_metrics_on_perfect_and_uniform_predictions():
    y = np.array([0, 1, 2, 0])
    perfect = np.eye(3)[y]
    assert metrics(perfect, y)["brier"] == 0 and metrics(perfect, y)["accuracy"] == 1
    uniform = np.full((4, 3), 1 / 3)
    assert metrics(uniform, y)["logLoss"] == pytest.approx(np.log(3))
    assert metrics(uniform, y)["brier"] == pytest.approx(2 / 3)


# ------------------------------------------------------------ exported JSON ----------


def test_export_is_consistent(saved):
    p = saved["pathways"]
    assert sum(o["pathProbability"] for o in p["outcomes"]) == pytest.approx(1, abs=1e-5)
    assert sum(o["jointProbability"] for o in p["outcomes"]) == pytest.approx(p["baseline"], abs=1e-5)
    assert len(saved["eligibility"]) == len(TEAMS)  # nobody silently dropped
    assert saved["forecasts"]["updated"]["completedSinceOriginal"] == []
    assert all(v == 0 for v in saved["forecasts"]["updated"]["changeFromOriginalPP"].values())
    for c in saved["monteCarloCrossChecks"]:
        assert abs(c["z"]) < 3.5


def test_exported_scenarios_are_feasible_and_settle_as_claimed(ds, saved):
    """Every representative scenario is a legal set of series results, and the Phase 1
    engine, run from scratch on it, gives the stated final top two."""
    by_series = {}
    for m in ds.fixtures:
        by_series.setdefault(m.series_no, []).append(m)
    scenarios = [rep for o in saved["pathways"]["outcomes"] for rep in o["representative"].values()]
    assert scenarios
    for sc in scenarios:
        fixed = {}
        for s in sc["series"]:
            ms = sorted(by_series[s["series"]], key=lambda m: m.test_no)
            assert s["homeWins"] + s["awayWins"] + s["draws"] == len(ms) == s["tests"]
            seq = ([Outcome.HOME_WIN] * s["homeWins"] + [Outcome.AWAY_WIN] * s["awayWins"]
                   + [Outcome.DRAW] * s["draws"])
            fixed.update({m.match_id: o for m, o in zip(ms, seq)})
        assert len(fixed) == len(ds.fixtures)
        ev = evaluate(ds.series, _fix(ds.matches, fixed))
        top = sorted(t for t, o in ev.outlook.items() if o.status.value == "qualified")
        assert top == sorted(sc["topTwo"])


def test_timelines_end_at_certainty(saved):
    for t in saved["timelines"]:
        assert t["steps"][0]["india"] == saved["pathways"]["baseline"]
        assert t["steps"][-1]["india"] in (0.0, 1.0)
