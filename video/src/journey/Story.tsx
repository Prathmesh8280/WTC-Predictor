import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {Flag} from '../roadmap/Flag';
import {C, F, TEAM, ease} from '../roadmap/kit';
import {data, NAME, pct, shortDate, type Code, type JStep} from '../roadmap/data';

/**
 * One continuous scene: the actual table on 26 Dec, the hook, then one illustrative season
 * settled series by series in fixture order. The India indicator (chance of the final) and
 * the WTC table (points percentage) stay on screen throughout and animate at each result.
 * Every number is read from data/roadmap.json (`journey`), computed by the season table.
 */

const J = data.journey;
const STEPS = J.steps; // [today, ...series in fixture order]
const SERIES = STEPS.slice(1);

export const OPEN = 195;
export const FINALE = 180;
const DUR: Record<number, number> = {21: 180, 22: 165, 24: 420, 23: 165, 25: 90, 26: 135, 27: 195};
const APPLY: Record<number, number> = {24: 232, 25: 24, 27: 70}; // frame (in the step) the result lands
const applyAt = (s: JStep) => APPLY[s.series!] ?? 44;
const MOVE = 26;

// the opening: India's chance alone first, then the panel, table and top bar arrive
const HERO_OUT = 116; // the hero's words fade out
const FLY = 124; // the number moves from centre stage into the India panel
const FLY_DUR = 28;
const CHROME = 136; // the India panel, its sparkline and header fade in
const T_TAB = 148; // the table rows slide in
const T_BAR = OPEN - 22; // the top bar ("one possible season") arrives as the journey begins

export const START: number[] = [];
let acc = OPEN;
for (const s of SERIES) {
  START.push(acc);
  acc += DUR[s.series!];
}
export const FINALE_START = acc;
export const STORY_FRAMES = acc + FINALE;

const cl = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const ramp = (f: number, a: number, d = 18) => interpolate(f, [a, a + d], [0, 1], {...cl, easing: ease});
const fade = (t: number, dy = 24): React.CSSProperties => ({opacity: t, transform: `translateY(${(1 - t) * dy}px)`});

// layout (px)
const X = 56;
const Y_TOP = 44;
const Y_IND = 108;
const H_IND = 188;
const Y_STAGE = 314;
const H_STAGE = 484;
const Y_TABLE = 816;

const idxOf = (no: number) => SERIES.findIndex((s) => s.series === no);
const delta = (i: number) => SERIES[i].india - STEPS[i].india; // change in India's chance at series i
const dateText = (s: JStep) => {
  const d = s.dates ?? [];
  if (!s.datesConfirmed) return 'March · dates TBC';
  if (d.length > 2) return `${shortDate(d[0])} – ${shortDate(d[d.length - 1])}`;
  const [a, b] = d.map(shortDate);
  return a.split(' ')[1] === b.split(' ')[1] ? `${a.split(' ')[0]} & ${b}` : `${a} & ${b}`;
};

/** Continuous position in the journey: 0 = 26 Dec, k = after the k-th series (eased). */
const posAt = (f: number) => SERIES.reduce((p, s, i) => p + ramp(f, START[i] + applyAt(s), MOVE), 0);

export const Story: React.FC = () => {
  const f = useCurrentFrame();
  const pos = posAt(f);
  const out = interpolate(f, [STORY_FRAMES - 12, STORY_FRAMES], [1, 0], cl);
  return (
    <AbsoluteFill style={{fontFamily: F.body, color: C.text, opacity: out}}>
      <TopBar f={f} />
      <Indicator f={f} pos={pos} />
      <Hero f={f} />
      {SERIES.map((s, i) => (s.series === 24 ? <IndiaCard key={i} i={i} f={f} /> : <SeriesCard key={i} i={i} f={f} />))}
      <Finale f={f} />
      <Table f={f} pos={pos} />
    </AbsoluteFill>
  );
};

