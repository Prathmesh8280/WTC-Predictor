# Phase 1 Validation Report: WTC 2025-27 qualification engine

| | |
|---|---|
| Audited commit | `f23986b` "Add Phase 1 WTC 2025-27 qualification engine" |
| Audit date | 26 December 2026 (snapshot: before the Boxing Day Tests) |
| Scope | Data, qualification engine, scenarios, penalties, code quality and reproducibility |
| Method | Independent reconstruction from official sources and Cricsheet; hand-calculated expectations; exhaustive enumeration written without using the engine |
| **Verdict** | **PASS** after remediation (part 2, section 13). The original audit verdict was CONDITIONAL PASS. |

> **Parts 1 and 2.** Sections 1-9 are the original audit of commit `f23986b`, left as
> written. Sections 10-13 record the remediation that followed and carry the final
> verdict. Where the two disagree, part 2 is current.

No core implementation or data file was changed during this audit. Discrepancies are
reported below for review. The audit added only:
- `tests/test_audit_independent.py`: 33 independent tests. Three are strict `xfail` and reproduce confirmed defects.
- `audit/independent_exact.py`: exhaustive qualification analysis that does not import `wtc`.
- `audit/cricsheet_reconcile.py`: reconciliation of `data/results.yaml` against the Cricsheet archive.

---

## 1. Audit summary

| Area | Result |
|---|---|
| Completed results (54) | **All correct.** Each result and start date matches Cricsheet. Every result is also confirmed by an ICC or board page. |
| Missing or duplicate matches | **None.** Every Test since June 2025 between two WTC teams is accounted for. The only one not in the data is the 2025 WTC Final, which belongs to the previous cycle. |
| Remaining fixtures (17) | **Correct.** 15 have dates and venues confirmed by boards or the ICC. Pakistan v New Zealand (2 Tests) is still undated. |
| Penalties (7, 55 points) | **All correct and recorded once.** None was appealed or reversed. |
| Standings before Boxing Day | **Reconciled.** All nine PCTs match the ICC figures of 21 Dec 2026, after correcting two ICC misprints. |
| Scoring and PCT rules | **Correct** (12/6/4/0; exact-fraction PCT; 1 point per penalty over). |
| Tie-break rules | **Correct order.** Unresolved ties are flagged properly. Real-data ties decided by series wins and by away PCT were tested. |
| Qualification status | Correct whenever the engine enumerates exactly. **Bangladesh is mislabelled** `in_contention` in the default (bounds) mode (AUD-03). |
| Scenario input validation | **Duplicate outcomes are silently accepted** (AUD-01). A recorded penalty can be entered again and counted twice (AUD-02). |
| Test suite | 29/29 original tests pass. With the audit tests: 59 pass and 3 xfail (the known defects). |
| Clean environment | Works as the README describes (`pip install -e`). A regular `pip install .` makes the CLI crash (AUD-04). |

Issue count: **0 Critical, 3 Major, 10 Minor** (section 5).

---

## 2. Data reconciliation

### 2.1 Completed results

**Method**
1. Built a list of every men's Test from the Cricsheet archive (`tests_male_json.zip`, built 21 Dec 2026, latest match starting 17 Dec 2026).
2. Matched each entry in `results.yaml` to Cricsheet by the pair of teams and a start date within 3 days.
3. Compared the result and the start date.
4. Checked results separately against ICC and board pages. Two independent reviewers did this without seeing the recorded results: one for 2025, one for 2026.

You can repeat step 1-3 with `python -I audit/cricsheet_reconcile.py <tests_male_json.zip> data/results.yaml data/fixtures.yaml`.

| Check | Result |
|---|---|
| Matches in `results.yaml` with exactly one Cricsheet match | 54 / 54 |
| Result agrees with Cricsheet | 54 / 54 |
| Start date agrees with Cricsheet | 54 / 54 |
| Result confirmed by an official page (ICC or board) | 54 / 54 |
| Cricsheet Tests between two WTC teams since 1 Jun 2025 that are missing from the data | 1: AUS v SA, 11 Jun 2025. This is the 2023-25 WTC Final, correctly excluded. |
| Other unmatched Cricsheet Tests | 8, all against Zimbabwe or Ireland (not WTC) |
| Duplicate ids, or duplicate (series, Test no.) | None |
| A team playing two overlapping Tests | None |

**Margins resting on Cricsheet alone.** For three matches the official pages found give the result but not a clear margin: ENG v IND 1st Test, and WI v AUS 1st and 2nd Tests. The margins are recorded only in notes and don't affect any calculation.

**End dates are recorded inconsistently.** See AUD-07.

### 2.2 Penalty deductions

**Method:** an independent search of ICC media releases and news for every team.

| # | Team | Match | Overs short / points | ICC announcement | In data |
|---|---|---|---|---|---|
| 1 | ENG | v IND, 3rd Test, Lord's (Jul 2025) | 2 | 16 Jul 2025 | yes, once |
| 2 | PAK | v BAN, 1st Test, Mirpur (May 2026) | 8 | 15 May 2026 | yes, once |
| 3 | ENG | v NZ, 2nd Test, The Oval (Jun 2026) | 12 | 21 Jun 2026 | yes, once |
| 4 | WI | v SL, 2nd Test, North Sound (Jul 2026) | 2 | 8 Jul 2026 | yes, once |
| 5 | PAK | v ENG, 3rd Test, Edgbaston (Sep 2026) | 11 | 14 Sep 2026 | yes, once |
| 6 | PAK | v SL, 1st Test, Rawalpindi (Nov 2026) | 5 | 17 Nov 2026 | yes, once |
| 7 | SL | v PAK, 1st Test, Rawalpindi (Nov 2026) | 15 | 17 Nov 2026 | yes, once |

Totals: ENG 14, PAK 24, SL 15, WI 2. AUS, IND, NZ, SA and BAN have no deductions.

- **Appeals:** none. In every case the captain accepted the sanction, so there was no hearing.
- **Near-miss, not a penalty:** the press reported that England were "set to" lose 4 points at the Gabba (Dec 2025). No ICC sanction followed, and England's 14-point total in the ICC figures confirms none was applied. The data correctly has no deduction for it.
- **Double counting:** each deduction is attached to exactly one match and one team, and `compute_records` sums them once. The test `test_total_deductions_equal_sum_of_seven_icc_penalties` enforces this. Re-entering a deduction through a scenario is possible (AUD-02).
- **Check against published figures:** every intermediate PCT the ICC published after a penalty reproduces exactly from these deductions: ENG 26.38/26.39, PAK 14.81, 4.63 and 3.33, WI 15.00, SL 15.48.

### 2.3 Standings as of 26 Dec 2026, before the Boxing Day Tests

The table was rebuilt from raw YAML with separate code that does not use `wtc`, then checked by hand series by series. It agrees with the engine, with `standings.yaml`, and with a third reconstruction built from Cricsheet plus the ICC penalties.

