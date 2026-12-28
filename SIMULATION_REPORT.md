# WTC 2025-27: India's chances of reaching the final

**Phase 2 simulation report. Pre-Boxing Day forecast, snapshot 26 December 2026.**

Machine-readable results: [`results/forecast_2026-12-26.json`](results/forecast_2026-12-26.json)
(full) and [`results/simulation-results.json`](results/simulation-results.json) (video schema).
Reproduce with `python -m wtc simulate` (100,000 seasons, seed 20261226).

## Headline

**India have a 9.9% chance of reaching the 2027 WTC final** (Monte Carlo
9.79% ± 0.09, exact 9.89%).

India (48.72%) can finish no higher than 62.96%, reached only by beating Australia 5-0.
A sweep would hold Australia to at most 51.5% (and England to 53.2%). But South
Africa (70.00%, four Tests left) stay above 62.96% with 24 more points (two wins, or
a win and three draws), and New Zealand (63.33%, six left) with 48 (four wins, or
three wins and three draws). India reach the final only if at least one of the two
falls short, so even 5-0 is not enough on its own. Neither can finish exactly level
with India. In this model P(5-0 qualifies) = 1 − P(SA ≥ 24) × P(NZ ≥ 48) =
1 − 0.7878 × 0.3041 = 76.0%, an independent closed-form check of the enumeration.

| Team | Qualification probability | Monte Carlo (± 1 s.e.) |
|---|---:|---:|
| South Africa | **93.6%** | 93.54% ± 0.08 |
| New Zealand | **55.3%** | 55.42% ± 0.16 |
| Australia | **41.1%** | 41.17% ± 0.16 |
| India | **9.9%** | 9.79% ± 0.09 |
| England | **0.1%** | 0.08% ± 0.01 |
| Bangladesh | **0.0%** | 0.00% ± 0.00 |
| Pakistan | **0.0%** | 0.00% ± 0.00 |
| Sri Lanka | **0.0%** | 0.00% ± 0.00 |
| West Indies | **0.0%** | 0.00% ± 0.00 |

Bangladesh, Pakistan, Sri Lanka and West Indies cannot reach the final; Phase 1
already showed this by exact enumeration. No simulated season ended in an unresolved
tie for a final place (exact probability 0.000000).

## India's series against Australia (21 Jan - 3 Mar 2027)

Probability that India reach the final for a given result of the five-Test series,
with every other Test still simulated:

| India v Australia | India's final PCT | Qualification probability | Monte Carlo |
|---|---:|---:|---:|
| Baseline (series simulated) | - | **9.9%** | 9.79% |
| Five wins (5-0) | 62.96% | **76.0%** | 76.00% |
| Four wins, one draw (4-0, 1 draw) | 59.26% | **52.7%** | 52.62% |
| Four wins, one loss (4-1) | 57.41% | **39.8%** | 39.78% |
| Three wins, two draws (3-0, 2 draws) | 55.56% | **29.7%** | 29.80% |
| Three wins, two losses (3-2) | 51.85% | **0.1%** | 0.05% |

Because a team's final PCT is all that matters here, the order in which the results
come is irrelevant. Draws count: 4-0 with one draw (52.7%) beats 4-1 (39.8%), and
3-0 with two draws (29.7%) is a live route, whereas 3-2 is effectively elimination
(0.05%).

## Boxing Day Tests: what Indian fans should want

India's qualification probability for each result, against the 9.89% baseline:

| Test | Result | Model probability of result | India qualify | Change |
|---|---|---:|---:|---:|
| Australia v New Zealand, MCG | Australia win | 59.5% | 11.6% | +1.7 pts |
| Australia v New Zealand, MCG | New Zealand win | 25.1% | 6.0% | −3.9 pts |
| Australia v New Zealand, MCG | Draw | 15.4% | 9.8% | −0.1 pts |
| South Africa v England, Centurion | South Africa win | 57.7% | 9.0% | −0.9 pts |
| South Africa v England, Centurion | England win | 26.5% | 11.7% | +1.8 pts |
| South Africa v England, Centurion | Draw | 15.8% | 10.1% | +0.2 pts |