// ------------------------------------------------------------------- chips and tags
export const Chip: React.FC<{kind: 'actual' | 'if' | 'stakes'; children: React.ReactNode; style?: React.CSSProperties}> = ({kind, children, style}) => {
  const st: Record<string, React.CSSProperties> = {
    actual: {border: '2px solid rgba(255,255,255,0.55)', color: C.text, background: 'rgba(255,255,255,0.10)'},
    if: {border: `2px dashed ${C.saffron}`, color: C.saffron, background: 'rgba(255,153,51,0.08)'},
    stakes: {border: `2px solid ${C.red}`, color: C.red, background: 'rgba(240,82,91,0.10)'},
  };
  return (
    <span style={{display: 'inline-flex', alignItems: 'center', gap: 8, padding: '3px 12px', borderRadius: 8, fontFamily: F.head, fontWeight: 800, fontSize: 21, letterSpacing: 2, textTransform: 'uppercase', whiteSpace: 'nowrap', ...st[kind], ...style}}>
      {children}
    </span>
  );
};

const Skew: React.FC<{children: React.ReactNode; accent?: boolean}> = ({children, accent}) => (
  <div style={{background: accent ? C.saffron : 'rgba(255,255,255,0.08)', color: accent ? C.bg : C.text, fontFamily: F.head, fontWeight: 800, fontSize: 30, letterSpacing: 3, padding: '3px 20px', textTransform: 'uppercase', transform: 'skewX(-14deg)'}}>
    <div style={{transform: 'skewX(14deg)'}}>{children}</div>
  </div>
);

const TopBar: React.FC<{f: number}> = ({f}) => {
  const t = ramp(f, T_BAR, 18);
  return (
    <div style={{position: 'absolute', left: X, right: X, top: Y_TOP, height: 48, display: 'flex', alignItems: 'center', justifyContent: 'space-between', ...fade(t, -14)}}>
      <div style={{display: 'flex'}}><Skew accent>India</Skew><Skew>One road to the final</Skew></div>
      <Chip kind="if">One possible season · not a prediction</Chip>
    </div>
  );
};

// ------------------------------------------------------------- India's chance (sticky)
// where the number sits on its own at the start, relative to its place in the panel
const HERO_DX = 164;
const HERO_DY = 366;
const HERO_SCALE = 2.3;

const Indicator: React.FC<{f: number; pos: number}> = ({f, pos}) => {
  const chrome = ramp(f, CHROME, 22);
  const hero = 1 - ramp(f, FLY, FLY_DUR);
  const k0 = Math.floor(pos + 1e-9);
  const fr = pos - k0;
  const a = STEPS[k0];
  const b = STEPS[Math.min(k0 + 1, STEPS.length - 1)];
  // numbers switch between exact engine values (never a tweened, uncomputed probability)
  const v = fr < 0.5 ? a.india : b.india;
  const numIn = f < OPEN ? ramp(f, 16, 20) : 1;
  const qualified = pos >= STEPS.length - 1 - 1e-3 && STEPS[STEPS.length - 1].india >= 0.9995;
  // a short pulse each time a result lands
  const bump = SERIES.reduce((m, s, i) => {
    const e = START[i] + applyAt(s) + MOVE;
    return Math.max(m, interpolate(f, [e - 8, e, e + 14], [0, 1, 0], cl));
  }, 0);
  const sub = pos < 1e-3 ? 'Model estimate · 26 Dec' : qualified ? 'In this season' : 'After the results so far';
  const sc = (1 + 0.07 * bump) * (0.85 + 0.15 * numIn) * (1 + (HERO_SCALE - 1) * hero);
  return (
    <div style={{position: 'absolute', left: X, right: X, top: Y_IND, height: H_IND}}>
      <div style={{position: 'absolute', inset: 0, borderRadius: 22, background: `linear-gradient(180deg, ${C.panel2}, ${C.panel})`, border: `1px solid ${C.line}`, borderLeft: `8px solid ${qualified ? C.green : C.india}`, boxShadow: '0 18px 40px rgba(0,0,0,0.35)', opacity: chrome}} />
      <div style={{position: 'relative', height: '100%', boxSizing: 'border-box', padding: '17px 27px 17px 34px', display: 'flex', flexDirection: 'column'}}>
        <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline', opacity: chrome}}>
          <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 28, letterSpacing: 2, textTransform: 'uppercase'}}>
            <Flag code="IND" h={22} style={{marginRight: 12, verticalAlign: -2}} />
            India's chance of reaching the final
          </span>
          <span style={{fontSize: 21, color: C.dim}}>{sub}</span>
        </div>
        <div style={{flex: 1, display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
          <div style={{fontFamily: F.head, fontWeight: 800, fontSize: qualified ? 96 : 122, lineHeight: 1, color: qualified ? C.green : C.india, fontVariantNumeric: 'tabular-nums', transform: `translate(${HERO_DX * hero}px, ${HERO_DY * hero}px) scale(${sc})`, opacity: numIn, transformOrigin: 'left center', width: 430, textShadow: `0 0 60px rgba(47,128,255,${0.5 * hero})`}}>
            {qualified ? 'QUALIFIED' : `${(v * 100).toFixed(1)}%`}
          </div>
          <Spark pos={f < OPEN ? 0 : pos} show={ramp(f, CHROME + 6, 20)} />
        </div>
      </div>
    </div>
  );
};