| Pos | Team | P | W | L | D | Ded | Net pts | PCT (exact) | Audit PCT | ICC published | Match |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SA | 10 | 7 | 3 | 0 | 0 | 84 | 84/120 | 70.00 | 70 (21 Dec) | yes |
| 2 | NZ | 10 | 5 | 1 | 4 | 0 | 76 | 76/120 | 63.33 | 63.33 | yes |
| 3 | AUS | 15 | 9 | 5 | 1 | 0 | 112 | 112/180 | 62.22 | 62.22 (also misprinted once as 63.22) | yes* |
| 4 | IND | 13 | 5 | 4 | 4 | 0 | 76 | 76/156 | 48.72 | 48.72 | yes |
| 5 | ENG | 17 | 8 | 8 | 1 | −14 | 86 | 86/204 | 42.16 | 42.16 | yes |
| 6 | BAN | 10 | 3 | 5 | 2 | 0 | 44 | 44/120 | 36.67 | 36.67 | yes |
| 7 | WI | 14 | 3 | 8 | 3 | −2 | 46 | 46/168 | 27.38 | 3.33 on 21 Dec (misprint); 27.38 on 17 Nov | yes* |
| 8 | SL | 8 | 1 | 3 | 4 | −15 | 13 | 13/96 | 13.54 | 13.54 | yes |
| 9 | PAK | 11 | 3 | 7 | 1 | −24 | 16 | 16/132 | 12.12 | 12.12 | yes |

\* The ICC's own pages contradict each other on these two rows:
- **AUS:** 62.22 appears in two ICC articles (21 and 24 Dec). The 63.22 in a third is a typo.
- **WI:** 3.33% isn't possible from 168 available points; the nearest possible values are 2.98% and 3.57%. It is Pakistan's 17 Nov figure. WI have played no Test since 17 Nov, when the ICC table showed 27.38.

The repo's `standings.yaml → conflicts` already records both of these correctly.

**ICC text errors not yet in `standings.yaml → conflicts`.** None of them affects the data:
- The ICC's 21 Dec article says Sri Lanka have "only one win from seven Tests". Its own table, and the results, show 8.
- An ICC article from the 2026 season describes Pakistan as "won two, lost six, drawn one" while giving a PCT of 14.81. That PCT corresponds to 2W 7L 0D (16/108).

**Played, won, lost and drawn are not officially published.** The ICC publishes P, W and PCT only, and its live table is rendered with JavaScript. L, D and points are therefore derived. They are consistent with every published P, W and PCT figure.

### 2.4 Remaining fixtures (17)

| Series | Tests | Dates | Venues | Confirmed by |
|---|---|---|---|---|
| AUS v NZ | 3, 4 | 26–30 Dec 2026; 4–8 Jan 2027 | MCG; SCG | CA schedule, ICC |
| SA v ENG | 2, 3 | 26–30 Dec 2026; 3–7 Jan 2027 | Centurion; Newlands | ECB release, ICC |
| IND v AUS | 1–5 | 21 Jan – 3 Mar 2027 | Nagpur, Chennai, Guwahati, Ranchi, Ahmedabad | BCCI, ICC, CA |
| NZ v SL | 1, 2 | 4–8 Feb; 12–16 Feb 2027 | Bay Oval; Seddon Park | NZC schedule PDF |
| BAN v ENG | 1, 2 | 14–18 Feb; 22–26 Feb 2027 | Mirpur; Sylhet | ECB, ICC |
| SL v SA | 1, 2 | 3–7 Mar; 11–15 Mar 2027 | Galle; Pallekele | ICC (16 Dec 2026) |
| PAK v NZ | 1, 2 | **not announced** ("March 2027", PCB FTP) | TBC | PCB FTP (snippet only), ICC State of Play |

- Every date and venue in `fixtures.yaml` agrees with the table above.
- Matches per team (played plus remaining) equal the Schedule 1 totals: AUS 22, ENG 21, IND 18, NZ 16, SA 14, WI 14, PAK 13, BAN 12, SL 12.
- No WTC match was postponed or cancelled.
- Two other Tests in the window are **not** WTC matches: AUS v ENG on 11 Mar 2027 (150th-anniversary Test), and BAN v ENG at Lord's in May 2027. The data correctly excludes both.

### 2.5 Series list (Schedule 1)

`data/series.yaml` was compared with Schedule 1 of the Competition Regulations PDF, transcribed independently. The 27 series, the home/away designations and the Test counts are identical (71 Tests; 3 home and 3 away series per team). The comparison is now a test: `test_series_list_matches_schedule_1`.

---

## 3. Qualification engine validation

### 3.1 Rules against the official text

| Rule | Official text | Engine | Verdict |
|---|---|---|---|
| Win 12, tie 6, draw 4, loss 0, per match regardless of series length | CR 9.1, PC 16.10.1 | `rules.points_for` | Correct |
| PCT = (points − penalty-over deductions) ÷ (12 × matches played) | CR 9.4, PC 16.12.1 | `rules.points_percentage` (exact `Fraction`) | Correct |
| Matches not played due to Acceptable Non-Compliance are excluded | CR 8.2, 9.5 | `Outcome.EXCLUDED` | Correct |
| Unacceptable Non-Compliance counts as a forfeit (loss / win) | CR 8.1 | Enter as a win for the other side | Correct by data entry |
| Abandoned and rated unfit: counts as an away win | CR 9.2, PC 16.10.2 | Enter as an away win | Correct by data entry |
| Abandoned for weather | Not stated explicitly. "Drawn for statistical purposes" (CR 9.2) | Enter as a draw | Ambiguous in the rules (AUD-10) |
| 1 point per penalty over, with no cap | CR 9.3, PC 12.9.7, 16.11.2. The ICC confirmed "not capped" on 17 Dec 2021 | Per-match `deductions` | Correct |
| Tie-break 1: more series wins | CR 9.6, PC 16.12.2 | `tiebreak.py` | Correct. "Series win" is not defined by the ICC (AUD-09). |
| Tie-break 2: away PCT, same formula, away matches only | CR 9.6, PC 16.12.3 | `team_away_pct`, deductions included | Correct |
| Tie-break 3: ICC Test ranking at the end of the window | CR 9.6 (1 Apr 2027) vs PC 16.12.4 (30 Apr 2027) | Needs `--rankings`; otherwise reported as unresolved | Correct handling of an official conflict |
| "Away" follows the schedule designation, including neutral venues | CR definitions ("Visiting Member") | Uses series home/away | Correct |
| Top two contest the final; a drawn final gives joint champions | CR 10.1, 10.4; PC 16.9.5, 16.13.1 | `FINALISTS = 2` | Correct |
| Tie-breaks apply "at the end of the Round Stage" | CR 9.6, PC 16.12.2 | Also applied to interim tables | A modelling choice, documented in the README (AUD-08) |

The rules are identical in the two Playing Conditions editions (June 2025 and October 2026). The October 2026 changes don't affect WTC points.

### 3.2 Rounding

