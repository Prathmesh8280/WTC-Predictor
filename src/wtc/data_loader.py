"""Load and validate the structured data files in data/."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path

import yaml

from .models import TEAMS, Deduction, Match, Outcome, Series

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def _read(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def _as_date(v) -> date | None:
    if v is None or isinstance(v, date):
        return v
    return date.fromisoformat(str(v))


@dataclass
class PublishedRow:
    team: str
    played: int
    won: int
    lost: int
    drawn: int
    tied: int
    deductions: int
    points: int
    pct: Decimal


@dataclass
class Dataset:
    sources: dict[str, dict]
    series: list[Series]
    completed: list[Match]
    fixtures: list[Match]
    published: list[PublishedRow]
    standings_meta: dict

    @property
    def matches(self) -> list[Match]:
        return self.completed + self.fixtures


def load_sources(path: Path) -> dict[str, dict]:
    out = {}
    for s in _read(path)["sources"]:
        if s["id"] in out:
            raise ValueError(f"Duplicate source id {s['id']}")
        out[s["id"]] = s
    return out


def load_series(path: Path) -> list[Series]:
    return [
        Series(
            series_no=int(s["number"]),  # not "no": YAML 1.1 reads that as False
            home=s["home"],
            away=s["away"],
            num_matches=int(s["matches"]),
            name=s.get("name"),
        )
        for s in _read(path)["series"]
    ]


def _parse_result(raw, home: str, away: str, mid: str) -> Outcome | None:
    if raw is None:
        return None
    v = str(raw).strip()
    if v == home:
        return Outcome.HOME_WIN
    if v == away:
        return Outcome.AWAY_WIN
    try:
        return Outcome(v.lower())
    except ValueError:
        raise ValueError(f"{mid}: bad result {raw!r}") from None


def _parse_match(d: dict) -> Match:
    deds = tuple(
        Deduction(
            team=x["team"],
            points=int(x["points"]),
            reason=x.get("reason", "slow over-rate"),
            source_ids=tuple(x.get("sources", [])),
            verified=bool(x.get("verified", True)),
            note=x.get("note", ""),
        )
        for x in d.get("deductions", []) or []
    )
    return Match(
        match_id=d["id"],
        series_no=int(d["series"]),
        test_no=int(d["test"]),
        home=d["home"],
        away=d["away"],
        venue=d.get("venue", ""),
        start=_as_date(d["start"]),
        end=_as_date(d.get("end")),
        outcome=_parse_result(d.get("result"), d["home"], d["away"], d["id"]),
        deductions=deds,
        source_ids=tuple(d.get("sources", [])),
        note=d.get("note", ""),
    )


def load_matches(path: Path, expect_played: bool) -> list[Match]:
    ms = [_parse_match(d) for d in _read(path)["matches"]]
    for m in ms:
        if expect_played and not m.is_played:
            raise ValueError(f"{m.match_id} in {path.name} has no result")
        if not expect_played and m.is_played:
            raise ValueError(f"{m.match_id} in {path.name} already has a result")
    return ms


def load_published_standings(path: Path) -> tuple[list[PublishedRow], dict]:
    raw = _read(path)
    rows = [
        PublishedRow(
            team=r["team"],
            played=int(r["played"]),
            won=int(r["won"]),
            lost=int(r["lost"]),
            drawn=int(r["drawn"]),
            tied=int(r.get("tied", 0)),
            deductions=int(r["deductions"]),
            points=int(r["points"]),
            pct=Decimal(str(r["pct"])),
        )
        for r in raw["teams"]
    ]
    meta = {k: v for k, v in raw.items() if k != "teams"}
    return rows, meta


def _check_source_refs(ds: Dataset) -> None:
    missing = set()
    for m in ds.matches:
        missing |= {s for s in m.source_ids if s not in ds.sources}
        for d in m.deductions:
            missing |= {s for s in d.source_ids if s not in ds.sources}
    missing |= {s for s in ds.standings_meta.get("sources", []) if s not in ds.sources}
    if missing:
        raise ValueError(f"Unknown source ids referenced: {', '.join(sorted(missing))}")


def load_dataset(data_dir: Path = DATA_DIR) -> Dataset:
    sources = load_sources(data_dir / "sources.yaml")
    series = load_series(data_dir / "series.yaml")
    completed = load_matches(data_dir / "results.yaml", expect_played=True)
    fixtures = load_matches(data_dir / "fixtures.yaml", expect_played=False)
    published, meta = load_published_standings(data_dir / "standings.yaml")
    ds = Dataset(sources, series, completed, fixtures, published, meta)
    _check_source_refs(ds)
    if {r.team for r in published} != set(TEAMS):
        raise ValueError("standings.yaml must list all nine teams")
    return ds