const Spark: React.FC<{pos: number; show: number}> = ({pos, show}) => {
  const W = 440;
  const H = 80;
  const n = STEPS.length - 1;
  const pts = STEPS.map((s, i) => [(i / n) * W, H - s.india * H] as const);
  const k0 = Math.floor(pos + 1e-9);
  const vis = pts.slice(0, k0 + 1);
  if (pos > k0 && k0 + 1 < pts.length) {
    const [px, py] = pts[k0];
    const [x, y] = pts[k0 + 1];
    const fr = pos - k0;
    vis.push([px + (x - px) * fr, py + (y - py) * fr]);
  }
  const d = vis.map(([x, y], i) => `${i === 0 ? 'M' : 'L'}${x},${y}`).join(' ');
  const [hx, hy] = vis[vis.length - 1];
  return (
    <svg width={W + 20} height={H + 34} style={{overflow: 'visible', opacity: show}}>
      <g transform="translate(10,6)">
        <line x1={0} x2={W} y1={0} y2={0} stroke="rgba(43,196,138,0.45)" strokeDasharray="6 6" />
        <text x={0} y={16} fill={C.green} fontSize={15} fontFamily="Inter, sans-serif" fontWeight={700}>100%</text>
        <line x1={0} x2={W} y1={H} y2={H} stroke="rgba(255,255,255,0.14)" />
        {pts.map(([x], i) => <circle key={i} cx={x} cy={H} r={3} fill={i <= pos + 1e-6 ? C.dim : 'rgba(255,255,255,0.15)'} />)}
        <path d={d} stroke={C.india} strokeWidth={5} fill="none" strokeLinejoin="round" strokeLinecap="round" />
        <circle cx={hx} cy={hy} r={8} fill={C.india} stroke="#fff" strokeWidth={2.5} />
        <text x={0} y={H + 24} fill={C.faint} fontSize={16} fontFamily="Inter, sans-serif" fontWeight={700}>26 DEC</text>
        <text x={W} y={H + 24} fill={C.faint} fontSize={16} textAnchor="end" fontFamily="Inter, sans-serif" fontWeight={700}>MARCH</text>
      </g>
    </svg>
  );
};

