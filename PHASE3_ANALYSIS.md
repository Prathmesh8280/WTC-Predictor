# Phase 3: what has to happen for India to reach the WTC 2025-27 final

**Data snapshot:** 26 Dec 2026, before the Boxing Day Tests.
**Status checked:** 28 Dec 2026. Both Boxing Day Tests were still in progress, so neither is counted as completed.
**Reproduce:** `python -m wtc phase3`, which writes [`results/phase3-analysis.json`](results/phase3-analysis.json).

Companion documents:
- [FAN_ROOTING_GUIDE.md](FAN_ROOTING_GUIDE.md): the same findings in plain language.
- [MODEL_BENCHMARK.md](MODEL_BENCHMARK.md): how good the match model is, and how much the answers depend on it.
- [SIMULATION_REPORT.md](SIMULATION_REPORT.md): the Phase 2 forecast this builds on.

This document uses three kinds of number, and keeps them separate:

| Term | Meaning | Depends on the model? |
|---|---|---|
| **Mathematically possible / guaranteed** | True in at least one / every combination of results under ICC rules | No |
| **Conditional probability** | P(India qualify \| some results), for example "76% if India win 5-0" | Yes |
| **Pathway probability** | P(those results happen at all), for example "2.7% that India win 5-0" | Yes |

The joint probability of a pathway (it happens *and* India qualify) is the product of the last two.

## 1. Data status: the original forecast is still current

| | 26 Dec (original, preserved) | 28 Dec (updated) |
|---|---:|---:|
| South Africa | 93.60% | 93.60% |
| New Zealand | 55.30% | 55.30% |
| Australia | 41.11% | 41.11% |
| **India** | **9.89%** | **9.89%** |
| England | 0.09% | 0.09% |
| Bangladesh, Pakistan, Sri Lanka, West Indies | eliminated | eliminated |

No WTC Test has finished since the original forecast. Status at the check:

| Test | Latest official report |
|---|---|
| Australia v New Zealand, MCG | Stumps on day 3: NZ 346-7, lead by 118 (ICC, 28 Dec) |
| South Africa v England, Centurion | Stumps on day 2: SA 247 & 83-2, England 267 (ICC, 27 Dec); no later official report was found |

Cricsheet has no Test after 21 Dec. The ICC standings table could not be read automatically (it is rendered by JavaScript), and NZC's scoring site refused automated requests (HTTP 429). The URLs are in [`data/sources.yaml`](data/sources.yaml), under the ids `icc_aus_nz_t3_day3`, `icc_sa_eng_t2_day2` and `cricsheet_recent_matches`.

The "updated" forecast is therefore identical to the original. It is stored separately in the JSON (`forecasts.updated`, change 0.00 pp for every team), and the original file [`results/forecast_2026-12-26.json`](results/forecast_2026-12-26.json) is untouched. Section 3 gives India's chance for each possible Boxing Day result, so the update can be read off as soon as the results are official.

> At stumps on day 3, New Zealand lead at the MCG. A New Zealand win there is the worst Boxing Day result for India: it takes India to 5.96%. The model does **not** use the match situation; it still prices that Test as it did before the first ball.

## 2. Method

All five teams that can still qualify are tracked in every combination of results. Australia, India, New Zealand, South Africa and England can qualify; Bangladesh, Pakistan, Sri Lanka and the West Indies cannot reach the top two in any combination, so they are reported as eliminated. No team is dropped from any calculation.

1. **The season table.** The validated Phase 1 enumerator walks all 979,776 series-level combinations of the 17 remaining Tests. These stand for all 3^17 = 129 million match-level combinations. Each combination is settled once with the ICC points, PCT and tie-break code. For every combination the table records who finishes in the top two, who is in an unresolved tie, and every team's points.
2. **Probabilities are reweightings of that table.** A combination's probability is a product of per-series multinomial terms built from the match model's home-win, away-win and draw probabilities. Each type of question is a different set of weights:
   - fixing a Test to a result;
   - fixing a whole India series outcome;
   - changing the model in a sensitivity run.

   No result here comes from sampling.
3. **Checks.**
   - Reweighting reproduces every Phase 2 exact probability to 12 decimal places, and matches a fresh run of the enumerator with Tests fixed.
   - The law of total probability holds for every Test.
   - Monte Carlo agrees, with 100,000 seasons per check:

     | Check | Exact | Monte Carlo | z |
     |---|---:|---:|---:|
     | Baseline | 9.888% | 9.789% | −1.05 |
     | Pakistan win the 1st Test v NZ | 14.039% | 13.848% | −1.75 |
     | NZ win the 1st Test in Pakistan | 6.530% | 6.534% | 0.05 |
     | India 4W 1L | 39.753% | 39.784% | 0.20 |

   - Every scenario quoted in this document was replayed from scratch through the Phase 1 engine. In each one, the engine gives the stated top two.
