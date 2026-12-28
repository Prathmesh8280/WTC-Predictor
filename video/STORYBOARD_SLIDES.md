# Storyboard (previous, slide-based cut): "An Indian fan's roadmap to the WTC final"

*Kept for comparison. The current video is the journey-led cut in [STORYBOARD.md](STORYBOARD.md).*

**Composition:** `RoadToFinal`, 1080×1350 (4:5), 30 fps, 2,705 frames (90.2 s).
**Render:** `npm run render:slides` → `out/india-road-to-wtc-final.mp4`
**Data:** `data/roadmap.json`. It is written by `python -m wtc story` from the Phase 3 analysis; never edit it by hand.

The earlier 52-second video (`WTCQualification`) is kept unchanged. Render it with `npm run render:v1`.

| # | Scene (seconds) | What the viewer learns | Key numbers (from `roadmap.json`) |
|---|---|---|---|
| 1 | Hook (0-5.7) | A fan's question: can India still reach the WTC final? "Instead of just hoping, I built a model to find out." | (none) |
| 2 | Where things stand (5.7-13.7) | India are 4th; top two make the final; India's chance today | Standings; **9.9%** (estimate, 26 Dec 2026) |
| 3 | What India control (13.7-24.7) | India's chance **if** each series result happens; even 5-0 isn't a guarantee | 76 / 53 / 40 / 30 / 3 / <0.1% |
| 4 | Three rivals (24.7-34.2) | South Africa = front-runner, New Zealand = main rival, Australia = opponent | 94 / 55 / 41%; SA ≤20 of 48 and NZ 48+ of 72 after a 5-0; Australia can't catch India with 4+ wins |
| 5 | Who joins India (34.2-43.2) | When India qualify, it's usually alongside South Africa (India take New Zealand's place). Australia's threat grows with every India defeat | 85 / 14 / 1%; Australia above India 0 / 0 / 54 / 94% |
| 6 | Watch list (43.2-56.7) | Who to cheer for in each fixture, most important first, with India's chance either way | Per-Test conditional chances (see Phase 3 match impact) |
| 7 | One road to the final (56.7-69.7) | A full example season (India win 4-1) animated result by result: live table and India's chance | 9.9 → 13.4 → 12.7 → 53.0 → 75.2% → qualified |
| 8 | The twist (69.7-76.7) | Same 51.85%, 18× the chance: defeats hand Australia points | 0.05% v 0.97%; Australia above India 94% v 54% |
| 9 | Behind the analysis (76.7-84.2) | Data, model, exact enumeration, honest limits; simulation noise ≠ forecast accuracy | 641 Tests; 129M combinations; 3-18% range; ±0.1 v ±4 pts |
| 10 | The roadmap (84.2-90.2) | Three takeaways, "your teams until March", discussion question, repo, caveats | (none) |

## Design notes
- **Broadcast look.** Night-stadium backdrop, skewed chapter tags, Barlow Condensed headlines with Inter body text, a cricket-ball motif, SVG flags (simplified, so nothing depends on emoji fonts) and a tricolour progress rail.
- **Readable on a phone without sound.** Every point is on screen as text. Headlines are 62-142 px and body text 25-34 px; the smallest footnotes are 19-22 px.
- **Conditional versus overall chances.** Overall chance appears once, in scene 2. Every later percentage is labelled "if …" (scene 3), "India's chance if one Test goes each way" (scene 6) or "India's chance after these results" (scene 7).
- **Uncertainty is on screen.** A persistent footer reads "Model estimates · forecast 26 Dec 2026". Scene 9 shows the 3-18% range and separates simulation noise from model uncertainty. The example season is labelled as an illustration (about a 1 in 9,000 chance as an exact season).
- **Every number comes from data.** Numbers are read from `roadmap.json` at render time. Wording that embeds a fact (for example "can't catch India") is checked against the same file by `tests/test_story.py`.