// ------------------------------------------------------------------------ the hook
/** The opening: one question and one number (the number itself is the India indicator's). */
const Hero: React.FC<{f: number}> = ({f}) => {
  const o = 1 - ramp(f, HERO_OUT, 14);
  if (o <= 0) return null;
  const line: React.CSSProperties = {position: 'absolute', left: 0, right: 0, display: 'flex', justifyContent: 'center', alignItems: 'center', textAlign: 'center'};
  return (
    <div style={{position: 'absolute', left: X, right: X, top: 0, bottom: 0, opacity: o}}>
      <div style={{...line, top: 372, gap: 16, ...fade(ramp(f, 6, 16), 20)}}>
        <Flag code="IND" h={36} />
        <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 46, letterSpacing: 2, textTransform: 'uppercase'}}>India's chance of reaching the WTC final</span>
      </div>
      <div style={{...line, top: 778, fontSize: 26, fontWeight: 600, letterSpacing: 2, color: C.dim, textTransform: 'uppercase', ...fade(ramp(f, 40, 14), 12)}}>
        Model estimate · {data.meta.forecastDate}
      </div>
      <div style={{...line, top: 886, fontFamily: F.head, fontWeight: 800, fontSize: 80, lineHeight: 0.98, textTransform: 'uppercase', color: C.saffron, ...fade(ramp(f, 58, 16), 26)}}>
        <span>But what exactly<br />needs to happen?</span>
      </div>
    </div>
  );
};

// ---------------------------------------------------------------- a series result card
const useCard = (i: number, f: number) => {
  const lf = f - START[i];
  const dur = DUR[SERIES[i].series!];
  const on = lf >= -1 && lf <= dur + 1;
  const tIn = ramp(lf, 0, 16);
  const tOut = ramp(lf, dur - 12, 12);
  const style: React.CSSProperties = {
    position: 'absolute', left: X, right: X, top: Y_STAGE, height: H_STAGE, boxSizing: 'border-box',
    opacity: tIn * (1 - tOut), transform: `translateX(${(1 - tIn) * 90 - tOut * 90}px)`,
  };
  return {lf, on, style};
};

const CardShell: React.FC<{s: JStep; i: number; style: React.CSSProperties; children: React.ReactNode; tag?: string}> = ({s, i, style, children, tag}) => (
  <div style={style}>
    <div style={{height: '100%', boxSizing: 'border-box', padding: '20px 28px', borderRadius: 22, background: 'linear-gradient(180deg, rgba(19,37,63,0.92), rgba(13,27,48,0.92))', border: `1px solid ${C.line}`, borderTop: `6px solid ${TEAM[s.home!]}`}}>
      <div style={{display: 'flex', justifyContent: 'space-between', fontSize: 23, fontWeight: 700, color: C.dim, letterSpacing: 1}}>
        <span>{tag ?? dateText(s).toUpperCase()}</span>
        <span style={{color: C.faint}}>SERIES {i + 1} OF {SERIES.length}</span>
      </div>
      <div style={{display: 'flex', alignItems: 'center', gap: 16, marginTop: 8}}>
        <Flag code={s.home!} h={46} />
        <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 56, lineHeight: 1, textTransform: 'uppercase'}}>
          {NAME[s.home!]} <span style={{color: C.dim, fontSize: 40}}>v</span> {NAME[s.away!]}
        </span>
        <Flag code={s.away!} h={46} />
      </div>
      {children}
    </div>
  </div>
);

const Why: React.FC<{i: number; text: string; t: number}> = ({i, text, t}) => {
  const d = delta(i);
  const up = d > 1e-9;
  const down = d < -1e-9;
  const move = `${pct(STEPS[i].india)} → ${SERIES[i].india >= 0.9995 ? 'qualified' : pct(SERIES[i].india)}`;
  const col = up ? C.green : down ? C.red : C.dim;
  return (
    <div style={{marginTop: 16, padding: '12px 18px', borderRadius: 14, background: up ? 'rgba(43,196,138,0.10)' : down ? 'rgba(240,82,91,0.10)' : 'rgba(255,255,255,0.05)', borderLeft: `6px solid ${col}`, ...fade(t, 16)}}>
      <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 24, letterSpacing: 2, color: col}}>
        {up ? `▲ HELPS INDIA · ${move}` : down ? `▼ HURTS INDIA · ${move}` : `● NO CHANGE FOR INDIA · STILL ${pct(SERIES[i].india)}`}
      </div>
      <div style={{fontSize: 27, lineHeight: 1.3, marginTop: 4}}>{text}</div>
    </div>
  );
};

