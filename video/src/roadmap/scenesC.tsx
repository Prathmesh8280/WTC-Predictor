import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {Flag} from './Flag';
import {C, Ball, Chapter, F, In, Panel, Scene, TEAM, Title, ease, useIn} from './kit';
import {data, NAME, pct, type Code} from './data';

// --------------------------------------------------------------- 7. Example season
const STEPS = data.example.steps.filter((s) => !s.minor);
const INTRO = 44;
const GAP = 46;
// 42px rows, plus a 20px second line under each series already under way
const ROWS_H = STEPS.slice(1).reduce((h, s) => h + 46 + (s.scoreBefore ? 20 : 0), 0);

export const Example: React.FC<{dur: number}> = ({dur}) => {
  const f = useCurrentFrame();
  // continuous "step position": 0 = today, k = after k-th result (with an eased move)
  const pos = STEPS.reduce((acc, _s, k) => {
    if (k === 0) return 0;
    const start = INTRO + (k - 1) * GAP;
    return acc + interpolate(f, [start, start + 22], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  }, 0);
  const k0 = Math.floor(pos);
  const frac = pos - k0;
  const a = STEPS[k0];
  const b = STEPS[Math.min(k0 + 1, STEPS.length - 1)];
  const india = a.india + (b.india - a.india) * frac;
  const locked = pos >= STEPS.length - 1.001 || india >= 0.9995;

  // table positions
  const order = (s: (typeof STEPS)[number]) => s.table.map((r) => r.code);
  const pctOf = (s: (typeof STEPS)[number], c: Code) => s.table.find((r) => r.code === c)!.pct;
  const teams: Code[] = ['SA', 'NZ', 'AUS', 'IND'];

  return (
    <Scene dur={dur}>
      <Chapter n="4" label="One road to the final" />
      <Title size={62}>What a 4-1 series win could look like</Title>
      <div style={{display: 'flex', gap: 22, marginTop: 26}}>
        <Panel accent={C.india} style={{flex: 1, padding: '20px 26px'}}>
          <div style={{fontSize: 24, color: C.dim, fontWeight: 600}}>India's chance after these results</div>
          <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 132, lineHeight: 1, color: locked ? C.green : C.india, fontVariantNumeric: 'tabular-nums'}}>
            {locked ? 'QUALIFIED' : `${(india * 100).toFixed(1)}%`}
          </div>
          <Spark pos={pos} />
        </Panel>
      </div>
      <div style={{marginTop: 16, display: 'flex', flexDirection: 'column', gap: 4, minHeight: ROWS_H}}>
        {STEPS.slice(1).map((s, i) => {
          const start = INTRO + i * GAP;
          const t = interpolate(f, [start, start + 14], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
          const prev = STEPS[i].india;
          const up = s.india >= prev;
          return (
            <div key={i} style={{opacity: t, transform: `translateX(${(1 - t) * 50}px)`}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 14, height: 42}}>
                <Flag code={s.home!} h={26} />
                <span style={{fontFamily: F.head, fontWeight: 700, fontSize: 30, width: 130}}>{s.home} v {s.away}</span>
                <span style={{fontSize: 27, fontWeight: 600, flex: 1}}>{s.result}</span>
                <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 32, color: up ? C.green : C.red}}>
                  {up ? '▲' : '▼'} {s.india >= 0.9995 ? 'India qualify' : pct(s.india)}
                </span>
              </div>
              {s.scoreBefore && (
                // series already under way: show the score so far and the full-series result
                <div style={{fontSize: 20, color: C.dim, marginLeft: 54, marginTop: -4, height: 24}}>
                  Series so far: {s.scoreBefore} → full series: {s.seriesResult}
                </div>
              )}
            </div>
          );
        })}
      </div>
      <div style={{position: 'relative', height: 4 * 64 + 30, marginTop: 26}}>
        {teams.map((c) => {
          const pa = order(a).indexOf(c);
          const pb = order(b).indexOf(c);
          const y = (pa + (pb - pa) * frac) * 64 + (pa + (pb - pa) * frac >= 2 ? 26 : 0);
          const v = pctOf(a, c) + (pctOf(b, c) - pctOf(a, c)) * frac;
          const isInd = c === 'IND';
          return (
            <div key={c} style={{position: 'absolute', left: 0, right: 0, top: y, height: 56, display: 'flex', alignItems: 'center', gap: 14, padding: '0 16px', borderRadius: 12, background: isInd ? 'rgba(47,128,255,0.22)' : 'rgba(255,255,255,0.04)', border: isInd ? '2px solid rgba(47,128,255,0.7)' : '1px solid transparent'}}>
              <Flag code={c} h={30} />
              <span style={{fontFamily: F.head, fontWeight: 700, fontSize: 32, width: 230, textTransform: 'uppercase'}}>{NAME[c]}</span>
              <div style={{flex: 1, height: 14, background: 'rgba(255,255,255,0.06)', borderRadius: 7}}>
                <div style={{width: `${((v - 40) / 40) * 100}%`, height: '100%', background: TEAM[c], borderRadius: 7}} />
              </div>
              <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 34, width: 120, textAlign: 'right', fontVariantNumeric: 'tabular-nums'}}>{v.toFixed(2)}%</span>
            </div>
          );
        })}
        <div style={{position: 'absolute', left: 0, right: 0, top: 2 * 64 - 2, borderTop: `3px dashed ${C.saffron}`}}>
          <span style={{position: 'absolute', right: 0, top: 0, fontSize: 18, fontWeight: 800, letterSpacing: 2, color: C.saffron}}>TOP 2</span>
        </div>
      </div>
      <div style={{flex: 1}} />
      <In delay={INTRO + (STEPS.length - 1) * GAP} style={{fontSize: 22, color: C.faint}}>
        An illustration, not a prediction: this exact season has about a 1 in {(Math.round(1 / data.example.probabilityOfThisExactSeason / 1000) * 1000).toLocaleString('en-US')} chance. Table shows points percentage so far.
      </In>
    </Scene>
  );
};

