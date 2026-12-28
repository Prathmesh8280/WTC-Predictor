# WTC Predictor: qualification engine and probability forecast

A Python engine for the **ICC World Test Championship 2025-27**. It computes the
standings from verified match results, applies the official ICC scoring,
penalty and tie-break rules, takes hypothetical results for the remaining Tests,
and reports which teams qualify for the final (top two) or are still in contention.

The data snapshot is the table as of **26 December 2026, before the Boxing Day
Tests**: 54 Tests played and 17 still to play.

- **Phase 1** (deterministic): standings, ICC rules, scenarios, qualification status.
- **Phase 2** (probabilistic): a match-outcome model fitted to historical Tests, a
  Monte Carlo simulation of the rest of the cycle, and an exact probability-weighted
  cross-check. Results and method: [SIMULATION_REPORT.md](SIMULATION_REPORT.md).
- **Phase 3** (explanation): what has to happen for India to qualify, covering:
  - the impact of every remaining Test, and India's 21 possible series results;
  - the points each rival can afford, and dependency matrices;
  - a fan rooting guide;
  - a model benchmark against simple baselines, with sensitivity analysis.

  Documents:
  - [PHASE3_ANALYSIS.md](PHASE3_ANALYSIS.md)
  - [FAN_ROOTING_GUIDE.md](FAN_ROOTING_GUIDE.md)
  - [MODEL_BENCHMARK.md](MODEL_BENCHMARK.md)

**Pre-Boxing Day forecast (26 Dec 2026):** South Africa 93.6%, New Zealand 55.3%,
Australia 41.1%, **India 9.9%**, England 0.1%. A 5-0 series win over Australia lifts
India to 76.0%, 4-0 with a draw to 52.7%, 4-1 to 39.8%. Indian fans should want
Australia to beat New Zealand at the MCG (+1.7 points) and England to beat South
Africa at Centurion (+1.8).

Even a 5-0 sweep does not guarantee a place. India's best possible finish is 62.96%;
if South Africa add 24 more points *and* New Zealand add 48, both finish above it and
India are third. Possible is not the same as likely: India *can* still qualify (a fact of
the table), with an *estimated* 9.9% chance (a model).

**Phase 3 in brief:**
- **India need about four wins from five.** Four or five wins supply 85% of their chance. Two wins is the
  mathematical minimum, and then only as 2W 3D.
- **India's realistic rival is New Zealand.** South Africa finish above India in at least 78.8% of cases
  on every pathway.
- **Indian fans should back the teams playing New Zealand:** Pakistan, Sri Lanka and Australia. They should
  also back England v South Africa and Sri Lanka v South Africa. The Australia advice flips only if India
  lose a home Test to Australia.
- **The model beats historical base rates** but is statistically indistinguishable from simple Elo or
  strength ratings. India's 9.9% is therefore best read as "about 10%, plausibly 3-18%". The
  rooting advice holds under every alternative tested.

---

## Quick start

```bash
python -m venv .venv
.venv/Scripts/python -m pip install -e ".[dev]" -c constraints.txt   # Windows; .venv/bin/python elsewhere

python -m wtc standings                          # table as of 26 Dec 2026
python -m wtc fixtures                           # the 17 remaining Tests
python -m wtc scenario scenarios/india_5_0.yaml  # India win the series 5-0
python -m wtc scenario scenarios/example_full_season.yaml --json
python -m pytest                                 # run the test suite
```

If you haven't installed the package, set `PYTHONPATH=src` first.

An editable install (`pip install -e .`) is required for the CLI to find `data/`,
because the data files live outside the package. After a plain `pip install .`, pass
`--data /path/to/data` or set `$WTC_DATA_DIR`; the error message says so too.
`constraints.txt` pins the versions the suite was last run against.

### Scenario files

```yaml
name: India beat Australia 5-0
outcomes:                 # match id -> winner code, or draw / tie / home / away
  IND-AUS-T1: IND
  IND-AUS-T2: draw
deductions:               # optional hypothetical over-rate deductions
  - {match: IND-AUS-T2, team: IND, points: 2}
```

Match ids follow the pattern `HOME-AWAY-T<n>`; `python -m wtc fixtures` lists them.
Outcomes can only be set for unplayed Tests (the API's `allow_override=True` lets
you change a completed one). Unknown ids are rejected.

Options:
- `--rankings FILE` supplies ICC Test ranking positions (`{IND: 1, AUS: 2, ...}`) for
  the last tie-breaker.
- `--max-combinations N` caps the series-level combinations enumerated exactly
  (default 2,000,000); above it the engine falls back to conservative bounds.