- **Ranking:** PCTs are compared as exact fractions, so rounding can never affect the order (`test_pct_comparison_is_exact`).
- **Display:** values are rounded half-up to two decimals.
- **The ICC is inconsistent:**
  - Some figures are rounded: 76/156 shows as 48.72, where truncation would give 48.71. 13/84 shows as 15.48.
  - Others are truncated: 38/144 = 26.389 was printed as 26.38, and the text version of 13/84 was printed as 15.47.
- The engine's half-up rounding matches the ICC tables in every comparison made. This only affects display (AUD-11).

### 3.3 Picking the two finalists and handling unresolved ties

The audit added tests for each case:
- **Ties on the line in a complete season:** when a tie straddles 2nd and 3rd and no rankings are given, both teams get `unresolved_tie`. Supplying rankings resolves it (`test_unresolved_tie_on_the_line_gives_unresolved_status`).
- **Two teams ahead:** a tied pair with two teams above it is correctly `eliminated`.
- **Partial rankings:** if any tied team has no ranking, the whole block stays unresolved. This is the correct conservative behaviour.
- **Exhaustive search of the real data:** across all 979,776 W/D/L combinations of the remaining fixtures, **no tie at 2nd/3rd ever reaches the rankings tie-breaker**. With current data, tie-break 3 can only matter through ties or future deductions.

---

## 4. Scenario testing

All expected values were calculated by hand first, with derivations in the test file. They were then compared with the engine and with `audit/independent_exact.py`, which does not use the engine. India's starting position: 13 Tests, 76 points.

### 4.1 India's results against Australia (other fixtures open)

| Scenario | India final | Hand-calculated PCT | Engine | Status (hand) | Engine status (exact mode) | Independent enumeration |
|---|---|---|---|---|---|---|
| 5 wins | 136/216 | 62.96 | 62.96 | In contention: SA (needs ≥ 106/168, i.e. 108 in practice) and NZ (needs ≥ 121/192, i.e. 124 in practice) can both pass | in_contention | IND top-2 in 43,086 of 46,656 series combinations |
| 4 wins, 1 draw | 128/216 | 59.26 | 59.26 | In contention | in_contention | 35,580 / 46,656 |
| 4 wins, 1 loss | 124/216 | 57.41 | 57.41 | In contention. AUS's maximum is 148/264 = 56.06, so AUS can't pass IND | in_contention; AUS max 56.06 | 32,148 / 46,656 |
| 5 losses | 76/216 | 35.19 | 35.19 | **Eliminated**: SA's minimum (50.00) and AUS's minimum (172/264 = 65.15) are both above | eliminated | 0 / 46,656 |
| 5 draws | 96/216 | 44.44 | 44.44 | n/a | n/a | n/a |

- Combination counts are series-level outcome combinations, not probabilities.
- With the India series fixed, 12 fixtures remain, so the engine was run with `--exact-limit 12`.
- In the engine's exact mode, the status of every team agreed with the independent enumeration in all four scenarios.
- India's 5-0 ceiling of 62.96% matches the ICC State of Play article (21 Dec 2026).

**Complete seasons, checked by hand:**
- **India 5-0 is not enough on its own.**
  - SA beat England twice and draw twice in Sri Lanka: 116/168 = 69.05.
  - NZ beat Australia twice and Sri Lanka twice, and draw twice in Pakistan: 132/192 = 68.75.
  - India finish 3rd and are eliminated.
- **India 5-0 with every other match drawn:** India 62.96 finish 1st and SA 59.52 2nd. Both qualify.

### 4.2 All remaining matches drawn

| Team | SA | AUS | NZ | IND | ENG | BAN | WI | SL | PAK |
|---|---|---|---|---|---|---|---|---|---|
| Net points / Tests | 100/168 | 140/264 | 100/192 | 96/216 | 102/252 | 52/144 | 46/168 | 29/144 | 24/156 |
| PCT | 59.52 | 53.03 | 52.08 | 44.44 | 40.48 | 36.11 | 27.38 | 20.14 | 15.38 |

Hand calculation and engine agree. **SA and Australia reach the final.**

### 4.3 Identical PCT (real fixtures, found by exhaustive search)

| Case | Tied teams | Tie-break | Expected | Engine |
|---|---|---|---|---|
| Two-way tie for 2nd at exactly 1/2 | SA, NZ (3 series wins each) | Away PCT: SA 1/2 > NZ 13/27 | SA 2nd and qualifies; NZ eliminated | Agrees, `decided_by = away_points_percentage` |
| Two-way tie for 2nd at 1/2 | SA, AUS | Series wins: SA 3 > AUS 2 | SA qualifies | Agrees, `decided_by = series_wins` |
| Three-way tie for 1st at 2/3 | AUS 176/264, NZ 128/192, SA 112/168 | Series wins: NZ 4, SA 4, AUS 3 | NZ and SA qualify; AUS 3rd | Agrees |
| Tie unresolved after all available criteria (synthetic data) | IND, AUS | Rankings missing | `unresolved_tie` for both; supplying rankings resolves it | Agrees |

### 4.4 A penalty deduction that changes the finalists

| Scenario | Expected | Engine |
|---|---|---|
| All drawn; Australia hypothetically −2 | AUS 138/264 = 52.27 > NZ 52.08: SA and AUS qualify | Agrees |
| All drawn; Australia hypothetically −3 | AUS 137/264 = 51.89 < NZ 52.08: **SA and NZ qualify** | Agrees |
| England beat SA ×2 and BAN ×2, all else drawn | ENG 134/252 = 53.17 just above AUS 53.03 | Agrees |
| The same, with England −1 | ENG 133/252 = 52.78: **AUS qualifies instead** | Agrees |

### 4.5 Duplicate or invalid outcomes

| Input | Expected | Engine |
|---|---|---|
| Winner who isn't in the match (`IND-AUS-T1: ENG`) | Reject | Rejected |
| Empty outcome or unknown match id | Reject | Rejected |
| Outcome for a completed match without `allow_override` | Reject | Rejected |
| Deduction for a team that isn't in the match, negative deduction, or deduction on an unplayed match | Reject | Rejected |
| Duplicate match or duplicate (series, Test) in the data | Reject | Rejected |
| **The same match id twice in a scenario YAML with different outcomes** | Reject | **Silently uses the last value (AUD-01)** |
| **A hypothetical deduction that repeats a recorded ICC penalty** | Reject or warn | **Accepted and counted twice (AUD-02)** |
| YAML `no` or `yes` as an outcome | Reject with a clear message | Rejected, but the message says `'False'` (AUD-12) |
| Zero-point deduction | Harmless | Accepted |

---

## 5. Identified discrepancies

Severity scale:
- **Critical:** wrong standings, finalists or data under the stated rules.
- **Major:** a user-facing output or input path that is wrong or misleading, or errors that are silently accepted.
- **Minor:** documentation, edge cases, cosmetic issues, or ambiguity in the official rules.

### Major

