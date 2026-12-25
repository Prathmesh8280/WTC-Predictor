# WTC Qualification — video

A Remotion template that turns the simulation engine's output into a 1080×1350
(4:5, LinkedIn-native) MP4, about 49 seconds long. No audio, no broadcast footage,
no third-party music — everything on screen is drawn in code.

The video is **data-driven**: it reads `data/simulation-results.json` and renders
whatever is in it. See **[SCHEMA.md](SCHEMA.md)** for the field-by-field contract.

> The checked-in `data/simulation-results.json` is **placeholder data**. While
> `meta.isPlaceholder` is `true`, the closing scene shows a visible
> "PLACEHOLDER DATA — NOT A REAL FORECAST" badge. The numbers in it are invented
> for layout purposes and are not a forecast of anything.

## Setup

```bash
cd video
npm install
```

First render downloads Remotion's pinned headless Chrome (~300 MB, one time,
about 15 minutes on a corporate connection). Every render after that is fast.
ffmpeg is bundled — nothing else to install.

## Commands

```bash
npm run studio        # live preview + scrubber at localhost:3000
npm run render        # full video  -> out/wtc-qualification.mp4
npm run render:test   # 5s smoke test -> out/smoke-test.mp4
```

One still, for checking a single moment cheaply:

```bash
npx remotion still src/index.ts WTCQualification out/f900.png --frame=900 --scale=0.5
```

## Structure

```
video/
├── data/simulation-results.json   # the ONLY input. Engine writes, video reads.
├── SCHEMA.md                      # the contract. Read this first.
├── src/
│   ├── index.ts                   # Remotion entry
│   ├── Root.tsx                   # composition registry
│   ├── WTCQualification.tsx       # scene timeline
│   ├── theme.ts                   # colours, type, scene timings
│   ├── types.ts                   # TypeScript form of SCHEMA.md
│   ├── components/ui.tsx          # Backdrop, Reveal, SceneHeading, ...
│   └── scenes/                    # one file per scene
└── out/                           # rendered output (gitignored)
```

## The timeline

Scene boundaries live in one place, `SCENES` in [src/theme.ts](src/theme.ts).
Change a duration there and the timeline, the total length and the bottom
progress rail all follow.

| # | Scene | Frames | Time | Shows |
|---|---|---|---|---|
| 1 | Hook | 0–120 | 0–4s | "Can India still reach the final?" |
| 2 | Standings | 120–375 | 4–12.5s | Top 7, bars animating to `pct`, India highlighted |
| 3 | Fixtures | 375–570 | 12.5–19s | Remaining Tests, counter + opponent cards |
| 4 | Simulation | 570–795 | 19–26.5s | 520-cell grid lighting up; blue = qualifies |
| 5 | Probability | 795–1050 | 26.5–35s | Ring + counter to the headline %, finish distribution |
| 6 | Scenarios | 1050–1290 | 35–43s | What-if bars, auto-coloured by probability |
| 7 | Closing | 1290–1470 | 43–49s | Takeaway, method, data date, repo |

30 fps, 1470 frames total.

## Design notes

- **Dark broadcast palette** with India blue (`#3E8FFF`) as the only strong accent;
  amber (`#FF9A3C`) is used sparingly for eyebrows and the mid-probability band.
- **Readable without audio.** Every number is labelled on screen; nothing depends
  on narration.
- **Deterministic.** The simulation grid uses Remotion's seeded `random()`, so the
  same JSON always produces an identical video, frame for frame.
- **Tabular numerals** on every animated figure so counters don't jitter.

## Changing the look

| Want to change | Edit |
|---|---|
| Colours | `theme` in [src/theme.ts](src/theme.ts) |
| Scene lengths / order | `SCENES` in [src/theme.ts](src/theme.ts) and the list in `WTCQualification.tsx` |
| Aspect ratio | `VIDEO` in [src/theme.ts](src/theme.ts) — 1080×1920 for Reels/Shorts |
| Wording | the scene files in `src/scenes/` |

## Going live

1. Point the engine at `data/simulation-results.json` and write real numbers.
2. Set `meta.isPlaceholder` to `false` — this removes the on-screen warning badge.
3. Fill in `meta.methodology`, `meta.dataAsOf`, `meta.repoUrl` and `takeaway`.
4. `npm run render`.
