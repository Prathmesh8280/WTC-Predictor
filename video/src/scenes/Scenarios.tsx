import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {theme} from '../theme';
import {Reveal, SceneFrame, SceneHeading} from '../components/ui';
import type {SimulationResults} from '../types';

const toneFor = (p: number) => (p >= 0.6 ? theme.good : p >= 0.3 ? theme.accent : theme.bad);

export const Scenarios: React.FC<{data: SimulationResults; duration: number}> = ({data, duration}) => {
  const frame = useCurrentFrame();
  const out = interpolate(frame, [duration - 14, duration], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const rows = data.scenarios.slice(0, 5);

  return (
    <SceneFrame>
      <div style={{opacity: out, display: 'flex', flexDirection: 'column', height: '100%'}}>
        <SceneHeading eyebrow="What has to happen" title="It depends on the run-in" />

        <div style={{marginTop: 44, display: 'flex', flexDirection: 'column', gap: 20}}>
          {rows.map((s, i) => {
            const delay = 16 + i * 14;
            const w = interpolate(frame, [delay + 8, delay + 46], [0, s.probability], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: (t) => 1 - Math.pow(1 - t, 3),
            });
            const shown = interpolate(frame, [delay + 8, delay + 46], [0, s.probability * 100], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: (t) => 1 - Math.pow(1 - t, 3),
            });
            const tone = toneFor(s.probability);
            return (
              <Reveal key={s.id} delay={delay} y={26}>
                <div
                  style={{
                    padding: '24px 26px',
                    borderRadius: 18,
                    backgroundColor: theme.surface,
                    border: `1px solid ${theme.line}`,
                  }}
                >
                  <div style={{display: 'flex', alignItems: 'center', gap: 18}}>
                    <div
                      style={{
                        fontSize: 26,
                        fontWeight: 800,
                        color: tone,
                        padding: '6px 14px',
                        borderRadius: 10,
                        backgroundColor: 'rgba(255,255,255,0.05)',
                        border: `1px solid ${tone}55`,
                        fontVariantNumeric: 'tabular-nums',
                        flexShrink: 0,
                      }}
                    >
                      {s.detail}
                    </div>
                    <div style={{flex: 1, fontSize: 33, fontWeight: 600, color: theme.text, letterSpacing: -0.7}}>
                      {s.label}
                    </div>
                    <div style={{fontSize: 44, fontWeight: 800, color: tone, fontVariantNumeric: 'tabular-nums'}}>
                      {shown.toFixed(0)}%
                    </div>
                  </div>
                  <div style={{marginTop: 18, height: 12, borderRadius: 6, backgroundColor: 'rgba(255,255,255,0.055)', overflow: 'hidden'}}>
                    <div style={{height: '100%', width: `${w * 100}%`, borderRadius: 6, backgroundColor: tone}} />
                  </div>
                </div>
              </Reveal>
            );
          })}
        </div>

        <Reveal delay={110} style={{marginTop: 'auto'}}>
          <div style={{fontSize: 25, color: theme.textDim, lineHeight: 1.45}}>
            Each bar: {data.focusTeam.name}'s qualification chance if the run-in ends that way.
          </div>
        </Reveal>
      </div>
    </SceneFrame>
  );
};