**AUD-01: Duplicate outcomes in scenario files are silently accepted**
- **Where:** `scenario.load_scenario` uses `yaml.safe_load`.
- **What happens:** PyYAML keeps the last of any duplicate keys. `IND-AUS-T1: IND` followed by `IND-AUS-T1: AUS` is evaluated as an Australia win, with no warning. A typo in a long scenario file can change the result unnoticed.
- **Reproduce:** `test_duplicate_outcome_in_scenario_file_is_rejected` (xfail).
- **Fix:** load scenarios (and data files) with a `SafeLoader` subclass that raises on duplicate mapping keys.

**AUD-02: A recorded penalty can be entered again and counted twice**
- **Where:** `scenario.apply_scenario`.
- **What happens:** a hypothetical `{match: ENG-IND-T3, team: ENG, points: 2}` is added on top of the recorded Lord's deduction, so England's deductions become 16. The ICC imposes one over-rate sanction per team per match.
- **Reproduce:** `test_recorded_penalty_cannot_be_added_twice` (xfail).
- **Fix:** reject a hypothetical deduction for a (match, team) pair that already has a recorded deduction, unless `allow_override` is set. Consider requiring that hypothetical deductions apply only to matches whose result also comes from the scenario.

**AUD-03: The default status for 26 Dec 2026 mislabels Bangladesh**
- **Where:** `qualification.evaluate`, bounds mode.
- **What happens:** with 17 fixtures left (3^17 ≈ 129M combinations), the engine uses independent best/worst bounds and reports Bangladesh as `in_contention`. Bangladesh is in fact eliminated: it finishes outside the top two in all 979,776 series-level W/D/L combinations.
  - **Proof by hand:** Bangladesh's ceiling is 68/144 = 47.22%. To finish 2nd they need AUS < 124.67 points and IND < 102. That means AUS gains at most 12 and IND at most 24 between them in their remaining Tests. But their five Tests against each other give them at least 40 points combined.
- **Other teams:** the statuses of the other eight teams are correct.
- **Documentation:** the README describes bounds mode as conservative, but the headline table still shows a wrong status.
- **Reproduce:** `test_bangladesh_is_eliminated_before_boxing_day` (xfail).
- **Fix:** enumerate per series (home wins, away wins, draws) rather than per match. This is exact for PCT, series wins and away PCT. `audit/independent_exact.py` covers all 17 fixtures in about 70 s in pure Python, and caching per-series contributions would make it faster. Until then, label bounds-mode statuses as "not excluded by bounds".

### Minor

**AUD-04: A regular (non-editable) install breaks the CLI**
- **Where:** `data_loader.DATA_DIR = Path(__file__).parents[2] / "data"`.
- **What happens:** after `pip install .`, `python -m wtc standings` raises `FileNotFoundError: ...\.venv\Lib\data\sources.yaml`.
- **Why Minor:** the README's documented editable install works, and the tests pass either way.
- **Fix:** ship `data/` as package data and read it with `importlib.resources`, or resolve the path from `--data` or an environment variable with a clear error. Alternatively, state in the README that only editable installs are supported.

**AUD-05: "Qualified" and "eliminated" assume no future penalties, but the README calls them "always correct"**
- **Context:** this cycle has already seen 55 penalty points, including 15 in a single Test, and the bounds ignore future deductions.
- **What happens:** statuses such as "SL eliminated" are certain only on that assumption. Sri Lanka's ceiling is 42.36%, and Australia's floor of 42.42% falls below that if Australia lose a single penalty point. In practice it would take several large penalties to keep SL alive.
- **Fix:** reword the README and the status notes, e.g. "certain unless further over-rate deductions are imposed".

**AUD-06: Competition-window end date conflict, and no check on fixture dates**
- **The conflict:** the CR says end of March 2027, with rankings on 1 Apr 2027. Both Playing Conditions editions say 30 April 2027. The README already records this for the rankings date.
- **The gap:** CR 4.2 counts only matches "completed within the Competition Window". The engine doesn't check fixture dates, and Pakistan v New Zealand is undated.
- **Fix:** flag any fixture dated after 31 Mar 2027 once dates are published, and get the official position on the conflict.

**AUD-07: The `end` field has inconsistent meaning**
- **What happens:** the header of `results.yaml` says `end` is the scheduled window. For WI-AUS-T2 (6 Jul), WI-AUS-T3 (14 Jul) and AUS-BAN-T1 (16 Aug), it holds the actual finish date. The other 51 entries use the scheduled 5th day.
- **Impact:** none on any calculation.
- **Fix:** use scheduled end dates throughout, or rename the field.

**AUD-08: Tie-breaks are applied to interim tables**
- **What happens:** the ICC applies them only at the end of the Round Stage (CR 9.6, PC 16.12.2) and says nothing about interim ordering.
- **Status:** already disclosed in the README.
- **Fix:** none needed beyond keeping the disclosure. Report outputs could mark interim tie-break decisions as "engine convention".

**AUD-09: "Series win" is undefined in ICC documents**
- **Engine's reading:** a completed series with more wins than the opponent; level series count for no one; series in progress don't count.
- **Assessment:** reasonable and documented, but it is an interpretation. If any series were cut short by Acceptable Non-Compliance, the engine would count it as complete with the Tests played.
- **Fix:** flag it as an assumption in the report output whenever tie-break 1 decides a place.

**AUD-10: Matches abandoned for weather**
- **The gap:** the rules don't state explicitly whether a match abandoned without a ball bowled scores 4 points and counts in the denominator.
- **Engine:** has no `abandoned` outcome, so the user must choose between `draw` and `excluded`.
- **Fix:** add an explicit outcome with a documented default, pending an ICC ruling.

**AUD-11: Display rounding differs from some ICC figures**
- **What happens:** the engine rounds half-up; the ICC sometimes truncates (26.38 for 38/144).
- **Impact:** display only; ranking uses exact fractions.
- **Fix:** document it, or show three decimals next to ICC comparisons.

**AUD-12: YAML 1.1 booleans give confusing errors**
- **What happens:** an outcome of `no`, `yes`, `on` or `off` is parsed as a boolean and reported as `'False'` or `'True'`.
- **Fix:** reject non-string scenario values with a message naming the key.

**AUD-13: Reproducibility details**
- **Unpinned versions:** dependencies are ranges with no lock file (`PyYAML>=6.0`, `pytest>=8`). The audit environment resolved to PyYAML 6.0.5 and pytest 9.2.0.
- **Untested floor:** `requires-python >=3.11`, but only Python 3.14.4 was exercised.
- **Fix:** add a constraints or lock file, and CI on 3.11 and the latest Python.

**Not counted as issues:** the README already discloses that some official sources were checked only via search snippets (`check: search`), mainly pcb.com.pk and cricket.co.za, which refuse automated fetches. This audit independently confirmed all 54 results against Cricsheet, which reduces that risk.

---

## 6. Penalty data audit: what a future penalty model would need (not implemented)

### 6.1 Rule history (official)