4. **Tests in the same series are interchangeable.** The model gives every Test in a series the same probabilities, so all five India v Australia Tests have identical impact, as do both Tests of each other series. That is a property of the model, not an analysis shortcut. A test checks it.

## 3. Which remaining Tests matter

The columns are:
- **India if…**: India's qualification probability given each result.
- **Swing**: the gap between the best and worst result (the theoretical impact).
- **Expected move**: the probability-weighted absolute change. This measures how much the Test is *likely* to change India's chances.
- **P(≥2 pp)**: the chance the result moves India by at least 2 points.

Baseline: 9.89%.

| Rank | Test (start) | Home / Away / Draw | India if home win | India if away win | India if draw | Best for India | Swing | Expected move | P(≥2 pp) |
|---:|---|---|---:|---:|---:|---|---:|---:|---:|
| 1-5 | India v Australia, each of 5 (21 Jan - 27 Feb) | 48.6 / 34.2 / 17.2% | **16.50%** | 2.50% | 5.87% | India | 14.0 | **6.43** | 100% |
| 6-7 | Pakistan v New Zealand, each of 2 (March, **TBC**) | 33.1 / 49.8 / 17.1% | **14.04%** | 6.53% | 11.64% | Pakistan | 7.5 | **3.35** | 83% |
| 8-9 | New Zealand v Sri Lanka, each of 2 (4 & 12 Feb) | 69.9 / 17.5 / 12.6% | 7.84% | **15.67%** | 13.20% | Sri Lanka | 7.8 | **2.86** | 100% |
| 10-11 | Australia v New Zealand (MCG 26 Dec, SCG 4 Jan) | 59.5 / 25.1 / 15.4% | **11.56%** | 5.96% | 9.83% | Australia | 5.6 | **1.99** | 25% |
| 12-13 | South Africa v England (Centurion 26 Dec, Cape Town 3 Jan) | 57.7 / 26.5 / 15.8% | 9.02% | **11.67%** | 10.08% | England | 2.7 | 1.01 | 0% |
| 14-15 | Sri Lanka v South Africa (Galle 3 Mar, Pallekele 11 Mar) | 28.4 / 55.3 / 16.3% | **11.54%** | 9.00% | 10.01% | Sri Lanka | 2.5 | 0.98 | 0% |
| 16-17 | Bangladesh v England (14 & 22 Feb) | 22.7 / 62.6 / 14.7% | 9.89% | 9.88% | 9.89% | (none) | 0.0 | 0.00 | 0% |

**Large swing versus likely change.** New Zealand v Sri Lanka has the largest swing outside India's own series, at 7.8 pp. But New Zealand are 70% favourites, so the most likely result moves India by only −2.0 pp. At the MCG and SCG, India gain little from the likely result (an Australia win, +1.7 pp), and the big move (−3.9 pp) comes only with the less likely New Zealand win. South Africa v England and Sri Lanka v South Africa matter at the margin: no result of either moves India by 2 pp. Bangladesh v England does not matter to India at all.

**Whole series.** Summed over each series:

| Series (Tests left) | Expected move | Swing | Best for India | Worst for India |
|---|---:|---:|---|---|
| India v Australia (5) | 14.78 | 76.0 | 5-0 → 76.04% | 0-0, 5 draws → 0% |
| New Zealand v Sri Lanka (2) | 3.94 | 15.9 | Sri Lanka 2-0 → 21.78% | NZ 2-0 → 5.85% |
| Pakistan v New Zealand (2) | 3.72 | 15.2 | Pakistan 2-0 → 18.98% | NZ 2-0 → 3.82% |
| Australia v New Zealand (last 2 of 4) | 3.08 | 10.4 | Australia win both → 13.39% (series AUS 2-1, 1 drawn) | NZ win both → 3.03% (series NZ 3-0, 1 drawn) |
| Sri Lanka v South Africa (2) | 1.28 | 6.6 | Sri Lanka 2-0 → 15.32% | SA 2-0 → 8.76% |
| South Africa v England (last 2 of 3) | 1.26 | 7.1 | England win both → 15.82% (series ENG 3-0) | SA win both → 8.76% (series SA 2-1) |
| Bangladesh v England (2) | 0.01 | 0.0 | (none) | (none) |

