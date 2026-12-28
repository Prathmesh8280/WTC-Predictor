import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {theme} from '../theme';
import {Eyebrow, Reveal, SceneFrame} from '../components/ui';
import type {SimulationResults} from '../types';

export const Closing: React.FC<{data: SimulationResults; duration: number}> = ({data}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const rule = spring({frame: frame - 10, fps, config: {damping: 200, mass: 0.9}});

  return (
    <SceneFrame>
      <div style={{display: 'flex', flexDirection: 'column', height: '100%', justifyContent: 'center'}}>
        <Reveal delay={0}>
          <Eyebrow>The takeaway</Eyebrow>
        </Reveal>

        <Reveal delay={8} y={40} style={{marginTop: 26}}>
          <div style={{fontSize: 62, fontWeight: 800, letterSpacing: -2.4, lineHeight: 1.12, color: theme.text}}>
            {data.takeaway}
          </div>
        </Reveal>

        <div
          style={{
            marginTop: 44,
            height: 8,
            width: `${rule * 46}%`,
            borderRadius: 4,
            background: `linear-gradient(90deg, ${theme.india}, ${theme.accent})`,
          }}
        />

        <Reveal delay={40} style={{marginTop: 54}}>
          <div style={{display: 'flex', flexDirection: 'column', gap: 20}}>
            <Row label="METHOD" value={data.meta.methodology} />
            <Row label="SIMULATIONS" value={`${data.simulation.iterations.toLocaleString('en-US')} seasons`} />
            <Row label="DATA AS OF" value={data.meta.dataAsOf} />
            <Row label="CODE" value={data.meta.repoUrl} accent />
          </div>
        </Reveal>

        {data.meta.isPlaceholder ? (
          <Reveal delay={74} style={{marginTop: 42}}>
            <div
              style={{
                display: 'inline-block',
                padding: '14px 22px',
                borderRadius: 12,
                border: `1px solid ${theme.accent}66`,
                backgroundColor: 'rgba(255,154,60,0.10)',
                color: theme.accent,
                fontSize: 24,
                fontWeight: 700,
                letterSpacing: 1.6,
              }}
            >
              PLACEHOLDER DATA — NOT A REAL FORECAST
            </div>
          </Reveal>
        ) : (
          <Reveal delay={74} style={{marginTop: 46}}>
            <div style={{fontSize: 27, color: theme.textDim, lineHeight: 1.4, maxWidth: 900}}>
              Percentages are model estimates, not certainties. Assumes no further penalty points.
            </div>
          </Reveal>
        )}
      </div>
    </SceneFrame>
  );
};

const Row: React.FC<{label: string; value: string; accent?: boolean}> = ({label, value, accent}) => (
  <div style={{display: 'flex', gap: 24, alignItems: 'baseline'}}>
    <div style={{width: 250, flexShrink: 0, fontSize: 24, fontWeight: 700, letterSpacing: 3, color: theme.textFaint}}>
      {label}
    </div>
    <div style={{fontSize: 29, fontWeight: 600, color: accent ? theme.india : theme.textDim, lineHeight: 1.35}}>
      {value}
    </div>
  </div>
);
