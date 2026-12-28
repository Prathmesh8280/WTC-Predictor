"""Phase 3: what has to happen for India to reach the WTC final.

    python -m wtc phase3                    # writes results/phase3-analysis.json

Every probability here is exact (probability-weighted enumeration of all 979,776
series-level outcomes, via `season_table.SeasonTable`); the important ones are
cross-checked by Monte Carlo. Three different quantities are kept apart throughout:

* mathematically possible / guaranteed  - true in at least one / every combination of
  results, whatever the model says;
* conditional probability               - P(India qualify | some results), from the model;
* pathway probability                   - P(those results happen at all), from the model.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import replace
from datetime import date, datetime, timezone
from fractions import Fraction
from pathlib import Path

import numpy as np

from .benchmark import _elo_pre_match, _ordered_logit_2, bootstrap_models, run_benchmark, _Y
from .data_loader import Dataset
from .forecast import FOCUS, _fix
from .model import backtest, fit, load_history, select
from .models import TEAMS, Outcome
from .qualification import evaluate
from .rules import to_percent_2dp
from .season_table import SeasonTable
from .simulation import fixture_probabilities, monte_carlo

RESULTS = (("home", Outcome.HOME_WIN), ("away", Outcome.AWAY_WIN), ("draw", Outcome.DRAW))
INDIA_SERIES_NO = 24
MAIN_PATHS = [(5, 0, 0), (4, 1, 0), (4, 0, 1), (3, 2, 0), (3, 1, 1), (3, 0, 2)]
PP = 100.0


def _r(x, k=6):
    return None if x is None else round(float(x), k)


def _pp(x):
    return round(PP * float(x), 2)


def _path_label(w, d, l):
    parts = [f"{w}W"] + ([f"{d}D"] if d else []) + ([f"{l}L"] if l else [])
    return " ".join(parts)


def _winner_name(m, key):
    return {"home": TEAMS[m.home], "away": TEAMS[m.away], "draw": "Draw"}[key]


class Analysis:
    def __init__(self, ds: Dataset, probs, table: SeasonTable):
        self.ds, self.probs, self.tb = ds, probs, table
        self.L = table.series_nos.index(INDIA_SERIES_NO)
        self.paths = table.options[self.L]  # (India wins, Australia wins, draws)
        self.key = table.choice[self.L].astype(np.int64)
        self.w0 = table.weights(probs)
        self.qual = table.in_top(FOCUS)
        self.tie = table.in_tie(FOCUS)
        self.p0 = float(self.w0[self.qual].sum())
        self.fixtures = sorted(ds.fixtures, key=lambda m: (m.start, m.match_id))

    # --- helpers ---------------------------------------------------------------
    def path_index(self, w, d, l):
        return self.paths.index((w, l, d))

    def by_path(self, w):
        k = len(self.paths)
        num = np.bincount(self.key, weights=w * self.qual, minlength=k)
        den = np.bincount(self.key, weights=w, minlength=k)
        return num, den

    def ratio(self, num, den):
        return [None if d <= 0 else float(n / d) for n, d in zip(num, den)]

    def gains_excluding_india(self, team):
        g = self.tb.gained[team].astype(np.int64)
        if team == "AUS":  # Australia's points from the India series are part of the path
            hw, aw, d = (np.array(x) for x in zip(*self.paths))
            g = g - (12 * aw + 4 * d)[self.key]
        return g

    def cmp_with_india(self, team):
        """sign(final PCT of team - final PCT of India), exactly, per aggregate."""
        tb = self.tb
        a = (tb.base_points[team] + tb.gained[team].astype(np.int64)) * tb.final_played[FOCUS]
        b = (tb.base_points[FOCUS] + tb.gained[FOCUS].astype(np.int64)) * tb.final_played[team]
        return np.sign(a - b)

    # --- sections ----------------------------------------------------------------
    def eligibility(self):
        out = []
        for t in TEAMS:
            top, tie = self.tb.in_top(t), self.tb.in_tie(t)
            out.append({
                "code": t, "name": TEAMS[t],
                "mathematicallyPossible": bool((top | tie).any()),
                "guaranteed": bool(top.all()),
                "probability": _r(self.w0[top].sum()),
                "unresolvedTieProbability": _r(self.w0[tie].sum()),
            })
        return sorted(out, key=lambda r: -r["probability"])

    def match_impact(self):
        rows = []
        for m in self.fixtures:
            p = dict(zip(("home", "away", "draw"), self.probs[m.match_id]))
            cond, all_teams, by_path = {}, {}, {}
            for key, o in RESULTS:
                w = self.tb.weights(self.probs, {m.match_id: o})
                cond[key] = float(w[self.qual].sum())
                all_teams[key] = {t: _r(self.tb.probability(t, w)) for t in ("SA", "NZ", "AUS", "IND", "ENG")}
                if m.series_no != INDIA_SERIES_NO:
                    by_path[key] = self.ratio(*self.by_path(w))
            total = sum(p[k] * cond[k] for k in p)
            assert abs(total - self.p0) < 1e-9, (m.match_id, total, self.p0)
            best = max(cond, key=cond.get)
            worst = min(cond, key=cond.get)
            exp_abs = sum(p[k] * abs(cond[k] - self.p0) for k in p)
            move2 = sum(p[k] for k in p if abs(cond[k] - self.p0) >= 0.02)
            row = {
                "matchId": m.match_id, "series": m.series_no, "test": m.test_no,
                "home": m.home, "away": m.away, "venue": m.venue,
                "start": m.start.isoformat(), "dateConfirmed": m.end is not None,
                "involvesIndia": FOCUS in m.teams(),
                "outcomeProbability": {k: _r(v, 4) for k, v in p.items()},
                "indiaIf": {k: _r(v) for k, v in cond.items()},
                "changePP": {k: _pp(v - self.p0) for k, v in cond.items()},
                "bestForIndia": best, "bestForIndiaLabel": _winner_name(m, best),
                "worstForIndia": worst, "worstForIndiaLabel": _winner_name(m, worst),
                "maxSwingPP": _pp(cond[best] - cond[worst]),
                "expectedAbsChangePP": _pp(exp_abs),
                "probabilityOfMoveAtLeast2PP": _r(move2, 4),
                "contendersIf": all_teams,
            }
            if by_path:
                row["_byPath"] = by_path
            rows.append(row)
        ranked = sorted(rows, key=lambda r: -r["expectedAbsChangePP"])
        for i, r in enumerate(ranked, 1):
            r["impactRank"] = i
        for i, r in enumerate(sorted(rows, key=lambda r: -r["maxSwingPP"]), 1):
            r["swingRank"] = i
        return rows

    def series_impact(self):
        out = []
        for lvl, ms in enumerate(self.tb.level_matches):
            k = len(self.tb.options[lvl])
            key = self.tb.choice[lvl].astype(np.int64)
            num = np.bincount(key, weights=self.w0 * self.qual, minlength=k)
            den = np.bincount(key, weights=self.w0, minlength=k)
            opts = []
            for j, (hw, aw, d) in enumerate(self.tb.options[lvl]):
                opts.append({"homeWins": hw, "awayWins": aw, "draws": d,
                             "probability": _r(den[j]), "india": _r(num[j] / den[j]),
                             "changePP": _pp(num[j] / den[j] - self.p0)})
            exp_abs = sum(o["probability"] * abs(o["india"] - self.p0) for o in opts)
            best = max(opts, key=lambda o: o["india"])
            worst = min(opts, key=lambda o: o["india"])
            entry = {"series": ms[0].series_no, "home": ms[0].home, "away": ms[0].away,
                     "testsLeft": len(ms), "outcomes": opts, "best": best, "worst": worst,
                     "maxSwingPP": _pp(best["india"] - worst["india"]),
                     "expectedAbsChangePP": _pp(exp_abs)}
            if ms[0].series_no != INDIA_SERIES_NO:
                kk = key * len(self.paths) + self.key
                size = k * len(self.paths)
                n2 = np.bincount(kk, weights=self.w0 * self.qual, minlength=size).reshape(k, -1)
                d2 = np.bincount(kk, weights=self.w0, minlength=size).reshape(k, -1)
                entry["byIndiaPath"] = {}
                for w_, d_, l_ in MAIN_PATHS:
                    j = self.path_index(w_, d_, l_)
                    vals = [float(n2[o, j] / d2[o, j]) for o in range(k)]
                    bi = int(np.argmax(vals))
                    entry["byIndiaPath"][_path_label(w_, d_, l_)] = {
                        "india": [_r(v) for v in vals],
                        "best": dict(zip(("homeWins", "awayWins", "draws"), self.tb.options[lvl][bi])),
                    }
            out.append(entry)
        return sorted(out, key=lambda e: -e["expectedAbsChangePP"])

    def _threshold(self, team, path_j, india_pct: Fraction):
        """Most points `team` can add (outside the India series) and stay below India."""
        tb = self.tb
        n_left = sum(1 for m in self.fixtures if team in m.teams() and m.series_no != INDIA_SERIES_NO)
        fixed = 0
        if team == "AUS":
            hw, aw, d = self.paths[path_j]
            fixed = 12 * aw + 4 * d
        achievable = sorted({12 * a + 4 * b for a in range(n_left + 1) for b in range(n_left + 1 - a)})
        below = [g for g in achievable if tb.exact_pct(team, fixed + g) < india_pct]
        level = [g for g in achievable if tb.exact_pct(team, fixed + g) == india_pct]
        above = [g for g in achievable if tb.exact_pct(team, fixed + g) > india_pct]
        return {
            "testsLeftOutsideIndiaSeries": n_left,
            "pointsFromIndiaSeries": fixed if team == "AUS" else None,
            "maxPointsAvailable": achievable[-1],
            "maxGainStayingBelow": below[-1] if below else None,
            "gainThatDrawsLevel": level[0] if level else None,
            "minGainToFinishAbove": above[0] if above else None,
            "canFinishAboveIndia": bool(above),
        }

    def pathways(self, contenders):
        num, den = self.by_path(self.w0)
        tie_num = np.bincount(self.key, weights=self.w0 * self.tie, minlength=len(self.paths))
        out = []
        for j, (iw, aw, d) in enumerate(self.paths):
            sel = self.key == j
            q = self.qual[sel]
            india_pct = self.tb.exact_pct(FOCUS, 12 * iw + 4 * d)
            rivals = {}
            for t in contenders:
                if t == FOCUS:
                    continue
                c = self.cmp_with_india(t)[sel]
                ws = self.w0[sel]
                rivals[t] = {
                    "probabilityAboveIndia": _r(ws[c > 0].sum() / ws.sum()),
                    "probabilityLevelWithIndia": _r(ws[c == 0].sum() / ws.sum()),
                    **self._threshold(t, j, india_pct),
                }
            # Representative scenarios: the single most likely full set of series results
            # in which India qualify / miss out, under this India series result.
            reps = {}
            for name, mask in (("qualify", self.qual & sel), ("miss", sel & ~self.qual & ~self.tie)):
                if mask.any():
                    row = int(np.argmax(np.where(mask, self.w0, -1.0)))
                    reps[name] = self.scenario(row)
            out.append({
                "id": _path_label(iw, d, aw), "indiaWins": iw, "draws": d, "indiaLosses": aw,
                "indiaFinalPct": float(to_percent_2dp(india_pct)),
                "pathProbability": _r(den[j]),
                "qualifyIfPath": _r(num[j] / den[j]),
                "unresolvedTieIfPath": _r(tie_num[j] / den[j]),
                "jointProbability": _r(num[j]),
                "mathematicallyPossible": bool((q | self.tie[sel]).any()),
                "guaranteed": bool(q.all()),
                "rivals": rivals,
                "representative": reps,
            })
        return sorted(out, key=lambda r: (-r["indiaWins"], r["indiaLosses"]))

    def scenario(self, row):
        tb = self.tb
        table = []
        for t in TEAMS:
            pts = tb.base_points[t] + int(tb.gained[t][row])
            table.append({"code": t, "points": pts, "played": tb.final_played[t],
                          "pct": float(to_percent_2dp(tb.exact_pct(t, int(tb.gained[t][row]))))})
        table.sort(key=lambda r: -r["pct"])
        return {
            "probability": _r(self.w0[row], 9),
            "series": tb.describe(row),
            "finalTable": table[:5],
            "topTwo": [t for t in TEAMS if tb.top[row] & tb.bit(t)],
            "unresolvedTie": [t for t in TEAMS if tb.tie[row] & tb.bit(t)],
        }

    def rule_check(self, contenders):
        """India top two  <=>  at most one team finishes strictly above India
        (and nobody level with India on the boundary). Counts exceptions."""
        above = sum((self.cmp_with_india(t) > 0).astype(int) for t in contenders if t != FOCUS)
        level = sum((self.cmp_with_india(t) == 0).astype(int) for t in contenders if t != FOCUS)
        clean = level == 0
        predicted = above <= 1
        mismatch = clean & (predicted != self.qual)
        return {"aggregates": int(self.tb.n), "levelOnPctAggregates": int((~clean).sum()),
                "levelOnPctProbability": _r(self.w0[~clean].sum()),
                "ruleMismatches": int(mismatch.sum())}

    def dependency(self, contenders):
        """India's chances by India series result x each rival's points from its other Tests."""
        matrices = {}
        k = len(self.paths)
        for t in contenders:
            if t == FOCUS:
                continue
            g = self.gains_excluding_india(t)
            vals = sorted(set(int(x) for x in np.unique(g)))
            gi = np.searchsorted(np.array(vals), g)
            kk = self.key * len(vals) + gi
            size = k * len(vals)
            n = np.bincount(kk, weights=self.w0 * self.qual, minlength=size).reshape(k, -1)
            d = np.bincount(kk, weights=self.w0, minlength=size).reshape(k, -1)
            rows = []
            for w_, d_, l_ in MAIN_PATHS:
                j = self.path_index(w_, d_, l_)
                rows.append({
                    "indiaPath": _path_label(w_, d_, l_),
                    "india": [_r(n[j, c] / d[j, c]) if d[j, c] > 0 else None for c in range(len(vals))],
                    "gainProbability": [_r(d[j, c] / d[j].sum()) for c in range(len(vals))],
                })
            matrices[t] = {"rival": t, "rivalPointsGained": vals, "rows": rows,
                           "note": "points from the rival's remaining Tests outside the India series"}
        # Two-rival grids for the two teams India mostly need to pass.
        grids = {}
        sa, nz = self.tb.gained["SA"].astype(np.int64), self.tb.gained["NZ"].astype(np.int64)
        sv, nv = sorted(set(sa.tolist())), sorted(set(nz.tolist()))
        si, ni = np.searchsorted(sv, sa), np.searchsorted(nv, nz)
        for w_, d_, l_ in MAIN_PATHS[:4]:
            j = self.path_index(w_, d_, l_)
            sel = self.key == j
            kk = si[sel] * len(nv) + ni[sel]
            n = np.bincount(kk, weights=(self.w0 * self.qual)[sel], minlength=len(sv) * len(nv)).reshape(len(sv), -1)
            d = np.bincount(kk, weights=self.w0[sel], minlength=len(sv) * len(nv)).reshape(len(sv), -1)
            grids[_path_label(w_, d_, l_)] = {
                "rows": "South Africa points gained", "columns": "New Zealand points gained",
                "saGained": sv, "nzGained": nv,
                "india": [[_r(n[a, b] / d[a, b]) if d[a, b] > 0 else None for b in range(len(nv))] for a in range(len(sv))],
                "cellProbability": [[_r(d[a, b] / d.sum()) for b in range(len(nv))] for a in range(len(sv))],
            }
        return {"byRival": matrices, "saByNz": grids}

    def timeline(self, row, label):
        """P(India) after each Test, in date order, along one full set of results.
        Within a series the order of wins, draws and defeats is illustrative."""
        tb = self.tb
        assign = {}
        for lvl, ms in enumerate(tb.level_matches):
            hw, aw, d = tb.options[lvl][tb.choice[lvl, row]]
            seq = [Outcome.HOME_WIN] * hw + [Outcome.DRAW] * d + [Outcome.AWAY_WIN] * aw
            for m, o in zip(ms, seq):
                assign[m.match_id] = o
        fixed, steps = {}, [{"after": None, "india": _r(self.p0)}]
        for m in self.fixtures:
            fixed[m.match_id] = assign[m.match_id]
            w = tb.weights(self.probs, fixed)
            res = {Outcome.HOME_WIN: m.home, Outcome.AWAY_WIN: m.away, Outcome.DRAW: "draw"}[assign[m.match_id]]
            steps.append({"after": m.match_id, "start": m.start.isoformat(),
                          "dateConfirmed": m.end is not None, "result": res,
                          "india": _r(w[self.qual].sum())})
        return {"label": label, "steps": steps}


def _modified(model, **kw):
    return replace(model, **kw)


def _elo_fixture_model(hist, as_of):
    """Elo ratings through `as_of` plus the ordered-logit mapping fitted on all earlier Tests."""
    from .benchmark import ELO_HOME, ELO_K
    from collections import defaultdict

    past = [m for m in hist if m.start < as_of]
    diffs = _elo_pre_match(past)
    predict, _ = _ordered_logit_2(np.array([diffs[m.cricsheet_id] for m in past]),
                                  np.array([_Y[m.result] for m in past]))
    r = defaultdict(lambda: 1500.0)
    for m in sorted(past, key=lambda m: (m.start, m.cricsheet_id)):
        diff = r[m.home] + ELO_HOME - r[m.away] if not m.neutral else r[m.home] - r[m.away]
        e = 1 / (1 + 10 ** (-diff / 400))
        s = {"home": 1.0, "draw": 0.5, "away": 0.0}[m.result]
        r[m.home] += ELO_K * (s - e)
        r[m.away] -= ELO_K * (s - e)

    class _M:
        def probabilities(self, home, away, neutral=False):
            ph, pa, pd = predict(np.array([r[home] + (0 if neutral else ELO_HOME) - r[away]]))[0]
            return float(ph), float(pa), float(pd)

    return _M()


def sensitivity(an: Analysis, hist, model, as_of, key_matches, log=print, n_boot=100):
    """Recompute India's chances and the rooting preferences under other assumptions."""
    tb = an.tb
    cases = [("Production model", model)]
    for f in (0.0, 0.5, 1.5):
        cases.append((f"Home advantage x{f:g}", _modified(model, home_adv={t: v * f for t, v in model.home_adv.items()})))
    for f in (0.5, 1.5):
        cases.append((f"Strength gaps x{f:g}", _modified(model, strength={t: v * f for t, v in model.strength.items()})))
    for dv in (-0.25, 0.25):
        s = dict(model.strength)
        s["IND"] += dv
        cases.append((f"India strength {dv:+.2f}", _modified(model, strength=s)))
    for f in (0.75, 1.25):
        cases.append((f"Draw band x{f:g}", _modified(model, draw_k0=model.draw_k0 + math.log(f))))
    for hl in (1.0, 2.0, 8.0):
        cases.append((f"Half-life {hl:g} y (refit)", fit(hist, as_of, hl, model.variant)))
    cases.append(("Team-strength-only model (refit)", fit(hist, as_of, model.half_life, "strength_only")))
    cases.append(("Elo model", _elo_fixture_model(hist, as_of)))

    i5 = {f"IND-AUS-T{i}": Outcome.HOME_WIN for i in range(1, 6)}

    def evaluate_case(mdl):
        probs = fixture_probabilities(mdl, an.fixtures)
        w = tb.weights(probs)
        res = {"india": float(w[an.qual].sum()),
               "india5W": float(tb.weights(probs, i5)[an.qual].sum()),
               "SA": tb.probability("SA", w), "NZ": tb.probability("NZ", w), "AUS": tb.probability("AUS", w),
               "indVsAus": [round(x, 4) for x in probs["IND-AUS-T1"]]}
        prefs, swing = {}, {}
        for mid in key_matches:
            vals = {k: float(tb.weights(probs, {mid: o})[an.qual].sum()) for k, o in RESULTS}
            prefs[mid] = max(vals, key=vals.get)
            swing[mid] = _pp(max(vals.values()) - min(vals.values()))
        res["preferred"], res["swing"] = prefs, swing
        return res

    base = evaluate_case(model)
    out = []
    for name, mdl in cases:
        r = evaluate_case(mdl)
        flips = [m for m in key_matches if r["preferred"][m] != base["preferred"][m]]
        out.append({"case": name, "india": _r(r["india"]), "india5W": _r(r["india5W"]),
                    "SA": _r(r["SA"]), "NZ": _r(r["NZ"]), "AUS": _r(r["AUS"]),
                    "indVsAusTest": r["indVsAus"],
                    "preferredResults": r["preferred"], "preferenceChanges": flips})
    log(f"  {len(out)} sensitivity cases")

    t = time.time()
    boots = bootstrap_models(hist, as_of, model.variant, model.half_life, b=n_boot)
    bvals, b5, bflip = [], [], {m: 0 for m in key_matches}
    for mdl in boots:
        r = evaluate_case(mdl)
        bvals.append(r["india"])
        b5.append(r["india5W"])
        for m in key_matches:
            bflip[m] += r["preferred"][m] != base["preferred"][m]
    log(f"  {n_boot} bootstrap refits ({time.time() - t:.0f}s)")
    pct = lambda a, q: _r(np.percentile(a, q))  # noqa: E731
    return {
        "cases": out,
        "bootstrap": {
            "refits": n_boot,
            "india": {"mean": _r(np.mean(bvals)), "sd": _r(np.std(bvals)), "p5": pct(bvals, 5), "p95": pct(bvals, 95)},
            "india5W": {"mean": _r(np.mean(b5)), "sd": _r(np.std(b5)), "p5": pct(b5, 5), "p95": pct(b5, 95)},
            "refitsChangingPreferenceByMatch": bflip,
        },
        "baselineSwingPP": base["swing"],
        "note": "A preference change in a Test whose results move India by under 0.1 pp "
                "(Bangladesh v England) is a change between practically equal outcomes.",
    }


