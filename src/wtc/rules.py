"""Official ICC WTC 2025-27 scoring rules.

Sources (see data/sources.yaml):
  * ICC WTC 2025-2027 Competition Regulations, Regulations 8-10
    (id: icc_wtc_competition_regulations)
  * ICC WTC 2025-2027 Playing Conditions, effective October 2026, clauses
    12.9.6-12.9.7 and 16.10-16.13 (id: icc_wtc_playing_conditions_oct)

All percentages are kept as exact fractions so that ties are detected exactly;
rounding to two decimals happens only for display.
"""

from __future__ import annotations

from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

from .models import Match, Outcome

# Reg. 9.1 / PC 16.10.1
POINTS_WIN = 12
POINTS_TIE = 6
POINTS_DRAW = 4
POINTS_LOSS = 0
MAX_POINTS_PER_MATCH = 12  # Reg. 9.4: "12 times the number of Matches played"

# Reg. 9.3 / PC 16.11: one point deducted per Penalty Over.
POINTS_PER_PENALTY_OVER = 1

# Number of teams that reach the final (Reg. 10.1 / PC 16.9.5).
FINALISTS = 2

# Date at which ICC Men's Test Team Rankings break a tie that survives the
# series-wins and away-PCT criteria. The two official documents disagree:
RANKINGS_DATE_COMPETITION_REGULATIONS = "2027-04-01"  # Reg. 9.6
RANKINGS_DATE_PLAYING_CONDITIONS = "2027-04-30"  # PC 16.12.4 (Oct 2026)

# End of the Competition Window. The same two documents disagree again, and only
# matters count under Reg. 4.2 that are "completed within the Competition Window".
# The engine deliberately does not choose between them: it reports any fixture that
# falls between the two dates so a human can resolve it (validation report, AUD-06).
WINDOW_END_COMPETITION_REGULATIONS = date(2027, 3, 31)  # CR: "June 2025 to end of March 2027"
WINDOW_END_PLAYING_CONDITIONS = date(2027, 4, 30)  # PC 16.12.4 / 16.13.1: "Friday 30 April 2027"


def points_for(match: Match, team: str) -> int:
    """Gross WTC points `team` earned in a completed `match` (before deductions)."""
    if team not in match.teams():
        raise ValueError(f"{team} did not play {match.match_id}")
    o = match.outcome
    if o is None:
        raise ValueError(f"{match.match_id} has not been played")
    if o is Outcome.EXCLUDED:
        return 0
    if o is Outcome.DRAW:
        return POINTS_DRAW
    if o is Outcome.TIE:
        return POINTS_TIE
    return POINTS_WIN if match.winner() == team else POINTS_LOSS


def points_percentage(net_points: int, played: int) -> Fraction | None:
    """Reg. 9.4: (points earned - points deducted) / (12 x matches played).

    Returned as a fraction of 1 (multiply by 100 for a percentage).
    None when no matches have been played (undefined).
    """
    if played < 0:
        raise ValueError("played must be non-negative")
    if played == 0:
        return None
    return Fraction(net_points, MAX_POINTS_PER_MATCH * played)


def to_percent_2dp(value: Fraction | None) -> Decimal | None:
    """Fraction of 1 -> percentage rounded half-up to two decimals (as the ICC table shows)."""
    if value is None:
        return None
    pct = Decimal(value.numerator * 100) / Decimal(value.denominator)
    return pct.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