const SeriesCard: React.FC<{i: number; f: number}> = ({i, f}) => {
  const s = SERIES[i];
  const {lf, on, style} = useCard(i, f);
  if (!on) return null;
  const ap = applyAt(s);
  const last = i === SERIES.length - 1;
  const c = s.contrast;
  const ifAt = last ? 44 : s.minor ? 6 : 18;
  return (
    <CardShell s={s} i={i} style={style} tag={s.minor ? `MEANWHILE · ${dateText(s).toUpperCase()}` : undefined}>
      {s.scoreBefore && (
        <div style={{display: 'flex', alignItems: 'center', gap: 14, marginTop: 16, ...fade(ramp(lf, 6, 14), 12)}}>
          <Chip kind="actual">● Played</Chip>
          <span style={{fontSize: 31, fontWeight: 600}}>{s.scoreBefore}</span>
        </div>
      )}
      {last && c && (
        <div style={{display: 'flex', alignItems: 'center', gap: 14, marginTop: 16, ...fade(ramp(lf, 14, 14), 12)}}>
          <Chip kind="stakes">The stakes</Chip>
          <span style={{fontSize: 29, fontWeight: 600}}>{c.label}? India {c.india === 0 ? 'are out (0%)' : `drop to ${pct(c.india)}`}</span>
        </div>
      )}
      <div style={{marginTop: 16, ...fade(ramp(lf, ifAt, 16), 16)}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
          <Chip kind="if">What if</Chip>
          {s.scoreBefore && <span style={{fontSize: 23, color: C.dim}}>Full series: {s.seriesResult}</span>}
        </div>
        <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 52, lineHeight: 1.02, textTransform: 'uppercase', marginTop: 6}}>{s.result}</div>
      </div>
      <Why i={i} text={s.why ?? ''} t={ramp(lf, ap + MOVE - 4, 16)} />
      {c && !last && (
        <div style={{marginTop: 12, fontSize: 25, color: C.dim, ...fade(ramp(lf, ap + MOVE + 34, 16), 10)}}>
          {delta(i) >= 0 ? 'The other way round' : 'Best case instead'}: <b style={{color: C.text}}>{c.label}</b> → India {pct(c.india)}
        </div>
      )}
    </CardShell>
  );
};

// ---------------------------------------------- India v Australia: what India control
const LADDER = data.indiaResults.filter((r) => r.id !== 'worse'); // conditional on India's series result only, forecast 26 Dec
const CHOSEN = LADDER.findIndex((r) => r.id === J.indiaResult);
const LADDER_LABEL: Record<string, string> = {
  '5W': 'Win 5-0', '4W 1D': 'Win 4, draw 1', '4W 1L': 'Win 4-1', '3W 2D': 'Win 3, draw 2',
  '3W 1D 1L': 'Win 3, draw 1, lose 1', worse: 'Anything worse',
};
const COLLAPSE = 196; // the ladder folds down to the chosen result

