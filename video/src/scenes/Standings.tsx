import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {theme} from '../theme';
import {Reveal, SceneFrame, SceneHeading} from '../components/ui';
import type {SimulationResults} from '../types';

const ROW_H = 76;

export const Standings: React.FC<{data: SimulationResults; duration: number}> = ({data, duration}) => {
  const frame = useCurrentFrame();
  const rows = data.standings.slice(0, 7);
  const maxPct = Math.max(...rows.map((r) => r.pct), 1);
  const out = interpolate(frame, [duration - 14, duration], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});

  return (
    <SceneFrame>
      <div style={{opacity: out, display: 'flex', flexDirection: 'column', height: '100%'}}>
        <SceneHeading eyebrow="Where it stands" title="The table right now" />

        <div style={{display: 'flex', gap: 24, marginTop: 36, paddingLeft: 4, color: theme.textFaint, fontSize: 20, fontWeight: 700, letterSpacing: 2}}>
          <div style={{width: 48}}>#</div>
          <div style={{flex: 1}}>TEAM</div>
          <div style={{width: 110, textAlign: 'right'}}>W-L-D</div>
          <div style={{width: 130, textAlign: 'right'}}>PCT</div>
        </div>

        <div style={{marginTop: 14, display: 'flex', flexDirection: 'column', gap: 8}}>
          {rows.map((r, i) => {
            const isFocus = r.code === data.focusTeam.code;
            const delay = 18 + i * 7;
            const bar = interpolate(frame, [delay + 6, delay + 40], [0, r.pct / maxPct], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: (t) => 1 - Math.pow(1 - t, 3),
            });
            const shown = interpolate(frame, [delay + 6, delay + 40], [0, r.pct], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: (t) => 1 - Math.pow(1 - t, 3),
            });
            return (
              <Reveal key={r.code} delay={delay} y={22}>
                <div
                  style={{
                    position: 'relative',
                    height: ROW_H,
                    display: 'flex',
                    alignItems: 'center',
                    gap: 24,
                    padding: '0 20px 0 16px',
                    borderRadius: 14,
                    overflow: 'hidden',
                    backgroundColor: isFocus ? 'rgba(62,143,255,0.10)' : 'rgba(255,255,255,0.028)',
                    border: `1px solid ${isFocus ? 'rgba(62,143,255,0.5)' : theme.line}`,
                  }}
                >
                  <div
                    style={{
                      position: 'absolute',
                      inset: 0,
                      width: `${bar * 100}%`,
                      background: isFocus
                        ? `linear-gradient(90deg, rgba(62,143,255,0.34), rgba(62,143,255,0.07))`
                        : `linear-gradient(90deg, rgba(255,255,255,0.075), rgba(255,255,255,0.015))`,
                    }}
                  />
                  <div style={{position: 'relative', width: 48, fontSize: 30, fontWeight: 800, color: isFocus ? theme.india : theme.textFaint}}>
                    {r.rank}
                  </div>
                  <div style={{position: 'relative', flex: 1, display: 'flex', alignItems: 'baseline', gap: 14}}>
                    <span style={{fontSize: 34, fontWeight: isFocus ? 800 : 600, color: isFocus ? theme.text : theme.text, letterSpacing: -0.6}}>
                      {r.name}
                    </span>
                    {isFocus ? (
                      <span style={{fontSize: 19, fontWeight: 800, letterSpacing: 2, color: theme.india}}>● FOCUS</span>
                    ) : null}
                  </div>
                  <div style={{position: 'relative', width: 110, textAlign: 'right', fontSize: 24, fontWeight: 600, color: theme.textDim, fontVariantNumeric: 'tabular-nums'}}>
                    {r.won}-{r.lost}-{r.drawn}
                  </div>
                  <div
                    style={{
                      position: 'relative',
                      width: 130,
                      textAlign: 'right',
                      fontSize: 34,
                      fontWeight: 800,
                      color: isFocus ? theme.india : theme.text,
                      fontVariantNumeric: 'tabular-nums',
                    }}
                  >
                    {shown.toFixed(1)}
                  </div>
                </div>
              </Reveal>
            );
          })}
        </div>

        <Reveal delay={92} style={{marginTop: 'auto'}}>
          <div style={{fontSize: 24, color: theme.textFaint, letterSpacing: 0.5}}>
            PCT = percentage of available points won · Top 2 play the final
          </div>
        </Reveal>
      </div>
    </SceneFrame>
  );
};