- `--method series|match|bounds` forces a method instead of choosing automatically.

Duplicate match ids in a scenario file are rejected rather than silently overwritten,
and a hypothetical deduction for a team that already has a recorded ICC penalty in
that match is rejected unless you explicitly override it (which replaces it).

### Phase 2: probability forecast

```bash
.venv/Scripts/python -m pip install -e ".[dev]" -c constraints.txt   # adds numpy, scipy
python -m wtc simulate                     # 100,000 seasons, seed 20261226, ~10 min
python -m wtc simulate --n 200000 --seed 7 --out results/alt
python -m pytest tests/test_simulation.py  # model, Monte Carlo and exact cross-checks
```

`simulate` fits the match model, runs the Monte Carlo simulation for the baseline,
the five India series scenarios and each Boxing Day result, checks every figure
against exact probability-weighted enumeration, and writes:

| File | Contents |
|---|---|
| `results/forecast_2026-12-26.json` | full forecast: model, backtest, match probabilities, all teams, India scenarios, Boxing Day impacts, convergence and consistency checks. **The pre-Boxing Day forecast; kept unchanged for later comparison.** |
| `results/simulation-results.json` | the video's input (schema 1.1.0, `video/SCHEMA.md`); identical to `video/data/simulation-results.json` |

### Phase 3: pathways, match impact and rooting guide

```bash
python -m wtc phase3                       # ~5 min; writes results/phase3-analysis.json
python -m wtc phase3 --mc 20000 --boot 20  # quicker: fewer Monte Carlo seasons and bootstrap refits
python -m pytest tests/test_phase3.py      # reweighting = re-enumeration, scenario replay, export checks
```

`phase3` settles all 979,776 series-level season outcomes once with the Phase 1
engine (`season_table.py`). It then answers every conditional question exactly, by
reweighting that table:
- a Test fixed to a result;
- an India series outcome;
- a rival's points;
- a different match model.

Monte Carlo is used only as a cross-check. The JSON is designed for the video
storyboard; its sections are listed at the end of [PHASE3_ANALYSIS.md](PHASE3_ANALYSIS.md).
The original forecast file is read, never rewritten.

### Phase 4: the story (video + LinkedIn post)

```bash
python -m wtc story                        # ~10 s; writes video/data/roadmap.json + results/phase4-story.json
cd video && npm run render                 # -> out/india-road-to-wtc-final-journey.mp4 (88 s, 1080x1350)
python -m pytest tests/test_story.py       # the video's data agrees with the Phase 3 analysis
```

**India's pathways across the three rivals** (forecast 26 Dec 2026):

| Rival | Role | What it means for India |
|---|---|---|
| South Africa (94%) | Front-runner | India pass them only if SA slip against England (2 Tests) or in Sri Lanka (2 Tests). After an India 5-0, SA must take 20 or fewer of their last 48 points. |
| New Zealand (55%) | Main rival | When India qualify, 85% of the time it is alongside SA, taking New Zealand's place. After an India 5-0, NZ need 48+ of their last 72 points to stay ahead. Three of the four biggest non-India series involve NZ. |
| Australia (41%) | India's opponent | Cannot finish above India if India win 4+ Tests (or 3 wins and 2 draws). Finishes above India 54% of the time after 3W 1D 1L, and 94% after 3-2. |