const IndiaCard: React.FC<{i: number; f: number}> = ({i, f}) => {
  const s = SERIES[i];
  const {lf, on, style} = useCard(i, f);
  if (!on) return null;
  const ap = applyAt(s);
  const fold = ramp(lf, COLLAPSE, 22);
  const phaseB = ramp(lf, COLLAPSE + 14, 16);
  const herePct = s.india;
  const fromToday = LADDER[CHOSEN].qualifyIfPath;
  return (
    <CardShell s={s} i={i} style={style} tag={`${dateText(s).toUpperCase()} · 5 TESTS IN INDIA`}>
      <div style={{marginTop: 12, opacity: 1 - fold, height: 34 * (1 - fold), overflow: 'hidden', ...fade(ramp(lf, 8, 14), 10)}}>
        <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 28, letterSpacing: 2, color: C.saffron}}>WHAT INDIA CONTROL</span>
        <span style={{fontSize: 22, color: C.dim}}> · chance of the final for each series result (26 Dec forecast)</span>
      </div>
      <div style={{marginTop: 6}}>
        {LADDER.map((r, k) => {
          const chosen = k === CHOSEN;
          const t = ramp(lf, 18 + k * 12, 14);
          const g = ramp(lf, 26 + k * 12, 30);
          const h = chosen ? 46 : 40 * (1 - fold);
          const p = r.qualifyIfPath;
          return (
            <div key={r.id} style={{height: h, overflow: 'hidden', opacity: t * (chosen ? 1 : 1 - fold), display: 'flex', alignItems: 'center', gap: 16, marginBottom: chosen || fold < 1 ? 2 : 0, padding: '0 12px', borderRadius: 10, background: chosen && lf > COLLAPSE - 30 ? 'rgba(255,153,51,0.12)' : 'transparent', border: chosen && lf > COLLAPSE - 30 ? `2px solid rgba(255,153,51,${0.6 * ramp(lf, COLLAPSE - 30, 14)})` : '2px solid transparent', boxSizing: 'border-box'}}>
              <span style={{fontFamily: F.head, fontWeight: 700, fontSize: 31, width: 330, textTransform: 'uppercase'}}>{LADDER_LABEL[r.id] ?? r.label}</span>
              <div style={{flex: 1, height: 20, background: 'rgba(255,255,255,0.06)', borderRadius: 6, overflow: 'hidden'}}>
                <div style={{width: `${p * 100 * g}%`, height: '100%', background: p >= 0.2 ? C.india : p >= 0.02 ? '#5E8FD6' : C.faint}} />
              </div>
              <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 38, width: 96, textAlign: 'right', fontVariantNumeric: 'tabular-nums'}}>{p < 0.001 ? '<0.1%' : `${Math.round(p * 100)}%`}</span>
              <span style={{fontSize: 19, color: C.dim, width: 118, whiteSpace: 'nowrap', opacity: chosen ? phaseB : 0}}>from 26 Dec</span>
            </div>
          );
        })}
      </div>
      {/* phase A: the context */}
      <div style={{position: 'absolute', left: 28, right: 28, bottom: 20, opacity: 1 - phaseB}}>
        <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 34, textTransform: 'uppercase', color: C.saffron, ...fade(ramp(lf, 100, 14), 12)}}>
          Even 5-0 isn't a guarantee.
        </div>
        <div style={{display: 'flex', alignItems: 'center', gap: 12, marginTop: 6, fontSize: 25, lineHeight: 1.3, ...fade(ramp(lf, 128, 14), 12)}}>
          <Flag code="AUS" h={26} />
          <span>Australia can't finish above India if India win four or more.</span>
        </div>
      </div>
      {/* phase B: this season's result */}
      {lf > COLLAPSE && (
        <div style={{position: 'absolute', left: 28, right: 28, top: 198, opacity: phaseB}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 14}}>
            <Chip kind="if">What if</Chip>
            <span style={{fontSize: 23, color: C.dim}}>India's most likely way to qualify</span>
          </div>
          <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 52, lineHeight: 1.02, textTransform: 'uppercase', marginTop: 6}}>{s.result}</div>
          <Why i={i} text={s.why ?? ''} t={ramp(lf, ap + MOVE - 4, 16)} />
          <div style={{marginTop: 10, fontSize: 24, color: C.dim, ...fade(ramp(lf, ap + MOVE + 40, 16), 10)}}>
            {pct(herePct)} here v {Math.round(fromToday * 100)}% on 26 Dec: the earlier results in this season help India.
          </div>
        </div>
      )}
    </CardShell>
  );
};

