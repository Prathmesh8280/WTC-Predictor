"""The video's input must be exactly what the engine generates from the saved forecast."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from wtc.forecast import VIDEO_SCHEMA, video_payload

ROOT = Path(__file__).resolve().parents[1]
FORECAST = ROOT / "results" / "forecast_2026-12-26.json"
VIDEO_JSON = ROOT / "video" / "data" / "simulation-results.json"
REPO_URL = "github.com/Prathmesh8280/WTC-Predictor"

pytestmark = pytest.mark.skipif(
    not (FORECAST.exists() and VIDEO_JSON.exists()), reason="forecast or video data missing"
)


@pytest.fixture(scope="module")
def full():
    return json.loads(FORECAST.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def video():
    return json.loads(VIDEO_JSON.read_text(encoding="utf-8"))


def _shown(p: float, digits: int = 1) -> str:
    """Python mirror of fmtProb in video/src/theme.ts."""
    floor = 10 ** -digits / 100
    if 0 < p < floor:
        return f"<{floor * 100:.{digits}f}%"
    return f"{p * 100:.{digits}f}%"


def test_video_json_is_generated_not_hand_edited(full, video):
    assert video == video_payload(full, REPO_URL)
    # The copy kept with the results is the same file.
    assert json.loads((ROOT / "results" / "simulation-results.json").read_text(encoding="utf-8")) == video


def test_no_placeholder_data(video):
    assert video["meta"]["isPlaceholder"] is False
    assert video["meta"]["schemaVersion"] == VIDEO_SCHEMA
    def strings(x):
        if isinstance(x, dict):
            for v in x.values():
                yield from strings(v)
        elif isinstance(x, list):
            for v in x:
                yield from strings(v)
        elif isinstance(x, str):
            yield x

    assert not [s for s in strings(video) if "PLACEHOLDER" in s.upper() or "example" in s]


def test_on_screen_numbers_match_the_report(full, video):
    ind = next(t for t in full["qualification"] if t["code"] == "IND")
    assert video["simulation"]["qualificationProbability"] == pytest.approx(ind["exact"], abs=1e-6)
    assert _shown(video["simulation"]["qualificationProbability"]) == "9.9%"
    assert [_shown(s["probability"]) for s in video["scenarios"]] == [
        "76.0%", "52.7%", "39.8%", "29.7%", "<0.1%",
    ]
    for s, ref in zip(video["scenarios"], full["india"]["scenarios"]):
        assert s["probability"] == pytest.approx(ref["exact"], abs=1e-6)
    pos = video["possibility"]
    assert pos == {
        "stillPossible": True, "bestCaseDetail": "5-0", "bestCasePct": 62.96,
        "bestCaseProbability": pytest.approx(0.760425, abs=1e-6), "bestCaseGuaranteed": False,
    }
    assert _shown(pos["bestCaseProbability"], 0) == "76%"
    assert video["simulation"]["iterations"] == full["meta"]["simulations"] == 100_000


def test_standings_and_distribution(full, video):
    assert [r["rank"] for r in video["standings"]] == sorted(r["rank"] for r in video["standings"])
    assert [(r["code"], r["pct"]) for r in video["standings"]] == [
        (r["code"], r["pct"]) for r in full["standings"]
    ]
    dist = video["simulation"]["finishDistribution"]
    assert [d["rank"] for d in dist] == [1, 2, 3, 4, 5]
    # Top-two share of the simulated seasons agrees with the headline within MC error.
    ind = next(t for t in full["qualification"] if t["code"] == "IND")
    assert dist[0]["probability"] + dist[1]["probability"] == pytest.approx(ind["monteCarlo"], abs=2e-4)


def test_schema_layout_limits(video):
    assert len(video["takeaway"]) <= 90
    assert len(video["meta"]["methodology"]) <= 70
    assert len(video["possibility"]["bestCaseDetail"]) <= 6
    for s in video["scenarios"]:
        assert len(s["label"]) <= 34 and len(s["detail"]) <= 6
    for f in video["remainingFixtures"]:
        assert 2 <= len(f["opponentCode"]) <= 4 and f["venue"] in ("home", "away", "neutral")