Who joins India when they qualify:
- South Africa 85%;
- New Zealand 14% (India qualify at South Africa's expense);
- Australia 1%.

The most likely final overall is SA v NZ (49%), ahead of SA v AUS (36%) and SA v IND (8%).

Storyboard: [video/STORYBOARD.md](video/STORYBOARD.md). Post draft: [LINKEDIN_POST.md](LINKEDIN_POST.md).

### Video

`video/` is a Remotion project with three 1080×1350 (4:5) compositions:
- **`RoadToFinalJourney`**, the Phase 4 story video (88 s). One illustrative qualifying season animated series by series, then the fan watch list: `npm run render` → `video/out/india-road-to-wtc-final-journey.mp4`.
- **`RoadToFinal`**, the earlier slide-based cut of the same story (90 s), kept for comparison: `npm run render:slides` → `video/out/india-road-to-wtc-final.mp4`.
- **`WTCQualification`**, the original 52-second forecast video: `npm run render:v1` → `video/out/wtc-qualification.mp4`.

Each reads only generated JSON, never edited by hand, and tests check this:

```bash
python -m wtc video-data results/forecast_2026-12-26.json   # v1 input: video/data/simulation-results.json
python -m wtc story                                         # roadmap input: video/data/roadmap.json
cd video && npm ci && npm run render
```

### Data status

Checked on **28 Dec 2026**, and again for Phase 3 later that day: both Boxing Day
Tests are still in progress, so no fixture has a new result and the 26 Dec forecast is
current. Latest official reports:
- **MCG:** at stumps on day 3, New Zealand were 346-7, leading by 118.
- **Centurion:** at stumps on day 2, SA were 247 & 83-2 and England 267.

See "Data freshness" in [SIMULATION_REPORT.md](SIMULATION_REPORT.md) and section 1 of
[PHASE3_ANALYSIS.md](PHASE3_ANALYSIS.md).

**When the Boxing Day results are official:**
1. Move both Tests from `fixtures.yaml` to `results.yaml`, with any penalties.
2. Update `standings.yaml` (`as_of`).
3. Run `simulate` (a new `forecast_<date>.json`) and `phase3 --original results/forecast_2026-12-26.json`.

The Phase 3 tests that pin the 26 Dec numbers will then fail on purpose. Update them to the new snapshot.

To rebuild the historical data from Cricsheet (optional; the CSV is committed):

```bash
curl -LO https://cricsheet.org/downloads/tests_male_json.zip
python -I tools/build_history.py tests_male_json.zip data/historical
```

The same seed gives exactly the same numbers. A new data snapshot is a new
`forecast_<date>.json`, so earlier forecasts are never overwritten.

---

## Project structure

```
data/
  sources.yaml     registry of every source URL (official vs secondary, how it was checked)
  series.yaml      the 27 series from ICC Competition Regulations Schedule 1
  results.yaml     54 completed Tests: result, venue, dates, per-match deductions, sources
  fixtures.yaml    17 remaining Tests: venue, dates, sources
  standings.yaml   published table as of 26 Dec 2026, official checkpoints, source conflicts
  historical/      tests.csv: Cricsheet Test results 2010-2026 between the nine teams (+ meta)
scenarios/         example scenario files
results/           Phase 2 outputs (forecast_<date>.json, simulation-results.json), Phase 3 phase3-analysis.json
tools/             build_history.py: rebuild data/historical from the Cricsheet archive
src/wtc/
  yamlio.py        YAML loading that rejects duplicate mapping keys
  models.py        domain types: Team codes, Series, Match, Outcome, Deduction, TeamRecord
  rules.py         ICC points table, points percentage (exact fractions), rounding
  standings.py     aggregate results into team records; series winners
  tiebreak.py      ranking with the ICC tie-break sequence; flags unresolved ties
  scenario.py      parse and apply hypothetical outcomes and deductions
  qualification.py qualification status (final / series / match enumeration / bounds)
  data_loader.py   load and cross-validate the YAML data
  report.py        text and JSON output
  cli.py           command-line interface (python -m wtc)
  model.py         Phase 2 match model (ordered logit), backtest, model selection
  simulation.py    Monte Carlo + exact probability-weighted enumeration
  forecast.py      Phase 2 pipeline and JSON export
  season_table.py  Phase 3: every season outcome settled once, reweighted per question
  phase3.py        Phase 3: match impact, pathways, dependency, rooting guide, sensitivity
  benchmark.py     Phase 3: rolling-origin benchmark (base rates, strength-only, Elo, nested)
  story.py         Phase 4: data for the roadmap video and post (reuses the Phase 3 season table)
tests/             unit tests (synthetic) + tests against the real data
audit/             independent cross-checks and benchmarks (do not import wtc)
```

---

## Rules implemented

All rules come from two ICC documents, both listed in `data/sources.yaml`:
- the **WTC 2025-2027 Competition Regulations** ("Reg.")
- the **WTC 2025-2027 Playing Conditions**, effective October 2026 ("PC")

| Rule | Source | Implementation |
|---|---|---|
| Win 12, tie 6, draw 4, loss 0 | Reg. 9.1, PC 16.10.1 | `rules.points_for` |
| One point deducted per Penalty Over (slow over-rate) | Reg. 9.3, PC 12.9.6-7, 16.11 | per-match `deductions` |
| PCT = (points − deductions) ÷ (12 × Tests played) | Reg. 9.4, PC 16.12.1 | `rules.points_percentage` (exact `Fraction`) |
| Tests not played due to Acceptable Non-Compliance are excluded | Reg. 8.2, 9.5 | `Outcome.EXCLUDED` |
| Abandoned for an unfit pitch counts as an away win | Reg. 9.2, PC 16.10.2 | enter it as an away win |
| Tie-break 1: more series wins | Reg. 9.6, PC 16.12.2 | `tiebreak.py` |
| Tie-break 2: higher away PCT (same formula, away Tests only) | Reg. 9.6, PC 16.12.3 | `tiebreak.py` |
| Tie-break 3: higher ICC Men's Test Team Ranking at the end of the window | Reg. 9.6, PC 16.12.4 | needs `--rankings`; otherwise the tie is **flagged as unresolved** |
| The top two after the Round Stage contest the final | Reg. 10.1, PC 16.9.5, 16.13.1 | `qualification.py` |

PCTs are compared as exact fractions, so 2/3 equals 2/3 and two different values
are never treated as equal because of rounding. Displayed values are rounded half-up
to two decimals, matching the ICC table (for example 13/84 shows as 15.48).

### Qualification status

- **final**: every Test has a result, so the table decides. If an unresolved tie
  spans 2nd and 3rd place, the teams involved get the status `unresolved_tie`.
- **series** (the default): every combination of remaining results is enumerated,
  aggregated per series into (home wins, away wins, draws). Aggregating is exact,
  because points, points percentage, away points percentage and series wins all
  depend on those counts alone and not on which Test produced which result. The 17
  fixtures outstanding on 26 Dec 2026 give 979,776 aggregates, covering all
  129,140,163 match-level combinations in about 3.5 seconds.
- **match**: the same question answered by enumerating every Test separately and
  rebuilding the whole table each time. Hundreds of times slower, and kept as the
  reference implementation that `series` is tested against.
- **bounds**: used only when there are more aggregates than `--max-combinations`.
  Each team's best and worst possible PCT are compared. `qualified` and `eliminated`
  are correct; `in_contention` is conservative, so a team marked this way may in fact
  already be out once shared fixtures are taken into account.

Each team also gets `combinations_top_two`: how many outcome combinations put it in
the final. Aggregates carry the number of match-level orderings they stand for, so
these are match-level counts. They are **counts, not probabilities** - a draw is not
as likely as a win, so they must not be read as odds.

**Every status assumes no further over-rate deductions.** The enumeration covers home
win / away win / draw only. A team shown as eliminated could still survive if its
rivals were docked enough points; this cycle has already seen 55 penalty points.

---

## Data sources and verification

The record uses **official sources only**: ICC pages, ICC rule PDFs, and the national
boards (BCCI, Cricket Australia, ECB, NZC, CSA, SLC, PCB, BCB, CWI). Every match and
deduction in the data cites at least one official source, and a test enforces this.
Wikipedia and media articles were used only to find official pages. They are listed
in `sources.yaml` as `secondary` and are not cited as the record.

- **Results:** all 54 completed Tests were confirmed against ICC and/or board pages
  on 26 Dec 2026. No official source disagreed with any result.
- **Deductions:** all seven over-rate penalties are confirmed by ICC releases.

| Team | Points | Match | Source |
|---|---|---|---|
| England | −2 | v India, Lord's, Jul 2025 | ICC media release (16 Jul 2025) |
| Pakistan | −8 | v Bangladesh, Mirpur, May 2026 | ICC (15 May 2026) |
| England | −12 | v New Zealand, The Oval, Jun 2026 | ICC media release (21 Jun 2026) |
| West Indies | −2 | v Sri Lanka, North Sound, Jul 2026 | ICC media release (8 Jul 2026) |
| Pakistan | −11 | v England, Edgbaston, Sep 2026 | ICC media release (14 Sep 2026) |
| Pakistan | −5 | v Sri Lanka, Rawalpindi, Nov 2026 | ICC media release (17 Nov 2026) |
| Sri Lanka | −15 | v Pakistan, Rawalpindi, Nov 2026 | ICC media release (17 Nov 2026) |

- **Standings:** the ICC's live standings page is rendered by JavaScript and can't be
  read automatically, and ICC articles publish **PCT only**. So played/won/lost/drawn
  are *derived* from the verified results. The tests check them against:
  - the ICC PCTs of 21 Dec 2026 (all nine teams)
  - four earlier official snapshots: ICC 4 Aug 2025, ICC 27 Dec 2025,
    Cricket Australia 3 Nov 2026 and ICC 17 Nov 2026
- **Fixtures:** the 17 remaining Tests come from the home boards' schedules, plus
  the ICC where no board page exists. They match the ICC's 21 Dec 2026 list of
  remaining series.
- **Rules:** quoted directly from the two ICC PDFs above.

### Standings before the Boxing Day Tests (26 Dec 2026)

| Pos | Team | P | W | L | D | Ded | Pts | PCT |
|---|---|---|---|---|---|---|---|---|
| 1 | South Africa | 10 | 7 | 3 | 0 | 0 | 84 | 70.00 |
| 2 | New Zealand | 10 | 5 | 1 | 4 | 0 | 76 | 63.33 |
| 3 | Australia | 15 | 9 | 5 | 1 | 0 | 112 | 62.22 |
| 4 | India | 13 | 5 | 4 | 4 | 0 | 76 | 48.72 |
| 5 | England | 17 | 8 | 8 | 1 | −14 | 86 | 42.16 |
| 6 | Bangladesh | 10 | 3 | 5 | 2 | 0 | 44 | 36.67 |
| 7 | West Indies | 14 | 3 | 8 | 3 | −2 | 46 | 27.38 |
| 8 | Sri Lanka | 8 | 1 | 3 | 4 | −15 | 13 | 13.54 |
| 9 | Pakistan | 11 | 3 | 7 | 1 | −24 | 16 | 12.12 |

---

## Conflicts in official sources (to be decided)

1. **Date of the Test rankings used for tie-break 3.** The Competition Regulations
   (Reg. 9.6) say the rankings "immediately after the final day of the Competition
   Window (**1 April 2027**)". The October 2026 Playing Conditions (PC 16.12.4 and
   16.13.1) say "the final day of the competition window (**Friday 30 April 2027**)".
   The engine doesn't pick a date: you supply ranking positions with `--rankings`,
   and both dates are recorded in `rules.py`. Every dated fixture ends by 15 Mar 2027,
   so this only matters if Pakistan v New Zealand is scheduled after 1 April.
