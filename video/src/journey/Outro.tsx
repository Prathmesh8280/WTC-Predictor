import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {Ball, C, F, ease} from '../roadmap/kit';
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

/** A small saffron calendar mark for the "through March" line. */
const Calendar: React.FC<{size?: number}> = ({size = 84}) => (
  <svg width={size} height={size} viewBox="0 0 84 84">
    <rect x={7} y={14} width={70} height={62} rx={10} fill="none" stroke={C.saffron} strokeWidth={4.5} />
    <line x1={7} x2={77} y1={32} y2={32} stroke={C.saffron} strokeWidth={4.5} />
    <line x1={26} x2={26} y1={6} y2={21} stroke={C.saffron} strokeWidth={4.5} strokeLinecap="round" />
    <line x1={58} x2={58} y1={6} y2={21} stroke={C.saffron} strokeWidth={4.5} strokeLinecap="round" />
    {[0, 1, 2].map((c) => [0, 1].map((r) => <rect key={`${c}${r}`} x={22 + c * 16} y={42 + r * 15} width={9} height={8} rx={1.5} fill={C.text} opacity={0.85} />))}
  </svg>
);

// deterministic "random" for the crowd lights
const rnd = (i: number) => {
  const x = Math.sin(i * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

/**
 * Night stadium at dusk with floodlights and a neutral, unbranded globe trophy on a plinth.
 * Drawn in SVG (no images, flags or logos). Coordinates: 1080 x 590, placed at the foot of the frame.
 */
const Stadium: React.FC<{f: number}> = ({f}) => {
  const W = 1080;
  const tIn = ramp(f, 0, 24);
  const lightL = ramp(f, 26, 10);
  const lightR = ramp(f, 34, 10);
  const rise = ramp(f, 46, 30);
  const shine = interpolate(f, [86, 130], [-260, 260], cl);
  const push = 1 + 0.035 * (f / CLOSE_FRAMES);
  const standY = (x: number, top: number, dip: number) => top + dip * (1 - ((x - W / 2) / (W / 2)) ** 2);
  const lights: React.ReactNode[] = [];
  [[150, 70], [205, 60]].forEach(([top, dip], tier) => {
    for (let i = 0; i < 70; i++) {
      const x = 8 + i * 15.4 + rnd(i + tier * 100) * 6;
      const y = standY(x, top, dip) + 14 + rnd(i * 3 + tier) * 22;
      if (Math.abs(x - W / 2) < 190 && y > 250) continue; // behind the plinth
      lights.push(<rect key={`${tier}-${i}`} x={x} y={y} width={7} height={3.2} fill="#FFE2B8" opacity={0.12 + 0.3 * rnd(i * 7 + tier)} />);
    }
  });
  const tower = (x: number, on: number, dir: 1 | -1) => (
    <g>
      <line x1={x} x2={x} y1={86} y2={standY(x, 150, 70) + 4} stroke="#1A2740" strokeWidth={7} />
      <circle cx={x} cy={64} r={120} fill="url(#flood)" opacity={0.9 * on} />
      <polygon points={`${x - 30},70 ${x + 30},70 ${W / 2 + dir * 120},430 ${W / 2 - dir * 40},430`} fill="url(#beam)" opacity={0.5 * on} />
      <g transform={`rotate(${dir * 8} ${x} 64)`}>
        <rect x={x - 37} y={42} width={74} height={46} rx={4} fill="#121C2E" />
        {Array.from({length: 15}).map((_, k) => (
          <rect key={k} x={x - 33 + (k % 5) * 14} y={46 + Math.floor(k / 5) * 14} width={11} height={10} rx={2} fill="#FFFFFF" opacity={0.15 + 0.85 * on} />
        ))}
      </g>
    </g>
  );
  return (
    <svg width={W} height={590} viewBox={`0 0 ${W} 590`} style={{position: 'absolute', left: 0, bottom: 0, overflow: 'visible', opacity: tIn, transform: `scale(${push})`, transformOrigin: '50% 100%'}}>
      <defs>
        <linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#06101F" stopOpacity={0} />
          <stop offset="22%" stopColor="#2A2350" stopOpacity={0.55} />
          <stop offset="38%" stopColor="#C2603A" stopOpacity={0.55} />
          <stop offset="46%" stopColor="#FF9933" stopOpacity={0.35} />
          <stop offset="60%" stopColor="#06101F" stopOpacity={0} />
        </linearGradient>
        <radialGradient id="sun" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#FFB060" stopOpacity={0.55} />
          <stop offset="100%" stopColor="#FF9933" stopOpacity={0} />
        </radialGradient>
        <radialGradient id="flood" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#FFFFFF" stopOpacity={0.85} />
          <stop offset="25%" stopColor="#FFF4DC" stopOpacity={0.35} />
          <stop offset="100%" stopColor="#FFF4DC" stopOpacity={0} />
        </radialGradient>
        <linearGradient id="beam" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#FFF4DC" stopOpacity={0.32} />
          <stop offset="100%" stopColor="#FFF4DC" stopOpacity={0} />
        </linearGradient>
        <linearGradient id="stand" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#141E33" />
          <stop offset="100%" stopColor="#070D19" />
        </linearGradient>
        <radialGradient id="field" cx="50%" cy="40%" r="60%">
          <stop offset="0%" stopColor="#1C3A3A" />
          <stop offset="100%" stopColor="#08131F" />
        </radialGradient>
        <linearGradient id="plinth" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#0A1120" />
          <stop offset="45%" stopColor="#26324A" />
          <stop offset="62%" stopColor="#1A2438" />
          <stop offset="100%" stopColor="#070C17" />
        </linearGradient>
        <radialGradient id="globe" cx="36%" cy="30%" r="78%">
          <stop offset="0%" stopColor="#FFFFFF" />
          <stop offset="28%" stopColor="#D5DCE6" />
          <stop offset="62%" stopColor="#7C889B" />
          <stop offset="100%" stopColor="#252D3C" />
        </radialGradient>
        <radialGradient id="rim" cx="78%" cy="82%" r="55%">
          <stop offset="0%" stopColor="#FF9933" stopOpacity={0.55} />
          <stop offset="100%" stopColor="#FF9933" stopOpacity={0} />
        </radialGradient>
        <linearGradient id="band" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#FFFFFF" />
          <stop offset="55%" stopColor="#AEB8C6" />
          <stop offset="100%" stopColor="#5C6779" />
        </linearGradient>
        <linearGradient id="collar" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#4A5568" />
          <stop offset="40%" stopColor="#E6EBF2" />
          <stop offset="100%" stopColor="#3A4456" />
        </linearGradient>
        <clipPath id="globeClip"><circle cx={540} cy={206} r={92} /></clipPath>
      </defs>

      {/* dusk sky and the sun's glow on the horizon */}
      <rect x={0} y={0} width={W} height={590} fill="url(#dusk)" />
      <ellipse cx={540} cy={230} rx={520} ry={150} fill="url(#sun)" />

      {/* floodlight towers (behind the stands) */}
      {tower(118, lightL, 1)}
      {tower(962, lightR, -1)}

      {/* two tiers of stands, curving round the ground, with crowd lights */}
      <path d={`M0,${standY(0, 150, 70)} ${Array.from({length: 41}).map((_, i) => `L${(i * W) / 40},${standY((i * W) / 40, 150, 70)}`).join(' ')} L${W},590 L0,590 Z`} fill="url(#stand)" />
      <path d={Array.from({length: 41}).map((_, i) => `${i ? 'L' : 'M'}${(i * W) / 40},${standY((i * W) / 40, 150, 70)}`).join(' ')} stroke="rgba(255,190,120,0.35)" strokeWidth={2} fill="none" />
      <path d={`M0,${standY(0, 205, 60)} ${Array.from({length: 41}).map((_, i) => `L${(i * W) / 40},${standY((i * W) / 40, 205, 60)}`).join(' ')} L${W},590 L0,590 Z`} fill="#0B1424" opacity={0.9} />
      {lights}

      {/* the outfield */}
      <ellipse cx={540} cy={470} rx={760} ry={150} fill="url(#field)" />
      <ellipse cx={540} cy={470} rx={760} ry={150} fill="none" stroke="rgba(255,255,255,0.08)" strokeWidth={2} />

      {/* the plinth */}
      <ellipse cx={540} cy={470} rx={210} ry={26} fill="rgba(0,0,0,0.45)" />
      <path d="M390,318 L390,462 A150,24 0 0 0 690,462 L690,318 Z" fill="url(#plinth)" />
      <ellipse cx={540} cy={318} rx={150} ry={24} fill="#1C273D" />
      <ellipse cx={540} cy={318} rx={150} ry={24} fill="none" stroke="rgba(255,190,120,0.55)" strokeWidth={2} />
      <path d="M392,330 A150,24 0 0 0 688,330" fill="none" stroke="rgba(255,255,255,0.10)" strokeWidth={1.5} />

      {/* the trophy: a silver globe with two swirling bands, on a short collar */}
      <g opacity={rise} transform={`translate(0 ${(1 - rise) * 40})`}>
        <ellipse cx={540} cy={312} rx={58} ry={10} fill="rgba(0,0,0,0.5)" />
        <path d="M506,312 L516,290 L564,290 L574,312 Z" fill="url(#collar)" />
        <ellipse cx={540} cy={290} rx={24} ry={5} fill="#C9D1DC" />
        <circle cx={540} cy={206} r={92} fill="url(#globe)" />
        <g clipPath="url(#globeClip)" fill="none" stroke="rgba(30,40,58,0.35)" strokeWidth={1.4}>
          {[0.35, 0.7].map((k) => <ellipse key={k} cx={540} cy={206} rx={92 * k} ry={92} />)}
          {[-50, 0, 50].map((dy) => <ellipse key={dy} cx={540} cy={206 + dy} rx={92 * Math.sqrt(1 - (dy / 92) ** 2)} ry={10} />)}
        </g>
        <ellipse cx={540} cy={206} rx={104} ry={30} transform="rotate(-32 540 206)" fill="none" stroke="url(#band)" strokeWidth={11} />
        <ellipse cx={540} cy={206} rx={100} ry={44} transform="rotate(38 540 206)" fill="none" stroke="url(#band)" strokeWidth={8} opacity={0.85} />
        <circle cx={540} cy={206} r={92} fill="url(#rim)" />
        <g clipPath="url(#globeClip)">
          <rect x={540 + shine - 18} y={90} width={36} height={240} fill="rgba(255,255,255,0.45)" transform={`rotate(24 ${540 + shine} 206)`} />
        </g>
        <ellipse cx={510} cy={160} rx={26} ry={14} fill="rgba(255,255,255,0.55)" transform="rotate(-30 510 160)" />
      </g>
    </svg>
  );
};

export const Close: React.FC = () => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 10], [0, 1], cl);
  return (
    <AbsoluteFill style={{opacity: o, fontFamily: F.body, color: C.text}}>
      <Stadium f={f} />
      <Ball size={100} spin={f * 5} style={{position: 'absolute', top: 40, right: 56, opacity: ramp(f, 0, 16)}} />
      <div style={{position: 'absolute', left: 56, right: 56, top: 64, display: 'flex', flexDirection: 'column'}}>
        <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 84, lineHeight: 0.98, textTransform: 'uppercase', paddingRight: 110, ...fade(ramp(f, 6, 18), 30)}}>
          India's road to the WTC final isn't just about winning their own Tests.
        </div>
        <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 84, lineHeight: 0.98, textTransform: 'uppercase', color: C.saffron, marginTop: 24, ...fade(ramp(f, 34, 18), 30)}}>
          It's about what happens across the cricketing world.
        </div>
        <div style={{display: 'flex', alignItems: 'center', gap: 28, marginTop: 40, ...fade(ramp(f, 70, 16), 16)}}>
          <Calendar size={100} />
          <div style={{width: 4, alignSelf: 'stretch', background: C.saffron, borderRadius: 2}} />
          <div style={{fontWeight: 800, fontSize: 37, lineHeight: 1.28, letterSpacing: 2.5, textTransform: 'uppercase'}}>
            A few key series results<br />through March<br /><span style={{color: C.saffron}}>could decide India's fate.</span>
          </div>
        </div>
      </div>
      <div style={{position: 'absolute', left: 56, right: 56, bottom: 30, textAlign: 'center'}}>
        <div style={{fontSize: 27, fontWeight: 700, ...fade(ramp(f, 100, 16), 12)}}>
          Code & data: <span style={{color: C.india}}>{data.meta.repoUrl}</span>
        </div>
        <div style={{marginTop: 6, fontSize: 20, color: C.dim, ...fade(ramp(f, 108, 16), 12)}}>
          Model estimates, not certainties. Forecast {data.meta.forecastDate}, {data.meta.forecastNote}.
        </div>
      </div>
    </AbsoluteFill>
  );
};