const Spark: React.FC<{pos: number}> = ({pos}) => {
  const W = 880;
  const H = 70;
  const n = STEPS.length - 1;
  const pts = STEPS.map((s, i) => [(i / n) * W, H - s.india * H] as const);
  const visible = pts.filter((_, i) => i <= Math.ceil(pos));
  const d = visible.map(([x, y], i) => {
    if (i === visible.length - 1 && i > 0 && i > pos) {
      const [px, py] = visible[i - 1];
      const fr = pos - (i - 1);
      return `L${px + (x - px) * fr},${py + (y - py) * fr}`;
    }
    return `${i === 0 ? 'M' : 'L'}${x},${y}`;
  }).join(' ');
  return (
    <svg width={W} height={H + 10} style={{marginTop: 8, overflow: 'visible'}}>
      <line x1={0} x2={W} y1={H} y2={H} stroke="rgba(255,255,255,0.12)" />
      <line x1={0} x2={W} y1={0} y2={0} stroke="rgba(43,196,138,0.35)" strokeDasharray="6 6" />
      <path d={d} stroke={C.india} strokeWidth={5} fill="none" strokeLinejoin="round" />
    </svg>
  );
};

// ---------------------------------------------------------------------- 8. Twist
export const Surprise: React.FC<{dur: number}> = ({dur}) => {
  const s = data.surprise;
  const ratio = Math.round(s.twoWinsThreeDraws.qualify / s.threeWinsTwoLosses.qualify);
  const cols = [
    {label: 'Win 3, lose 2', q: s.threeWinsTwoLosses.qualify, aus: s.threeWinsTwoLosses.ausAbove, color: C.red},
    {label: 'Win 2, draw 3', q: s.twoWinsThreeDraws.qualify, aus: s.twoWinsThreeDraws.ausAbove, color: C.green},
  ];
  return (
    <Scene dur={dur}>
      <Chapter label="The twist" />
      <Title size={84}>Same points. <span style={{color: C.saffron}}>{ratio}× the chance.</span></Title>
      <In delay={14} style={{marginTop: 18, fontSize: 30, color: C.dim}}>Two series results. Both leave India on {s.pct.toFixed(2)}%.</In>
      <div style={{display: 'flex', gap: 22, marginTop: 30}}>
        {cols.map((c, i) => (
          <In key={c.label} delay={30 + i * 24} style={{flex: 1}}>
            <Panel accent={c.color} style={{padding: '26px 26px'}}>
              <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 48, textTransform: 'uppercase'}}>{c.label}</div>
              <div style={{fontSize: 24, color: C.dim, marginTop: 6}}>India finish on {s.pct.toFixed(2)}%</div>
              <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 120, lineHeight: 1, marginTop: 14, color: c.color}}>{(c.q * 100).toFixed(c.q < 0.01 ? 2 : 1)}%</div>
              <div style={{fontSize: 24, color: C.dim}}>chance of the final</div>
              <div style={{marginTop: 18, paddingTop: 16, borderTop: `1px solid ${C.line}`, display: 'flex', alignItems: 'center', gap: 12, fontSize: 25}}>
                <Flag code="AUS" h={26} /> Australia above India: <b style={{fontFamily: F.head, fontSize: 36}}>{Math.round(c.aus * 100)}%</b>
              </div>
            </Panel>
          </In>
        ))}
      </div>
      <In delay={90} style={{marginTop: 30}}>
        <Panel style={{padding: '24px 30px', display: 'flex', gap: 22, alignItems: 'center'}}>
          <Flag code="AUS" h={56} />
          <div style={{fontSize: 32, lineHeight: 1.35}}>
            Why? Every India defeat hands <b>Australia</b> 12 points, and Australia are chasing the same final. A draw gives them only 4.
          </div>
        </Panel>
      </In>
      <In delay={130} style={{marginTop: 40, fontFamily: F.head, fontWeight: 700, fontSize: 52, lineHeight: 1, textTransform: 'uppercase', color: C.saffron}}>
        Defeats cost India twice: India lose points, Australia gain them.
      </In>
    </Scene>
  );
};

