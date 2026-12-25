"""Phase 2: match model, Monte Carlo simulation and exact weighted enumeration."""

from __future__ import annotations

import math
from dataclasses import replace
from datetime import date

import pytest

pytest.importorskip("numpy")
pytest.importorskip("scipy")

from wtc.data_loader import find_data_dir  # noqa: E402
from wtc.forecast import _fix, _india_fixed, _india_pct  # noqa: E402
from wtc.model import backtest, fit, load_history, select  # noqa: E402
from wtc.models import TEAMS, Outcome  # noqa: E402
from wtc.qualification import evaluate  # noqa: E402
from wtc.rules import to_percent_2dp  # noqa: E402
from wtc.simulation import exact_probabilities, fixture_probabilities, monte_carlo  # noqa: E402

AS_OF = date(2026, 12, 26)


@pytest.fixture(scope="module")
def history():
    return load_history(find_data_dir() / "historical" / "tests.csv")


@pytest.fixture(scope="module")
def model(history):
    return fit(history, AS_OF, 4.0, "global_home")


@pytest.fixture(scope="module")
def probs(ds, model):
    return fixture_probabilities(model, ds.fixtures)


# ---------------------------------------------------------------- model -----------


def test_history_is_cricsheet_tests_between_wtc_teams(history):
    assert len(history) > 600
    assert all(h.home in TEAMS and h.away in TEAMS for h in history)
    assert max(h.start for h in history) < AS_OF  # nothing from the future


def test_fit_uses_only_matches_before_the_cutoff(history):
    m = fit(history, date(2020, 1, 1), 4.0, "global_home")
    assert m.n_matches == sum(1 for h in history if h.start < date(2020, 1, 1))


def test_probabilities_are_valid_and_home_advantage_is_positive(model, probs):
    for ph, pa, pd in probs.values():
        assert min(ph, pa, pd) > 0 and math.isclose(ph + pa + pd, 1.0)
    assert all(v > 0 for v in model.home_adv.values())
    # Equal teams: home side favoured, a neutral venue is symmetric.
    ph, pa, _ = model.probabilities("IND", "IND")
    assert ph > pa
    ph, pa, _ = model.probabilities("IND", "IND", neutral=True)
    assert math.isclose(ph, pa)


def test_fit_is_deterministic(history, model):
    again = fit(history, AS_OF, 4.0, "global_home")
    assert again.strength == model.strength and again.draw_k0 == model.draw_k0


def test_backtest_selected_model_beats_base_rates(history):
    bt = backtest(history, years=(2024, 2025), half_lives=(4.0,), variants=("global_home",))
    v, hl = select(bt)
    assert bt[f"{v}/hl={hl:g}"]["log_loss"] < bt["base_rates"]["log_loss"]


# ---------------------------------------------------------------- exact -----------


def test_exact_mass_is_one_and_two_finalists(ds, probs):
    ex = exact_probabilities(ds.series, ds.matches, probs)
    assert ex.total == pytest.approx(1.0, abs=1e-9)
    # Two places: outright finalists plus places left to unresolved ties.
    assert sum(ex.top_two.values()) <= 2 + 1e-9
    assert sum(ex.top_two.values()) + sum(ex.tie.values()) >= 2 - 1e-9


def test_uniform_probabilities_reproduce_phase1_combination_counts(ds, live):
    """With every result equally likely, probabilities are Phase 1 counts / 3^17."""
    third = 1 / 3
    uniform = {m.match_id: (third, third, third) for m in ds.fixtures}
    ex = exact_probabilities(ds.series, ds.matches, uniform)
    total = 3 ** len(ds.fixtures)
    for t, o in live.outlook.items():
        assert ex.top_two[t] * total == pytest.approx(o.combinations_top_two, rel=1e-9, abs=1e-6)
        assert ex.tie[t] * total == pytest.approx(o.combinations_unresolved, rel=1e-9, abs=1e-6)