ASSUMPTIONS = [
    "Standings and penalties as recorded before the Boxing Day Tests (26 Dec 2026); both "
    "Boxing Day Tests were still in progress at the 28 Dec check and are treated as unplayed.",
    "No further over-rate penalties. A penalty can only lower a team's points; for India's rivals it "
    "would help India.",
    "Tied Tests (none among these teams since 2010) and abandoned Tests are not modelled.",
    "Results of different Tests are independent given the model probabilities; Tests in the same "
    "series have identical probabilities, so their impacts are identical.",
    "Pakistan v New Zealand is modelled as a Pakistan home series (dates and venue TBC).",
    "Team strengths are frozen at their 26 Dec 2026 estimate (no in-season updating).",
    "A tie on PCT that survives series wins and away PCT needs the ICC Test rankings at the end "
    "of the window; such outcomes are reported as unresolved, never assigned. Their probability "
    "is reported wherever it is non-zero.",
    "Teams are excluded from no calculation: all nine are in every enumeration; teams that cannot "
    "reach the top two in any combination of results are reported as eliminated.",
]


def run(ds: Dataset, hist_path: Path, original_path: Path, mc_n: int = 100_000,
        seed: int = 20261226, n_boot: int = 100, log=print) -> dict:
    as_of = date.fromisoformat(str(ds.standings_meta.get("as_of", "2026-12-26")))
    hist = load_history(hist_path)
    original = json.loads(original_path.read_text(encoding="utf-8"))

    t0 = time.time()
    variant, half_life = select(backtest(hist))
    model = fit(hist, as_of, half_life, variant)
    probs = fixture_probabilities(model, ds.fixtures)
    log(f"model {variant}/hl={half_life:g} ({time.time() - t0:.0f}s)")
    t0 = time.time()
    tb = SeasonTable.build(ds.series, ds.matches)
    an = Analysis(ds, probs, tb)
    log(f"season table: {tb.n:,} aggregates ({time.time() - t0:.0f}s); India {an.p0:.6f}")

    elig = an.eligibility()
    contenders = [e["code"] for e in elig if e["mathematicallyPossible"]]
    orig_ind = next(t for t in original["qualification"] if t["code"] == FOCUS)["exact"]
    assert abs(round(an.p0, 6) - orig_ind) < 1e-9, "baseline no longer reproduces the original forecast"

    log("match impact")
    impact = an.match_impact()
    log("series impact")
    series = an.series_impact()
    log("pathways")
    paths = an.pathways(contenders)
    rule = an.rule_check(contenders)
    log("dependency matrices")
    dep = an.dependency(contenders)

    # Rooting guide: rank non-India Tests by expected impact.
    non_india = sorted([r for r in impact if not r["involvesIndia"]], key=lambda r: -r["expectedAbsChangePP"])
    guide = []
    path_labels = [_path_label(*p) for p in MAIN_PATHS]
    for r in non_india[:5]:
        by_path = {}
        for lbl, (w_, d_, l_) in zip(path_labels, MAIN_PATHS):
            j = an.path_index(w_, d_, l_)
            vals = {k: r["_byPath"][k][j] for k, _ in RESULTS}
            best = max(vals, key=vals.get)
            by_path[lbl] = {"preferred": best, "india": {k: _r(v) for k, v in vals.items()},
                            "gapPP": _pp(vals[best] - sorted(vals.values())[-2])}
        guide.append({"matchId": r["matchId"], "home": r["home"], "away": r["away"], "venue": r["venue"],
                      "start": r["start"], "support": r["bestForIndiaLabel"], "preferred": r["bestForIndia"],
                      "opposite": r["worstForIndia"], "indiaIf": r["indiaIf"], "changePP": r["changePP"],
                      "outcomeProbability": r["outcomeProbability"], "expectedAbsChangePP": r["expectedAbsChangePP"],
                      "maxSwingPP": r["maxSwingPP"], "byIndiaPath": by_path,
                      "preferenceDependsOnIndia": len({v["preferred"] for v in by_path.values()}) > 1})
    # Robustness of the rooting advice is checked for every non-India series (one Test
    # stands for its series: Tests in a series have identical probabilities).
    key_matches = []
    for m in an.fixtures:
        if m.series_no != INDIA_SERIES_NO and all(
                an.tb.level_of(k) != an.tb.level_of(m.match_id) for k in key_matches):
            key_matches.append(m.match_id)

    log("Monte Carlo cross-checks")
    cross = []
    checks = [("baseline", {})]
    top = non_india[0]
    oc = dict(RESULTS)
    checks.append((f"{top['matchId']}={top['bestForIndia']}", {top["matchId"]: oc[top["bestForIndia"]]}))
    checks.append((f"{top['matchId']}={top['worstForIndia']}", {top["matchId"]: oc[top["worstForIndia"]]}))
    i41 = {f"IND-AUS-T{i}": o for i, o in zip(range(1, 6), [Outcome.HOME_WIN] * 4 + [Outcome.AWAY_WIN])}
    checks.append(("India 4W 1L", i41))
    cache: dict = {}
    for label, fixed in checks:
        w = tb.weights(probs, fixed)
        ex = float(w[an.qual].sum())
        mc = monte_carlo(ds.series, _fix(ds.matches, fixed), probs, n=mc_n, seed=seed, cache=cache)
        se = mc.stderr(FOCUS)
        cross.append({"check": label, "exact": _r(ex), "monteCarlo": _r(mc.p(FOCUS)), "stdErr": _r(se),
                      "z": round((mc.p(FOCUS) - ex) / se, 2) if se else None})
        log(f"  {label}: exact {ex:.6f}  MC {mc.p(FOCUS):.6f}  z {cross[-1]['z']}")

    log("benchmark")
    bench = run_benchmark(hist, log=log)
    log("sensitivity")
    sens = sensitivity(an, hist, model, as_of, key_matches, log=log, n_boot=n_boot)

    # Timelines for the video: most likely route in, most likely route out, and the
    # most likely 5-0 that still misses.
    w0 = an.w0
    best_row = int(np.argmax(np.where(an.qual, w0, -1)))
    worst_row = int(np.argmax(np.where(~an.qual & ~an.tie, w0, -1)))
    j5 = an.path_index(5, 0, 0)
    miss5 = int(np.argmax(np.where((an.key == j5) & ~an.qual & ~an.tie, w0, -1)))
    timelines = [an.timeline(best_row, "Most likely set of results in which India qualify"),
                 an.timeline(worst_row, "Most likely set of results overall (India miss out)"),
                 an.timeline(miss5, "Most likely 5-0 sweep in which India still miss out")]

    for r in impact:
        r.pop("_byPath", None)

    ev = evaluate(ds.series, ds.matches, method="bounds")
    standings = [{"rank": row.position, "code": row.team, "name": TEAMS[row.team],
                  "played": row.record.played, "won": row.record.won, "lost": row.record.lost,
                  "drawn": row.record.drawn, "deductions": row.record.deductions,
                  "points": row.record.net_points,
                  "pct": float(to_percent_2dp(row.pct)) if row.pct is not None else None}
                 for row in ev.table]

    possible = [p for p in paths if p["mathematicallyPossible"]]
    min_wins = min(p["indiaWins"] for p in possible)
    by_id = {p["id"]: p for p in paths}

    return {
        "meta": {
            "phase": 3,
            "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "dataSnapshot": as_of.isoformat(),
            "statusCheckedOn": "2026-12-28",
            "model": {"variant": variant, "halfLifeYears": half_life, **{k: v for k, v in model.as_dict().items() if k in ("strength", "home_advantage", "draw_k0")}},
            "aggregatesEnumerated": tb.n,
            "matchLevelCombinations": 3 ** len(an.fixtures),
            "monteCarloRunsPerCheck": mc_n, "seed": seed,
        },
        "forecasts": {
            "original": {"asOf": "2026-12-26", "label": "Before the Boxing Day Tests",
                         "file": "results/forecast_2026-12-26.json",
                         "qualification": {t["code"]: t["exact"] for t in original["qualification"]}},
            "updated": {
                "asOf": "2026-12-28", "label": "28 Dec 2026, Boxing Day Tests in progress",
                "completedSinceOriginal": [],
                "inProgress": [
                    {"matchId": "AUS-NZ-T3", "state": "Day 3 stumps: NZ 346-7, lead by 118", "source": "icc_aus_nz_t3_day3"},
                    {"matchId": "SA-ENG-T2", "state": "Day 2 stumps: SA 247 & 83-2, ENG 267 (latest official report)",
                     "source": "icc_sa_eng_t2_day2"},
                ],
                "qualification": {e["code"]: e["probability"] for e in elig},
                "changeFromOriginalPP": {e["code"]: _pp(e["probability"] - next(
                    t["exact"] for t in original["qualification"] if t["code"] == e["code"])) for e in elig},
                "note": "No WTC Test has finished since the original forecast; in-progress Tests are not treated as completed.",
            },
        },
        "standings": standings,
        "remainingFixtures": [
            {"matchId": m.match_id, "home": m.home, "away": m.away, "venue": m.venue,
             "start": m.start.isoformat(), "dateConfirmed": m.end is not None,
             "pHome": _r(probs[m.match_id][0], 4), "pAway": _r(probs[m.match_id][1], 4),
             "pDraw": _r(probs[m.match_id][2], 4)} for m in an.fixtures
        ],
        "eligibility": elig,
        "matchImpact": sorted(impact, key=lambda r: r["impactRank"]),
        "seriesImpact": series,
        "pathways": {
            "baseline": _r(an.p0),
            "minimumIndiaWinsForEligibility": min_wins,
            "canGuaranteeOwnQualification": any(p["guaranteed"] for p in paths),
            "outcomes": paths,
            "mostProbableQualifying": [p["id"] for p in sorted(paths, key=lambda p: -p["jointProbability"])[:5]],
            "mostProbableElimination": [p["id"] for p in sorted(
                paths, key=lambda p: -(p["pathProbability"] - p["jointProbability"]))[:5]],
            "costOfDropping": {
                "drawInsteadOfWinFrom5W": _pp(by_id["4W 1D"]["qualifyIfPath"] - by_id["5W"]["qualifyIfPath"]),
                "lossInsteadOfWinFrom5W": _pp(by_id["4W 1L"]["qualifyIfPath"] - by_id["5W"]["qualifyIfPath"]),
                "singleTest": next(
                    {"win": r["indiaIf"]["home"], "draw": r["indiaIf"]["draw"], "loss": r["indiaIf"]["away"]}
                    for r in impact if r["matchId"] == "IND-AUS-T1"),
            },
            "ruleCheck": rule,
        },
        "dependency": dep,
        "rootingGuide": guide,
        "timelines": timelines,
        "monteCarloCrossChecks": cross,
        "benchmark": bench,
        "sensitivity": sens,
        "uncertainty": {
            "monteCarloStdErrBaseline": cross[0]["stdErr"],
            "exactEnumerationSamplingError": 0.0,
            "modelParameterSd": sens["bootstrap"]["india"]["sd"],
        },
        "assumptions": ASSUMPTIONS,
    }


def write(full: dict, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(full, indent=2) + "\n", encoding="utf-8")
    return path
