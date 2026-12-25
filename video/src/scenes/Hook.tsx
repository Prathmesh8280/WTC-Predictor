import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {font, theme} from '../theme';
import {Eyebrow, Reveal} from '../components/ui';
import type {SimulationResults} from '../types';

export const Hook: React.FC<{data: SimulationResults; duration: number}> = ({data, duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const underline = spring({frame: frame - 48, fps, config: {damping: 200, mass: 0.9}});
  const out = interpolate(frame, [duration - 14, duration], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const pulse = 1 + Math.sin(frame / 12) * 0.012;

  return (
    <AbsoluteFill
      style={{
        justifyContent: 'center',
        padding: '0 80px',
        fontFamily: font.family,
        opacity: out,
      }}
    >
      <Reveal delay={0}>
        <Eyebrow>World Test Championship {data.meta.cycle}</Eyebrow>
      </Reveal>

      <div style={{height: 38}} />

      <Reveal delay={8} y={48}>
        <div style={{fontSize: 104, fontWeight: 800, letterSpacing: -4, lineHeight: 0.98, color: theme.text}}>
          Can{' '}
          <span style={{color: theme.india, display: 'inline-block', transform: `scale(${pulse})`}}>
            {data.focusTeam.name}
          </span>
        </div>
      </Reveal>
      <Reveal delay={16} y={48}>
        <div style={{fontSize: 104, fontWeight: 800, letterSpacing: -4, lineHeight: 1.02, color: theme.text}}>
          still reach
        </div>
      </Reveal>
      <Reveal delay={24} y={48}>
        <div style={{fontSize: 104, fontWeight: 800, letterSpacing: -4, lineHeight: 1.02, color: theme.text}}>
          the final?
        </div>
      </Reveal>

      <div
        style={{
          marginTop: 44,
          height: 12,
          width: `${underline * 62}%`,
          borderRadius: 6,
          background: `linear-gradient(90deg, ${theme.india}, ${theme.accent})`,
        }}
      />

      <Reveal delay={62} style={{marginTop: 46}}>
        <div style={{fontSize: 34, fontWeight: 500, color: theme.textDim, lineHeight: 1.4, maxWidth: 820}}>
          {data.simulation.iterations.toLocaleString('en-US')} simulated run-outs of the remaining schedule.
        </div>
      </Reveal>
    </AbsoluteFill>
  );
};
