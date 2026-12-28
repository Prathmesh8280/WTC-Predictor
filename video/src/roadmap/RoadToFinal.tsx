import React from 'react';
import {AbsoluteFill, Sequence, interpolate, useCurrentFrame} from 'remotion';
import {Backdrop, C, F} from './kit';
import {data} from './data';
import {Hook, OwnResults, Today} from './scenesA';
import {Partners, Rivals, Rooting} from './scenesB';
import {Behind, Close, Example, Surprise} from './scenesC';

/** Storyboard (frames @30 fps). See video/STORYBOARD.md. */
export const ROADMAP_SCENES = [
  {key: 'hook', dur: 170, El: Hook},
  {key: 'today', dur: 240, El: Today},
  {key: 'own-results', dur: 330, El: OwnResults},
  {key: 'rivals', dur: 285, El: Rivals},
  {key: 'partners', dur: 270, El: Partners},
  {key: 'rooting', dur: 405, El: Rooting},
  {key: 'example', dur: 390, El: Example},
  {key: 'twist', dur: 210, El: Surprise},
  {key: 'behind', dur: 225, El: Behind},
  {key: 'close', dur: 180, El: Close},
] as const;

export const ROADMAP_FRAMES = ROADMAP_SCENES.reduce((a, s) => a + s.dur, 0);

const Footer: React.FC = () => {
  const f = useCurrentFrame();
  const hookEnd = ROADMAP_SCENES[0].dur;
  const closeStart = ROADMAP_FRAMES - ROADMAP_SCENES[ROADMAP_SCENES.length - 1].dur;
  const o = interpolate(f, [hookEnd - 10, hookEnd + 10, closeStart - 10, closeStart], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', pointerEvents: 'none'}}>
      <div style={{opacity: o, display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '0 64px 34px', fontFamily: F.head, fontWeight: 700, fontSize: 24, letterSpacing: 2, color: C.faint, textTransform: 'uppercase'}}>
        <span>Model estimates · forecast {data.meta.forecastDate}</span>
        <span>WTC 2025-27</span>
      </div>
      <div style={{height: 8, background: 'rgba(255,255,255,0.06)'}}>
        <div style={{height: '100%', width: `${(f / ROADMAP_FRAMES) * 100}%`, background: `linear-gradient(90deg, ${C.saffron}, #FFFFFF 50%, #138808)`}} />
      </div>
    </AbsoluteFill>
  );
};

export const RoadToFinal: React.FC = () => {
  let from = 0;
  return (
    <AbsoluteFill style={{backgroundColor: C.bg}}>
      <Backdrop />
      {ROADMAP_SCENES.map(({key, dur, El}) => {
        const seq = (
          <Sequence key={key} from={from} durationInFrames={dur} name={key}>
            <El dur={dur} />
          </Sequence>
        );
        from += dur;
        return seq;
      })}
      <Footer />
    </AbsoluteFill>
  );
};
