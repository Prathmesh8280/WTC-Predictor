import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {C, F, ease} from '../roadmap/kit';
import {data} from '../roadmap/data';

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

/** Closing card: type only, on the plain backdrop. A short saffron rule, the statement, one line, a footer. */
export const Close: React.FC = () => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 12], [0, 1], cl);
  const head: React.CSSProperties = {fontFamily: F.head, fontWeight: 800, fontSize: 88, lineHeight: 0.98, textTransform: 'uppercase', letterSpacing: 0.5};
  return (
    <AbsoluteFill style={{opacity: o, fontFamily: F.body, color: C.text}}>
      <div style={{position: 'absolute', left: 72, right: 72, top: 0, bottom: 220, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
        <div style={{width: 96 * ramp(f, 4, 22), height: 6, background: C.saffron, borderRadius: 3, marginBottom: 40}} />
        <div style={{...head, ...fade(ramp(f, 8, 22), 16)}}>
          India's road to the WTC final isn't just about winning their own Tests.
        </div>
        <div style={{...head, color: C.saffron, marginTop: 30, ...fade(ramp(f, 34, 22), 16)}}>
          It's about what happens across the cricketing world.
        </div>
        <div style={{marginTop: 56, fontSize: 38, fontWeight: 500, lineHeight: 1.35, color: C.dim, maxWidth: 820, ...fade(ramp(f, 66, 22), 12)}}>
          A few key series results through March<br />could decide <span style={{color: C.text, fontWeight: 700}}>India's fate.</span>
        </div>
      </div>
      <div style={{position: 'absolute', left: 72, right: 72, bottom: 64, ...fade(ramp(f, 96, 22), 8)}}>
        <div style={{height: 1, background: C.line, marginBottom: 26}} />
        <div style={{fontSize: 28, fontWeight: 700}}>
          Code & data: <span style={{color: C.india}}>{data.meta.repoUrl}</span>
        </div>
        <div style={{marginTop: 10, fontSize: 22, lineHeight: 1.4, color: C.dim}}>
          Model estimates, not certainties. Forecast {data.meta.forecastDate}, {data.meta.forecastNote}.
        </div>
      </div>
    </AbsoluteFill>
  );
};