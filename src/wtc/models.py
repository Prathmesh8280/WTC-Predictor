"""Core domain types for the WTC 2025-27 qualification engine."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date
from enum import Enum

# The nine teams contesting the 2025-27 ICC World Test Championship
# (ICC WTC 2025-2027 Competition Regulations, Introduction (A)).
TEAMS: dict[str, str] = {
    "AUS": "Australia",
    "BAN": "Bangladesh",
    "ENG": "England",
    "IND": "India",
    "NZ": "New Zealand",
    "PAK": "Pakistan",
    "SA": "South Africa",
    "SL": "Sri Lanka",
    "WI": "West Indies",
}


class Outcome(str, Enum):
    """Result of a single Test from the WTC points perspective."""

    HOME_WIN = "home_win"
    AWAY_WIN = "away_win"
    DRAW = "draw"
    TIE = "tie"
    # Not played due to Acceptable Non-Compliance: no points, excluded from PCT
    # (Competition Regulations 8.2 / 9.5).
    EXCLUDED = "excluded"


@dataclass(frozen=True)
class Deduction:
    """WTC points deducted from one team in one match (one point per Penalty Over)."""

    team: str
    points: int
    reason: str = "slow over-rate"
    source_ids: tuple[str, ...] = ()
    # False when the individual deduction is not confirmed by an official notice
    # (its total may still be implied by official standings).
    verified: bool = True
    note: str = ""

    def __post_init__(self) -> None:
        if self.team not in TEAMS:
            raise ValueError(f"Unknown team code in deduction: {self.team!r}")
        if self.points < 0:
            raise ValueError("Deduction points must be non-negative")


@dataclass(frozen=True)
class Series:
    """One of the 27 WTC series listed in Schedule 1 of the Competition Regulations."""

    series_no: int
    home: str
    away: str
    num_matches: int
    name: str | None = None

    def __post_init__(self) -> None:
        for t in (self.home, self.away):
            if t not in TEAMS:
                raise ValueError(f"Unknown team code in series {self.series_no}: {t!r}")
        if not 2 <= self.num_matches <= 5:
            raise ValueError("A WTC series has 2-5 Tests (Playing Conditions 16.9.4)")


@dataclass(frozen=True)
class Match:
    """A WTC Test, completed (outcome set) or still to be played (outcome None)."""

    match_id: str
    series_no: int
    test_no: int
    home: str
    away: str
    venue: str
    start: date
    end: date | None = None
    outcome: Outcome | None = None
    deductions: tuple[Deduction, ...] = ()
    source_ids: tuple[str, ...] = ()
    note: str = ""

    def __post_init__(self) -> None:
        if self.home == self.away:
            raise ValueError(f"{self.match_id}: home and away teams are the same")
        for t in (self.home, self.away):
            if t not in TEAMS:
                raise ValueError(f"{self.match_id}: unknown team code {t!r}")
        for d in self.deductions:
            if d.team not in (self.home, self.away):
                raise ValueError(
                    f"{self.match_id}: deduction for {d.team}, who did not play this match"
                )

    @property
    def is_played(self) -> bool:
        return self.outcome is not None

    @property
    def counts_for_points(self) -> bool:
        """True if the match is part of the points-percentage calculation."""
        return self.outcome is not None and self.outcome is not Outcome.EXCLUDED

    def teams(self) -> tuple[str, str]:
        return (self.home, self.away)

    def opponent(self, team: str) -> str:
        if team == self.home:
            return self.away
        if team == self.away:
            return self.home
        raise ValueError(f"{team} did not play {self.match_id}")

    def winner(self) -> str | None:
        if self.outcome is Outcome.HOME_WIN:
            return self.home
        if self.outcome is Outcome.AWAY_WIN:
            return self.away
        return None

    def with_result(
        self, outcome: Outcome, extra_deductions: tuple[Deduction, ...] = ()
    ) -> "Match":
        return replace(
            self, outcome=outcome, deductions=self.deductions + tuple(extra_deductions)
        )


@dataclass
class TeamRecord:
    """Aggregated WTC record of a team. Points are gross (before deductions)."""

    team: str
    played: int = 0
    won: int = 0
    lost: int = 0
    drawn: int = 0
    tied: int = 0
    points: int = 0
    deductions: int = 0
    away_played: int = 0
    away_points: int = 0
    away_deductions: int = 0
    series_won: int = 0
    series_won_ids: list[int] = field(default_factory=list)

    @property
    def name(self) -> str:
        return TEAMS[self.team]

    @property
    def net_points(self) -> int:
        return self.points - self.deductions

    @property
    def contested(self) -> int:
        return 12 * self.played
