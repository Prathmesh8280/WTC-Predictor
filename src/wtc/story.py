"""Phase 4: the data behind "An Indian fan's roadmap to the WTC final" (video + post).

    python -m wtc story            # writes video/data/roadmap.json and results/phase4-story.json

No new modelling. It reuses the Phase 3 season table (exact, 979,776 outcomes) with the
production model, plus the saved Phase 3 analysis, and adds only:
  * who India would share the final with (and so whose place India take);
  * how often each rival finishes above India for each India series result;
  * one fully specified example season, settled step by step, for the animation.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path

import numpy as np

from .forecast import FOCUS
from .models import TEAMS, Outcome
from .phase3 import Analysis, _path_label
from .rules import to_percent_2dp
from .season_table import SeasonTable
from .simulation import fixture_probabilities
from .model import fit, load_history

RIVALS = ("SA", "NZ", "AUS")
ROWS = [  # India v Australia results shown in the video
    ("5W", "Win 5-0", [(5, 0, 0)]),
    ("4W 1D", "Win 4, draw 1", [(4, 1, 0)]),
    ("4W 1L", "Win 4-1", [(4, 0, 1)]),
    ("3W 2D", "Win 3, draw 2", [(3, 2, 0)]),
    ("3W 1D 1L", "Win 3, draw 1, lose 1", [(3, 1, 1)]),
    ("worse", "Anything worse", None),  # everything else
]
# Example season for the animation: the most likely set of results in which India
# qualify after beating Australia 4-1 (India's single most likely qualifying route).
EXAMPLE_PATH = (4, 0, 1)
STEP_ORDER = [21, 22, 24, 23, 25, 27, 26]  # series in calendar order
# Journey video: the same season in fixture order. Sri Lanka v South Africa (3 & 11 Mar)
# comes before Pakistan v New Zealand, whose March dates are not yet announced.
JOURNEY_ORDER = [21, 22, 24, 23, 25, 26, 27]
JOURNEY_WHY = {  # one line per step; facts checked in tests/test_story.py
    21: "New Zealand, India's main rival, lose twice. Australia rise, but India play them next.",
    22: "South Africa pull clear at the top. India are now chasing second place.",
    24: "India jump from fourth to second. The one defeat gives Australia 12 points, but they stay below India.",
    23: "Sri Lanka take a Test off New Zealand. India's chance climbs again.",
    25: "England can't reach the top two in this season. India's chance doesn't move.",
    26: "South Africa drop a Test, but they are already sure of a top-two place. India's chance doesn't move.",
    27: "India needed New Zealand to drop just one Test. They do, and finish below India.",
}
# Watch-list wording where the preferred result depends on India's own series (checked
# against bestByIndiaPath in tests/test_story.py).
WATCH_NOTE = {
    21: "Only while India are winning. If India win just three and lose to Australia, "
        "India no longer want Australia winning here.",
}
SERIES_NAME = {21: "Australia v New Zealand", 22: "South Africa v England",
               23: "New Zealand v Sri Lanka", 24: "India v Australia",
               25: "Bangladesh v England", 26: "Sri Lanka v South Africa",
               27: "Pakistan v New Zealand"}
WHY = {
    23: "New Zealand are India's main rival for second place. Every point they drop helps.",
    27: "New Zealand's last two Tests. A slip here can hand India second place.",
    21: "If India win four or more, Australia can't catch them. New Zealand can.",
    22: "South Africa lead the table. India can only take their place if they drop points.",
    26: "South Africa's last two Tests: another chance for them to drop points.",
    24: "Nothing matters more. Each win lifts India's chance; each defeat helps Australia too.",
    25: "England can't catch India here. This series doesn't move India's chances.",
}


def _r(x, k=4):
    return round(float(x), k)


def _completed_by_series(ds) -> dict[int, tuple[int, int, int]]:
    """(home wins, away wins, draws) already played in each series."""
    out: dict[int, list[int]] = {s.series_no: [0, 0, 0] for s in ds.series}
    for m in ds.matches:
        if m.is_played:
            k = {Outcome.HOME_WIN: 0, Outcome.AWAY_WIN: 1, Outcome.DRAW: 2}.get(m.outcome)
            if k is not None:
                out[m.series_no][k] += 1
    return {k: tuple(v) for k, v in out.items()}


def _drawn(d):
    return f" ({d} drawn)" if d else ""


def _series_result(home, away, hw, aw, d):
    """Full-series scoreline, e.g. 'Australia win 2-1 (1 drawn)'."""
    if hw > aw:
        return f"{TEAMS[home]} win {hw}-{aw}" + _drawn(d)
    if aw > hw:
        return f"{TEAMS[away]} win {aw}-{hw}" + _drawn(d)
    return f"Series drawn {hw}-{aw}" + _drawn(d)


def _lead(home, away, hw, aw, d):
    """Score so far in a series that is under way, e.g. 'New Zealand lead 1-0'."""
    if hw > aw:
        return f"{TEAMS[home]} lead {hw}-{aw}" + _drawn(d)
    if aw > hw:
        return f"{TEAMS[away]} lead {aw}-{hw}" + _drawn(d)
    return f"Level {hw}-{aw}" + _drawn(d)


def _remaining_result(home, away, hw, aw, d):
    """Results of the remaining Tests only, worded so they can't be read as the series score."""
    n = hw + aw + d
    every = "both remaining Tests" if n == 2 else f"all {n} remaining Tests"
    if hw == n:
        return f"{TEAMS[home]} win {every}"
    if aw == n:
        return f"{TEAMS[away]} win {every}"
    if d == n:
        return f"{every[0].upper()}{every[1:]} drawn"
    parts = [f"{TEAMS[home]} win {hw}" if hw else "", f"{TEAMS[away]} win {aw}" if aw else "",
             f"{d} drawn" if d else ""]
    return "Remaining Tests: " + ", ".join(p for p in parts if p)


