# `simulation-results.json` — contract between the simulation engine and the video

The Remotion video reads exactly one file: **`video/data/simulation-results.json`**.
Nothing else is shared. The engine writes it; the video renders it. If the file
matches this schema, the video renders without any code change.

TypeScript definitions live in `video/src/types.ts` and are the authority if the
two ever disagree.

## Conventions

- **All probabilities are fractions in `0..1`**, never percentages. `0.374` means 37.4%.
  The video does the `×100` and the rounding. Export at least 6 decimals: rounding
  twice (e.g. 0.527477 → 0.5275 → "52.8%") makes the video disagree with the report.
- **`pct` is the exception**: it is the WTC points percentage as normally published,
  `0..100` (e.g. `59.8`). This matches how the ICC reports it.
- Strings are rendered verbatim. The video never reformats or translates them.
- No field is optional. Emit every key, every time.

## Top level

| Key | Type | Notes |
|---|---|---|
| `meta` | object | Provenance and labelling. See below. |
| `focusTeam` | object | The team the video is about. `{code, name}`. |
| `standings` | array | Full table. The video shows the **top 7**. |
| `remainingFixtures` | array | Focus team's remaining series. The video shows **all**; 2–4 entries fit comfortably. |
| `simulation` | object | Headline numbers. |
| `possibility` | object | *(1.1.0)* Mathematical possibility, kept apart from estimated probability. |
| `scenarios` | array | What-if branches. The video shows the **first 5**. |
| `takeaway` | string | One sentence, **≤ ~90 characters**. Rendered at 62px; longer text will wrap past three lines and overflow. |

## `meta`

| Key | Type | Notes |
|---|---|---|
| `schemaVersion` | string | `"1.1.0"`. Bump if you change the shape. |
| `cycle` | string | e.g. `"2025-27"`. Shown in the hook. |
| `generatedAt` | string | ISO 8601 timestamp. Not currently rendered; kept for traceability. |
| `dataAsOf` | string | Shown verbatim in the closing card. Any readable form, e.g. `"2026-01-14"`. |
| `isPlaceholder` | boolean | **Important.** While `true`, the closing scene shows a "PLACEHOLDER DATA — NOT A REAL FORECAST" badge. Set to `false` only when the numbers are real and publishable. |
| `repoUrl` | string | Shown in the closing card. |
| `methodology` | string | One line, ≤ ~70 chars. Shown in the closing card. |

## `standings[]`

One row per team, **pre-sorted by `rank` ascending** — the video does not sort.

| Key | Type | Notes |
|---|---|---|
| `rank` | number | 1-based. |
| `code` | string | 2–4 letters, e.g. `"IND"`. Must match `focusTeam.code` for the highlighted row. |
| `name` | string | Full name, e.g. `"India"`. |
| `played` `won` `lost` `drawn` | number | Counts. Only `won`/`lost`/`drawn` are rendered (as `W-L-D`). |
| `points` | number | Points earned. |
| `pointsAvailable` | number | Points contested so far. |
| `pct` | number | **`0..100`.** Drives the bar length and the big number. |

The row whose `code` equals `focusTeam.code` is highlighted in India blue. If no row
matches, nothing is highlighted and the scene still renders.

## `remainingFixtures[]`

| Key | Type | Notes |
|---|---|---|
| `opponentCode` | string | Shown in the square badge. **2–4 characters** — longer will clip. |
| `opponentName` | string | Shown as "vs {name}". |
| `venue` | `"home" \| "away" \| "neutral"` | Uppercased into a pill. |
| `tests` | number | Number of Tests in the series. The scene sums these for its counter. |
| `window` | string | Free text, e.g. `"Feb–Mar 2027"`. Shown under the opponent. |

## `simulation`

| Key | Type | Notes |
|---|---|---|
| `iterations` | number | Shown in the hook and counted up in the simulation scene. |
| `qualificationProbability` | number | `0..1`. The headline figure. Also sets the share of grid cells that light up blue. |
| `finishDistribution` | array of `{rank, probability}` | `probability` is `0..1`. Ranks 1 and 2 are coloured as qualifying. **Supply 5 buckets** (ranks 1–5); more will squeeze the bars. These need not sum to 1 if you truncate the tail. |

## `possibility` (added in 1.1.0)

Facts of the ICC table, not model estimates, except `bestCaseProbability`. The hook,
the fixtures card and the probability panel use them to separate *what can happen*
from *how likely it is*.

| Key | Type | Notes |
|---|---|---|
| `stillPossible` | boolean | The focus team finishes top two in at least one outcome. |
| `bestCaseDetail` | string | Best result in the remaining Tests, e.g. `"5-0"`. ≤ 6 characters. |
| `bestCasePct` | number | Focus team's final PCT (`0..100`) with that result. |
| `bestCaseProbability` | number | `0..1`. Estimated chance of reaching the final with that result. |
| `bestCaseGuaranteed` | boolean | `true` only if that result alone guarantees the final. Changes the hook's wording. |

## `scenarios[]`

| Key | Type | Notes |
|---|---|---|
| `id` | string | Unique; used as the React key only. |
| `label` | string | ≤ ~34 characters. Longer will wrap and unbalance the row. |
| `detail` | string | Short badge, e.g. `"4-1"`. ≤ 6 characters. |
| `probability` | number | `0..1`. Bar colour is automatic: **≥ 0.60 green, ≥ 0.30 amber, below that red.** |

## Minimal valid example

```json
{
  "meta": {
    "schemaVersion": "1.1.0",
    "cycle": "2025-27",
    "generatedAt": "2027-01-14T09:00:00Z",
    "dataAsOf": "2027-01-14",
    "isPlaceholder": false,
    "repoUrl": "github.com/you/wtc-predictor",
    "methodology": "Monte Carlo over remaining fixtures, Elo-weighted",
    "_comment": "values below are illustrative only"
  },
  "focusTeam": {"code": "IND", "name": "India"},
  "standings": [
    {"rank": 1, "code": "AUS", "name": "Australia", "played": 12, "won": 8, "lost": 3, "drawn": 1, "points": 98, "pointsAvailable": 144, "pct": 68.1}
  ],
  "remainingFixtures": [
    {"opponentCode": "SA", "opponentName": "South Africa", "venue": "away", "tests": 2, "window": "Feb 2027"}
  ],
  "simulation": {
    "iterations": 100000,
    "qualificationProbability": 0.374,
    "finishDistribution": [{"rank": 1, "probability": 0.121}]
  },
  "possibility": {
    "stillPossible": true, "bestCaseDetail": "5-0", "bestCasePct": 62.96,
    "bestCaseProbability": 0.760425, "bestCaseGuaranteed": false
  },
  "scenarios": [
    {"id": "sweep", "label": "Win every remaining Test", "detail": "5-0", "probability": 0.912}
  ],
  "takeaway": "India control their own fate — but only just."
}
```

## Integration checklist for the engine

1. Write the file to `video/data/simulation-results.json` (from the repo root:
   `python -m wtc video-data results/forecast_<date>.json`).
2. Keep probabilities as `0..1`; keep `pct` as `0..100`.
3. Pre-sort `standings` by `rank`.
4. Respect the length limits above — they are layout constraints, not style advice.
5. Flip `meta.isPlaceholder` to `false` as the last step, once the numbers are real.
6. Re-render: `npm run render`. No code change needed.