Results are for the Tests still to play. Two series were already under way on 26 Dec: New Zealand led Australia 1-0 with one draw (Perth drawn, NZ won in Adelaide), and England led South Africa 1-0 (England won in Johannesburg). Those results are fixed in every calculation; the full-series score is in brackets.

Three of the four most important series outside India's own involve New Zealand, who still have six Tests to play.

## 4. India's pathways

India's chance by their result against Australia:

| India v Australia | India final PCT | P(pathway) | P(qualify \| pathway) | Joint | Possible? | Guaranteed? |
|---|---:|---:|---:|---:|:-:|:-:|
| 5W | 62.96% | 2.72% | **76.04%** | 2.07% | yes | **no** |
| 4W 1D | 59.26% | 4.81% | 52.75% | 2.54% | yes | no |
| 4W 1L | 57.41% | 9.56% | 39.75% | 3.80% | yes | no |
| 3W 2D | 55.56% | 3.40% | 29.73% | 1.01% | yes | no |
| 3W 1D 1L | 53.70% | 13.52% | 3.34% | 0.45% | yes | no |
| 3W 2L | 51.85% | 13.43% | 0.05% | 0.01% | yes | no |
| 2W 3D | 51.85% | 1.20% | 0.97% | 0.01% | yes | no |
| Any other result (14 outcomes, ≤ 50.00%) | | 50.4% | 0 | 0 | **no** | no |

The probabilities in this table sum exactly to the 9.89% baseline.

- **India cannot guarantee qualification through their own results.** Even 5-0 leaves them depending on others.
- **Minimum for mathematical eligibility: two wins**, and only as 2W 3D. Every outcome with fewer than three wins, apart from 2W 3D, is mathematically eliminated. So is every outcome that ends on 50.00% or lower.
- **India's chance rests mostly on winning at least four Tests.** Four or five wins (probability 17.1%) supply 85% of India's 9.89%. Within that, 4W 1L is the most likely qualifying route (3.80% joint), ahead of 4W 1D (2.54%) and 5-0 (2.07%).
- **India's most likely ways to miss out:**

  | India v Australia | Probability, and India miss out |
  |---|---:|
  | 2W 1D 2L | 14.3% |
  | 3W 2L | 13.4% |
  | 3W 1D 1L | 13.1% |
  | 2W 3L | 9.4% |
  | 2W 2D 1L | 7.2% |

- **The price of a draw or a defeat.** For any one India Test, a win takes India to 16.50%, a draw to 5.87% and a defeat to 2.50%. From a 5-0 sweep, one draw costs 23.3 pp (to 52.75%) and one defeat 36.3 pp (to 39.75%). A draw is closer to a defeat than to a win, because India need wins, not just points.
- **Same PCT, twentyfold difference.** 3W 2L and 2W 3D both leave India on 51.85%. The chance after 3W 2L is 0.05%; after 2W 3D it is 0.97%. The two defeats hand Australia 24 points, which takes Australia above India in 94% of cases (54% after 2W 3D). India's results decide Australia's total as well as their own.

### What the rest of the field must do

India reach the final if **at most one team finishes above them on PCT**. This was verified on all 979,776 combinations with no exception. In 1.1% of the probability, a team finishes level with India; the ICC tie-breaks settle all of those cases, so no unresolved tie remains.

The table below shows, for each pathway, how many more points each rival can collect (outside the India series) and still finish below India. Points come in steps of 4: a draw is 4 and a win 12.

| India v Australia | South Africa (4 Tests left, max 48) | New Zealand (6 Tests left, max 72) | Australia (2 v NZ, max 24) | England (4 left, max 48) |
|---|---|---|---|---|
| 5W | ≤ 20 (passes India in 78.8%) | ≤ 44 (30.4%) | cannot pass | cannot pass |
| 4W 1D | ≤ 12 (91.8%) | ≤ 36 (51.5%) | cannot pass | cannot pass |
| 4W 1L | ≤ 12 (91.8%) | ≤ 32 (65.6%) | cannot pass | cannot pass |
| 3W 2D | ≤ 8 (96.9%) | ≤ 28 (72.5%) | cannot pass | cannot pass |
| 3W 1D 1L | ≤ 4 (98.1%) | ≤ 24 (83.6%) | ≤ 12 (53.7%) | cannot pass |
| 3W 2L | 0 (99.4%) | ≤ 20 (91.0%) | 0 (93.7%) | ≤ 40 (2.7%) |

