# Model benchmark and sensitivity analysis

**Question:** is the Phase 2 match model good enough to support the qualification probabilities and the rooting guide, and how much do those answers depend on it?

**Reproduce:** `python -m wtc phase3`. The numbers are in `benchmark` and `sensitivity` in [`results/phase3-analysis.json`](results/phase3-analysis.json); the code is in [`src/wtc/benchmark.py`](src/wtc/benchmark.py).

## Summary

1. **The model clearly beats the historical base rates.** The base rates are home 51.7%, away 35.0% and draw 13.3%. This is the one comparison whose 95% confidence interval excludes zero.
2. **It cannot be shown to beat simpler strength models.**
   - A team-strength-only model and an Elo model perform about as well over 180 Tests.
   - With model selection done honestly (nested), the production model ties with Elo.
   - The production model's published backtest score (0.925) is slightly flattering, because it was the best of 12 candidates scored on the same Tests.
3. **It over-predicts home wins and under-predicts away wins.** India's own home Tests are exactly where this matters.
4. **India's overall chance is model-sensitive.**
   - The best estimate is 9.9%. Reasonable alternatives give 3%-15%, and bootstrap refits give a 90% interval of 5%-18%.
   - Uncertainty about the model is about 45 times the Monte Carlo sampling error.
5. **The rooting advice is not model-sensitive.** In all 14 alternative settings and 100 bootstrap refits, the preferred result of every series that matters stays the same.

The model was not changed after this benchmark. Nothing was tuned to produce a more interesting answer.

## 1. Set-up: identical, chronological splits

For each test year Y from 2022 to 2026:
- Every model is fitted only on Tests that started before 1 January Y.
- It then predicts every Test played in year Y.

That is 180 Tests in all, with no information from year Y leaking backwards. Elo also updates on results earlier in year Y, which a forecaster would know at the time. This gives Elo a small advantage over the models that are refitted only once a year.

| Model | Description |
|---|---|
| Base rates | Training frequencies of home win, away win and draw. No team information. |
| Strength only | Ordered logit with team strengths and a draw band, but **no home advantage**; same time decay as production |
| Elo | K = 20, home advantage 100 Elo points, both **fixed in advance (not tuned)**. The rating difference is mapped to win/draw/loss by a two-parameter ordered logit fitted on earlier Tests |
| Nested | The production model family, but for year Y the variant and half-life are chosen using only years before Y. This is the honest estimate of the selection procedure |
| Production | Ordered logit with a common home advantage and a 4-year half-life. This was the best of 12 candidates in the Phase 2 backtest |

## 2. Results over 180 Tests, 2022-26

| Model | Log loss ↓ | Brier ↓ | Accuracy ↑ |
|---|---:|---:|---:|
| Base rates | 0.995 | 0.601 | 51.7% |
| Strength only | 0.931 | 0.553 | 55.6% |
| Elo | 0.941 | 0.553 | 55.6% |
| Nested selection | 0.941 | 0.554 | 56.1% |
| **Production** | **0.925** | **0.544** | **56.7%** |

The Brier score here is the multiclass version: squared errors summed over the three outcomes. Accuracy is the share of Tests where the most likely outcome happened.

**Paired bootstrap** (2,000 resamples of the 180 Tests) of the per-Test log-loss difference, production minus baseline. Negative means production is better.

| Compared with | Mean difference | 95% CI | Share of resamples where production is better |
|---|---:|---|---:|
| Base rates | −0.070 | −0.131 to −0.009 | 98.7% |
| Strength only | −0.006 | −0.051 to +0.041 | 57.5% |
| Elo | −0.015 | −0.035 to +0.002 | 96.0% |
| Nested selection | −0.016 | −0.026 to −0.007 | 99.95% |

The last row measures **selection optimism**. Choosing the best of 12 candidates on the same Tests flatters the production score by about 0.016. Against Elo, production is better in 96% of resamples, but the interval still includes zero.

**Year by year** (log loss):

| Year | Tests | Base rates | Strength only | Elo | Production |
|---|---:|---:|---:|---:|---:|
| 2022 | 43 | 0.982 | 0.939 | 0.891 | 0.883 |
| 2023 | 27 | 1.014 | 0.986 | 0.953 | 0.944 |
| 2024 | 49 | 0.954 | 0.861 | 0.946 | 0.909 |
| 2025 | 30 | 1.002 | 0.807 | 0.851 | 0.833 |
| 2026 | 31 | **1.054** | 1.100 | 1.076 | 1.082 |

In 2026, the year closest to the forecast, **every team-strength model did worse than the base rates**. Thirty-one Tests is a small sample, but it is a warning that this season has been less predictable than the model expects.

## 3. Calibration (production model, 180 Tests)

| Outcome | Mean predicted | Observed | Expected calibration error |
|---|---:|---:|---:|
| Home win | 55.2% | 51.7% | 0.061 |
| Away win | 29.0% | 35.0% | 0.076 |
| Draw | 15.8% | 13.3% | 0.024 |

Home-win predictions by bin:

| Predicted home-win range | Tests | Mean predicted | Observed |
|---|---:|---:|---:|
| 0-20% | 6 | 16.5% | 16.7% |
| 20-40% | 27 | 31.3% | 29.6% |
| 40-60% | 76 | 49.8% | 42.1% |
| 60-80% | 53 | 69.2% | 73.6% |
| 80-100% | 18 | 85.3% | 72.2% |