| Cycle | Points per penalty over | Points system | Notes |
|---|---|---|---|
| 2019-21 | **2** | 120 per series, split across its matches | Exemptions at 60 overs per innings and 120 overs for bowling a side out twice; fine 20% per over |
| 2021-23 | 1 | 12/6/4/0 per match, ranked by PCT | No cap on points (ICC clarification, 17 Dec 2021) |
| 2023-25 | 1 | 12/6/4/0, PCT | From 13 Jul 2023 (applied back to the start of the cycle): fine 5% per over, capped at 50%; exemptions raised to 80 overs per innings and 160 overs for bowling out twice |
| 2025-27 | 1 | 12/6/4/0, PCT | Unchanged. Stop clock (PC 41.9.4) from the first Test of the cycle. The October 2026 PC changes don't affect points. |

Any historical training data must be normalised across these regimes. For example, 2019-21 deductions must be halved to get overs short, and pre-July-2023 exemption thresholds differ.

### 6.2 Data needed

1. **Every Test in 2019-2027, including those with no sanction**, not just the penalised ones. Sanctions alone give no base rate.
2. **The sanction record for every Test:** overs short, WTC points, fine %, team, match referee, date, and appeal outcome. The source is ICC media releases. Code of Conduct Art. 2.22 fines in non-WTC Tests are also useful as extra signal.
3. **Inputs to the over-rate calculation (PC 12.9):**
   - overs bowled per innings
   - scheduled and actual playing time, and time lost
   - number of wickets (2 minutes are allowed per wicket)
   - DRS reviews and third-umpire referrals
   - injury stoppages
   - drinks breaks
   - whether the 80-over and 160-over exemptions applied

   **Gap:** Cricsheet has ball-by-ball data but no timestamps, and the ICC doesn't publish the referee's over-rate calculation. Minutes and allowances will need another source or must be modelled.
4. **Match context:**
   - home/away
   - venue, climate and day-night
   - pace/spin share of overs bowled (from Cricsheet)
   - captain
   - match length in days
   - whether the match went to day 5
   - weather interruptions
5. **Stop-clock warnings and 5-run penalties (from 2025)**, which aren't in Cricsheet.
6. **Rule-regime flags** for each match (section 6.1).

---

## 7. Code quality and reproducibility

| Check | Result |
|---|---|
| Original suite (29 tests) | 29 passed (project venv and fresh clone) |
| Suite with audit tests | 59 passed, 3 xfailed (AUD-01, 02, 03), in 1.4 s |
| Fresh clone + new venv + `pip install -e ".[dev]"` (as in the README) | CLI and tests work |
| Fresh clone + `pip install ".[dev]"` | Tests pass; CLI fails (AUD-04) |
| Hardcoded assumptions | Team list, `FINALISTS = 2`, points table, both rankings dates (all match the rules); `DATA_DIR` path (AUD-04); exact limit of 10 (AUD-03) |
| Rounding | Exact `Fraction` throughout; `Decimal` used only for display. No floating point in any comparison. |
| Edge cases now covered by tests | Negative PCT (deductions > points); tie outcome; tie-straddling status with and without rankings; duplicate data rows; date ordering; overlapping fixtures |

**Coverage that was missing before this audit and is now added:**
- the Schedule 1 transcription
- independent table reconstruction
- all scenario classes in section 4
- the `unresolved_tie` status in a complete season
- invalid-input matrix
- date and overlap integrity

---

## 8. Sources

All sources were retrieved on **26 December 2026**. Wikipedia was not used as evidence.

### Rules
- **ICC WTC 2025-27 Competition Regulations** (effective 11 Apr 2025): https://images.icc-cricket.com/image/upload/prd/doztximb3sxhwcc4oo3f.pdf
- **ICC WTC 2025-27 Playing Conditions, effective October 2026:** https://images.icc-cricket.com/image/upload/prd/jrwhpcwk8mmpv0fx3lnd.pdf
- **ICC WTC 2025-27 Playing Conditions, effective June 2025:**
  - https://images.icc-cricket.com/image/upload/prd/ntbrhb0vzofky6htl7o6.pdf
  - re-typeset copy: https://images.icc-cricket.com/image/upload/prd/xgmt8r5r41onkqbb5nxv.pdf
- **ICC, start of the 2025-27 cycle** (17 Jun 2025): https://www.icc-cricket.com/media-releases/world-test-championship-2025-27-cycle-commences-with-sri-lanka-bangladesh-and-england-india-series
- **ICC 2019-21 "What's different" explainer** (rule history only): https://images.icc-cricket.com/image/upload/prd/slmsq8bcoa41z9k8myxs.pdf
- **ICC WTC 2021-23 FAQs:** https://www.icc-cricket.com/news/icc-world-test-championship-2-faqs
- **ICC clarification that penalty points are uncapped** (17 Dec 2021): https://www.icc-cricket.com/media-releases/clarification-on-wtc-points-penalty-on-england
- **ICC over-rate sanction changes** (Jul 2023): https://www.icc-cricket.com/news/icc-announces-changes-to-over-rate-sanctions
- **ICC playing-condition changes:**
  - Jun 2025: https://www.icc-cricket.com/news/several-changes-made-to-icc-playing-conditions
  - Oct 2026: https://www.icc-cricket.com/news/key-changes-across-formats-with-new-icc-playing-conditions

### Penalties (ICC)
- England, Lord's (16 Jul 2025):
  - https://www.icc-cricket.com/media-releases/england-penalised-for-slow-over-rate-in-lord-s-test
  - https://www.icc-cricket.com/news/england-docked-points-for-slow-over-rate
- Pakistan, Mirpur (15 May 2026): https://www.icc-cricket.com/news/pakistan-docked-wtc-points-for-slow-over-rate-in-mirpur-test
- England, The Oval (21 Jun 2026):
  - https://www.icc-cricket.com/media-releases/england-penalised-for-slow-over-rate-in-the-oval-test
  - https://www.icc-cricket.com/news/england-docked-wtc-points-for-slow-over-rate-in-oval-test
- West Indies, North Sound (8 Jul 2026):
  - https://www.icc-cricket.com/media-releases/west-indies-penalised-for-slow-over-rate-in-second-test-against-sri-lanka
  - https://www.icc-cricket.com/news/west-indies-docked-wtc-points-for-slow-over-rate
- Pakistan, Edgbaston (14 Sep 2026):
  - https://www.icc-cricket.com/media-releases/pakistan-penalised-for-slow-over-rate-in-edgbaston-test
  - https://www.icc-cricket.com/news/pakistan-hit-with-duel-world-test-championship-sanction
- Pakistan and Sri Lanka, Rawalpindi (17 Nov 2026):
  - https://www.icc-cricket.com/media-releases/pakistan-sri-lanka-fined-for-slow-over-rate-in-first-test-match
  - https://www.icc-cricket.com/tournaments/world-test-championship/news/pakistan-sri-lanka-handed-big-wtc27-points-deduction