**Root for Australia at the MCG and England at Centurion.**

* **Australia v New Zealand is the bigger swing.** A New Zealand win is the worst
  result for India (−3.9 points): it lifts New Zealand from 63.33% further out of
  reach. An Australian win helps (+1.7) even though Australia are a direct rival,
  because India still play Australia five times and a New Zealand slip opens the
  second place. A draw is neutral (−0.1).
* **South Africa v England:** an England win helps (+1.8) by pulling South Africa back
  towards the pack; a South African win hurts (−0.9).

Both Tests together (exact):

| MCG | Centurion | India qualify | Change |
|---|---|---:|---:|
| Australia win | England win | 13.0% | +3.1 pts |
| Australia win | Draw | 11.7% | +1.8 pts |
| Draw | England win | 11.5% | +1.6 pts |
| Australia win | South Africa win | 10.9% | +1.0 pts |
| Draw | Draw | 10.0% | +0.1 pts |
| Draw | South Africa win | 9.0% | −0.9 pts |
| New Zealand win | England win | 8.6% | −1.3 pts |
| New Zealand win | Draw | 6.3% | −3.6 pts |
| New Zealand win | South Africa win | 4.7% | −5.2 pts |

The best pair (Australia and England win) adds 3.1 points; the worst (New Zealand and
South Africa win) takes 5.2 points off. As a consistency check, weighting each
conditional probability by the model probability of its result gives back the
baseline exactly (tested in `tests/test_simulation.py`).

## Methodology

### 1. Match-outcome model

