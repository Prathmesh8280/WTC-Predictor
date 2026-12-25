"""Load and validate the structured data files in data/."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path

from .models import TEAMS, Deduction, Match, Outcome, Series
from .rules import WINDOW_END_COMPETITION_REGULATIONS, WINDOW_END_PLAYING_CONDITIONS
from .yamlio import load_yaml

_REQUIRED = ("sources.yaml", "series.yaml", "results.yaml", "fixtures.yaml", "standings.yaml")


def _candidate_data_dirs() -> list[Path]:
    """Where to look for the data directory, in order of preference.

    The data files live at the top level of the repository rather than inside the
    package, so they are importable only from a source checkout or an editable
    install. A non-editable `pip install .` therefore has to be told where they are
    with $WTC_DATA_DIR or --data (validation report, AUD-04).
    """
    here = Path(__file__).resolve()
    out = []
    env = os.environ.get("WTC_DATA_DIR")
    if env:
        out.append(Path(env))
    out += [
        here.parents[2] / "data",  # src/wtc/../../data: source checkout, editable install
        here.parent / "data",  # packaged alongside the module
        Path.cwd() / "data",
    ]
    return out


def find_data_dir() -> Path:
    """Locate the data directory, or raise an error naming every place tried."""
    tried = _candidate_data_dirs()
    for d in tried:
        if all((d / name).is_file() for name in _REQUIRED):
            return d
    raise FileNotFoundError(
        "Could not find the WTC data directory (it must contain "
        + ", ".join(_REQUIRED)
        + "). Looked in:\n  "
        + "\n  ".join(str(d) for d in tried)
        + "\nSet $WTC_DATA_DIR or pass --data /path/to/data. A plain `pip install .` "
        "does not install the data files; use `pip install -e .` from a checkout."
    )


class _DataDir:
    """`DATA_DIR` resolved on first use, so importing the package never fails."""

    def __fspath__(self) -> str:
        return str(find_data_dir())

    def __truediv__(self, other) -> Path:
        return find_data_dir() / other

    def __str__(self) -> str:
        return str(find_data_dir())

    def __repr__(self) -> str:
        return f"<data dir: {self}>"


DATA_DIR = _DataDir()


def _read(path: Path) -> dict:
    return load_yaml(path) or {}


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
    warnings: list[str] = field(default_factory=list)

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


def _window_warnings(matches: list[Match]) -> list[str]:
    """Flag fixtures that the two ICC documents would place inside different windows.

    The Competition Regulations end the window on 31 Mar 2027 and the Playing
    Conditions on 30 Apr 2027. Only Matches "completed within the Competition Window"
    count (CR 4.2), so a Test between those dates is governed by whichever document
    prevails - which the ICC has not said. The engine reports it rather than guessing.
    """
    out = []
    for m in matches:
        if m.is_played:
            continue
        if m.start > WINDOW_END_PLAYING_CONDITIONS:
            out.append(
                f"{m.match_id} starts {m.start}, after both stated ends of the "
                f"Competition Window ({WINDOW_END_COMPETITION_REGULATIONS} per the "
                f"Competition Regulations, {WINDOW_END_PLAYING_CONDITIONS} per the "
                "Playing Conditions); whether it counts is unresolved"
            )
        elif m.start > WINDOW_END_COMPETITION_REGULATIONS:
            out.append(
                f"{m.match_id} starts {m.start}, inside the Playing Conditions window "
                f"(to {WINDOW_END_PLAYING_CONDITIONS}) but after the Competition "
                f"Regulations window (to {WINDOW_END_COMPETITION_REGULATIONS}); the two "
                "official documents conflict and the engine does not choose between them"
            )
    tbc = [m.match_id for m in matches if not m.is_played and m.end is None]
    if tbc:
        out.append(
            "no official date published yet for " + ", ".join(sorted(tbc))
            + "; the placeholder start dates are not used in any calculation"
        )
    return out


def load_dataset(data_dir: Path = DATA_DIR) -> Dataset:
    sources = load_sources(data_dir / "sources.yaml")
    series = load_series(data_dir / "series.yaml")
    completed = load_matches(data_dir / "results.yaml", expect_played=True)
    fixtures = load_matches(data_dir / "fixtures.yaml", expect_played=False)
    published, meta = load_published_standings(data_dir / "standings.yaml")
    ds = Dataset(sources, series, completed, fixtures, published, meta)
    ds.warnings = _window_warnings(ds.matches)
    _check_source_refs(ds)
    if {r.team for r in published} != set(TEAMS):
        raise ValueError("standings.yaml must list all nine teams")
    return ds