The model gives India a 48.6% chance of winning each home Test against Australia. That falls in the 40-60% bin, where home teams won 42% of the time against 50% predicted. If that pattern holds, **India's chances are somewhat overstated**. The "half home advantage" row in section 4 is a reasonable way to read that risk: India's chance would be 6.3% instead of 9.9%.

## 4. Sensitivity of the qualification answers

Each row changes one assumption. Every probability is recomputed exactly over all 979,776 season outcomes.

| Case | India per home Test v Australia (W / L / D) | India | India if 5-0 | SA | NZ | AUS |
|---|---|---:|---:|---:|---:|---:|
| **Production** | 48.6 / 34.2 / 17.2% | **9.89%** | **76.0%** | 93.6% | 55.3% | 41.1% |
| Home advantage ×0 | 38.4 / 44.1 / 17.5% | 3.87% | 70.2% | 92.2% | 58.8% | 45.0% |
| Home advantage ×0.5 | 43.5 / 39.0 / 17.5% | 6.33% | 73.1% | 93.0% | 57.3% | 43.3% |
| Home advantage ×1.5 | 53.9 / 29.6 / 16.5% | 14.74% | 79.1% | 94.1% | 52.6% | 38.5% |
| Strength gaps ×0.5 | 50.1 / 32.9 / 17.0% | 14.29% | 84.8% | 91.4% | 50.1% | 44.1% |
| Strength gaps ×1.5 | 47.2 / 35.5 / 17.3% | 6.54% | 65.7% | 95.4% | 59.9% | 38.1% |
| India strength −0.25 | 42.4 / 40.0 / 17.6% | 6.21% | 76.0% | 92.9% | 52.3% | 48.5% |
| India strength +0.25 | 54.9 / 28.8 / 16.3% | 14.73% | 76.0% | 94.0% | 57.4% | 33.8% |
| Draw band ×0.75 | 50.9 / 36.2 / 13.0% | 10.41% | 72.7% | 93.0% | 55.4% | 41.1% |
| Draw band ×1.25 | 46.4 / 32.2 / 21.4% | 9.34% | 79.0% | 94.1% | 55.4% | 41.1% |
| Half-life 1 year (refit) | 43.4 / 37.7 / 18.9% | 4.21% | 58.6% | 94.4% | 71.7% | 29.6% |
| Half-life 2 years (refit) | 45.2 / 38.1 / 16.8% | 5.85% | 65.8% | 93.8% | 63.0% | 37.3% |
| Half-life 8 years (refit) | 50.5 / 31.1 / 18.4% | 13.65% | 83.2% | 94.1% | 48.5% | 43.6% |
| Strength-only model (refit) | 36.5 / 46.8 / 16.8% | 3.03% | 68.5% | 91.6% | 58.4% | 46.9% |
| Elo model | 48.9 / 31.1 / 20.0% | 10.39% | 77.6% | 93.9% | 56.2% | 39.4% |

**Parameter uncertainty.** I refitted the production model on 100 bootstrap resamples of its training Tests:

| | Mean | Standard deviation | 5th-95th percentile |
|---|---:|---:|---:|
| India | 10.6% | 4.2 pp | 4.95%-17.57% |
| India if 5-0 | 77.1% | 7.5 pp | 66.0%-87.2% |

What moves the answer most:
1. **Home advantage.** The strength-only model backtests about as well as production yet gives India only 3.0%. The data cannot tell how large India's home edge is, and that is the main uncertainty in India's chance.
2. **Weighting of recent form.** Weighting recent results more heavily (half-life 1-2 years) favours New Zealand's recent form and halves India's chance, to 4%-6%. Weighting them less raises it to 14%.
3. **The draw rate matters least** (9.3%-10.4%).

What does not move: **the rooting advice.** For every series except Bangladesh v England, the preferred result is the same in all 14 alternatives and all 100 refits:
- Australia v New Zealand: Australia.
- South Africa v England: England.
- New Zealand v Sri Lanka: Sri Lanka.
- Pakistan v New Zealand: Pakistan.
- Sri Lanka v South Africa: Sri Lanka.

Bangladesh v England changes preferred result in 5 alternatives and 20 refits. Its results move India by at most 0.01 pp, so India are indifferent to it.

## 5. Two kinds of uncertainty

| Source | Size for India's 9.89% |
|---|---:|
| Monte Carlo sampling (100,000 seasons) | 0.09 pp standard error |
| Exact enumeration (used for every published number) | 0 |
| Model parameters (bootstrap) | 4.2 pp standard deviation |
| Model choice (sensitivity range) | 3.0%-14.7% |

Running more simulations would not make the 9.89% more reliable. The limit is the match model, not the arithmetic. The structural results do not depend on the model at all:
- what is possible and what is guaranteed;
- the points thresholds;
- the rule that India need at most one team above them.

## 6. Verdict

The model is fit for purpose as an explainable, reasonably calibrated estimate, and it beats the base rates. It should not be presented as more accurate than simple Elo or strength ratings: the data cannot separate them. Publish India's chance as "about 10%", with the range, and lead with the structural findings, which do not depend on the model.