def test_certain_results_give_the_deterministic_table(ds):
    """Probability 1 on one outcome per Test must match Phase 1 on that season."""
    certain = {m.match_id: (1.0, 0.0, 0.0) for m in ds.fixtures}
    ex = exact_probabilities(ds.series, ds.matches, certain)
    season = [replace(m, outcome=Outcome.HOME_WIN) if not m.is_played else m for m in ds.matches]
    final = evaluate(ds.series, season)
    for t, o in final.outlook.items():
        assert ex.top_two[t] == pytest.approx(1.0 if o.status.value == "qualified" else 0.0)


# ---------------------------------------------------------------- Monte Carlo -----


def test_monte_carlo_is_reproducible(ds, probs):
    a = monte_carlo(ds.series, ds.matches, probs, n=2_000, seed=11)
    b = monte_carlo(ds.series, ds.matches, probs, n=2_000, seed=11)
    c = monte_carlo(ds.series, ds.matches, probs, n=2_000, seed=12)
    assert a.top_two == b.top_two and a.positions == b.positions
    assert a.top_two != c.top_two


def test_monte_carlo_agrees_with_exact(ds, probs):
    n = 20_000
    mc = monte_carlo(ds.series, ds.matches, probs, n=n, seed=3)
    ex = exact_probabilities(ds.series, ds.matches, probs)
    for t in TEAMS:
        se = max(math.sqrt(ex.top_two[t] * (1 - ex.top_two[t]) / n), 1 / n)
        assert abs(mc.p(t) - ex.top_two[t]) < 5 * se, t
    # Every season has exactly two finalists or open places.
    assert sum(mc.top_two.values()) + mc.open_slots == 2 * n
    assert all(sum(v) == n for v in mc.positions.values())


def test_shared_cache_does_not_leak_between_scenarios(ds, probs):
    """Regression: scenarios fixing the same Tests to different results once shared
    cache entries, so every India scenario reported the 5-0 figure."""
    shared: dict = {}
    five = _fix(ds.matches, _india_fixed(5, 0, 0))
    two_losses = _fix(ds.matches, _india_fixed(3, 0, 2))
    a = monte_carlo(ds.series, five, probs, n=3_000, seed=5, cache=shared)
    b = monte_carlo(ds.series, two_losses, probs, n=3_000, seed=5, cache=shared)
    fresh = monte_carlo(ds.series, two_losses, probs, n=3_000, seed=5)
    assert b.top_two == fresh.top_two
    assert a.p("IND") > 0.5 > b.p("IND")


def test_monte_carlo_rejects_bad_probabilities(ds, probs):
    bad = dict(probs)
    bad["IND-AUS-T1"] = (0.5, 0.5, 0.5)
    with pytest.raises(ValueError):
        monte_carlo(ds.series, ds.matches, bad, n=10)


# ---------------------------------------------------------------- India -----------


def test_india_scenarios_are_ordered_and_five_wins_is_62_96(ds, probs):
    p = {}
    for w, d, l in [(5, 0, 0), (4, 1, 0), (4, 0, 1), (3, 2, 0), (3, 0, 2)]:
        ms = _fix(ds.matches, _india_fixed(w, d, l))
        p[(w, d, l)] = exact_probabilities(ds.series, ms, probs).top_two["IND"]
    assert str(to_percent_2dp(_india_pct(ds, 5, 0))) == "62.96"
    assert p[(5, 0, 0)] >= p[(4, 1, 0)] >= p[(4, 0, 1)]
    assert p[(4, 1, 0)] >= p[(3, 2, 0)] >= p[(3, 0, 2)]


def test_boxing_day_conditionals_average_to_baseline(ds, probs):
    """Law of total probability: sum_o P(o) * P(IND | o) = P(IND)."""
    base = exact_probabilities(ds.series, ds.matches, probs).top_two["IND"]
    for mid in ("AUS-NZ-T3", "SA-ENG-T2"):
        mix = 0.0
        for k, o in enumerate((Outcome.HOME_WIN, Outcome.AWAY_WIN, Outcome.DRAW)):
            cond = exact_probabilities(ds.series, _fix(ds.matches, {mid: o}), probs)
            mix += probs[mid][k] * cond.top_two["IND"]
        assert mix == pytest.approx(base, abs=1e-9)