### Standings (ICC)
- State of Play (21 Dec 2026): https://www.icc-cricket.com/news/state-of-play-as-the-icc-world-test-championship-2025-27-resumes
- After the AUS v NZ 2nd Test (21 Dec 2026): https://www.icc-cricket.com/tournaments/world-test-championship/news/big-changes-on-wtc27-standings-after-new-zealand-test-victory
- 24 Dec 2026 (AUS 62.22): https://www.icc-cricket.com/tournaments/world-test-championship/news/ravindra-lauds-super-calm-latham-ahead-of-melbourne-milestone
- After the NZ v IND 2nd Test (1 Dec 2026): https://www.icc-cricket.com/tournaments/world-test-championship/news/rain-puts-dampener-on-wtc27-final-hopes-for-new-zealand-india
- Live standings page (JavaScript-rendered; returned no table): https://www.icc-cricket.com/tournaments/world-test-championship/standings
- 2027 Final venue and dates: https://www.icc-cricket.com/news/venue-and-dates-for-world-test-championship-2027-final-revealed

### Results
- **Cricsheet, men's Tests** (archive built 21 Dec 2026): https://cricsheet.org/downloads/tests_male_json.zip and https://cricsheet.org/matches/
- **Per-match ICC and board URLs:** listed in `data/sources.yaml`. Each was re-checked by the blinded reviewers.
- **Additional official pages found during the audit:**
  - https://www.icc-cricket.com/news/takeaways-from-the-series-after-england-and-india-share-the-spoils
  - https://www.icc-cricket.com/news/all-the-records-as-australia-re-write-history-books
  - https://www.icc-cricket.com/news/australia-seal-4-1-ashes-win-in-sydney
  - https://www.icc-cricket.com/tournaments/world-test-championship/news/england-breach-south-africa-resistance-to-win-wanderers-test
  - https://www.icc-cricket.com/tournaments/world-test-championship/news/latham-lauds-team-effort-behind-historic-australia-win
  - https://www.windiescricket.com/news/west-indies-secure-first-test-series-win-against-sri-lanka-in-23-years/
  - https://www.bcci.tv/series/international/97b4c72d-a7dd-42f7-9d4c-e2412d7dbae2/india-in-sri-lanka-9323

### Fixtures
- **Cricket Australia 2026-27 schedule:** https://www.cricket.com.au/news/4473637/australian-cricket-schedule-2026-27-summer-tests-odi-t20i-bangladesh-new-zealand-england-150th-women-fixtures-dates-start-times
- **ECB, South Africa tour:** https://www.ecb.co.uk/news/4455456/fixtures-for-england-mens-202627-tour-to-south-africa-announced
- **BCCI, home season 2026-27:** https://www.bcci.tv/news/article/fixtures-unveiled-for-team-india-s-international-home-season-2026-27
- **ICC, India home season:** https://www.icc-cricket.com/news/india-announce-schedule-for-blockbuster-home-season
- **NZC international schedule 2026-27 (PDF):** https://www.nzc.nz/media/os0hximr/nzc-international-schedule-26-27.pdf
- **England in Bangladesh:**
  - ECB: https://www.ecb.co.uk/news/4620106/schedule-for-england-mens-test-series-in-bangladesh-confirmed
  - ICC: https://www.icc-cricket.com/tournaments/world-test-championship/news/england-confirm-schedule-for-bangladesh-wtc27-series
- **ICC, Sri Lanka v South Africa dates:** https://www.icc-cricket.com/tournaments/world-test-championship/news/dates-confirmed-for-proteas-wtc27-series-against-sri-lanka
- **PCB home FTP** (snippet only; the site refuses fetches): https://www.pcb.com.pk/press-release-detail/pakistan-to-host-10-test-playing-nations-between-2023-and-2027-.html

---

## 9. Remaining uncertainties and final verdict

### Remaining uncertainties
1. **No machine-readable official table.** Losses, draws and points are derived. Only P, W and PCT are published by the ICC.
2. **West Indies.** The ICC's latest article misprints West Indies as 3.33%. Our 27.38% rests on the ICC table of 17 Nov 2026 plus arithmetic.
3. **Pakistan v New Zealand.** No dates or venues have been announced. If the series falls after 31 March 2027, the competition-window conflict (AUD-06) becomes material.
4. **Rankings date.** The ICC documents give two dates for tie-break 3 (1 Apr vs 30 Apr 2027).
5. **Undefined rules:** "series win" and the treatment of matches abandoned for weather (AUD-09, AUD-10).
6. **Sites that refuse fetches.** Some pages (pcb.com.pk, cricket.co.za) were seen only in search results. Cricsheet corroborates every result, but Cricsheet is independent rather than official.
7. **Summarised fetches.** Reviewers read ICC pages through a fetch summariser, so short quotations may be paraphrased. Every number used here was cross-checked arithmetically.
8. **Boxing Day Tests.** These began on 26 Dec 2026 and are treated as fixtures, which is correct for this snapshot. Their results must be added before the next run.

### Verdict: **CONDITIONAL PASS**

**What passes:**
- The data is correct: 54/54 results, 7/7 penalties, all 17 fixtures, and all 9 standings rows.
- The scoring, PCT and tie-break rules match the official text.
- Every hand-calculated scenario agrees with the engine.

**No Critical issue was found.**

**Conditions for a full PASS, to review before any core change:**
1. Fix AUD-01: reject duplicate keys in scenario files.
2. Fix AUD-02: block deductions that repeat a recorded penalty.
3. Fix AUD-03: make the 26-Dec status exact (per-series enumeration), or clearly label bounds-mode statuses.
4. Correct the README claim in AUD-05, and fix or document AUD-04.

---
---

# Part 2: Remediation

| | |
|---|---|
| Remediation date | 26 December 2026 |
| Base commit | `f7eae85` (part 1 audit) |
| Scope | AUD-01 to AUD-13 |
| Data changes | 3 `end` fields normalised (AUD-07). No result, penalty, fixture or standings value changed. |
| **Final verdict** | **PASS** (section 13) |

## 10. Issues resolved

### Major

**AUD-01 — Duplicate YAML keys silently overwrote outcomes. RESOLVED.**

`src/wtc/yamlio.py` adds `StrictLoader`, a `yaml.SafeLoader` subclass whose
`construct_mapping` raises `DuplicateKeyError` naming the key, line and column. Every
YAML read in the project now goes through it: scenario files, all five data files, and
the `--rankings` file. A repeated match id is an error instead of a silent overwrite.

```
$ python -m wtc scenario dup.yaml
DuplicateKeyError: dup.yaml: duplicate key 'IND-AUS-T1' at line 3, column 3
```

**AUD-02 — A recorded penalty could be entered twice. RESOLVED.**

`apply_scenario` now rejects a hypothetical deduction for a (match, team) pair that
already carries a recorded ICC penalty, because the ICC imposes at most one over-rate
sanction per team per match. The error names the recorded total. With
`allow_override=True` the hypothetical deduction **replaces** the recorded one rather
than adding to it, as the remediation brief requires. Two hypothetical deductions for
the same team in the same match are rejected outright, and a deduction for a team that
did not play the match is rejected at the scenario layer rather than deep in `Match`.