// ------------------------------------------------------------------------ the finale
const Finale: React.FC<{f: number}> = ({f}) => {
  const lf = f - FINALE_START;
  if (lf < 0) return null;
  const [a, b] = J.finalTopTwo.includes('IND') ? (['IND', J.finalTopTwo.find((c) => c !== 'IND')!] as Code[]) : (J.finalTopTwo as Code[]);
  const end = STEPS[STEPS.length - 1].table;
  const ind = end.find((r) => r.code === 'IND')!;
  const third = end[2];
  const odds = Math.round(1 / J.probabilityOfThisExactSeason / 1000) * 1000;
  return (
    <div style={{position: 'absolute', left: X, right: X, top: Y_STAGE, height: H_STAGE, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 18, ...fade(ramp(lf, 0, 16), 30)}}>
        <Flag code={a} h={60} />
        <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 50, color: C.dim}}>v</span>
        <Flag code={b} h={60} />
        <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 40, letterSpacing: 2, color: C.dim, textTransform: 'uppercase'}}>in the final</span>
      </div>
      <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 96, lineHeight: 0.95, textTransform: 'uppercase', color: C.green, marginTop: 14, ...fade(ramp(lf, 4, 16), 30)}}>
        India are in.
      </div>
      <div style={{fontSize: 31, lineHeight: 1.3, marginTop: 18, ...fade(ramp(lf, 30, 16), 16)}}>
        {NAME[third.code]} finish just <b>{(ind.pct - third.pct).toFixed(2)} percentage points</b> behind India.
      </div>
      <div style={{marginTop: 18, padding: '14px 20px', borderRadius: 14, border: `2px dashed ${C.saffron}`, fontSize: 25, lineHeight: 1.35, color: C.dim, ...fade(ramp(lf, 56, 16), 12)}}>
        <b style={{color: C.saffron}}>One illustrative season, not a prediction.</b> This exact set of results has about a 1 in {odds.toLocaleString('en-US')} chance. Plenty of other roads lead to the final, and many more don't.
      </div>
      <div style={{marginTop: 22, fontFamily: F.head, fontWeight: 800, fontSize: 46, textTransform: 'uppercase', color: C.saffron, ...fade(ramp(lf, 108, 16), 16)}}>
        So which matches should you watch? →
      </div>
    </div>
  );
};

// ------------------------------------------------------------------ the live table
const ROW_H = 76;
const GAP = 8;
const CUT = 30;
const rowTop = (p: number) => 42 + p * (ROW_H + GAP) + CUT * Math.max(0, Math.min(1, p - 1));
const TEAMS4: Code[] = ['SA', 'NZ', 'AUS', 'IND'];
const RIVAL_TAG: Partial<Record<Code, {text: string; from: number}>> = {
  NZ: {text: "India's main rival", from: idxOf(21)},
  SA: {text: 'Front-runners', from: idxOf(22)},
  AUS: {text: "India's opponent", from: idxOf(24)},
};

