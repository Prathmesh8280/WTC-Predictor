import pytest

from helpers import match, series
from wtc.models import Outcome
from wtc.qualification import Status, evaluate
from wtc.scenario import HypotheticalDeduction, Scenario, apply_scenario, parse_outcome


def _small_league():
    # Three relevant teams with one fixture left between IND and AUS.
    s1 = series(1, "IND", "ENG", 2)
    s2 = series(2, "AUS", "NZ", 2)
    s3 = series(3, "IND", "AUS", 2)
    ms = [match(s1, 1, "IND"), match(s1, 2, "IND"), match(s2, 1, "AUS"), match(s2, 2, "draw")]
    ms += [match(s3, 1, "draw"), match(s3, 2, None)]
    return [s1, s2, s3], ms


def test_parse_outcome_accepts_team_codes_and_words():
    _, ms = _small_league()
    fx = ms[-1]
    assert parse_outcome(fx, "IND") is Outcome.HOME_WIN
    assert parse_outcome(fx, "aus") is Outcome.AWAY_WIN
    assert parse_outcome(fx, "Draw") is Outcome.DRAW
    assert parse_outcome(fx, "tie") is Outcome.TIE
    with pytest.raises(ValueError):
        parse_outcome(fx, "ENG")


def test_apply_scenario_rejects_unknown_and_completed_matches():
    _, ms = _small_league()
    with pytest.raises(KeyError):
        apply_scenario(ms, Scenario(outcomes={"XXX": "IND"}))
    with pytest.raises(ValueError):
        apply_scenario(ms, Scenario(outcomes={ms[0].match_id: "ENG"}))
    changed = apply_scenario(ms, Scenario(outcomes={ms[0].match_id: "ENG"}), allow_override=True)
    assert changed[0].outcome is Outcome.AWAY_WIN


def test_hypothetical_deduction_applied():
    ss, ms = _small_league()
    fx = ms[-1].match_id
    sc = Scenario(outcomes={fx: "IND"}, deductions=[HypotheticalDeduction(fx, "IND", 2)])
    ev = evaluate(ss, apply_scenario(ms, sc))
    ind = next(r for r in ev.table if r.team == "IND")
    assert ind.record.deductions == 2 and ind.record.net_points == 12 * 3 + 4 - 2
    with pytest.raises(ValueError):
        apply_scenario(ms, Scenario(deductions=[HypotheticalDeduction(fx, "IND", 2)]))


def test_final_status_when_all_played():
    ss, ms = _small_league()
    ev = evaluate(ss, apply_scenario(ms, Scenario(outcomes={ms[-1].match_id: "AUS"})))
    assert ev.method == "final"
    statuses = {t: o.status for t, o in ev.outlook.items()}
    # IND: W W D L -> 28/48; AUS: W D D W -> 32/48; NZ 4/24; ENG 0
    assert statuses["AUS"] is Status.QUALIFIED and statuses["IND"] is Status.QUALIFIED
    assert statuses["NZ"] is Status.ELIMINATED


def test_exact_and_bounds_methods_agree_on_certain_outcomes():
    ss, ms = _small_league()
    exact = evaluate(ss, ms, method="series")
    bounds = evaluate(ss, ms, method="bounds")
    assert exact.method == "series" and bounds.method == "bounds"
    for t in ("IND", "AUS"):
        assert exact.outlook[t].status is Status.QUALIFIED
    assert exact.outlook["ENG"].status is Status.ELIMINATED
    # bounds may be less decisive, but never contradict exact enumeration
    for t, o in bounds.outlook.items():
        if o.status in (Status.QUALIFIED, Status.ELIMINATED):
            assert exact.outlook[t].status is o.status
