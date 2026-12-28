import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {theme} from '../theme';
import {Pill, Reveal, SceneFrame, SceneHeading} from '../components/ui';
import type {SimulationResults} from '../types';

export const Fixtures: React.FC<{data: SimulationResults; duration: number}> = ({data, duration}) => {
  const frame = useCurrentFrame();
  const fixtures = data.remainingFixtures;
  const totalTests = fixtures.reduce((a, f) => a + f.tests, 0);
  const out = interpolate(frame, [duration - 14, duration], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  const counted = Math.round(
    interpolate(frame, [16, 44], [0, totalTests], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'})
  );

  return (
    <SceneFrame>
      <div style={{opacity: out, display: 'flex', flexDirection: 'column', height: '100%'}}>
        <SceneHeading eyebrow="What's left" title={`${data.focusTeam.name}'s run-in`} />

        <Reveal delay={14} style={{marginTop: 40}}>
          <div style={{display: 'flex', alignItems: 'flex-end', gap: 20}}>
            <span style={{fontSize: 132, fontWeight: 800, color: theme.india, lineHeight: 0.9, letterSpacing: -6, fontVariantNumeric: 'tabular-nums'}}>
              {counted}
            </span>
            <span style={{fontSize: 36, fontWeight: 600, color: theme.textDim, paddingBottom: 14}}>
              Tests remaining
            </span>
          </div>
        </Reveal>

        <div style={{marginTop: 48, display: 'flex', flexDirection: 'column', gap: 18}}>
          {fixtures.map((f, i) => {
            const delay = 34 + i * 12;
            return (
              <Reveal key={`${f.opponentCode}-${i}`} delay={delay} y={28}>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: 22,
                    padding: '26px 28px',
                    borderRadius: 18,
                    backgroundColor: theme.surface,
                    border: `1px solid ${theme.line}`,
                    borderLeft: `5px solid ${theme.india}`,
                  }}
                >
                  <div
                    style={{
                      width: 92,
                      height: 92,
                      borderRadius: 14,
                      backgroundColor: 'rgba(62,143,255,0.13)',
                      border: '1px solid rgba(62,143,255,0.32)',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: 30,
                      fontWeight: 800,
                      color: theme.india,
                      letterSpacing: 0.5,
                      flexShrink: 0,
                    }}
                  >
                    {f.opponentCode}
                  </div>
                  <div style={{flex: 1, minWidth: 0}}>
                    <div style={{fontSize: 40, fontWeight: 700, color: theme.text, letterSpacing: -1}}>
                      vs {f.opponentName}
                    </div>
                    <div style={{fontSize: 28, color: theme.textDim, marginTop: 8}}>{f.window}</div>
                  </div>
                  <div style={{display: 'flex', flexDirection: 'column', gap: 10, alignItems: 'flex-end'}}>
                    <Pill tone="india">{f.tests} {f.tests === 1 ? 'TEST' : 'TESTS'}</Pill>
                    <Pill>{f.venue.toUpperCase()}</Pill>
                  </div>
                </div>
              </Reveal>
            );
          })}
        </div>

        {/* A fact of the table, not a model estimate: the ceiling if every Test is won. */}
        <Reveal delay={70} style={{marginTop: 36}}>
          <div
            style={{
              padding: '26px 28px',
              borderRadius: 18,
              backgroundColor: 'rgba(53,208,138,0.07)',
              border: `1px solid ${theme.good}55`,
            }}
          >
            <div style={{fontSize: 24, fontWeight: 700, letterSpacing: 3, color: theme.good}}>BEST POSSIBLE FINISH</div>
            <div style={{display: 'flex', alignItems: 'baseline', gap: 18, marginTop: 10}}>
              <span style={{fontSize: 84, fontWeight: 800, color: theme.text, letterSpacing: -3, fontVariantNumeric: 'tabular-nums'}}>
                {data.possibility.bestCasePct.toFixed(2)}%
              </span>
              <span style={{fontSize: 30, fontWeight: 600, color: theme.textDim}}>PCT with a {data.possibility.bestCaseDetail} sweep</span>
            </div>
            <div style={{fontSize: 27, color: theme.textDim, lineHeight: 1.4, marginTop: 6}}>
              Mathematically, that is the ceiling. Whether it is enough depends on the rivals.
            </div>
          </div>
        </Reveal>

        <Reveal delay={90} style={{marginTop: 'auto'}}>
          <div style={{fontSize: 28, color: theme.textDim, lineHeight: 1.4}}>
            Every one of these is worth 12 points — and every rival result matters too.
          </div>
        </Reveal>
      </div>
    </SceneFrame>
  );
};