const Table: React.FC<{f: number; pos: number}> = ({f, pos}) => {
  const k0 = Math.floor(pos + 1e-9);
  const fr = pos - k0;
  const a = STEPS[k0];
  const b = STEPS[Math.min(k0 + 1, STEPS.length - 1)];
  const order = (s: JStep) => s.table.map((r) => r.code);
  const val = (s: JStep, c: Code) => s.table.find((r) => r.code === c)!.pct;
  // the table is the real one until the first hypothetical result lands
  const j = ramp(f, START[0] + applyAt(SERIES[0]) - 8, 16);
  // which result's change to show next to the table (from when it lands until the next card)
  let shown = -1;
  SERIES.forEach((s, i) => {
    if (f >= START[i] + applyAt(s) && f < START[i] + DUR[s.series!] - 6) shown = i;
  });
  const cut = interpolate(f, [T_TAB + 24, T_TAB + 44], [0, 1], cl);
  return (
    <div style={{position: 'absolute', left: X, right: X, top: Y_TABLE, height: 420}}>
      <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center', height: 32, opacity: ramp(f, T_TAB - 4, 14)}}>
        <div style={{position: 'relative', fontFamily: F.head, fontWeight: 800, fontSize: 26, letterSpacing: 2, textTransform: 'uppercase'}}>
          <span style={{opacity: 1 - j}}>WTC table on 26 Dec</span>
          <span style={{opacity: j, position: 'absolute', left: 0, whiteSpace: 'nowrap', color: C.saffron}}>WTC table in this season</span>
        </div>
        <span style={{fontSize: 21, color: C.dim}}>Points percentage (PCT)</span>
      </div>
      {TEAMS4.map((c, n) => {
        const pa = order(a).indexOf(c);
        const pb = order(b).indexOf(c);
        const p = pa + (pb - pa) * fr;
        const v = val(a, c) + (val(b, c) - val(a, c)) * fr;
        const isInd = c === 'IND';
        const tIn = ramp(f, T_TAB + n * 6, 18);
        const tag = RIVAL_TAG[c];
        const tagT = tag && tag.from >= 0 ? ramp(f, START[tag.from] + 10, 16) : 0;
        const d = shown >= 0 ? val(SERIES[shown], c) - val(STEPS[shown], c) : 0;
        const dT = shown >= 0 ? ramp(f, START[shown] + applyAt(SERIES[shown]) + MOVE - 6, 12) : 0;
        const pulse = isInd ? interpolate(f, [T_TAB + 30, T_TAB + 44, T_TAB + 62], [0, 1, 0], cl) : 0;
        return (
          <div key={c} style={{position: 'absolute', left: 0, right: 0, top: rowTop(p), height: ROW_H, display: 'flex', alignItems: 'center', gap: 16, padding: '0 18px', borderRadius: 14, boxSizing: 'border-box', opacity: tIn, transform: `translateX(${(1 - tIn) * 60}px) scale(${1 + 0.02 * pulse})`, background: isInd ? 'linear-gradient(90deg, rgba(47,128,255,0.30), rgba(47,128,255,0.08))' : 'rgba(255,255,255,0.045)', border: isInd ? '2px solid rgba(47,128,255,0.75)' : '1px solid transparent'}}>
            <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 36, width: 26, color: C.dim}}>{Math.round(p) + 1}</span>
            <Flag code={c} h={36} />
            <div style={{width: 268}}>
              <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 38, lineHeight: 1, textTransform: 'uppercase'}}>{NAME[c]}</div>
              {tag && tagT > 0 && <div style={{fontSize: 17, fontWeight: 800, letterSpacing: 1.5, color: C.saffron, textTransform: 'uppercase', marginTop: 3, opacity: tagT}}>{tag.text}</div>}
            </div>
            <div style={{flex: 1, height: 14, background: 'rgba(255,255,255,0.06)', borderRadius: 7, overflow: 'hidden'}}>
              <div style={{width: `${Math.max(0, Math.min(1, (v - 40) / 40)) * 100 * ramp(f, T_TAB + 6 + n * 6, 30)}%`, height: '100%', background: TEAM[c], borderRadius: 7}} />
            </div>
            <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 42, width: 128, textAlign: 'right', fontVariantNumeric: 'tabular-nums'}}>{(fr < 0.5 ? val(a, c) : val(b, c)).toFixed(2)}%</span>
            <span style={{width: 92, textAlign: 'right', fontFamily: F.head, fontWeight: 800, fontSize: 26, color: d > 0 ? C.green : C.red, opacity: Math.abs(d) > 0.004 ? dT : 0}}>
              {d > 0 ? '▲' : '▼'}{Math.abs(d).toFixed(2)}
            </span>
          </div>
        );
      })}
      <div style={{position: 'absolute', left: 0, right: 0, top: rowTop(2) - CUT / 2 - GAP / 2 - 2, display: 'flex', alignItems: 'center', gap: 12, opacity: cut}}>
        <div style={{flex: 1, borderTop: `3px dashed ${C.saffron}`}} />
        <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 20, letterSpacing: 2.5, color: C.saffron}}>TOP 2 PLAY THE FINAL</span>
      </div>
    </div>
  );
};
