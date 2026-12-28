"""Phase 2 forecast: fit the match model, simulate, and export the results.

    python -m wtc simulate                  # 100,000 runs, seed 20261226
    python -m wtc simulate --n 200000 --seed 7 --out results

Writes, under --out (default results/):
  forecast_<as_of>.json         full machine-readable forecast (kept per snapshot date)
  simulation-results.json       the same headline numbers in the video's schema v1.0.0
"""

from __future__ import annotations

import json
import time
from dataclasses import replace
from datetime import date, datetime, timezone
from pathlib import Path

from .data_loader import Dataset, find_data_dir
from .model import backtest, fit, load_history, select
from .models import TEAMS, Outcome
from .qualification import evaluate
from .rules import to_percent_2dp
from .simulation import exact_probabilities, fixture_probabilities, monte_carlo

FOCUS = "IND"
INDIA_SERIES = ["IND-AUS-T1", "IND-AUS-T2", "IND-AUS-T3", "IND-AUS-T4", "IND-AUS-T5"]
INDIA_SCENARIOS = [
    ("5W", "Five wins", "5-0", 5, 0, 0),
    ("4W1D", "Four wins, one draw", "4-0, 1 draw", 4, 1, 0),
    ("4W1L", "Four wins, one loss", "4-1", 4, 0, 1),
    ("3W2D", "Three wins, two draws", "3-0, 2 draws", 3, 2, 0),
    ("3W2L", "Three wins, two losses", "3-2", 3, 0, 2),
]
BOXING_DAY = {
    "AUS-NZ-T3": ("Australia v New Zealand, MCG", {"AUS": Outcome.HOME_WIN, "NZ": Outcome.AWAY_WIN, "draw": Outcome.DRAW}),
    "SA-ENG-T2": ("South Africa v England, Centurion", {"SA": Outcome.HOME_WIN, "ENG": Outcome.AWAY_WIN, "draw": Outcome.DRAW}),
}
LABEL = {"AUS": "Australia win", "NZ": "New Zealand win", "SA": "South Africa win",
         "ENG": "England win", "draw": "Draw"}


def _fix(matches, fixed: dict[str, Outcome]):
    return [replace(m, outcome=fixed[m.match_id]) if m.match_id in fixed else m for m in matches]


def _india_fixed(w: int, d: int, l: int) -> dict[str, Outcome]:
    seq = [Outcome.HOME_WIN] * w + [Outcome.DRAW] * d + [Outcome.AWAY_WIN] * l
    return dict(zip(INDIA_SERIES, seq))


def _r(x: float, k: int = 4) -> float:
    return round(x, k)