**Data.** Every men's Test between the nine WTC teams since 1 January 2010 in the
Cricsheet archive (https://cricsheet.org/downloads/tests_male_json.zip, ODC-BY 1.0):
641 Tests, the latest starting on 17 December 2026 (Australia v New Zealand,
Adelaide). `tools/build_history.py` builds `data/historical/tests.csv` from the archive
header fields only (teams, dates, venue, city, outcome) and records the archive's
SHA-256 in `tests_meta.json`. The host country is looked up from a venue table; an
unknown venue stops the build. UAE venues and third-country WTC finals are neutral
(36 Tests). None of the 641 is a tie or a no-result; the loader would drop them.

**Model.** An ordered logit, the standard model for win/draw/loss outcomes:

```
d        = s[home] − s[away] + h            (h = 0 at a neutral venue)
P(away)  = σ(−κ − d)
P(home)  = σ(d − κ)
P(draw)  = 1 − P(home) − P(away)
```

`s` is team strength, `h` home advantage and `κ` the width of the draw band. The
draw probability is highest between evenly matched sides and shrinks as the gap
grows. Parameters are fitted by maximum likelihood with a small ridge penalty (which
also fixes the strength scale's origin). **Recent form** enters through time decay:
each Test is weighted `0.5^(age in years / half-life)`.

**Model selection by rolling backtest.** For each year 2022-2026, every candidate was
fitted on the Tests before 1 January of that year and scored on that year's Tests (180
out-of-sample Tests, mean log loss, lower is better):

| Candidate | Half-life 1 y | 2 y | 4 y | 8 y |
|---|---:|---:|---:|---:|
| Common home advantage (selected) | 0.9411 | 0.9279 | **0.9251** | 0.9281 |
| Team-specific home advantage | 0.9450 | 0.9345 | 0.9347 | 0.9396 |
| ... plus host-country draw rate | 0.9438 | 0.9343 | 0.9374 | 0.9445 |

Benchmark (overall home/away/draw frequencies): **0.9948**.

The simplest variant won: one home advantage for all teams and one draw band, with a
four-year half-life. Team-specific home advantage and host-country draw rates did not
improve out-of-sample accuracy, so they are not used. Every candidate beats the
frequency benchmark.

**Calibration** (the same 180 backtest predictions):

| | Mean predicted | Observed |
|---|---:|---:|
| Home win | 55.2% | 51.7% |
| Away win | 29.0% | 35.0% |
| Draw | 15.8% | 13.3% |

| Predicted P(home win) | Tests | Mean predicted | Observed |
|---|---:|---:|---:|
| 0-20% | 6 | 16.5% | 16.7% |
| 20-40% | 27 | 31.3% | 29.6% |
| 40-60% | 76 | 49.8% | 42.1% |
| 60-80% | 53 | 69.2% | 73.6% |
| 80-100% | 18 | 85.3% | 72.2% |

The model ranks matches well but, over 2022-26, slightly overstated home wins and
draws. Away wins have become more common than the decayed history implies. For
India this cuts both ways: it may slightly overstate India's home edge over
Australia, and also the draw rate.

**Fitted model (26 Dec 2026, effective sample 198 Tests):**

| Team | Strength `s` |
|---|---:|
| Australia | +0.674 |
| South Africa | +0.558 |
| India | +0.557 |
| New Zealand | +0.353 |
| England | +0.309 |
| Pakistan | -0.413 |
| Sri Lanka | -0.428 |
| West Indies | -0.632 |
| Bangladesh | -0.977 |

Home advantage `h` = 0.417 (logit scale); draw-band `κ` = 0.355.

**Probabilities for the 17 remaining Tests:**

| Match | Venue | Home win | Away win | Draw |
|---|---|---:|---:|---:|
| AUS-NZ-T3 | MCG, Melbourne | 59.5% | 25.1% | 15.4% |
| SA-ENG-T2 | SuperSport Park, Centurion | 57.7% | 26.5% | 15.8% |
| SA-ENG-T3 | Newlands, Cape Town | 57.7% | 26.5% | 15.8% |
| AUS-NZ-T4 | SCG, Sydney | 59.5% | 25.1% | 15.4% |
| IND-AUS-T1 | VCA Stadium, Nagpur | 48.6% | 34.2% | 17.2% |
| IND-AUS-T2 | MA Chidambaram Stadium, Chennai | 48.6% | 34.2% | 17.2% |
| NZ-SL-T1 | Bay Oval, Mount Maunganui | 69.9% | 17.5% | 12.6% |
| IND-AUS-T3 | Barsapara Cricket Stadium, Guwahati | 48.6% | 34.2% | 17.2% |
| NZ-SL-T2 | Seddon Park, Hamilton | 69.9% | 17.5% | 12.6% |
| BAN-ENG-T1 | Shere Bangla National Stadium, Mirpur | 22.7% | 62.5% | 14.7% |
| IND-AUS-T4 | JSCA International Stadium Complex, Ranchi | 48.6% | 34.2% | 17.2% |
| BAN-ENG-T2 | Sylhet International Cricket Stadium | 22.7% | 62.5% | 14.7% |
| IND-AUS-T5 | Narendra Modi Stadium, Ahmedabad | 48.6% | 34.2% | 17.2% |
| PAK-NZ-T1 | TBC | 33.1% | 49.8% | 17.1% |
| PAK-NZ-T2 | TBC | 33.1% | 49.8% | 17.1% |
| SL-SA-T1 | Galle International Stadium | 28.4% | 55.3% | 16.3% |
| SL-SA-T2 | Pallekele International Cricket Stadium, Kandy | 28.4% | 55.3% | 16.3% |

### 2. Monte Carlo simulation

* 100,000 simulated seasons, `random.Random(20261226)`. Each remaining Test is drawn
  independently from its three probabilities.
* Each season is settled with the **Phase 1 code itself**: `compute_records` (ICC
  points, existing penalty deductions, PCT), `rank_teams` (series wins, then away
  PCT, then ICC rankings) and `_top_two_from_table`. Seasons are cached by each
  series' (home wins, away wins, draws), which Phase 1 showed determines points,
  PCT, away PCT and series wins exactly; the cache changes speed, not results.
* Outcomes are counted as: outright top two; **unresolved tie** (level on PCT,
  series wins and away PCT across 2nd/3rd, which needs ICC rankings as at the end of
  the window that cannot be known now); and finishing position.
* The India and Boxing Day scenarios fix the relevant results and simulate the rest
  with the same seed.

### 3. Exact probability-weighted enumeration (cross-check)

The Phase 1 series-level enumerator visits all 979,776 aggregates that stand for the
3^17 = 129,140,163 match-level outcomes. Phase 2 weights each aggregate by its
probability (a product of per-series multinomial terms) instead of its match-level
count. This takes about 3 seconds per scenario and gives the exact probabilities
implied by the model, so it is used for the headline figures, with the Monte Carlo
as an independent check. The two share only the table logic: the simulation rebuilds
the whole table with `compute_records`/`rank_teams`, while the enumerator uses
Phase 1's integer fast path, which Phase 1 validated against that same table code.

## Validation

| Check | Result |
|---|---|
| Monte Carlo vs exact, all 9 teams (baseline) | max \|z\| = 1.11; all within 2 s.e. |
| Monte Carlo vs exact, India, all 11 scenarios | max \|z\| = 1.48 |
| Exact probability mass | 1.000000000 |
| Sum of qualification probabilities (two places) | exact 2.000000, Monte Carlo 2.000000 |
| Each season's finish positions sum to the season count | yes (tested) |
| Convergence, India | 1,000: 11.00%, 10,000: 9.76%, 50,000: 9.68%, 100,000: 9.79% |
| Uniform probabilities × 3^17 = Phase 1 combination counts | exact, every team (tested) |
| Certain results (P = 1) reproduce the deterministic Phase 1 table | yes (tested) |
| Law of total probability over each Boxing Day result | equal to 1e-9 (tested) |
| Same seed, same output; different seed, different output | yes (tested) |
| India 5-0 gives a final PCT of 62.96% | yes (tested) |
| Model fit deterministic; no data after the snapshot | yes (tested) |
| Selected model beats the frequency benchmark out of sample | yes (tested) |

A bug found and fixed during validation: the Monte Carlo season cache was first keyed
by *which* Tests had fixed results, not *what* those results were. So the 4-1, 3-2
and similar scenarios briefly reported the 5-0 Monte Carlo figure. The exact
cross-check exposed it (76.0% Monte Carlo against 39.8% exact for 4-1). The cache is
now keyed by the full results, and a regression test covers it.

Test suite: 101 passed (82 Phase 1 + 14 Phase 2 + 5 video data), CPython 3.14.4,
numpy 2.5.5, scipy 1.18.1.

### Pre-publication audit (28 Dec 2026)

An independent review, run in a separate context with its own code that does not
import `wtc`, re-derived the table from the YAML data and re-enumerated all 979,776
aggregates with numpy:

| Quantity | This report | Independent |
|---|---:|---:|
| India, baseline | 0.098879 | 0.098879 |
| India, 5-0 | 0.760425 | 0.760425 (also by the closed form above) |
| India, if New Zealand win at the MCG | 0.059602 | 0.059602 |
| India, if New Zealand and South Africa both win | 0.046691 | 0.046691 |

It found no leakage. Training uses only Tests that started before the cutoff, with
decay measured from it. Each backtest fold trains only on years before its test
year. The audit also confirmed the probability weighting, the Monte Carlo standard
errors, the conditional scenarios and the tie-break order. Of the 3,851 aggregates
with a PCT tie at the 2nd/3rd boundary, all are settled by series wins or away PCT;
the unresolved-tie probability is 0.

It found no publication blockers. Minor points, all now disclosed or fixed:

* *Fixed:* the thresholds for South Africa and New Zealand above were first given as
  22 and 45 points. Points come in steps of 4, so the real figures are 24 and 48.
* The backtest log loss of the selected model (0.925) is the best of 12 candidates,
  so it is slightly optimistic as an estimate of future accuracy.
* The Pakistan-home assumption for Pakistan v New Zealand and the no-new-penalties
  assumption were not stress-tested.

Concrete seasons behind "5-0 is not enough":
* **India win 5-0 and miss:** South Africa beat England twice and lose both Tests in
  Sri Lanka (108/168 = 64.29%). New Zealand lose both in Australia but win 2-0 in
  Sri Lanka and Pakistan (124/192 = 64.58%). India finish third on 62.96%.
* **India win 5-0 and qualify:** the same season, but New Zealand draw both Tests in
  Pakistan (108/192 = 56.25%). India finish second.

## Data freshness (checked 28 Dec 2026)

Neither Boxing Day Test has finished. On 28 Dec (day 3 of 5) the ICC match pages, the
Cricket Australia match centre and New Zealand Cricket's live scoring show both in
progress:

* Australia v New Zealand, MCG: Australia 228; New Zealand 174-5 at lunch on day 3.
* South Africa v England, Centurion: South Africa 247 and 83-2; England 267 (close of
  day 2).

No remaining fixture has a result. The Cricsheet archive downloaded again on 28 Dec is
byte-identical to the one the model was fitted on (SHA-256 `46e365db…100ee5`, in
`data/historical/tests_meta.json`), so there is no new historical data either. So **no updated forecast is needed yet**, and
`results/forecast_2026-12-26.json` remains the current, pre-Boxing Day forecast. The
Boxing Day tables above already give India's chances for each possible result. Once
a result is official, add it to `data/results.yaml` with its ICC source, move the
snapshot date and run `python -m wtc simulate`; that writes a new
`forecast_<date>.json` alongside the original. The URLs checked are in
`data/sources.yaml`. The official sources did not conflict.

## Penalty points

All recorded over-rate deductions are kept: England 14, Pakistan 24, Sri Lanka 15,
West Indies 2. The baseline assumes **no further deductions**. Future penalty
modelling was optional and is not implemented. A deduction is at most a few points
against totals of 100+, so it would move a team's final PCT by roughly 0.5-1.5 points
per incident. That would matter only in a close race for second place.

## Assumptions

* Standings and recorded penalties as of 26 Dec 2026, before the Boxing Day Tests.
* No further over-rate penalties.
* Results of different Tests are independent given the model probabilities. In
  reality momentum, injuries and dead rubbers create dependence within a series.
* Team strengths stay at their 26 Dec 2026 estimates for the rest of the cycle.
* Ties (about 1 in 1,000 Tests) and abandonments are not simulated.
* Pakistan v New Zealand is treated as a Pakistan home series in Pakistan (venue and
  dates not yet announced).
* No venue-specific effects: all Tests in a series share the same probabilities.

## Limitations

* **Team strength only.** The model knows results, not squads: injuries, selection,
  retirements and pitch preparation are invisible to it. Australia's results in India
  are a single home-advantage parameter shared with every other host.
* **Small samples.** About 200 effective Tests inform nine strengths; uncertainty in
  the parameters is not propagated into the probabilities (a Bayesian or bootstrap
  layer would widen them).
* **Mild calibration bias** towards home wins and draws over 2022-26 (above).
* **Cricsheet coverage.** The archive is used as-is; its WTC-era results were
  reconciled with the official record in the Phase 1 audit, but older years were not
  checked match by match.
* **Unresolved rules.** The two official documents disagree on the rankings date for
  tie-break 3 (1 vs 30 April 2027) and on the end of the window. Neither affects these
  numbers: no simulated season needed tie-break 3, and every remaining fixture ends
  by 15 March 2027 (Pakistan v New Zealand is TBC, "March 2027").

## Reproducibility

```
python -m wtc simulate --n 100000 --seed 20261226
```

Model fit, backtest and exact enumeration are deterministic; the Monte Carlo is fixed
by the seed. `results/forecast_2026-12-26.json` is the pre-Boxing Day forecast. Keep
it unchanged and compare later snapshots against it.