How to read the 5-0 row:
- India miss the final **only if South Africa gain 24+ points *and* New Zealand gain 48+**.
- For South Africa that is two wins from four Tests; for New Zealand it is four wins from six, or three wins and three draws.
- South Africa and New Zealand play no more Tests against each other, so the two events are independent: P(miss) = 0.788 × 0.304 = 24.0%.
- The same structure holds down to 3W 2D: India need *either* South Africa *or* New Zealand to fall short.

**India's race is with New Zealand, not South Africa.** South Africa finish above India in at least 78.8% of cases on every pathway, so they are close to a lock for one place. The realistic target is to finish above New Zealand. Below four wins, Australia becomes a third team that must also be kept below India.

**Representative scenarios.** For each pathway, the JSON (`pathways.outcomes[].representative`) holds the single most likely full set of series results in which India qualify, and the one in which they miss. Each scenario has a tiny probability of its own (about 1 in 10,000), so read them as illustrations of what is typical, not predictions. Two examples:
- **5-0 and qualify.** Australia win both remaining Tests against New Zealand (series 2-1 to Australia, one drawn), South Africa win both remaining Tests against England (series 2-1 to South Africa), NZ beat Sri Lanka 2-0, NZ split 1-1 in Pakistan, and SA split 1-1 in Sri Lanka. Final: SA 71.43%, India 62.96%, NZ 58.33%.
- **5-0 and miss.** As above, except Australia and New Zealand win one of the remaining Tests each (series 2-1 to New Zealand, one drawn). NZ finish on 64.58% and pass India.

That single Test at the SCG is the difference.

## 5. Dependence on other teams

All matrices are in `dependency` in the JSON. Each cell is conditioned on actual combinations of results, so no cell can mix results that could not happen together. For example, Australia's and New Zealand's points from their two remaining Tests are always counted together.

**By rival points (`dependency.byRival`).** India's chance after 4W 1L, by how many points New Zealand gain from their six remaining Tests:

| NZ gain | 0-32 | 36-72 |
|---|---:|---:|
| India | 100% | 8.2% |
| Probability of that NZ gain | 34.4% | 65.6% |

The 8.2% is the chance that South Africa *also* stay at or below 12. The same pattern holds on every pathway down to 3W 2D: India's fate is decided by two thresholds, one for South Africa and one for New Zealand.

**The two-rival grid (`dependency.saByNz`).** The grid for 5-0 is a clean corner: India miss only when SA gain ≥ 24 *and* NZ gain ≥ 48. This grid is the most direct picture for the video of "what India need from others".

**Australia v New Zealand: draw or decisive?** This depends on India's own results. India's chance by the result of the two remaining Tests (MCG and SCG; New Zealand already lead 1-0 with one draw):

| India v Australia | AUS win both | one each | both drawn | NZ win both | Best for India |
|---|---:|---:|---:|---:|---|
| 5W | 90.4% | 63.0% | 80.4% | 34.3% | Australia win both |
| 4W 1L | 56.8% | 23.4% | 37.2% | 9.9% | Australia win both |
| 3W 2D | 49.7% | 15.3% | 19.2% | 4.2% | Australia win both |
| **3W 1D 1L** | 0.6% | 7.7% | **14.3%** | 2.2% | **two draws** |

Australia only becomes a threat when India drop a Test to them. At 3W 1D 1L, two Australia wins over New Zealand would push Australia above India, so the best result is two draws: they keep both Australia and New Zealand down.

**England** can only finish above India after 3W 2L or 2W 3D. Everywhere else, India want England to take points: from South Africa in the two remaining Tests between them, and in Bangladesh, where England's points do not matter to India. England are **mathematically eliminated if South Africa win at Centurion**. India still want England to win that Test.

## 6. The rooting guide

The full plain-language guide is [FAN_ROOTING_GUIDE.md](FAN_ROOTING_GUIDE.md); the JSON is in `rootingGuide`.

| Series | Support | Changes with India's results? |
|---|---|---|
| India v Australia | India | no |
| Pakistan v New Zealand | Pakistan | no |
| New Zealand v Sri Lanka | Sri Lanka (a draw is almost as good) | no |
| Australia v New Zealand | Australia | **yes**: if India go 3W 1D 1L, a New Zealand win in a single Test, or two draws over the series, is better for India |
| South Africa v England | England | no |
| Sri Lanka v South Africa | Sri Lanka | no |

