import React from 'react';
import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {fmtProb, theme} from '../theme';
import {Reveal, SceneFrame, SceneHeading} from '../components/ui';
import type {SimulationResults} from '../types';

const R = 158;
const STROKE = 26;
const C = 2 * Math.PI * R;
const BOX = R * 2 + STROKE + 20;

export const Probability: React.FC<{data: SimulationResults; duration: number}> = ({data, duration}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const out = interpolate(frame, [duration - 14, duration], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  const target = data.simulation.qualificationProbability;
  const ease = interpolate(frame, [22, 100], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: (t) => 1 - Math.pow(1 - t, 3),
  });
  const value = target * ease;
  const pop = spring({frame: frame - 100, fps, config: {damping: 11, mass: 0.5}});
  const scale = 1 + pop * 0.045;
  // The counter lands exactly on the formatted headline value.
  const shown = ease >= 1 ? fmtProb(target) : `${(value * 100).toFixed(1)}%`;

  const dist = data.simulation.finishDistribution;
  const maxP = Math.max(...dist.map((d) => d.probability), 0.0001);
  const pos = data.possibility;

  return (
    <SceneFrame>
      <div style={{opacity: out, display: 'flex', flexDirection: 'column', height: '100%'}}>
        <SceneHeading eyebrow="The answer" title="Chance of making the final" />

        <div style={{marginTop: 18, display: 'flex', justifyContent: 'center'}}>
          <Reveal delay={14}>
            <div style={{position: 'relative', width: BOX, height: BOX, transform: `scale(${scale})`}}>
              <svg width="100%" height="100%" viewBox={`0 0 ${BOX} ${BOX}`}>
                <defs>
                  <linearGradient id="arcGrad" x1="0" y1="0" x2="1" y2="1">
                    <stop offset="0%" stopColor={theme.indiaDeep} />
                    <stop offset="100%" stopColor={theme.india} />
                  </linearGradient>
                </defs>
                <circle cx={BOX / 2} cy={BOX / 2} r={R} fill="none" stroke={theme.surface} strokeWidth={STROKE} />
                <circle
                  cx={BOX / 2}
                  cy={BOX / 2}
                  r={R}
                  fill="none"
                  stroke="url(#arcGrad)"
                  strokeWidth={STROKE}
                  strokeLinecap="round"
                  strokeDasharray={C}
                  strokeDashoffset={C * (1 - value)}
                  transform={`rotate(-90 ${BOX / 2} ${BOX / 2})`}
                />
              </svg>
              <div style={{position: 'absolute', inset: 0, display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center'}}>
                <div style={{fontSize: 124, fontWeight: 800, color: theme.text, letterSpacing: -6, lineHeight: 1, fontVariantNumeric: 'tabular-nums'}}>
                  {shown.replace('%', '')}
                  <span style={{fontSize: 58, color: theme.india, letterSpacing: -2}}>%</span>
                </div>
                <div style={{marginTop: 10, fontSize: 24, fontWeight: 700, letterSpacing: 3, color: theme.textDim}}>ESTIMATED</div>
              </div>
            </div>
          </Reveal>
        </div>

        {/* Mathematical possibility (a fact of the table) vs estimated probability (a model). */}
        <Reveal delay={112} style={{marginTop: 26}}>
          <div style={{display: 'flex', gap: 16}}>
            <Fact
              label="MATHEMATICALLY POSSIBLE?"
              value={pos.stillPossible ? 'Yes' : 'No'}
              tone={pos.stillPossible ? theme.good : theme.bad}
              note={`Best case ${pos.bestCaseDetail}: ${pos.bestCasePct.toFixed(2)}% PCT`}
            />
            <Fact
              label="ESTIMATED CHANCE"
              value={fmtProb(target)}
              tone={theme.india}
              note="From a model of Test results"
            />
          </div>
        </Reveal>

        <Reveal delay={150} style={{marginTop: 'auto'}}>
          <div style={{fontSize: 24, letterSpacing: 3, fontWeight: 700, color: theme.textFaint, marginBottom: 14}}>
            WHERE {data.focusTeam.name.toUpperCase()} FINISH · TOP 2 PLAY THE FINAL
          </div>
          <div style={{display: 'flex', gap: 14, alignItems: 'flex-end', height: 190}}>
            {dist.map((d, i) => {
              const h = interpolate(frame, [158 + i * 6, 188 + i * 6], [0, (d.probability / maxP) * 104], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
                easing: (t) => 1 - Math.pow(1 - t, 3),
              });
              const top2 = d.rank <= 2;
              return (
                <div key={d.rank} style={{flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6}}>
                  <div style={{fontSize: 26, fontWeight: 700, color: top2 ? theme.india : theme.textDim, fontVariantNumeric: 'tabular-nums'}}>
                    {fmtProb(d.probability, 0)}
                  </div>
                  <div
                    style={{
                      width: '100%',
                      height: h,
                      borderRadius: '8px 8px 2px 2px',
                      background: top2 ? `linear-gradient(180deg, ${theme.india}, ${theme.indiaDeep})` : theme.surfaceAlt,
                    }}
                  />
                  <div style={{fontSize: 26, fontWeight: 700, color: top2 ? theme.text : theme.textDim}}>#{d.rank}</div>
                </div>
              );
            })}
          </div>
        </Reveal>
      </div>
    </SceneFrame>
  );
};

const Fact: React.FC<{label: string; value: string; tone: string; note: string}> = ({label, value, tone, note}) => (
  <div
    style={{
      flex: 1,
      padding: '20px 24px',
      borderRadius: 18,
      backgroundColor: theme.surface,
      border: `1px solid ${theme.line}`,
    }}
  >
    <div style={{fontSize: 22, fontWeight: 700, letterSpacing: 2, color: theme.textFaint}}>{label}</div>
    <div style={{fontSize: 56, fontWeight: 800, color: tone, letterSpacing: -2, lineHeight: 1.15}}>{value}</div>
    <div style={{fontSize: 25, color: theme.textDim, lineHeight: 1.3}}>{note}</div>
  </div>
);
