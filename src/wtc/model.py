"""Match-outcome probabilities for a Test: home win / draw / away win.

Model (an ordered logit, fitted by penalised, time-weighted maximum likelihood):

    d        = s[home] - s[away] + h[home]          (h = 0 at a neutral venue)
    kappa    = exp(k0 + c[host])                    (half-width of the draw band)
    P(away)  = sigmoid(-kappa - d)
    P(home)  = sigmoid(d - kappa)
    P(draw)  = 1 - P(home) - P(away)

* s[t]  team strength (logit scale). Ridge-penalised towards 0, which also fixes the
        scale's origin.
* h[t]  = h0 + u[t]: a common home advantage plus a team-specific deviation that is
        ridge-penalised towards 0 (so teams with little data fall back to h0).
* c[x]  host-country deviation of the draw band (pitches and conditions differ),
        ridge-penalised towards 0. Optional (variant "team_home_draw").
* Recent form enters only through time decay: each match is weighted
        0.5 ** (age_in_years / half_life).

The history is Cricsheet's men's Test archive (data/historical/tests.csv, built by
tools/build_history.py). Ties and no-results would be dropped (there are none
among these teams since 2010): the WTC simulation draws home win / away win / draw only.

The variant and half-life are chosen by a rolling-origin backtest (see `backtest`):
for each year Y, fit on everything before 1 January Y and score the log loss of the
predictions for the Tests played in Y.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from .models import TEAMS

TEAM_LIST = list(TEAMS)
TI = {t: i for i, t in enumerate(TEAM_LIST)}
N = len(TEAM_LIST)

VARIANTS = ("global_home", "team_home", "team_home_draw")
RIDGE_STRENGTH = 0.5
RIDGE_HOME = 2.0
RIDGE_DRAW = 2.0


@dataclass(frozen=True)
class HistMatch:
    cricsheet_id: str
    start: date
    home: str
    away: str
    neutral: bool
    result: str  # "home", "away" or "draw"


def load_history(path: str | Path) -> list[HistMatch]:
    out = []
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            res = r["result"]
            if res == r["home"]:
                y = "home"
            elif res == r["away"]:
                y = "away"
            elif res == "draw":
                y = "draw"
            else:
                continue  # tie / no_result
            out.append(
                HistMatch(r["cricsheet_id"], date.fromisoformat(r["start"]), r["home"],
                          r["away"], r["neutral"] == "1", y)
            )
    return out


@dataclass
class FittedModel:
    variant: str
    half_life: float
    as_of: date
    strength: dict[str, float]
    home_adv: dict[str, float]
    draw_k0: float
    draw_host: dict[str, float]
    n_matches: int
    effective_n: float
    extra: dict = field(default_factory=dict)

    def probabilities(self, home: str, away: str, neutral: bool = False) -> tuple[float, float, float]:
        """(P home win, P away win, P draw)."""
        d = self.strength[home] - self.strength[away]
        if not neutral:
            d += self.home_adv[home]
        kappa = math.exp(self.draw_k0 + (0.0 if neutral else self.draw_host.get(home, 0.0)))
        p_away = _sig(-kappa - d)
        p_home = _sig(d - kappa)
        return p_home, p_away, 1.0 - p_home - p_away

    def as_dict(self) -> dict:
        return {
            "variant": self.variant,
            "half_life_years": self.half_life,
            "as_of": self.as_of.isoformat(),
            "training_matches": self.n_matches,
            "effective_matches": round(self.effective_n, 1),
            "strength": {t: round(v, 4) for t, v in self.strength.items()},
            "home_advantage": {t: round(v, 4) for t, v in self.home_adv.items()},
            "draw_k0": round(self.draw_k0, 4),
            "draw_host_deviation": {t: round(v, 4) for t, v in self.draw_host.items()},
        }


def _sig(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def _arrays(matches: list[HistMatch], as_of: date, half_life: float):
    hi = np.array([TI[m.home] for m in matches])
    ai = np.array([TI[m.away] for m in matches])
    home_flag = np.array([0.0 if m.neutral else 1.0 for m in matches])
    y = np.array([{"away": 0, "draw": 1, "home": 2}[m.result] for m in matches])
    age = np.array([(as_of - m.start).days / 365.25 for m in matches])
    w = 0.5 ** (age / half_life)
    return hi, ai, home_flag, y, w


def _unpack(theta, variant):
    s = theta[:N]
    h0 = theta[N]
    u = theta[N + 1 : 2 * N + 1] if variant != "global_home" else np.zeros(N)
    k0 = theta[2 * N + 1]
    c = theta[2 * N + 2 : 3 * N + 2] if variant == "team_home_draw" else np.zeros(N)
    return s, h0, u, k0, c


def fit(
    matches: list[HistMatch],
    as_of: date,
    half_life: float = 2.0,
    variant: str = "team_home_draw",
) -> FittedModel:
    """Fit on matches that started before `as_of`, decay measured from `as_of`.

    `variant="strength_only"` is a benchmark baseline, not a production candidate
    (it is not in VARIANTS): it has no home advantage at all.
    """
    if variant not in VARIANTS + ("strength_only",):
        raise ValueError(f"unknown variant {variant!r}")
    train = [m for m in matches if m.start < as_of]
    hi, ai, hf, y, w = _arrays(train, as_of, half_life)
    if variant == "strength_only":
        hf = np.zeros_like(hf)  # home advantage never enters; h0 stays at its start, 0

    def nll(theta):
        s, h0, u, k0, c = _unpack(theta, variant)
        d = s[hi] - s[ai] + hf * (h0 + u[hi])
        kappa = np.exp(k0 + hf * c[hi])
        lo = -kappa - d  # logit of P(away)
        up = kappa - d  # logit of P(away or draw)
        p_away = 1 / (1 + np.exp(-lo))
        p_le_draw = 1 / (1 + np.exp(-up))
        p = np.where(y == 0, p_away, np.where(y == 1, p_le_draw - p_away, 1 - p_le_draw))
        ll = np.sum(w * np.log(np.clip(p, 1e-12, 1)))
        pen = RIDGE_STRENGTH * np.sum(s**2) + RIDGE_HOME * np.sum(u**2) + RIDGE_DRAW * np.sum(c**2)
        return -ll + pen

    theta0 = np.zeros(3 * N + 2)
    theta0[2 * N + 1] = math.log(0.8)
    res = minimize(nll, theta0, method="L-BFGS-B")
    if not res.success:
        raise RuntimeError(f"model fit failed: {res.message}")
    s, h0, u, k0, c = _unpack(res.x, variant)
    return FittedModel(
        variant=variant,
        half_life=half_life,
        as_of=as_of,
        strength={t: float(s[i]) for i, t in enumerate(TEAM_LIST)},
        home_adv={t: float(h0 + u[i]) for i, t in enumerate(TEAM_LIST)},
        draw_k0=float(k0),
        draw_host={t: float(c[i]) for i, t in enumerate(TEAM_LIST)},
        n_matches=len(train),
        effective_n=float(w.sum()),
        extra={"objective": float(res.fun)},
    )


def log_loss(model: FittedModel, matches: list[HistMatch]) -> float:
    total = 0.0
    for m in matches:
        ph, pa, pd = model.probabilities(m.home, m.away, m.neutral)
        p = {"home": ph, "away": pa, "draw": pd}[m.result]
        total -= math.log(max(p, 1e-12))
    return total / len(matches)


def base_rate_log_loss(train: list[HistMatch], test: list[HistMatch]) -> float:
    """Benchmark: the overall home/away/draw frequencies of the training data."""
    n = len(train)
    freq = {k: sum(1 for m in train if m.result == k) / n for k in ("home", "away", "draw")}
    return -sum(math.log(freq[m.result]) for m in test) / len(test)


def backtest(
    matches: list[HistMatch],
    years: tuple[int, ...] = (2022, 2023, 2024, 2025, 2026),
    half_lives: tuple[float, ...] = (1.0, 2.0, 4.0, 8.0),
    variants: tuple[str, ...] = VARIANTS,
) -> dict:
    """Rolling-origin backtest. Returns per-candidate mean log loss over all test matches."""
    results = {}
    tests_by_year = {
        y: [m for m in matches if date(y, 1, 1) <= m.start < date(y + 1, 1, 1)] for y in years
    }
    n_test = sum(len(v) for v in tests_by_year.values())
    base = 0.0
    for y, tests in tests_by_year.items():
        base += base_rate_log_loss([m for m in matches if m.start < date(y, 1, 1)], tests) * len(tests)
    results["base_rates"] = {"log_loss": base / n_test, "test_matches": n_test}
    for v in variants:
        for hl in half_lives:
            total = 0.0
            for y, tests in tests_by_year.items():
                mdl = fit(matches, date(y, 1, 1), hl, v)
                total += log_loss(mdl, tests) * len(tests)
            results[f"{v}/hl={hl:g}"] = {
                "variant": v, "half_life": hl, "log_loss": total / n_test, "test_matches": n_test,
            }
    return results


def select(bt: dict) -> tuple[str, float]:
    best = min((k for k in bt if k != "base_rates"), key=lambda k: bt[k]["log_loss"])
    return bt[best]["variant"], bt[best]["half_life"]


__all__ = [
    "HistMatch", "FittedModel", "load_history", "fit", "log_loss", "backtest", "select",
    "VARIANTS",
]