def build(ds, hist_path: Path, phase3_path: Path, repo_url: str) -> dict:
    p3 = json.loads(phase3_path.read_text(encoding="utf-8"))
    mdl = p3["meta"]["model"]
    model = fit(load_history(hist_path), __import__("datetime").date.fromisoformat(p3["meta"]["dataSnapshot"]),
                mdl["halfLifeYears"], mdl["variant"])
    probs = fixture_probabilities(model, ds.fixtures)
    tb = SeasonTable.build(ds.series, ds.matches)
    an = Analysis(ds, probs, tb)
    assert round(an.p0, 6) == p3["pathways"]["baseline"], "model differs from the Phase 3 analysis"
    w, q = an.w0, an.qual

    # ---- India's own results -----------------------------------------------------------
    paths = {p["id"]: p for p in p3["pathways"]["outcomes"]}
    shown = set()
    india_rows = []
    for rid, label, members in ROWS:
        if members is None:
            ids = [p for p in paths if p not in shown]
        else:
            ids = [_path_label(*m) for m in members]
        shown.update(ids)
        pp = sum(paths[i]["pathProbability"] for i in ids)
        joint = sum(paths[i]["jointProbability"] for i in ids)
        india_rows.append({
            "id": rid, "label": label,
            "indiaPct": paths[ids[0]]["indiaFinalPct"] if len(ids) == 1 else None,
            "pathProbability": _r(pp), "qualifyIfPath": _r(joint / pp if pp else 0, 4),
            "possible": any(paths[i]["mathematicallyPossible"] for i in ids),
        })

    # ---- who India share the final with ------------------------------------------------
    partners = {t: _r(w[q & tb.in_top(t)].sum() / an.p0) for t in ("SA", "NZ", "AUS", "ENG")}
    pairs = []
    for a, b in combinations(TEAMS, 2):
        pr = float(w[tb.in_top(a) & tb.in_top(b)].sum())
        if pr > 0.0005:
            pairs.append({"teams": [a, b], "probability": _r(pr)})
    pairs.sort(key=lambda x: -x["probability"])

    # ---- rival threat by India result ---------------------------------------------------
    threat = []
    for rid, label, members in ROWS[:5]:
        (iw, d, l), = members
        j = an.path_index(iw, d, l)
        sel = an.key == j
        den = w[sel].sum()
        threat.append({
            "id": rid, "label": label,
            "aboveIndia": {t: _r(w[sel & (an.cmp_with_india(t) > 0)].sum() / den) for t in RIVALS},
            "withIndia": {t: _r(w[sel & q & tb.in_top(t)].sum() / den) for t in RIVALS},
            "thresholds": {t: {k: paths[rid]["rivals"][t][k] for k in
                               ("maxGainStayingBelow", "minGainToFinishAbove", "maxPointsAvailable",
                                "canFinishAboveIndia")} for t in RIVALS},
        })

    # ---- rooting guide (per Test numbers from Phase 3; series order by expected impact) --
    impact = {r["matchId"]: r for r in p3["matchImpact"]}
    series_rank = [s["series"] for s in p3["seriesImpact"]]
    fixtures = []
    for no in series_rank:
        ms = sorted((m for m in ds.fixtures if m.series_no == no), key=lambda m: m.start)
        r = impact[ms[0].match_id]
        s = next(x for x in p3["seriesImpact"] if x["series"] == no)
        best, worst = r["bestForIndia"], r["worstForIndia"]
        done = _completed_by_series(ds)[no]
        fixtures.append({
            "series": no, "home": ms[0].home, "away": ms[0].away, "name": SERIES_NAME[no],
            "tests": len(ms), "testsInSeries": len(ms) + sum(done),
            "playedSoFar": {"homeWins": done[0], "awayWins": done[1], "draws": done[2]},
            "scoreSoFar": _lead(ms[0].home, ms[0].away, *done) if sum(done) else None,
            "dates": [m.start.isoformat() for m in ms],
            "datesConfirmed": all(m.end is not None for m in ms),
            "venues": [m.venue for m in ms],
            "support": {"home": ms[0].home, "away": ms[0].away, "draw": "draw"}[best]
            if s["maxSwingPP"] >= 0.1 else None,
            "indiaIf": r["indiaIf"], "outcomeProbability": r["outcomeProbability"],
            "best": best, "worst": worst,
            "seriesExpectedMovePP": s["expectedAbsChangePP"], "seriesSwingPP": s["maxSwingPP"],
            "why": WHY[no],
            "watchNote": WATCH_NOTE.get(no),
            "bestByIndiaPath": {k: v["best"] for k, v in s.get("byIndiaPath", {}).items()},
        })

    # ---- example season, series by series ----------------------------------------------
    j = an.path_index(*EXAMPLE_PATH)
    so_far = _completed_by_series(ds)
    row = int(np.argmax(np.where((an.key == j) & q, w, -1)))
    agg = {d["series"]: d for d in tb.describe(row)}
    from .standings import compute_records
    base = compute_records(ds.series, ds.matches)

    def settle(order, detail=False):
        """Fix the example season's results series by series, in `order`, recording after
        each series the live table and India's exact conditional chance (season table)."""
        fixed: dict[str, Outcome] = {}
        played = {t: base[t].played for t in TEAMS}
        pts = {t: base[t].net_points for t in TEAMS}

        def table():
            rows = [{"code": t, "pct": float(to_percent_2dp(__import__("fractions").Fraction(pts[t], 12 * played[t])))}
                    for t in ("SA", "NZ", "AUS", "IND")]
            rows = sorted(rows, key=lambda x: -x["pct"])
            if detail:
                for r in rows:
                    r.update(points=pts[r["code"]], played=played[r["code"]])
            return rows

        steps = [{"series": None, "label": "Today", "india": _r(an.p0), "table": table()}]
        for no in order:
            a = agg[no]
            ms = sorted((m for m in ds.fixtures if m.series_no == no), key=lambda m: m.test_no)
            alts = []
            if detail and len(ms) == 2:
                # India's exact chance for every possible result of this series, given the journey so far
                lvl = list(tb.series_nos).index(no)
                opts = tb.options[lvl]
                lw = tb.level_weights(probs, fixed)[lvl]
                for i, (h, aw_, d) in enumerate(opts):
                    oh = np.zeros(len(opts))
                    oh[i] = 1.0
                    alts.append({"homeWins": int(h), "awayWins": int(aw_), "draws": int(d),
                                 "label": _remaining_result(a["home"], a["away"], h, aw_, d) if sum(so_far[no])
                                 else _series_result(a["home"], a["away"], h, aw_, d),
                                 "probability": _r(lw[i]),
                                 "india": _r(tb.weights(probs, fixed, {lvl: oh})[q].sum())})
            seq = [Outcome.HOME_WIN] * a["homeWins"] + [Outcome.AWAY_WIN] * a["awayWins"] + [Outcome.DRAW] * a["draws"]
            for m, o in zip(ms, seq):
                assert not m.is_played  # completed results are never overwritten
                fixed[m.match_id] = o
            hw, aw, dr = a["homeWins"], a["awayWins"], a["draws"]
            gain = {a["home"]: 12 * hw + 4 * dr, a["away"]: 12 * aw + 4 * dr}
            for t, g in gain.items():
                pts[t] += g
                played[t] += len(ms)
            p = float(tb.weights(probs, fixed)[q].sum())
            # hw/aw/dr are the results of the REMAINING Tests only; completed Tests of the
            # same series stay fixed and are added to get the full-series scoreline.
            done = so_far[no]
            full = (done[0] + hw, done[1] + aw, done[2] + dr)
            underway = sum(done) > 0
            series_txt = _series_result(a["home"], a["away"], *full)
            st = {"series": no, "label": SERIES_NAME[no], "home": a["home"], "away": a["away"],
                  "remainingTests": len(ms), "testsInSeries": len(ms) + sum(done),
                  "remainingResult": {"homeWins": hw, "awayWins": aw, "draws": dr},
                  "scoreBefore": _lead(a["home"], a["away"], *done) if underway else None,
                  "seriesResult": series_txt,
                  "fullSeries": {"homeWins": full[0], "awayWins": full[1], "draws": full[2]},
                  "result": _remaining_result(a["home"], a["away"], hw, aw, dr) if underway else series_txt,
                  "india": _r(p), "table": table(),
                  "minor": no == 25}
            if detail:
                st.update(pointsGained=gain, dates=[m.start.isoformat() for m in ms],
                          datesConfirmed=all(m.end is not None for m in ms),
                          venues=[m.venue for m in ms], why=JOURNEY_WHY[no], alternatives=alts)
                # the "had it gone the other way" line: the worst alternative after a result that
                # helped India, the best after one that hurt; none if no result could move India
                prev = steps[-1]["india"]
                if alts and len({x["india"] for x in alts}) > 1:
                    pick = min if p >= prev else max
                    st["contrast"] = pick(alts, key=lambda x: x["india"])
                else:
                    st["contrast"] = None
            steps.append(st)
        assert steps[-1]["india"] == 1.0
        return steps

    steps = settle(STEP_ORDER)
    journey = settle(JOURNEY_ORDER, detail=True)
    final_top = [t for t in TEAMS if tb.top[row] & tb.bit(t)]

    # ---- the surprise: same PCT, very different chance -----------------------------------
    a, b = paths["3W 2L"], paths["2W 3D"]
    surprise = {
        "pct": a["indiaFinalPct"], "assert": a["indiaFinalPct"] == b["indiaFinalPct"],
        "threeWinsTwoLosses": {"qualify": a["qualifyIfPath"], "ausAbove": a["rivals"]["AUS"]["probabilityAboveIndia"]},
        "twoWinsThreeDraws": {"qualify": b["qualifyIfPath"], "ausAbove": b["rivals"]["AUS"]["probabilityAboveIndia"]},
    }
    assert surprise["assert"]

    bench = p3["benchmark"]["metrics"]
    sens = p3["sensitivity"]
    case = {c["case"]: c["india"] for c in sens["cases"]}
    return {
        "meta": {
            "generatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "forecastDate": "26 Dec 2026", "forecastNote": "before the Boxing Day Tests",
            "checkedOn": "28 Dec 2026",
            "checkNote": "Boxing Day Tests still in progress at the last official check",
            "repoUrl": repo_url,
        },
        "standings": [s for s in p3["standings"] if s["code"] in ("SA", "NZ", "AUS", "IND", "ENG")],
        "baseline": {e["code"]: e["probability"] for e in p3["eligibility"] if e["probability"] > 0},
        "eliminated": [e["code"] for e in p3["eligibility"] if not e["mathematicallyPossible"]],
        "indiaResults": india_rows,
        "partners": partners,
        "finalPairs": pairs,
        "threat": threat,
        "australiaAboveIndia": [
            {"id": i, "probability": paths[i]["rivals"]["AUS"]["probabilityAboveIndia"],
             "canPass": paths[i]["rivals"]["AUS"]["canFinishAboveIndia"]}
            for i in ("5W", "4W 1D", "4W 1L", "3W 2D", "3W 1D 1L", "3W 2L")
        ],
        "fixtures": fixtures,
        "example": {"indiaResult": "4W 1L", "probabilityOfThisExactSeason": _r(w[row], 6),
                    "steps": steps, "finalTopTwo": final_top},
        # The same example season in fixture order, for the journey-led video (v3).
        "journey": {"indiaResult": "4W 1L", "probabilityOfThisExactSeason": _r(w[row], 6),
                    "order": JOURNEY_ORDER, "finalTopTwo": final_top, "steps": journey},
        "surprise": surprise,
        "method": {
            "historicalTests": 641, "since": 2010, "outcomes": tb.n, "matchCombinations": 3 ** len(an.fixtures),
            "monteCarloSeasons": 100_000,
            "logLoss": {k: bench[k]["logLoss"] for k in ("base_rates", "strength_only", "elo", "selected")},
            "range": {"low": min(case.values()), "high": max(case.values()),
                      "bootP5": sens["bootstrap"]["india"]["p5"], "bootP95": sens["bootstrap"]["india"]["p95"]},
        },
    }


def write(story: dict, *paths: Path) -> list[Path]:
    text = json.dumps(story, indent=2) + "\n"
    for p in paths:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return list(paths)
