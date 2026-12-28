import React, {useMemo} from 'react';
import {interpolate, random, useCurrentFrame} from 'remotion';
import {theme} from '../theme';
import {Reveal, SceneFrame, SceneHeading} from '../components/ui';
import type {SimulationResults} from '../types';

const COLS = 40;
const ROWS = 25;
const CELLS = COLS * ROWS;

export const Simulation: React.FC<{data: SimulationResults; duration: number}> = ({data, duration}) => {
  const frame = useCurrentFrame();
  const out = interpolate(frame, [duration - 14, duration], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const qualifies = data.simulation.qualificationProbability;
  const perCell = Math.round(data.simulation.iterations / CELLS);

  // Exactly round(p x CELLS) squares are "reach the final", at deterministic shuffled
  // positions, so the share of blue squares is the headline probability (to one square)
  // rather than a random draw that would differ from it.
  const cells = useMemo(() => {
    const hits = Math.round(qualifies * CELLS);
    const order = new Array(CELLS)
      .fill(0)
      .map((_, i) => i)
      .sort((a, b) => random(`pos-${a}`) - random(`pos-${b}`));
    const hitSet = new Set(order.slice(0, hits));
    return new Array(CELLS).fill(0).map((_, i) => ({at: 24 + random(`at-${i}`) * 92, hit: hitSet.has(i)}));
  }, [qualifies]);
  const runs = Math.round(
    interpolate(frame, [20, 140], [0, data.simulation.iterations], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: (t) => 1 - Math.pow(1 - t, 2.2),
    })
  );

  return (
    <SceneFrame>
      <div style={{opacity: out, display: 'flex', flexDirection: 'column', height: '100%'}}>
        <SceneHeading eyebrow="The method" title="Play the season out, again and again" />

        <Reveal delay={12} style={{marginTop: 36}}>
          <div
            style={{
              padding: 26,
              borderRadius: 20,
              backgroundColor: theme.bgElevated,
              border: `1px solid ${theme.line}`,
            }}
          >
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: `repeat(${COLS}, 1fr)`,
                gap: 4,
              }}
            >
              {cells.map((c, i) => {
                const age = frame - c.at;
                const on = age >= 0;
                const flash = on ? interpolate(age, [0, 8], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'}) : 0;
                const base = on ? (c.hit ? theme.india : theme.surfaceAlt) : 'rgba(255,255,255,0.035)';
                return (
                  <div
                    key={i}
                    style={{
                      aspectRatio: '1 / 1',
                      borderRadius: 2,
                      backgroundColor: base,
                      opacity: on ? (c.hit ? 0.55 + flash * 0.45 : 0.9) : 1,
                      boxShadow: c.hit && flash > 0.1 ? `0 0 ${flash * 14}px ${theme.indiaGlow}` : undefined,
                    }}
                  />
                );
              })}
            </div>
          </div>
        </Reveal>

        <Reveal delay={26} style={{marginTop: 34}}>
          <div style={{display: 'flex', gap: 56, alignItems: 'flex-end'}}>
            <div>
              <div style={{fontSize: 24, letterSpacing: 3, fontWeight: 700, color: theme.textFaint}}>SEASONS SIMULATED</div>
              <div style={{fontSize: 76, fontWeight: 800, color: theme.text, letterSpacing: -3, fontVariantNumeric: 'tabular-nums', lineHeight: 1.1}}>
                {runs.toLocaleString('en-US')}
              </div>
            </div>
            <div style={{paddingBottom: 12, fontSize: 28, fontWeight: 600, color: theme.textDim, lineHeight: 1.35}}>
              Each square = {perCell.toLocaleString('en-US')} seasons
            </div>
          </div>
        </Reveal>

        <Reveal delay={100} style={{marginTop: 'auto'}}>
          <div style={{display: 'flex', gap: 34, alignItems: 'center', fontSize: 28, color: theme.textDim}}>
            <span style={{display: 'flex', alignItems: 'center', gap: 12}}>
              <span style={{width: 20, height: 20, borderRadius: 4, backgroundColor: theme.india}} />
              {data.focusTeam.name} reaches the final
            </span>
            <span style={{display: 'flex', alignItems: 'center', gap: 12}}>
              <span style={{width: 20, height: 20, borderRadius: 4, backgroundColor: theme.surfaceAlt}} />
              Falls short
            </span>
          </div>
        </Reveal>
      </div>
    </SceneFrame>
  );
};