def run(
    ds: Dataset,
    history_path: Path,
    n: int = 100_000,
    seed: int = 20261226,
    log=print,
) -> dict:
    as_of = date.fromisoformat(str(ds.standings_meta.get("as_of", "2026-12-26")))
    hist = load_history(history_path)
    t0 = time.time()
    bt = backtest(hist)
    variant, half_life = select(bt)
    model = fit(hist, as_of, half_life, variant)
    log(f"model: {variant}, half-life {half_life:g} y, fitted on {model.n_matches} Tests "
        f"({time.time() - t0:.1f}s)")

    probs = fixture_probabilities(model, ds.fixtures)
    cache: dict = {}

    def both(matches, label, mc_n=n):
        t = time.time()
        ex = exact_probabilities(ds.series, matches, probs)
        mc = monte_carlo(ds.series, matches, probs, n=mc_n, seed=seed, cache=cache) if mc_n else None
        log(f"  {label}: exact IND {ex.top_two[FOCUS]:.4f}"
            + (f", MC {mc.p(FOCUS):.4f}" if mc else "") + f" ({time.time() - t:.1f}s)")
        return ex, mc

    log("baseline")
    base_ex, base_mc = both(ds.matches, "baseline")

    # Convergence: running Monte Carlo estimates against the exact values.
    conv = [
        {"n": c["n"], **{t: _r(c[t]) for t in TEAMS}} for c in base_mc.checkpoints
    ] + [{"n": n, **{t: _r(base_mc.p(t)) for t in TEAMS}}]

    teams = []
    for t in TEAMS:
        se = base_mc.stderr(t)
        teams.append({
            "code": t, "name": TEAMS[t],
            "exact": _r(base_ex.top_two[t], 6),
            "exactUnresolvedTie": _r(base_ex.tie[t], 6),
            "monteCarlo": _r(base_mc.p(t), 6),
            "monteCarloUnresolvedTie": _r(base_mc.p_tie(t), 6),
            "monteCarloStdErr": _r(se, 6),
            "zScore": _r((base_mc.p(t) - base_ex.top_two[t]) / se, 2) if se > 0 else None,
            "finishDistribution": [
                {"rank": i + 1, "probability": _r(c / n)}
                for i, c in enumerate(base_mc.positions[t])
            ],
        })
    teams.sort(key=lambda r: -r["exact"])

    log("India scenarios")
    india = []
    for sid, label, detail, w, d, l in INDIA_SCENARIOS:
        ex, mc = both(_fix(ds.matches, _india_fixed(w, d, l)), sid)
        india.append({
            "id": sid, "label": label, "detail": detail, "wins": w, "draws": d, "losses": l,
            "exact": _r(ex.top_two[FOCUS], 6), "monteCarlo": _r(mc.p(FOCUS), 6),
            "monteCarloStdErr": _r(mc.stderr(FOCUS), 6),
            "unresolvedTie": _r(ex.tie[FOCUS], 6),
            "indiaFinalPct": float(to_percent_2dp(_india_pct(ds, w, d))),
        })

    log("Boxing Day conditionals")
    boxing = []
    for mid, (title, outcomes) in BOXING_DAY.items():
        rows = []
        for key, o in outcomes.items():
            ex, mc = both(_fix(ds.matches, {mid: o}), f"{mid}={key}")
            rows.append({
                "result": key, "label": LABEL[key],
                "modelProbability": _r(probs[mid][[Outcome.HOME_WIN, Outcome.AWAY_WIN, Outcome.DRAW].index(o)]),
                "india": _r(ex.top_two[FOCUS], 6), "indiaMonteCarlo": _r(mc.p(FOCUS), 6),
                "impactPP": _r(100 * (ex.top_two[FOCUS] - base_ex.top_two[FOCUS]), 2),
                "allTeams": {t: _r(ex.top_two[t], 6) for t in TEAMS},
            })
        best = max(rows, key=lambda r: r["india"])
        boxing.append({"matchId": mid, "title": title, "outcomes": rows, "bestForIndia": best["result"]})

    joint = []
    a_id, b_id = list(BOXING_DAY)
    for ka, oa in BOXING_DAY[a_id][1].items():
        for kb, ob in BOXING_DAY[b_id][1].items():
            ex = exact_probabilities(ds.series, _fix(ds.matches, {a_id: oa, b_id: ob}), probs)
            joint.append({
                a_id: ka, b_id: kb, "india": _r(ex.top_two[FOCUS], 6),
                "impactPP": _r(100 * (ex.top_two[FOCUS] - base_ex.top_two[FOCUS]), 2),
            })
    joint.sort(key=lambda r: -r["india"])
    log(f"  joint Boxing Day table done")

    records = evaluate(ds.series, ds.matches, method="bounds")
    standings = []
    for row in records.table:
        r = row.record
        standings.append({
            "rank": row.position, "code": row.team, "name": TEAMS[row.team], "played": r.played,
            "won": r.won, "lost": r.lost, "drawn": r.drawn, "tied": r.tied,
            "deductions": r.deductions, "points": r.net_points, "pointsAvailable": 12 * r.played,
            "pct": float(to_percent_2dp(row.pct)) if row.pct is not None else None,
        })

    fixtures = []
    for m in sorted(ds.fixtures, key=lambda m: (m.start, m.match_id)):
        ph, pa, pd = probs[m.match_id]
        fixtures.append({
            "matchId": m.match_id, "home": m.home, "away": m.away, "venue": m.venue,
            "start": m.start.isoformat() if m.end else None,
            "end": m.end.isoformat() if m.end else None,
            "dateConfirmed": m.end is not None,
            "pHomeWin": _r(ph), "pAwayWin": _r(pa), "pDraw": _r(pd),
        })

    sum_top = sum(base_ex.top_two.values())
    exp_open = base_mc.open_slots / n
    return {
        "meta": {
            "snapshotDate": as_of.isoformat(),
            "snapshotDescription": "standings before the Boxing Day Tests (26 Dec 2026)",
            "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "simulations": n, "seed": seed,
            "historicalData": {
                "source": "Cricsheet men's Test archive (https://cricsheet.org), ODC-BY 1.0",
                "matches": len(hist),
                "window": f"{min(h.start for h in hist)} to {max(h.start for h in hist)}",
            },
        },
        "model": {
            **model.as_dict(),
            "backtest": {k: {**v, "log_loss": _r(v["log_loss"])} for k, v in bt.items()},
        },
        "methodology": METHODOLOGY,
        "assumptions": ASSUMPTIONS,
        "standings": standings,
        "remainingFixtures": fixtures,
        "qualification": teams,
        "convergence": conv,
        "consistency": {
            "sumExactTopTwo": _r(sum_top, 6),
            "sumExactUnresolved": _r(sum(base_ex.tie.values()), 6),
            "exactProbabilityMass": _r(base_ex.total, 9),
            "monteCarloExpectedOpenSlots": _r(exp_open, 6),
            "monteCarloSumTopTwoPlusOpen": _r(sum(base_mc.p(t) for t in TEAMS) + exp_open, 6),
        },
        "india": {"baseline": _r(base_ex.top_two[FOCUS], 6), "scenarios": india},
        "boxingDay": {"matches": boxing, "joint": joint},
    }


