import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {Flag} from '../roadmap/Flag';
import {Ball, C, F, ease} from '../roadmap/kit';
import {data, type Code} from '../roadmap/data';

const cl = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const ramp = (f: number, a: number, d = 18) => interpolate(f, [a, a + d], [0, 1], {...cl, easing: ease});
const fade = (t: number, dy = 24): React.CSSProperties => ({opacity: t, transform: `translateY(${(1 - t) * dy}px)`});
const shell = (f: number, dur: number): React.CSSProperties => ({
  opacity: interpolate(f, [0, 10, dur - 10, dur], [0, 1, 1, 0], cl),
  padding: '44px 56px 110px', fontFamily: F.body, color: C.text, display: 'flex', flexDirection: 'column',
});

const Tag: React.FC<{children: React.ReactNode}> = ({children}) => (
  <div style={{display: 'flex'}}>
    <div style={{background: C.saffron, color: C.bg, fontFamily: F.head, fontWeight: 800, fontSize: 30, letterSpacing: 3, padding: '3px 20px', textTransform: 'uppercase', transform: 'skewX(-14deg)'}}>
      <div style={{transform: 'skewX(14deg)'}}>{children}</div>
    </div>
  </div>
);

// --------------------------------------------------------------------- how I built it
export const METHOD_FRAMES = 255;

export const Method: React.FC = () => {
  const f = useCurrentFrame();
  const m = data.method;
  const ll = m.logLoss;
  const steps = [
    {h: 'Historical Test data', t: `${m.historicalTests} Tests between the nine WTC teams since ${m.since} (Cricsheet), plus official ICC results and rules.`},
    {h: 'Match outcome model', t: 'Team strength, home advantage and draw rates give win / draw / loss odds for every remaining Test.'},
    {h: 'Every remaining fixture', t: `All ${(m.matchCombinations / 1e6).toFixed(0)} million result combinations of the 17 Tests left, ranked by ICC rules and computed exactly. Cross-checked with ${m.monteCarloSeasons.toLocaleString('en-US')} simulated seasons.`},
    {h: 'Conditional analysis', t: "India's chance for any scenario: a series result, a rival's slip, one Test going either way."},
    {h: 'Honest limits', t: `Beats historical averages (log-loss ${ll.selected.toFixed(3)} v ${ll.base_rates.toFixed(3)}) but isn't clearly better than simple Elo (${ll.elo.toFixed(3)}). Other sensible assumptions put India anywhere from ${Math.round(m.range.low * 100)}% to ${Math.round(m.range.bootP95 * 100)}%.`},
  ];
  return (
    <AbsoluteFill style={shell(f, METHOD_FRAMES)}>
      <div style={{opacity: ramp(f, 0, 14)}}><Tag>Behind the analysis</Tag></div>
      <div style={{marginTop: 18, fontFamily: F.head, fontWeight: 800, fontSize: 80, lineHeight: 0.98, textTransform: 'uppercase', ...fade(ramp(f, 4, 16))}}>How I built it</div>
      <div style={{position: 'relative', marginTop: 26}}>
        <div style={{position: 'absolute', left: 27, top: 30, bottom: 60, width: 4, background: 'rgba(255,255,255,0.10)'}}>
          <div style={{width: '100%', height: `${ramp(f, 16, 110) * 100}%`, background: C.india}} />
        </div>
        {steps.map((s, i) => {
          const t = ramp(f, 18 + i * 24, 16);
          const last = i === steps.length - 1;
          return (
            <div key={s.h} style={{display: 'flex', gap: 22, marginBottom: 30, ...fade(t, 18)}}>
              <div style={{width: 58, height: 58, borderRadius: 29, flexShrink: 0, background: last ? C.saffron : C.india, color: last ? C.bg : C.text, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: F.head, fontWeight: 800, fontSize: 34, position: 'relative'}}>{i + 1}</div>
              <div>
                <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 40, lineHeight: 1, textTransform: 'uppercase', color: last ? C.saffron : C.text}}>{s.h}</div>
                <div style={{fontSize: 27, lineHeight: 1.33, color: C.dim, marginTop: 6}}>{s.t}</div>
              </div>
            </div>
          );
        })}
      </div>
      <div style={{flex: 1}} />
      <div style={{padding: '16px 22px', borderRadius: 16, background: 'rgba(255,255,255,0.05)', border: `1px solid ${C.line}`, fontSize: 25, lineHeight: 1.35, ...fade(ramp(f, 150, 16), 12)}}>
        Simulation noise: <b>±0.1 points</b>. Uncertainty in the model itself: <b>about ±4 points</b>. <span style={{color: C.dim}}>More simulations wouldn't make the forecast more accurate.</span>
      </div>
    </AbsoluteFill>
  );
};

// ----------------------------------------------------------------------------- close
export const CLOSE_FRAMES = 180;
const BACK: Code[] = ['IND', 'SL', 'PAK', 'AUS', 'ENG'];

export const Close: React.FC = () => {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={shell(f, CLOSE_FRAMES + 10)}>
      <div style={{display: 'flex', justifyContent: 'flex-end'}}>
        <Ball size={110} spin={f * 5} style={{opacity: ramp(f, 0, 16)}} />
      </div>
      <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 92, lineHeight: 0.96, textTransform: 'uppercase', marginTop: 10, ...fade(ramp(f, 6, 18), 30)}}>
        India's road to the WTC final isn't just about winning their own Tests.
      </div>
      <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 92, lineHeight: 0.96, textTransform: 'uppercase', color: C.saffron, marginTop: 26, ...fade(ramp(f, 34, 18), 30)}}>
        It's about what happens across the cricketing world.
      </div>
      <div style={{marginTop: 60, ...fade(ramp(f, 70, 16), 16)}}>
        <div style={{fontSize: 22, letterSpacing: 2, fontWeight: 800, color: C.dim}}>YOUR TEAMS UNTIL MARCH</div>
        <div style={{display: 'flex', justifyContent: 'space-between', marginTop: 14}}>
          {BACK.map((c, i) => (
            <div key={c} style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8, ...fade(ramp(f, 74 + i * 6, 14), 14)}}>
              <Flag code={c} h={66} />
              <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 32}}>{c === 'AUS' ? 'AUS*' : c}</span>
            </div>
          ))}
        </div>
        <div style={{fontSize: 21, color: C.faint, marginTop: 8}}>*Against New Zealand, and only while India are winning.</div>
      </div>
      <div style={{flex: 1}} />
      <div style={{fontSize: 30, fontWeight: 700, ...fade(ramp(f, 100, 16), 12)}}>
        Code & data: <span style={{color: C.india}}>{data.meta.repoUrl}</span>
      </div>
      <div style={{marginTop: 10, fontSize: 22, color: C.dim, lineHeight: 1.4, ...fade(ramp(f, 108, 16), 12)}}>
        Model estimates, not certainties. Forecast {data.meta.forecastDate}, {data.meta.forecastNote}.
      </div>
    </AbsoluteFill>
  );
};
