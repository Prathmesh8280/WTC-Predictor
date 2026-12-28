"""Model credibility: rolling-origin benchmark against simple baselines.

Every candidate is scored on the same Tests, with the same chronological splits:
for each year Y in 2022-2026, a model may use only Tests that started before
1 January Y (Elo additionally updates on results earlier in year Y, which a
forecaster would also know). Nothing from year Y's results enters a prediction for
a Test in year Y before that Test is played.

Candidates
    base_rates     training-set frequencies of home win / away win / draw
    strength_only  ordered logit with team strengths and a draw band, no home advantage
    elo            Elo ratings (K=20, home advantage 100 points, fixed in advance, not
                   tuned), mapped to home/draw/away by a two-parameter ordered logit fitted
                   on earlier Tests
    selected       the production model (variant and half-life chosen by backtest)
    nested         an honest version of "selected": for year Y the variant and half-life
                   are chosen using only years before Y (2022 uses the production default)

Metrics: multiclass log loss, multiclass Brier score (sum over the three outcomes of
squared error), accuracy of the most likely outcome, and calibration tables.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from datetime import date

import numpy as np
from scipy.optimize import minimize

from .model import VARIANTS, HistMatch, fit

YEARS = (2022, 2023, 2024, 2025, 2026)
HALF_LIVES = (1.0, 2.0, 4.0, 8.0)
_Y = {"home": 0, "away": 1, "draw": 2}  # column order of every probability array
ELO_K, ELO_HOME = 20.0, 100.0


def _tests_in(hist, y):
    return [m for m in hist if date(y, 1, 1) <= m.start < date(y + 1, 1, 1)]


def _model_probs(mdl, tests):
    return np.array([mdl.probabilities(m.home, m.away, m.neutral) for m in tests])


def metrics(p: np.ndarray, y: np.ndarray) -> dict:
    n = len(y)
    onehot = np.zeros_like(p)
    onehot[np.arange(n), y] = 1
    ll = -np.log(np.clip(p[np.arange(n), y], 1e-12, 1))
    return {
        "logLoss": float(ll.mean()),
        "brier": float(((p - onehot) ** 2).sum(axis=1).mean()),
        "accuracy": float((p.argmax(axis=1) == y).mean()),
        "n": n,
    }


def calibration(p: np.ndarray, y: np.ndarray, edges=(0, 0.2, 0.4, 0.6, 0.8, 1.0001)) -> dict:
    """Per outcome: predicted vs observed frequency in probability bins, plus ECE."""
    out = {}
    for name, k in _Y.items():
        rows, ece = [], 0.0
        for lo, hi in zip(edges[:-1], edges[1:]):
            sel = (p[:, k] >= lo) & (p[:, k] < hi)
            if sel.sum() == 0:
                continue
            pred, obs = float(p[sel, k].mean()), float((y[sel] == k).mean())
            rows.append({"bin": f"{lo:.1f}-{min(hi, 1):.1f}", "n": int(sel.sum()),
                         "predicted": round(pred, 4), "observed": round(obs, 4)})
            ece += sel.sum() / len(y) * abs(pred - obs)
        out[name] = {"bins": rows, "ece": round(ece, 4),
                     "meanPredicted": round(float(p[:, k].mean()), 4),
                     "observed": round(float((y == k).mean()), 4)}
    return out


# --------------------------------------------------------------------------- Elo


def _elo_pre_match(hist: list[HistMatch]) -> dict[str, float]:
    """Pre-match rating difference (home - away, incl. home advantage) per Test."""
    r: dict[str, float] = defaultdict(lambda: 1500.0)
    out = {}
    for m in sorted(hist, key=lambda m: (m.start, m.cricsheet_id)):
        diff = r[m.home] + (0.0 if m.neutral else ELO_HOME) - r[m.away]
        out[m.cricsheet_id] = diff
        e = 1 / (1 + 10 ** (-diff / 400))
        s = {"home": 1.0, "draw": 0.5, "away": 0.0}[m.result]
        r[m.home] += ELO_K * (s - e)
        r[m.away] -= ELO_K * (s - e)
    return out


def _ordered_logit_2(x: np.ndarray, y: np.ndarray):
    """Fit P(home)=sig(a x - kappa), P(away)=sig(-kappa - a x)."""

    def nll(th):
        a, k0 = th
        kap = math.exp(k0)
        pa = 1 / (1 + np.exp(kap + a * x))
        ph = 1 / (1 + np.exp(kap - a * x))
        p = np.stack([ph, pa, 1 - ph - pa], axis=1)
        return -np.log(np.clip(p[np.arange(len(y)), y], 1e-12, 1)).sum()

    a, k0 = minimize(nll, [0.005, math.log(0.8)], method="L-BFGS-B").x

    def predict(xs):
        kap = math.exp(k0)
        pa = 1 / (1 + np.exp(kap + a * xs))
        ph = 1 / (1 + np.exp(kap - a * xs))
        return np.stack([ph, pa, 1 - ph - pa], axis=1)

    return predict, {"slope": float(a), "drawK0": float(k0)}


# ---------------------------------------------------------------------- benchmark


def run_benchmark(hist: list[HistMatch], log=print, n_boot: int = 2000, seed: int = 7) -> dict:
    tests = {y: _tests_in(hist, y) for y in YEARS}
    y_all = np.array([_Y[m.result] for y in YEARS for m in tests[y]])
    preds: dict[str, list[np.ndarray]] = defaultdict(list)

    # every ordered-logit candidate, per year (also gives the nested selection)
    cand = [(v, hl) for v in VARIANTS for hl in HALF_LIVES]
    per_year: dict[tuple, dict[int, np.ndarray]] = {c: {} for c in cand}
    for v, hl in cand:
        for y in YEARS:
            per_year[(v, hl)][y] = _model_probs(fit(hist, date(y, 1, 1), hl, v), tests[y])
    log(f"  {len(cand)} candidates x {len(YEARS)} years fitted")

    def ll_of(p, ys):
        return float(-np.log(np.clip(p[np.arange(len(ys)), ys], 1e-12, 1)).mean())

    ys = {y: np.array([_Y[m.result] for m in tests[y]]) for y in YEARS}
    pooled = {c: np.concatenate([per_year[c][y] for y in YEARS]) for c in cand}
    scores = {c: ll_of(pooled[c], y_all) for c in cand}
    selected = min(scores, key=scores.get)
    worst = max(scores, key=scores.get)

    nested_choice = {}
    for y in YEARS:
        prior = [x for x in YEARS if x < y]
        if not prior:
            c = ("team_home_draw", 2.0)  # fit()'s documented default, fixed before any data
        else:
            def prior_ll(c):
                p = np.concatenate([per_year[c][x] for x in prior])
                return ll_of(p, np.concatenate([ys[x] for x in prior]))
            c = min(cand, key=prior_ll)
        nested_choice[y] = c
        preds["nested"].append(per_year[c][y])
        preds["selected"].append(per_year[selected][y])

    elo_diff = _elo_pre_match(hist)
    elo_params = {}
    for y in YEARS:
        train = [m for m in hist if m.start < date(y, 1, 1)]
        n = len(train)
        freq = np.array([sum(m.result == k for m in train) / n for k in _Y])
        preds["base_rates"].append(np.tile(freq, (len(tests[y]), 1)))
        preds["strength_only"].append(
            _model_probs(fit(hist, date(y, 1, 1), selected[1], "strength_only"), tests[y]))
        xtr = np.array([elo_diff[m.cricsheet_id] for m in train])
        ytr = np.array([_Y[m.result] for m in train])
        predict, prm = _ordered_logit_2(xtr, ytr)
        elo_params[y] = prm
        preds["elo"].append(predict(np.array([elo_diff[m.cricsheet_id] for m in tests[y]])))

    P = {k: np.concatenate(v) for k, v in preds.items()}
    order = ["base_rates", "strength_only", "elo", "nested", "selected"]
    table = {k: metrics(P[k], y_all) for k in order}
    calib = {k: calibration(P[k], y_all) for k in ("base_rates", "elo", "selected")}

    # Paired bootstrap of per-Test log-loss differences (selected minus each baseline).
    rng = np.random.default_rng(seed)
    idx = np.arange(len(y_all))
    ll = {k: -np.log(np.clip(P[k][idx, y_all], 1e-12, 1)) for k in order}
    boot = {}
    samples = rng.integers(0, len(y_all), size=(n_boot, len(y_all)))
    for k in order:
        if k == "selected":
            continue
        d = ll["selected"] - ll[k]
        bs = d[samples].mean(axis=1)
        boot[k] = {"meanDiff": round(float(d.mean()), 4),
                   "ci95": [round(float(np.percentile(bs, 2.5)), 4), round(float(np.percentile(bs, 97.5)), 4)],
                   "shareBootstrapSelectedBetter": round(float((bs < 0).mean()), 4)}

    return {
        "testYears": list(YEARS),
        "testMatches": int(len(y_all)),
        "observedFrequencies": {k: round(float((y_all == v).mean()), 4) for k, v in _Y.items()},
        "selected": {"variant": selected[0], "halfLife": selected[1]},
        "candidates": {f"{v}/hl={hl:g}": round(s, 4) for (v, hl), s in sorted(scores.items(), key=lambda x: x[1])},
        "candidateSpread": {"best": round(scores[selected], 4), "worst": round(scores[worst], 4),
                            "worstCandidate": f"{worst[0]}/hl={worst[1]:g}"},
        "nestedChoices": {str(y): f"{v}/hl={hl:g}" for y, (v, hl) in nested_choice.items()},
        "elo": {"k": ELO_K, "homeAdvantage": ELO_HOME, "mapping": {str(y): p for y, p in elo_params.items()}},
        "metrics": {k: {m: round(v, 4) if isinstance(v, float) else v for m, v in d.items()} for k, d in table.items()},
        "pairedBootstrapLogLoss": boot,
        "calibration": calib,
        "perYear": {
            str(y): {k: metrics(preds[k][i], ys[y]) for k in order} for i, y in enumerate(YEARS)
        },
    }


def bootstrap_models(hist, as_of, variant, half_life, b: int = 100, seed: int = 11):
    """Refit the production model on `b` resamples of the history (parameter uncertainty)."""
    rng = random.Random(seed)
    train = [m for m in hist if m.start < as_of]
    out = []
    for _ in range(b):
        sample = [train[rng.randrange(len(train))] for _ in train]
        out.append(fit(sample, as_of, half_life, variant))
    return out


__all__ = ["run_benchmark", "bootstrap_models", "metrics", "calibration"]
