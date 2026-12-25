import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {theme} from '../theme';
import {Reveal, SceneFrame, SceneHeading} from '../components/ui';
import type {SimulationResults} from '../types';

const R = 196;
const STROKE = 30;
const C = 2 * Math.PI * R;

export const Probability: React.FC<{data: SimulationResults; duration: number}> = ({data, duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const out = interpolate(frame, [duration - 14, duration], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  const target = data.simulation.qualificationProbability;
  const ease = interpolate(frame, [22, 105], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: (t) => 1 - Math.pow(1 - t, 3),
  });
  const value = target * ease;
  const pop = spring({frame: frame - 104, fps, config: {damping: 11, mass: 0.5}});
  const scale = 1 + pop * 0.045;

  const dist = data.simulation.finishDistribution;
  const maxP = Math.max(...dist.map((d) => d.probability), 0.0001);

  return (
    <SceneFrame>
      <div style={{opacity: out, display: 'flex', flexDirection: 'column', height: '100%'}}>
        <SceneHeading eyebrow="The answer" title="Chance of making the final" />

        <div style={{marginTop: 24, display: 'flex', justifyContent: 'center'}}>
          <Reveal delay={14}>
            <div style={{position: 'relative', width: R * 2 + STROKE + 20, height: R * 2 + STROKE + 20, transform: `scale(${scale})`}}>
              <svg width="100%" height="100%" viewBox={`0 0 ${R * 2 + STROKE + 20} ${R * 2 + STROKE + 20}`}>
                <defs>
                  <linearGradient id="arcGrad" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stopColor={theme.indiaDeep} />
                    <stop offset="100%" stopColor={theme.india} />
                  </linearGradient>
                </defs>
                <circle
                  cx={R + (STROKE + 20) / 2}
                  cy={R + (STROKE + 20) / 2}
                  r={R}
                  fill="none"
                  stroke={theme.surface}
                  strokeWidth={STROKE}
                />
                <circle
                  cx={R + (STROKE + 20) / 2}
                  cy={R + (STROKE + 20) / 2}
                  r={R}
                  fill="none"
                  stroke="url(#arcGrad)"
                  strokeWidth={STROKE}
                  strokeLinecap="round"
                  strokeDasharray={C}
                  strokeDashoffset={C * (1 - value)}
                  transform={`rotate(-90 ${R + (STROKE + 20) / 2} ${R + (STROKE + 20) / 2})`}
                />
              </svg>
              <div
                style={{
                  position: 'absolute',
                  inset: 0,
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <div
                  style={{
                    fontSize: 148,
                    fontWeight: 800,
                    color: theme.text,
                    letterSpacing: -8,
                    lineHeight: 1,
                    fontVariantNumeric: 'tabular-nums',
                  }}
                >
                  {(value * 100).toFixed(1)}
                  <span style={{fontSize: 68, color: theme.india, letterSpacing: -2}}>%</span>
                </div>
                <div style={{marginTop: 12, fontSize: 26, fontWeight: 700, letterSpacing: 3, color: theme.textFaint}}>
                  {data.focusTeam.name.toUpperCase()} QUALIFY
                </div>
              </div>
            </div>
          </Reveal>
        </div>

        <Reveal delay={112} style={{marginTop: 'auto'}}>
          <div style={{fontSize: 21, letterSpacing: 3, fontWeight: 700, color: theme.textFaint, marginBottom: 16}}>
            WHERE THEY FINISH
          </div>
          <div style={{display: 'flex', gap: 12, alignItems: 'flex-end', height: 170}}>
            {dist.map((d, i) => {
              const h = interpolate(frame, [120 + i * 6, 150 + i * 6], [0, (d.probability / maxP) * 140], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
                easing: (t) => 1 - Math.pow(1 - t, 3),
              });
              const top2 = d.rank <= 2;
              return (
                <div key={d.rank} style={{flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8}}>
                  <div style={{fontSize: 22, fontWeight: 700, color: top2 ? theme.india : theme.textDim, fontVariantNumeric: 'tabular-nums'}}>
                    {(d.probability * 100).toFixed(0)}%
                  </div>
                  <div
                    style={{
                      width: '100%',
                      height: h,
                      borderRadius: '8px 8px 2px 2px',
                      background: top2
                        ? `linear-gradient(180deg, ${theme.india}, ${theme.indiaDeep})`
                        : theme.surfaceAlt,
                    }}
                  />
                  <div style={{fontSize: 22, fontWeight: 700, color: top2 ? theme.text : theme.textFaint}}>#{d.rank}</div>
                </div>
              );
            })}
          </div>
        </Reveal>
      </div>
    </SceneFrame>
  );
};