def _india_pct(ds: Dataset, w: int, d: int):
    from .standings import compute_records
    from .tiebreak import team_pct

    played = [m for m in ds.matches if m.is_played]
    fixed = _fix([m for m in ds.fixtures if m.match_id in INDIA_SERIES], _india_fixed(w, d, 5 - w - d))
    return team_pct(compute_records(ds.series, played + fixed)["IND"])


METHODOLOGY = (
    "Ordered-logit match model (team strength, home advantage, draw band) fitted by "
    "time-weighted maximum likelihood on Cricsheet Test results since 2010; variant and "
    "half-life chosen by rolling backtest. Each remaining Test is simulated independently; "
    "every simulated season is ranked with the Phase 1 ICC points, PCT and tie-break code. "
    "Cross-checked against exact probability-weighted enumeration of all 3^17 outcomes."
)
ASSUMPTIONS = [
    "Standings and recorded penalties as of 26 Dec 2026, before the Boxing Day Tests.",
    "No further over-rate penalties in any remaining Test.",
    "Results of different Tests are independent given the model probabilities.",
    "Ties (about 1 in 1,000 Tests) and abandonments are not simulated.",
    "Pakistan v New Zealand is modelled as a Pakistan home series (venue TBC).",
    "Team strength is fixed at its 26 Dec 2026 estimate for the rest of the cycle.",
    "A tie that survives series wins and away PCT needs ICC Test rankings at the end of "
    "the window; such seasons are counted as unresolved, not assigned.",
]


VIDEO_SCHEMA = "1.1.0"
# Short labels for the video (schema limits: label <= 34 chars, detail <= 6 chars).
_VIDEO_SCENARIO = {
    "5W": ("Win all five Tests", "5-0"),
    "4W1D": ("Four wins and a draw", "4W 1D"),
    "4W1L": ("Four wins, one defeat", "4-1"),
    "3W2D": ("Three wins, two draws", "3W 2D"),
    "3W2L": ("Three wins, two defeats", "3-2"),
}


def video_payload(full: dict, repo_url: str) -> dict:
    """The video's input (video/SCHEMA.md, schema 1.1.0), built from a saved forecast.

    Every probability the video shows is the exact model probability, the same figure
    as SIMULATION_REPORT.md; the Monte Carlo agrees with it to within sampling error.
    The finishing-position histogram is the one quantity only the Monte Carlo
    produces, so it comes from the simulated seasons.
    """
    ind = next(t for t in full["qualification"] if t["code"] == FOCUS)
    sweep = full["india"]["scenarios"][0]
    assert sweep["id"] == "5W"
    as_of = date.fromisoformat(full["meta"]["snapshotDate"])
    return {
        "meta": {
            "schemaVersion": VIDEO_SCHEMA,
            "cycle": "2025-27",
            "generatedAt": full["meta"]["generatedAt"],
            "dataAsOf": f"{as_of.day} {as_of:%b %Y}, before the Boxing Day Tests",
            "isPlaceholder": False,
            "repoUrl": repo_url,
            "methodology": "Ordered-logit match model + ICC rules",
        },
        "focusTeam": {"code": FOCUS, "name": TEAMS[FOCUS]},
        "standings": [
            {k: s[k] for k in ("rank", "code", "name", "played", "won", "lost", "drawn",
                               "points", "pointsAvailable", "pct")}
            for s in full["standings"]
        ],
        "remainingFixtures": [
            {"opponentCode": "AUS", "opponentName": "Australia", "venue": "home", "tests": 5,
             "window": "21 Jan - 3 Mar 2027"}
        ],
        "simulation": {
            "iterations": full["meta"]["simulations"],
            "qualificationProbability": round(ind["exact"], 6),
            "finishDistribution": [d for d in ind["finishDistribution"] if d["rank"] <= 5],
        },
        "possibility": {
            "stillPossible": ind["exact"] + ind["exactUnresolvedTie"] > 0,
            "bestCaseDetail": "5-0",
            "bestCasePct": sweep["indiaFinalPct"],
            "bestCaseProbability": round(sweep["exact"], 6),
            "bestCaseGuaranteed": sweep["exact"] >= 1.0,
        },
        "scenarios": [
            {"id": s["id"], "label": _VIDEO_SCENARIO[s["id"]][0],
             "detail": _VIDEO_SCENARIO[s["id"]][1], "probability": round(s["exact"], 6)}
            for s in full["india"]["scenarios"]
        ],
        "takeaway": f"Even a 5-0 sweep leaves India at {100 * sweep['exact']:.0f}%: "
        "they need New Zealand or South Africa to slip.",
    }


def write(full: dict, out_dir: Path, repo_url: str) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    a = out_dir / f"forecast_{full['meta']['snapshotDate']}.json"
    b = out_dir / "simulation-results.json"
    a.write_text(json.dumps(full, indent=2) + "\n", encoding="utf-8")
    write_video(full, b, repo_url)
    return [a, b]


def write_video(full: dict, path: Path, repo_url: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(video_payload(full, repo_url), indent=2) + "\n", encoding="utf-8")
    return path


def default_history() -> Path:
    return find_data_dir() / "historical" / "tests.csv"
