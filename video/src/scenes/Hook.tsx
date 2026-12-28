import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {fmtProb, font, theme} from '../theme';
import {Eyebrow, Reveal} from '../components/ui';
import type {SimulationResults} from '../types';

/**
 * Opening hook: the strongest verified finding. Winning every remaining Test is the
 * best India can do, and even that is an estimated chance, not a certainty.
 */
export const Hook: React.FC<{data: SimulationResults; duration: number}> = ({data, duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const pos = data.possibility;
  const tests = data.remainingFixtures.reduce((a, f) => a + f.tests, 0);

  const underline = spring({frame: frame - 34, fps, config: {damping: 200, mass: 0.9}});
  const out = interpolate(frame, [duration - 14, duration], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const big = {fontSize: 96, fontWeight: 800, letterSpacing: -3.5, lineHeight: 1.02, color: theme.text} as const;

  return (
    <AbsoluteFill style={{justifyContent: 'center', padding: '0 80px', fontFamily: font.family, opacity: out}}>
      <Reveal delay={0}>
        <Eyebrow>World Test Championship {data.meta.cycle}</Eyebrow>
      </Reveal>

      <div style={{height: 34}} />

      <Reveal delay={6} y={44}>
        <div style={big}>
          What if <span style={{color: theme.india}}>{data.focusTeam.name}</span>
        </div>
      </Reveal>
      <Reveal delay={12} y={44}>
        <div style={big}>win all {tests}</div>
      </Reveal>
      <Reveal delay={18} y={44}>
        <div style={big}>remaining Tests?</div>
      </Reveal>

      <div
        style={{
          marginTop: 38,
          height: 10,
          width: `${underline * 62}%`,
          borderRadius: 5,
          background: `linear-gradient(90deg, ${theme.india}, ${theme.accent})`,
        }}
      />

      <Reveal delay={48} y={30} style={{marginTop: 40}}>
        <div style={{fontSize: 66, fontWeight: 800, letterSpacing: -2, lineHeight: 1.08, color: theme.accent}}>
          {pos.bestCaseGuaranteed ? 'That would seal the final.' : 'They could still miss the final.'}
        </div>
      </Reveal>

      <Reveal delay={78} style={{marginTop: 34}}>
        <div style={{fontSize: 36, fontWeight: 500, color: theme.textDim, lineHeight: 1.4, maxWidth: 900}}>
          Estimated chance with a {pos.bestCaseDetail} sweep:{' '}
          <span style={{color: theme.text, fontWeight: 800}}>{fmtProb(pos.bestCaseProbability, 0)}</span>
          {pos.bestCaseGuaranteed ? '' : ', not 100%.'}
        </div>
      </Reveal>
    </AbsoluteFill>
  );
};