// ------------------------------------------------------------- 9. Behind the analysis
export const Behind: React.FC<{dur: number}> = ({dur}) => {
  const m = data.method;
  const tiles = [
    {big: `${m.historicalTests} Tests`, text: `Every Test between these nine teams since ${m.since}, from Cricsheet's open archive.`},
    {big: 'Match model', text: 'Team strength, home advantage and draw rate turn into win / draw / loss odds for each Test.'},
    {big: '129 million endings', text: `Every result combination of the 17 Tests, ranked by ICC rules and computed exactly. Cross-checked with ${m.monteCarloSeasons.toLocaleString('en-US')} simulations.`},
    {big: 'Honest limits', text: `Beats historical averages, but isn't clearly better than simple Elo ratings. Other sensible assumptions give India ${Math.round(m.range.low * 100)}–${Math.round(m.range.bootP95 * 100)}%.`},
  ];
  return (
    <Scene dur={dur}>
      <Chapter label="Behind the analysis" />
      <Title size={72}>How I built it</Title>
      <div style={{display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 20, marginTop: 30}}>
        {tiles.map((t, i) => (
          <In key={t.big} delay={18 + i * 16}>
            <Panel accent={i === 3 ? C.saffron : C.india} style={{padding: '24px 24px', height: 330, boxSizing: 'border-box'}}>
              <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 52, lineHeight: 1, textTransform: 'uppercase'}}>{t.big}</div>
              <div style={{fontSize: 27, color: C.dim, marginTop: 14, lineHeight: 1.4}}>{t.text}</div>
            </Panel>
          </In>
        ))}
      </div>
      <div style={{flex: 1}} />
      <In delay={100}>
        <Panel style={{padding: '22px 28px', fontSize: 29, lineHeight: 1.4}}>
          Simulation noise: <b>±0.1 points</b>. Uncertainty in the model itself: <b>about ±4 points</b>.
          <span style={{color: C.dim}}> More simulations wouldn't make the forecast more accurate.</span>
        </Panel>
      </In>
    </Scene>
  );
};

// ------------------------------------------------------------------------- 10. Close
export const Close: React.FC<{dur: number}> = ({dur}) => {
  const f = useCurrentFrame();
  const lines = [
    {n: '1', t: 'India win at least 4 of 5 against Australia'},
    {n: '2', t: 'Cheer for whoever plays New Zealand'},
    {n: '3', t: 'Hope South Africa slip v England or Sri Lanka'},
  ];
  return (
    <Scene dur={dur}>
      <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
        <Chapter label="The roadmap" />
        <Ball size={96} spin={f * 5} />
      </div>
      <div style={{marginTop: 40, display: 'flex', flexDirection: 'column', gap: 34}}>
        {lines.map((l, i) => (
          <In key={l.n} delay={10 + i * 16} x={60} y={0}>
            <div style={{display: 'flex', alignItems: 'center', gap: 26}}>
              <div style={{width: 96, height: 96, borderRadius: 48, background: C.saffron, color: C.bg, display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: F.head, fontWeight: 800, fontSize: 62, flexShrink: 0}}>{l.n}</div>
              <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 68, lineHeight: 0.98, textTransform: 'uppercase', flex: 1}}>{l.t}</div>
            </div>
          </In>
        ))}
      </div>
      <In delay={58} style={{marginTop: 44}}>
        <Panel style={{padding: '22px 26px'}}>
          <div style={{fontSize: 22, letterSpacing: 2, fontWeight: 700, color: C.dim}}>YOUR TEAMS UNTIL MARCH</div>
          <div style={{display: 'flex', justifyContent: 'space-between', marginTop: 14}}>
            {(['IND', 'SL', 'PAK', 'AUS', 'ENG'] as const).map((c) => (
              <div key={c} style={{display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8}}>
                <Flag code={c} h={48} />
                <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 30}}>{c === 'AUS' ? 'AUS*' : c}</span>
              </div>
            ))}
          </div>
          <div style={{fontSize: 19, color: C.faint, marginTop: 8}}>*v New Zealand only. Against India, obviously not.</div>
        </Panel>
      </In>
      <div style={{flex: 1}} />
      <In delay={70} style={{fontFamily: F.head, fontWeight: 700, fontSize: 48, textTransform: 'uppercase', color: C.saffron}}>
        Which result are you watching most?
      </In>
      <In delay={80} style={{marginTop: 22, fontSize: 24, color: C.dim, lineHeight: 1.45}}>
        Model estimates, not certainties. Forecast {data.meta.forecastDate}, {data.meta.forecastNote}; assumes no further penalty points.
      </In>
      <In delay={90} style={{marginTop: 16, fontSize: 28, fontWeight: 700}}>
        Code & data: <span style={{color: C.india}}>{data.meta.repoUrl}</span>
      </In>
    </Scene>
  );
};