2. **Misprints in ICC articles,** settled by arithmetic from the verified results
   (details in `data/standings.yaml` → `conflicts`):
   - Australia was reportedly given as 63.22% on 21 Dec; the correct figure is 62.22%.
   - West Indies was given as 3.33% in the 21 Dec "State of Play"; the correct figure is 27.38%.
   - Sri Lanka's deduction was dated 17 Oct; it was 17 Nov.
   - Sri Lanka was given as 15.47% vs 15.48%, which is rounding only.

---

## Assumptions

- The snapshot is 26 Dec 2026 **before** the Boxing Day Tests (AUS v NZ 3rd Test and
  SA v ENG 2nd Test). Those two Tests are treated as fixtures.
- **No further over-rate deductions** happen unless a scenario adds them. This applies
  to the min/max PCT bounds *and* to every `qualified` / `eliminated` status.
- **Series win:** a completed series in which a team won more Tests than its opponent.
  A level series counts for neither team. A series counts only once every scheduled
  Test has an outcome, so in-progress series (AUS v NZ, SA v ENG) don't count yet.
  The ICC defines "Series" (two or more Tests in succession, per the WTC Schedule)
  but doesn't spell out "series win", so this is the natural reading.
- **Away PCT** uses the same formula as overall PCT, deductions included. A team
  whose away deductions exceed its away points therefore gets a negative away PCT
  (Sri Lanka and Pakistan currently do).
