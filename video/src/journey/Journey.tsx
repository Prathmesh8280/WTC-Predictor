import React from 'react';
import {AbsoluteFill, Sequence, interpolate, useCurrentFrame} from 'remotion';
import {Backdrop, C, F} from '../roadmap/kit';
import {data} from '../roadmap/data';
import {OPEN, STORY_FRAMES, Story} from './Story';
import {WATCH_FRAMES, Watch} from './Watch';
import {CLOSE_FRAMES, Close, METHOD_FRAMES, Method} from './Outro';

/**
 * "India's road to the WTC final", journey-led version. See video/STORYBOARD.md.
 * The earlier slide-based cut (RoadToFinal) is kept unchanged for comparison.
 */
export const JOURNEY_SCENES = [
  {key: 'journey', dur: STORY_FRAMES, El: Story},
  {key: 'watch-list', dur: WATCH_FRAMES, El: Watch},
  {key: 'method', dur: METHOD_FRAMES, El: Method},
  {key: 'close', dur: CLOSE_FRAMES, El: Close},
] as const;

export const JOURNEY_FRAMES = JOURNEY_SCENES.reduce((a, s) => a + s.dur, 0);

const Footer: React.FC = () => {
  const f = useCurrentFrame();
  const closeStart = JOURNEY_FRAMES - CLOSE_FRAMES;
  // the footer waits until the journey begins, so the opening stays uncluttered
  const o = interpolate(f, [OPEN - 12, OPEN + 4, closeStart - 10, closeStart], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', pointerEvents: 'none'}}>
      <div style={{opacity: o, display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0 56px 30px', fontFamily: F.head, fontWeight: 700, fontSize: 24, letterSpacing: 2, color: C.faint, textTransform: 'uppercase'}}>
        <span>Model estimates · forecast {data.meta.forecastDate}</span>
        <span>WTC 2025-27</span>
      </div>
      <div style={{height: 8, background: 'rgba(255,255,255,0.06)'}}>
        <div style={{height: '100%', width: `${(f / JOURNEY_FRAMES) * 100}%`, background: `linear-gradient(90deg, ${C.saffron}, #FFFFFF 50%, #138808)`}} />
      </div>
    </AbsoluteFill>
  );
};

export const RoadToFinalJourney: React.FC = () => {
  let from = 0;
  return (
    <AbsoluteFill style={{backgroundColor: C.bg}}>
      <Backdrop />
      {JOURNEY_SCENES.map(({key, dur, El}) => {
        const seq = (
          <Sequence key={key} from={from} durationInFrames={dur} name={key}>
            <El />
          </Sequence>
        );
        from += dur;
        return seq;
      })}
      <Footer />
    </AbsoluteFill>
  );
};
