# LinkedIn post: draft

*Attach `video/out/india-road-to-wtc-final-journey.mp4`. All figures come from the 26 Dec 2026 forecast (before the Boxing Day Tests). If the Boxing Day results are in when you post, re-run the forecast or keep the "before Boxing Day" wording.*

*Keep the two numbers apart: "about 10%" is India's overall chance across every possible ending. The video's season is one illustrative route to the final, not the forecast.*

---

I was getting bored over the weekend, and as an Indian cricket fan, I had one question on my mind: can India still qualify for the WTC final?

Rather than just hoping for the best or reading another qualification article, I decided to build something to find out.

Short answer: yes, but it's a long shot. My model gives India about a 10% chance. The more interesting part was working out what has to happen. A few things surprised me:

🏏 **Even 5-0 isn't enough.** If India beat Australia in all five home Tests, their chance goes up to about 76%, not 100%. They'd still need South Africa or New Zealand to slip somewhere.

🇳🇿 **India's real rival is New Zealand, not Australia.** In about 85% of the scenarios where India make it, their opponent in the final is South Africa. India are taking New Zealand's place, not South Africa's. So for the next three months I'm supporting Sri Lanka and Pakistan against New Zealand, and Australia in their two Tests against New Zealand. That last one hurt to type.

🇦🇺 **Every India defeat counts twice.** Losing to Australia costs India points and hands them to a team chasing the same final. If India win four or more, Australia can't catch them. After a 3-2 series, Australia finish above India about 94% of the time.

🤯 **Same points, very different odds.** 3-2 and two wins plus three draws both leave India on exactly 51.85%. The second gives India about 18 times the chance, because draws give Australia only 4 points instead of 12.

🎬 **About the video.** The animation follows one possible, model-derived scenario in which India reach the WTC final: the model's most likely set of results in which India beat Australia 4-1 and qualify. It is not a prediction of how every remaining series will unfold. Instead, it shows how different results across the cricketing world can push India's qualification chances up or down, series by series. That exact sequence of results is itself a long shot (about 1 in 9,000). India's overall chance is still the roughly 10% above.

On the build: I used 641 Tests since 2010 from Cricsheet's open data. I built a simple, explainable match model (team strength, home advantage, draw rate), then calculated every possible ending of the 17 remaining Tests under the ICC's points and tie-break rules. That's 129 million combinations, computed exactly and cross-checked with 100,000 simulations.

I also tested it honestly. It clearly beats historical averages, but it isn't clearly better than a simple Elo rating. With other reasonable assumptions, India's chance moves anywhere from about 3% to 18%. So treat the 10% as a rough guide. The "who to support" list doesn't change under any of them.

Code, data and the full fan rooting guide: https://github.com/Prathmesh8280/WTC-Predictor

Which match are you most nervous about: India v Australia, or New Zealand's two Tests against Pakistan? And would you take a 4-1 series win right now?

#WTC #Cricket #SportsAnalytics