- The tie-break rules formally apply at the end of the Round Stage. The engine uses
  the same ordering for interim tables.
- Exact enumeration covers home win, away win and draw. It leaves out ties and future
  deductions, which are rare and only matter in edge cases.

## Remaining limitations

- **Pakistan v New Zealand (2 Tests):** no official dates or venues yet. PCB says
  "March 2027". `fixtures.yaml` uses placeholder start dates marked `date_status: tbc`,
  which don't affect any calculation.
- **Away PCT tie-breaks** rely on the per-match deduction attribution above. Every
  deduction is ICC-confirmed, but the engine assumes no deduction was later reversed
  on appeal.
- **No official machine-readable standings:** W/L/D are derived from results and
  checked against published PCTs only.
- **Some sources were confirmed from official-domain search results without a full
  page fetch:** sites such as pcb.com.pk and cricket.co.za refused automated fetches.
  `sources.yaml` marks each one `check: search` or `check: fetched`.
- **ICC Test rankings** are not included, so a tie that survives the first two
  tie-breakers is reported as unresolved unless `--rankings` is given.
- **Bounds mode** is conservative, but it is now only reached above
  `--max-combinations` aggregates, not in the default run.
- **Ties and future deductions are not enumerated.** Both are rare and only matter at
  the margins, but a status is exact only within home win / away win / draw.
- **The end of the Competition Window is disputed** between the two ICC documents
  (31 Mar 2027 in the Competition Regulations, 30 Apr 2027 in the Playing
  Conditions). The engine does not choose: it reports any fixture that falls between
  the two dates as a data note.
- **Only CPython 3.14.4 has been exercised.** `requires-python` is `>=3.11` and the
  code uses nothing newer, but 3.11 to 3.13 are untested here.
- The data is a static snapshot. Results after 26 Dec 2026 must be added to
  `results.yaml`, moving them out of `fixtures.yaml`.