For each of these series, the preferred result is the same under all 14 alternative model settings and all 100 bootstrap refits of the model (section 7). Only Bangladesh v England changes "preferred" result, in 5 settings and 20 refits. Its results move India by at most 0.01 pp, so India are indifferent to it.

## 7. How far to trust the numbers

Details are in [MODEL_BENCHMARK.md](MODEL_BENCHMARK.md).

**The model.** Over 180 Tests (2022-26, chronological), it beats historical base rates clearly: log loss 0.925 against 0.995, with a 95% CI for the difference of −0.131 to −0.009. It is not distinguishable from a team-strength-only model or an Elo model. With model selection done honestly (nested), it scores 0.941, the same as Elo. It over-predicts home wins (55% predicted, 52% observed).

**Sensitivity of India's 9.89%:**

| Assumption | India | India if 5-0 |
|---|---:|---:|
| Production model | 9.89% | 76.0% |
| Half the home advantage | 6.33% | 73.1% |
| No home advantage | 3.87% | 70.2% |
| Team-strength-only model (refit) | 3.03% | 68.5% |
| Elo model | 10.39% | 77.6% |
| Recent form weighted more (half-life 1 y / 2 y) | 4.21% / 5.85% | 58.6% / 65.8% |
| Recent form weighted less (half-life 8 y) | 13.65% | 83.2% |
| Bootstrap refits, 5th-95th percentile | 4.95-17.57% | 66.0-87.2% |

**Two kinds of uncertainty.** The Monte Carlo standard error is 0.09 pp, and the exact enumeration has none. Uncertainty about the model itself is about 4.2 pp (bootstrap standard deviation), roughly 45 times larger. Report India's chance as "about 10%, plausibly anywhere from 3% to 18%", not as 9.89%. The low end comes from the team-strength-only model, which has no home advantage at all. The structural findings do not depend on the model:
- the thresholds;
- what is possible and what is guaranteed;
- the rule that India need at most one team above them;
- which team to support in each match.

## 8. Limitations and assumptions

- **Pakistan v New Zealand has no official dates or venue.** It is modelled as a Pakistan home series. At a neutral venue, India's chance would be 8.46% instead of 9.89%. This is the most consequential non-India series, so its venue matters.
- **No further over-rate penalties.** Any penalty on a rival would help India.
- **Tied and abandoned Tests are not modelled.** No Test between these teams has been tied since 2010.
- **Team strengths are frozen at 26 Dec**, and in-progress match situations are ignored.
- **Tests are independent given their probabilities.**
- **ICC Test rankings for the third tie-break are not known in advance.** Outcomes that would need them are reported as unresolved. Their probability is 0 here: every level finish is settled by series wins or away PCT.
- **Representative scenarios illustrate; they do not predict.** In timelines, the order of results *within* a series is illustrative.
- **Open data questions** (not affecting these numbers): the ICC rankings date conflict (1 vs 30 April 2027) and the ICC match id for the MCG Test (270222 vs 270223).

## 9. JSON for visualisation (`results/phase3-analysis.json`)

| Key | Contents | Video use |
|---|---|---|
| `meta` | Timestamps, model parameters, enumeration size | Footnote |
| `forecasts.original` / `forecasts.updated` | Preserved 26 Dec forecast; 28 Dec update with in-progress status and per-team change | "What changed" |
| `standings`, `remainingFixtures` | Current table; 17 Tests with dates, a date-confirmed flag and model probabilities | Standings, fixture timeline |
| `eligibility` | All nine teams: possible / guaranteed / probability | Who's still alive |
| `matchImpact` | Per Test: outcome probabilities; India and every contender's chance for each result; swing; expected move; ranks | Bar chart of important Tests; "if X wins" cards |
| `seriesImpact` | Per series: every result of the Tests still to play (win/draw counts exclude completed Tests, as in `representative`), with India's chance; best result by India pathway | Rooting by scenario |
| `pathways` | 21 India outcomes: PCT, possible/guaranteed, pathway / conditional / joint probability, rival thresholds, representative scenarios with final tables | Pathway ladder, best and worst cases |
| `dependency` | Matrices of India pathway × rival points, and SA × NZ grids for 4 pathways | Heatmaps |
| `rootingGuide` | 5 key non-India Tests, preferred result, dependence on India's results | Rooting cards |
| `timelines` | India's chance after each Test along three full seasons (most likely qualifying, most likely overall, 5-0 but miss) | Animated line chart |
| `monteCarloCrossChecks`, `benchmark`, `sensitivity`, `uncertainty` | Validation and robustness | Methodology slide |
| `assumptions` | As listed above | Disclaimer |
