"""Phase 4: the roadmap video's data agrees with the Phase 3 analysis (no recomputation)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "video" / "data" / "roadmap.json"


@pytest.fixture(scope="module")
def s():
    return json.loads(STORY.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def p3():
    return json.loads((ROOT / "results" / "phase3-analysis.json").read_text(encoding="utf-8"))


def test_series_scorelines_respect_completed_tests(s):
    """Hypothetical results cover only unplayed Tests; full-series scores include the played ones."""
    from wtc.data_loader import load_dataset
    from wtc.story import _completed_by_series, _series_result

    done = _completed_by_series(load_dataset(ROOT / "data"))
    assert done[21] == (0, 1, 1) and done[22] == (0, 1, 0)  # NZ 1-0 (1 drawn), ENG 1-0 at 26 Dec
    for f in s["fixtures"]:
        d = done[f["series"]]
        assert f["testsInSeries"] == f["tests"] + sum(d)
        assert (f["scoreSoFar"] is not None) == (sum(d) > 0)
    for st in s["example"]["steps"][1:]:
        d = done[st["series"]]
        r, full = st["remainingResult"], st["fullSeries"]
        assert (full["homeWins"], full["awayWins"], full["draws"]) == (
            d[0] + r["homeWins"], d[1] + r["awayWins"], d[2] + r["draws"])
        assert st["seriesResult"] == _series_result(st["home"], st["away"], *full.values())
        if sum(d):  # under way: the headline must not read as a full-series score
            assert st["scoreBefore"] and "remaining" in st["result"].lower()
        else:
            assert st["scoreBefore"] is None and st["result"] == st["seriesResult"]


def test_video_copy_matches_results_copy(s):
    assert s == json.loads((ROOT / "results" / "phase4-story.json").read_text(encoding="utf-8"))


def test_headline_numbers_match_phase3(s, p3):
    assert s["baseline"]["IND"] == p3["pathways"]["baseline"]
    by_id = {p["id"]: p for p in p3["pathways"]["outcomes"]}
    for row in s["indiaResults"][:5]:
        assert row["qualifyIfPath"] == pytest.approx(by_id[row["id"]]["qualifyIfPath"], abs=1e-4)
    shown = {r["id"] for r in s["indiaResults"][:5]}
    # the video labels "Anything worse" as "India finish on <surprise pct>% or less"
    assert max(p["indiaFinalPct"] for i, p in by_id.items() if i not in shown) == s["surprise"]["pct"]
    worse = s["indiaResults"][-1]
    assert worse["pathProbability"] == pytest.approx(1 - sum(r["pathProbability"] for r in s["indiaResults"][:5]), abs=1e-3)


def test_partner_shares_add_up(s):
    india_pairs = sum(p["probability"] for p in s["finalPairs"] if "IND" in p["teams"])
    assert india_pairs == pytest.approx(s["baseline"]["IND"], abs=1e-3)
    assert sum(s["partners"].values()) == pytest.approx(1, abs=1e-3)
    assert max(s["partners"], key=s["partners"].get) == "SA"


def test_wording_backed_by_data(s):
    # "If India win 4 or more, Australia can't catch them" (and not after 3W 2D either)
    assert [r["canPass"] for r in s["australiaAboveIndia"]] == [False, False, False, False, True, True]
    sweep = s["threat"][0]["thresholds"]
    assert sweep["SA"]["maxGainStayingBelow"] == 20 and sweep["NZ"]["minGainToFinishAbove"] == 48
    sp = s["surprise"]
    assert round(sp["twoWinsThreeDraws"]["qualify"] / sp["threeWinsTwoLosses"]["qualify"]) == 18


def test_rooting_matches_phase3(s, p3):
    best = {r["series"]: r for r in p3["seriesImpact"]}
    for f in s["fixtures"]:
        if f["series"] == 25:
            assert f["support"] is None  # Bangladesh v England does not matter to India
            continue
        winner = {"home": f["home"], "away": f["away"], "draw": "draw"}[f["best"]]
        assert f["support"] == winner
        assert f["indiaIf"][f["best"]] > s["baseline"]["IND"] > f["indiaIf"][f["worst"]]
    assert [f["series"] for f in s["fixtures"]] == [r["series"] for r in p3["seriesImpact"]]


def test_example_season_is_consistent(s, p3):
    steps = s["example"]["steps"]
    assert steps[0]["india"] == pytest.approx(s["baseline"]["IND"], abs=1e-4)
    aus_nz = next(r for r in p3["seriesImpact"] if r["series"] == 21)
    two_nil = next(o for o in aus_nz["outcomes"] if o["homeWins"] == 2)
    assert steps[1]["india"] == pytest.approx(two_nil["india"], abs=1e-4)
    assert steps[-1]["india"] == 1.0 and "IND" in s["example"]["finalTopTwo"]
    assert sum(1 for st in steps[1:]) == 7  # every remaining series, in calendar order


# ---------------------------------------------------------------- journey video (v3)
def _step(s, no):
    return next(st for st in s["journey"]["steps"][1:] if st["series"] == no)


def _pos(st, code):
    return [r["code"] for r in st["table"]].index(code)


def test_journey_is_the_example_season_in_fixture_order(s):
    j, ex = s["journey"], s["example"]
    assert j["order"] == [21, 22, 24, 23, 25, 26, 27]
    key = lambda st: (st["series"], st["remainingResult"]["homeWins"], st["remainingResult"]["awayWins"],
                      st["remainingResult"]["draws"])
    assert sorted(map(key, j["steps"][1:])) == sorted(map(key, ex["steps"][1:]))  # same season
    assert j["probabilityOfThisExactSeason"] == ex["probabilityOfThisExactSeason"]
    assert j["steps"][0] == ex["steps"][0] or j["steps"][0]["india"] == ex["steps"][0]["india"]
    assert [r["pct"] for r in j["steps"][-1]["table"]] == [r["pct"] for r in ex["steps"][-1]["table"]]
    # same order for the first five series, so the same conditional chances
    for a, b in zip(j["steps"][1:6], ex["steps"][1:6]):
        assert a["series"] == b["series"] and a["india"] == b["india"]
    assert j["steps"][-1]["india"] == 1.0
    # fixture chronology: confirmed series by start date, the unannounced one last
    dated = [st for st in j["steps"][1:] if st["datesConfirmed"]]
    assert [st["dates"][0] for st in dated] == sorted(st["dates"][0] for st in dated)
    assert not j["steps"][-1]["datesConfirmed"]


def test_journey_alternatives_match_each_step(s):
    prev = s["journey"]["steps"][0]["india"]
    for st in s["journey"]["steps"][1:]:
        alts = st["alternatives"]
        if st["series"] == 24:
            assert alts == [] and st["contrast"] is None
        else:
            r = st["remainingResult"]
            chosen = next(a for a in alts if (a["homeWins"], a["awayWins"], a["draws"]) ==
                          (r["homeWins"], r["awayWins"], r["draws"]))
            assert chosen["india"] == st["india"]
            assert sum(a["probability"] for a in alts) == pytest.approx(1, abs=1e-3)
            if len({a["india"] for a in alts}) == 1:
                assert st["contrast"] is None  # "no change for India" / "doesn't move"
            else:
                pick = min if st["india"] >= prev else max
                assert st["contrast"]["india"] == pick(a["india"] for a in alts)
        prev = st["india"]
    # "The stakes: New Zealand win 2-0? India are out" - and any other result qualifies India
    last = s["journey"]["steps"][-1]
    assert last["home"] == "PAK" and last["away"] == "NZ"
    for a in last["alternatives"]:
        assert a["india"] == (0.0 if a["awayWins"] == 2 else 1.0)
    assert last["contrast"]["label"] == "New Zealand win 2-0"


def test_journey_wording_backed_by_data(s):
    today = s["journey"]["steps"][0]
    assert round(today["india"], 1) == 0.1  # "roughly a 10% chance"
    assert [round(r["qualifyIfPath"] * 100) for r in s["indiaResults"][:5]] == [76, 53, 40, 30, 3]
    # 21: "New Zealand ... lose twice. Australia rise"
    st = _step(s, 21)
    assert st["remainingResult"] == {"homeWins": 2, "awayWins": 0, "draws": 0}
    assert _pos(st, "AUS") < _pos(today, "AUS")
    # 22: "South Africa pull clear at the top"
    assert _pos(_step(s, 22), "SA") == 0
    # 24: "India jump from fourth to second ... Australia 12 points, but they stay below India"
    before = s["journey"]["steps"][s["journey"]["steps"].index(_step(s, 24)) - 1]
    st = _step(s, 24)
    assert _pos(before, "IND") == 3 and _pos(st, "IND") == 1
    assert st["pointsGained"]["AUS"] == 12 and _pos(st, "AUS") > _pos(st, "IND")
    # 25 and 26: "India's chance doesn't move"; 26: SA "already sure of a top-two place"
    for no in (25, 26):
        assert len({a["india"] for a in _step(s, no)["alternatives"]}) == 1
    pre = _step(s, 25)["table"]
    row = {r["code"]: r for r in pre}
    sa_worst = row["SA"]["points"] / (12 * (row["SA"]["played"] + 2))
    nz_best = (row["NZ"]["points"] + 24) / (12 * (row["NZ"]["played"] + 2))
    final = {r["code"]: r for r in s["journey"]["steps"][-1]["table"]}
    assert sa_worst * 100 > max(nz_best * 100, final["IND"]["pct"], final["AUS"]["pct"])
    assert final["IND"]["played"] == row["IND"]["played"] and final["AUS"]["played"] == row["AUS"]["played"]
    # 27: New Zealand finish below India; India and South Africa in the final
    assert _pos(_step(s, 27), "NZ") > _pos(_step(s, 27), "IND")
    assert set(s["journey"]["finalTopTwo"]) == {"IND", "SA"}


def test_watch_list_nuance_backed_by_data(s):
    aus_nz = next(f for f in s["fixtures"] if f["series"] == 21)
    best = aus_nz["bestByIndiaPath"]
    # "Only while India are winning. If India win just three and lose to Australia,
    #  India no longer want Australia winning here."
    for path in ("5W", "4W 1D", "4W 1L", "3W 2D"):
        assert best[path] == {"homeWins": 2, "awayWins": 0, "draws": 0}
    for path in ("3W 1D 1L", "3W 2L"):
        assert best[path]["homeWins"] < 2
    assert aus_nz["watchNote"]
    # slide cut's closing card: "Your teams until March" = the sides the watch list backs
    assert {f["support"] for f in s["fixtures"] if f["support"]} == {"IND", "SL", "PAK", "AUS", "ENG"}