Re-entering England's −2 at Lord's used to make their total 16; it is now an error, and
an explicit override of the same size leaves the total at 14.

**AUD-03 — Bangladesh mislabelled, and the default method was conservative. RESOLVED.**

The default is now exact series-level enumeration, with bounds kept only as a fallback
above `--max-combinations` (default 2,000,000).

*Why aggregating is exact.* Points, points percentage, away points percentage and
series wins depend only on how many Tests of a series were won, lost and drawn, never
on which Test produced which result. So the remaining Tests of each series collapse to
(home wins, away wins, draws). The 17 outstanding fixtures give 979,776 aggregates in
place of 129,140,163 match-level combinations, a factor of 132.

*How it was made fast.*
- **Fixed denominators.** Every remaining Test is played in every combination, so each
  team's final Test count — and therefore the denominator of its points percentage —
  is known in advance. Scaling each team's net points by
  `lcm(denominators)/denominator` turns every points-percentage comparison into one
  between plain integers, with no loss of exactness. The same trick is applied to away
  points percentage.
- **Pre-computed contributions.** Each series aggregate's effect on the two teams'
  scaled points, scaled away points and series wins is computed once, before the walk.
- **Incremental walk.** A depth-first walk applies and undoes one series' contribution
  at a time rather than rebuilding totals per leaf. Series are ordered with the largest
  branching factor innermost, which minimises the number of intermediate nodes.
- **Field pruning.** A team with two rivals whose worst case beats its best case can
  never be in the top two, and those two rivals are above it in every combination, so
  dropping it cannot change anyone else's top-two membership. That is proved in the
  code comment and shrinks the per-leaf sort from 9 teams to 6 here.

*Tie-breaking is preserved.* The leaf sorts on scaled points percentage; only when the
2nd and 3rd values are equal does it run the full ICC sequence — series wins, then away
points percentage, then ICC Test rankings — mirroring `tiebreak._resolve` clause for
clause, including skipping away points percentage when it is undefined for any team in
the tied block, and leaving a block unresolved when rankings are missing.

*Multiplicities preserved.* Each aggregate carries the multinomial coefficient
`n!/(h! a! d!)` for the orderings it stands for, so the reported counts are match-level
counts, not aggregate counts. Totals reconcile exactly: every team's
`combinations_total` is 3^17 = 129,140,163, and the top-two counts sum to twice that,
since exactly two teams reach the final in every combination. The aggregates are
explicitly **not** equally likely — a 1-1 split of a two-Test series covers twice as
many orderings as a 2-0 sweep — which is what makes the counts usable for probability
work later. Both the text and JSON output label them counts, not probabilities.

*Bangladesh.* Now correctly `eliminated`, in 0 of 129,140,163 combinations reaching the
top two. The hand proof in part 1, section 5 is reproduced in the test.

### Minor

| ID | Status | What was done |
|---|---|---|
| AUD-04 | **Mitigated** | `find_data_dir()` searches `$WTC_DATA_DIR`, the checkout, the package directory and `./data`, and raises a `FileNotFoundError` listing every path tried and naming the fix. `DATA_DIR` resolves lazily, so importing `wtc` no longer depends on the layout, and the CLI exits 2 with that message instead of a traceback. Not fully resolved: see section 11. |
| AUD-05 | **Resolved** | `NO_FUTURE_PENALTIES` is stated in the module docstring, in every `qualified` / `eliminated` status note, as a standing note on every evaluation, and in the README. The README no longer calls these statuses "always correct". |
| AUD-06 | **Resolved as far as the ICC allows** | Both window end dates are recorded in `rules.py`. `load_dataset` returns `warnings` flagging any fixture between them, and any fixture with no published date; the CLI prints them as "Data note". The engine does not choose a date, per the brief. |
| AUD-07 | **Resolved** | The three `end` fields holding an actual finish (WI-AUS-T2, WI-AUS-T3, AUS-BAN-T1) now hold the scheduled last day, with the early finish moved into `note`. The file header states the rule and a test enforces `end == start + 4 days` for all 54 played Tests. |
| AUD-08 | **Resolved by disclosure** | When an interim table is decided by a tie-break, the output now says the ICC applies these criteria only at the end of the Round Stage and that their use here is the engine's convention. |
| AUD-09 | **Open by design** | "Series win" stays as documented. The ICC does not define it, so inventing a rule would be an unsupported assumption. |
| AUD-10 | **Open by design** | No `abandoned` outcome was added. The rules do not say whether a weather-abandoned Test scores 4 points and counts in the denominator; guessing would bake in an unsupported assumption. Documented instead. |
| AUD-11 | **Resolved by disclosure** | Half-up rounding is documented against the ICC's inconsistency (it rounds 13/84 to 15.48 but truncates 38/144 to 26.38). JSON already carries `pct_exact` as an exact fraction, so no consumer need rely on the rounded value. |
| AUD-12 | **Resolved** | Scenario values that are YAML booleans (`no`, `yes`, `on`, `off`) now raise an error naming the key and suggesting quotes, instead of surfacing as `'False'`. Nulls, lists and mappings are rejected too. |
| AUD-13 | **Partly resolved** | `constraints.txt` pins the exact versions the suite was last run against. Version support is now stated honestly rather than implied: see section 11. |

### API changes

`evaluate()`'s `exact_limit` (a count of fixtures) is replaced by `max_combinations`
(a count of series-level aggregates) plus `method=` to force `series`, `match` or
`bounds`. The CLI flag `--exact-limit` becomes `--max-combinations`, and `--method` is
new. `TeamOutlook` and `Evaluation` gained combination-count fields; nothing was
removed from either. The two tests that used `exact_limit` were updated.

## 11. Remaining issues and why

1. **AUD-04 is mitigated, not fixed.** Making `pip install .` work would mean moving
   `data/` inside the package, which would contradict the documented project layout
   and the paths used throughout the README and the audit scripts. The failure is now
   a clear, actionable message rather than a stray traceback, and the documented
   editable install works. Fixing it properly is a layout decision, not a bug fix.
2. **Only CPython 3.14.4 was exercised.** No other interpreter is installed on this
   machine, so `requires-python = ">=3.11"` rests on inspection of the source (nothing
   newer than 3.11 syntax is used), not on a test run. A CI matrix across 3.11-3.14
   would settle it; none was added, because that would start workflow runs on the
   GitHub account without being asked.
3. **AUD-09 and AUD-10 stay open on purpose.** The ICC does not define "series win"
   and does not say how a weather-abandoned Test is scored. Both are documented
   assumptions, and the brief asks for unresolved regulatory conflicts to be preserved.
4. **The competition-window conflict is reported, not resolved** (AUD-06). It needs an
   ICC ruling. No current fixture falls between the two dates, so nothing turns on it
   today; Pakistan v New Zealand is still undated and could.
5. **Ties and future deductions are still outside the enumeration.** Both are rare.
   Future deductions are the larger gap, and are now disclosed everywhere a status is
   reported rather than only in the README.
