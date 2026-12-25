"""Plain-text and JSON rendering of an evaluation."""

from __future__ import annotations

import json

from .models import TEAMS, Match
from .qualification import Evaluation
from .rules import to_percent_2dp


def _pct(v) -> str:
    d = to_percent_2dp(v)
    return "-" if d is None else f"{d:.2f}"


def render_text(ev: Evaluation, title: str = "WTC 2025-27 standings") -> str:
    lines = [title, ""]
    hdr = (
        f"{'Pos':<4}{'Team':<14}{'P':>3}{'W':>3}{'L':>3}{'D':>3}{'T':>3}"
        f"{'Ded':>5}{'Pts':>5}{'PCT':>8}{'SerW':>6}{'AwayPCT':>9}  {'Left':>4}"
        f"{'Min':>8}{'Max':>8}  Status"
    )
    lines += [hdr, "-" * len(hdr)]
    for row in ev.table:
        r, o = row.record, ev.outlook[row.team]
        pos = f"{row.position}{'=' if row.unresolved else ''}"
        lines.append(
            f"{pos:<4}{r.name:<14}{r.played:>3}{r.won:>3}{r.lost:>3}{r.drawn:>3}{r.tied:>3}"
            f"{-r.deductions if r.deductions else 0:>5}{r.net_points:>5}{_pct(row.pct):>8}"
            f"{r.series_won:>6}{_pct(row.away_pct):>9}  {o.remaining:>4}"
            f"{_pct(o.min_pct):>8}{_pct(o.max_pct):>8}  {o.status.value}"
        )
    lines.append("")
    lines.append(f"Qualification method: {ev.method}")
    for n in ev.notes:
        lines.append(f"Note: {n}")
    for row in ev.table:
        if row.tied_with or row.unresolved:
            lines.append(
                f"Tie: {row.record.name} level with {', '.join(row.tied_with)}"
                f" - decided by {row.decided_by}. {row.note}".rstrip()
            )
    return "\n".join(lines)


def render_fixtures(fixtures: list[Match]) -> str:
    lines = [f"{'Match id':<14}{'Home':<14}{'Away':<14}{'Start':<12}{'End':<12}Venue"]
    for m in sorted(fixtures, key=lambda m: (m.start, m.match_id)):
        lines.append(
            f"{m.match_id:<14}{TEAMS[m.home]:<14}{TEAMS[m.away]:<14}"
            f"{m.start.isoformat():<12}{(m.end.isoformat() if m.end else '?'):<12}{m.venue}"
        )
    return "\n".join(lines)


def to_json(ev: Evaluation) -> str:
    def pct(v):
        d = to_percent_2dp(v)
        return None if d is None else float(d)

    rows = []
    for row in ev.table:
        r, o = row.record, ev.outlook[row.team]
        rows.append(
            {
                "position": row.position,
                "team": r.team,
                "name": r.name,
                "played": r.played,
                "won": r.won,
                "lost": r.lost,
                "drawn": r.drawn,
                "tied": r.tied,
                "points_gross": r.points,
                "deductions": r.deductions,
                "points": r.net_points,
                "pct": pct(row.pct),
                "pct_exact": None if row.pct is None else f"{row.pct.numerator}/{row.pct.denominator}",
                "series_won": r.series_won,
                "away_pct": pct(row.away_pct),
                "decided_by": row.decided_by,
                "tied_with": list(row.tied_with),
                "tie_note": row.note,
                "remaining": o.remaining,
                "min_pct": pct(o.min_pct),
                "max_pct": pct(o.max_pct),
                "status": o.status.value,
                "status_note": o.note,
            }
        )
    return json.dumps(
        {"method": ev.method, "notes": ev.notes, "standings": rows,
         "remaining_fixtures": [m.match_id for m in ev.remaining]},
        indent=2,
    )
