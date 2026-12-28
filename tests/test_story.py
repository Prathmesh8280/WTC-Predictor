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