6. **Everything in part 1, section 9 still stands**, including the West Indies
   misprint in the ICC's own article and the absence of a machine-readable official
   table.

## 12. Test results and benchmarks

### Suite

```
$ python -m pytest -q
82 passed in 9.6s
```
(9.6-12.0 s across runs; the machine was also running an unrelated build.)

62 tests before remediation (29 original + 33 audit), 82 after. No test was deleted
and no previously passing assertion was weakened.

| File | Tests | Purpose |
|---|---|---|
| `test_rules.py` | 6 | Points table, PCT formula, deductions, series winner |
| `test_tiebreak.py` | 5 | The ICC tie-break sequence |
| `test_scenario_and_qualification.py` | 5 | Scenario parsing and statuses |
| `test_dataset.py` | 13 | The real data against published ICC figures |
| `test_audit_independent.py` | 33 | Part 1's independent audit tests |
| `test_enumeration.py` | 20 | **New.** Series vs match enumeration, multiplicities |

**The three expected failures are now passing regression tests**, each strengthened
beyond the original reproduction:

| Was | Now |
|---|---|
| `test_duplicate_outcome_in_scenario_file_is_rejected` (xfail) | Asserts `DuplicateKeyError` names the duplicated id, and that a clean file still loads |
| `test_recorded_penalty_cannot_be_added_twice` (xfail) | Asserts the error, that the recorded total is untouched by the failed attempt, that an override replaces rather than adds, and that two hypothetical deductions for one team are rejected |
| `test_bangladesh_is_eliminated_before_boxing_day` (xfail) | Asserts Bangladesh is eliminated with 0 top-two combinations under the default method, **and** that the bounds fallback still cannot see it |

### Series vs match enumeration

`method="match"` enumerates every Test and rebuilds the table with `compute_records`
and `rank_teams` for each combination. It shares no arithmetic with the fast path, so
agreement is real evidence. Seven tests compare the two on statuses **and on every
combination count**, covering: all fixtures open; a partly played series (so an
already-won Test feeds the series-win tie-break); a tie that needs the ICC rankings,
with and without them supplied; a team with no away Tests, where the away criterion
must be skipped; deductions and an excluded Test; and two cut-downs of the real data,
one of them with rankings. All agree exactly.

Order-independence — the assumption that makes aggregation sound — is tested directly:
India beating Australia four times and drawing once gives identical totals, series
wins, away PCT and combination counts whichever of the five Tests is the draw.

### Independent cross-check

`audit/independent_exact.py` does not import `wtc`. It reads the YAML itself, uses
`Fraction` throughout rather than scaled integers, and was written during part 1
before any of this code existed. It now carries multiplicities too. Its counts match
the engine exactly:

| Team | Independent script | Engine | Status |
|---|---|---|---|
| SA | 116,846,777 | 116,846,777 | in_contention |
| AUS | 68,604,832 | 68,604,832 | in_contention |
| NZ | 63,145,612 | 63,145,612 | in_contention |
| IND | 9,356,442 | 9,356,442 | in_contention |
| ENG | 326,663 | 326,663 | in_contention |
| BAN, WI, SL, PAK | 0 | 0 | eliminated |

Sum of top-two counts: 258,280,326 = 2 × 129,140,163. Exactly two finalists per
combination, as it must be.

### India's scenarios, re-verified

Hand-calculated percentages, then the engine, then the independent script:

| Scenario | India PCT (hand) | Engine | India in top two | Status |
|---|---|---|---|---|
| Win all 5 | 136/216 = 62.96 | 62.96 | 500,472 of 531,441 | in_contention |
| Win 4, draw 1 | 128/216 = 59.26 | 59.26 | 404,217 of 531,441 | in_contention |
| Win 4, lose 1 | 124/216 = 57.41 | 57.41 | 359,577 of 531,441 | in_contention |
| Lose all 5 | 76/216 = 35.19 | 35.19 | 0 | **eliminated** |

The independent script agrees on all four. For the two scenarios with a draw its count
is exactly five times the engine's, five being the number of ways to place one draw
among five Tests — the multiplicity handling, confirmed from the outside.

Even a 5-0 sweep leaves India short in 30,969 of 531,441 combinations: South Africa
beating England twice and drawing in Sri Lanka (116/168 = 69.05%) with New Zealand
winning in Australia and Sri Lanka (132/192 = 68.75%) puts India third.

### Benchmarks

`python audit/benchmark.py`, CPython 3.14.4, Windows 11, single core.

| Fixtures open | Series aggregates | Match combinations | `series` | `match` |
|---|---|---|---|---|
| 4 | 36 | 81 | 0.00 s | 0.07 s |
| 6 | 216 | 729 | 0.00 s | 0.71 s |
| 8 | 1,080 | 6,561 | 0.01 s | 7.24 s |
| 10 | 6,480 | 59,049 | 0.03 s | not run |
| **17 (live data)** | **979,776** | **129,140,163** | **3.52 s** | not run |

- **Before:** the default produced bounds instantly but got Bangladesh wrong. The old
  exact mode was capped at 10 fixtures and the README timed it at about 4 seconds;
  the same work now takes 0.03 s.
- **After:** the full 17-fixture question, previously not attempted at all, takes
  3.5 seconds. Extrapolating the match-level rate from the 8-fixture row, the same
  answer by brute force would take roughly 40 hours, so the saving is about 4 orders
  of magnitude.
- The independently written verifier takes 147 s for the same 979,776 aggregates,
  which is the cost of `Fraction` arithmetic and per-leaf rebuilding. A 42x gap
  between two correct implementations is the measure of the optimisation.
- Suite runtime fell from 57 s to about 10 s, because the live evaluation moved to a
  session-scoped fixture in `tests/conftest.py` instead of being recomputed per test.

### Regression check

The headline table is unchanged: the standings, points, deductions and percentages for
all nine teams are identical to part 1, which in turn matched the ICC's published
figures. The only status that changed is Bangladesh's, from `in_contention` to
`eliminated`, which was the defect. `python -m wtc standings`, `fixtures`, `scenario`
and `--json` all work, and both example scenario files still run.

## 13. Final verdict

**PASS.**

- All three Major issues are fixed, each with a regression test that fails if the
  defect returns.
- Ten Minor issues are resolved, mitigated or documented. Three stay open on purpose:
  two because the ICC's own rules are silent (AUD-09, AUD-10) and one because it is a
  project-layout decision rather than a defect (AUD-04).
- The exact enumeration is validated three ways: against a slow reference
  implementation that shares no arithmetic with it, against an independently written
  verifier that does not import the package, and against hand calculations.
- Combination counts reconcile exactly to 3^17 and carry correct multiplicities, so
  they can feed probability modelling later without being mistaken for probabilities.
- No regression: 82 tests pass and the published standings are unchanged.

The data verdict from part 1 is unaffected: 54/54 results, 7/7 penalties, 17/17
fixtures and all nine standings rows reconcile with official sources.

**Phase 2 has not been started**, as instructed.
