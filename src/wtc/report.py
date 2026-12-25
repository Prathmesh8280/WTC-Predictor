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
    if ev.remaining:
        lines.append(
            "Note: 'Top2' counts outcome combinations in which a team finishes in the "
            "top two. They are counts, not probabilities: a draw is not as likely as a win."
        )
    if ev.remaining:
        hdr2 = f"{'Team':<14}{'Top2':>14}{'Tie':>12}{'of':>14}"
        lines += ["", hdr2, "-" * len(hdr2)]
        for row in ev.table:
            o = ev.outlook[row.team]
            lines.append(
                f"{row.record.name:<14}{o.combinations_top_two:>14,}"
                f"{o.combinations_unresolved:>12,}{o.combinations_total:>14,}"
            )
    for row in ev.table:
        if row.tied_with or row.unresolved:
            lines.append(
                f"Tie: {row.record.name} level with {', '.join(row.tied_with)}"
                f" - decided by {row.decided_by}. {row.note}".rstrip()
            )
    if ev.remaining and any(r.tied_with or r.unresolved for r in ev.table):
        lines.append(
            "Note: the ICC applies the tie-break criteria only at the end of the Round "
            "Stage; their use in an interim table is this engine's convention."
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


def to_json(ev: Evaluation, warnings: list[str] | None = None) -> str:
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
                # Counts of outcome combinations, not probabilities.
                "combinations_top_two": o.combinations_top_two,
                "combinations_unresolved": o.combinations_unresolved,
                "combinations_total": o.combinations_total,
            }
        )
    return json.dumps(
        {
            "method": ev.method,
            "notes": ev.notes,
            "data_notes": list(warnings or []),
            "combinations": ev.combinations,
            "series_combinations": ev.series_combinations,
            "standings": rows,
            "remaining_fixtures": [m.match_id for m in ev.remaining],
        },
        indent=2,
    )
