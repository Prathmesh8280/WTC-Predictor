# Storyboard: "India's road to the WTC final" (journey-led cut)

**Composition:** `RoadToFinalJourney`, 1080×1350 (4:5), 30 fps, 2,640 frames (88.0 s).
**Render:** `npm run render` → `out/india-road-to-wtc-final-journey.mp4`
**Data:** `data/roadmap.json` (`journey`, `indiaResults`, `fixtures`, `method`). It is written by `python -m wtc story`; never edit it by hand.

The previous slide-based cut (`RoadToFinal`, 90 s) is unchanged: see [STORYBOARD_SLIDES.md](STORYBOARD_SLIDES.md) and `npm run render:slides`.
The first render of this journey cut, before the Phase 5 opening and closing refinements, is kept for comparison as `out/india-road-to-wtc-final-journey-v1.mp4`. The Phase 5 render with the illustrated stadium close is kept as `out/india-road-to-wtc-final-journey-v2.mp4`.

## Idea
One continuous sporting story. The viewer follows one illustrative qualifying season, series by series, in fixture order. Two anchors never leave the screen during the journey:
- **India's chance of reaching the final** (a probability, top panel, with a sparkline of the road so far).
- **The WTC table** (points percentage, bottom), whose rows re-sort and show each result's PCT change.

The supporting analysis appears at the moment it matters, instead of on separate slides.

## Beats

| Time (s) | Beat | On screen | Numbers (from `roadmap.json`) |
|---|---|---|---|
| 0-4 | **Hook** | A clean screen with one number. "India's chance of reaching the WTC final", a large **9.9%** centre stage, "Model estimate · 26 Dec 2026", then "But what exactly needs to happen?" Nothing else is on screen (no table, header or footer). | **9.9%** |
| 4-6.5 | Into the journey | The words fade; the 9.9% flies up into the India panel, whose frame, title and sparkline fade in around it. Then the real WTC table on 26 Dec slides in row by row, and the header ("One road to the final" + dashed "One possible season · not a prediction" chip) and footer arrive as Series 1 begins. | Table 70.00 / 63.33 / 62.22 / 48.72 |
| 6.5-12.5 | Australia v New Zealand | Card: **Played**: New Zealand lead 1-0 (1 drawn). **What if**: Australia win both remaining Tests (full series 2-1). New Zealand get the "India's main rival" tag. | 9.9 → 13.4%; other way round 3.0% |
| 12.5-18 | South Africa v England | Played: England lead 1-0. What if: South Africa win both remaining Tests. South Africa get the "Front-runners" tag. A result that **hurts** India. | 13.4 → 12.7%; best case instead 17.1% |
| 18-32 | India v Australia | **What India control**: the ladder from 26 Dec (win 5-0 76%; win 4, draw 1 53%; win 4-1 40%; win 3, draw 2 30%; win 3, draw 1, lose 1 3%). "Even 5-0 isn't a guarantee." Australia get the "India's opponent" tag: they can't finish above India if India win four or more. The ladder then folds to the scenario's result: **India win 4-1**. India jump from 4th to 2nd. "53.0% here v 40% on 26 Dec: the earlier results in this season help India." | 12.7 → 53.0% |
| 32-37.5 | New Zealand v Sri Lanka | Series drawn 1-1. Sri Lanka take a Test off New Zealand. | 53.0 → 75.2%; other way round (NZ 2-0) 25.2% |
| 37.5-40.5 | Bangladesh v England | "Meanwhile". England win 2-0: no change for India. | 75.2% |
| 40.5-45 | Sri Lanka v South Africa | Series drawn 1-1. South Africa drop a Test but are already sure of a top-two place: no change. | 75.2% |
| 45-51.5 | Pakistan v New Zealand | **The stakes**: "New Zealand win 2-0? India are out (0%)". What if: series drawn 1-1. The indicator turns to QUALIFIED. | 75.2% → qualified |
| 51.5-57.5 | Finale | India v South Africa in the final. "Australia finish just 1.35 percentage points behind India." Disclaimer box: one illustrative season, about a 1 in 9,000 chance. Then "So which matches should you watch? →" | Final table 71.43 / 57.41 / 56.06 / 52.08 |
| 57.5-73.5 | **Watch list** (2 pages × 8 s) | Six fixtures, most important first: teams, dates, **score so far** where under way, CHEER FOR, India's chance if one Test goes each way. Australia v New Zealand carries the condition: "Only while India are winning…". Bangladesh v England is noted as irrelevant. | Per-Test chances from Phase 3 |
| 73.5-82 | How I built it | Five steps: historical data → match model → every remaining fixture (129 million combinations, exact) → conditional analysis → honest limits. Panel: simulation noise ±0.1 v model uncertainty ±4 points. | 641 Tests; log-loss 0.925 / 0.995 / 0.941; 3-18% |
| 82-88 | Close | "India's road to the WTC final isn't just about winning their own Tests. It's about what happens across the cricketing world." Then "A few key series results through March could decide India's fate." A typography-only card on the plain navy backdrop: a short saffron rule, the statement, one supporting line and lots of empty space. Each line fades up in turn. A footer below a hairline gives the repo and the forecast caveat. There are no images, icons, flags or illustrations. | (none) |

## Design notes
- **Actual v hypothetical.** Solid white "Played" chips mark real results. Dashed saffron "What if" chips mark hypothetical ones. The header chip reads "One possible season · not a prediction" for the whole journey. The table header reads "WTC table on 26 Dec" (the real table) until the first hypothetical result lands, then "WTC table in this season".
- **Opening (Phase 5).** The opening shows only India's chance, one question and lots of empty space. The panel, table, header and footer arrive in that order during the last 2.5 s, as the journey begins. The hero number is the same element as the India panel's number, so it moves into place rather than being repeated.
- **Probability v PCT.** The top panel is always "India's chance of reaching the final" (a percentage chance). The table is always "points percentage (PCT)". Each card's verdict line gives the chance before and after ("12.7% → 53.0%"), and the table chips give the PCT change (▲4.45).
- **Analytical safeguards.** Every probability on screen is the exact conditional chance from the season table, for exactly the results fixed so far. The "other way round" lines are exact too: India's chance for each alternative result of that series, given the same earlier results. Completed Tests are never overwritten (an assertion in `story.py`). The India ladder is labelled as the 26 Dec forecast, because it is conditional on India's series result alone.
- **Order.** Series are in fixture order by start date. Pakistan v New Zealand (March, dates not yet announced) comes last. Compared with the earlier cut, the only change is that Sri Lanka v South Africa (3 & 11 Mar) now comes before Pakistan v New Zealand. India's chance after each of the first five series is unchanged.
- **Mixed results.** The season includes results that hurt India (South Africa beat England; India lose a Test to Australia) as well as ones that help. It is the single most likely season in which India win 4-1 and qualify.
- **Mobile.** Headlines are 52-96 px, card text 25-31 px, and the smallest text is the 15-17 px sparkline labels and table tags. Each step holds for at least 3 s after its verdict appears.
- **Tests.** `tests/test_story.py` checks the journey against the example season, the alternatives and the stakes line, and every factual phrase on screen ("jump from fourth to second", "already sure of a top-two place", "only while India are winning", and so on).
