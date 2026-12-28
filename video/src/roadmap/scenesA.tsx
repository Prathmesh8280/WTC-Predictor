import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Flag} from './Flag';
import {C, Ball, Chapter, Count, F, In, Panel, Scene, TEAM, Title, useIn, usePop} from './kit';
import {data, NAME, pct} from './data';

// ------------------------------------------------------------------------- 1. Hook
export const Hook: React.FC<{dur: number}> = ({dur}) => {
  const f = useCurrentFrame();
  const pop = usePop(46);
  return (
    <Scene dur={dur} pad="110px 72px 120px">
      <div style={{display: 'flex', alignItems: 'center', gap: 22}}>
        <In delay={0} x={-30} y={0}>
          <Flag code="IND" h={58} />
        </In>
        <In delay={6} y={0} style={{fontFamily: F.head, fontSize: 34, fontWeight: 700, letterSpacing: 4, color: C.saffron, textTransform: 'uppercase'}}>
          A fan's data-driven roadmap
        </In>
      </div>
      <div style={{flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center'}}>
      <In delay={10} style={{fontSize: 48, fontWeight: 500, color: C.dim, lineHeight: 1.3}}>
        A slow weekend. One question I couldn't shake:
      </In>
      <div style={{marginTop: 34, transform: `scale(${0.92 + 0.08 * pop})`, transformOrigin: 'left center', opacity: Math.min(1, pop * 1.4)}}>
        <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 142, lineHeight: 0.92, textTransform: 'uppercase'}}>
          Can India still reach the <span style={{color: C.saffron}}>WTC final?</span>
        </div>
      </div>
      </div>
      <div style={{display: 'flex', alignItems: 'flex-end', justifyContent: 'space-between', gap: 24}}>
        <In delay={96} style={{fontSize: 46, fontWeight: 600, lineHeight: 1.25, maxWidth: 700}}>
          Instead of just hoping, I built a model to find out.
        </In>
        <Ball size={170} spin={f * 4} style={{opacity: useIn(30, 20), transform: `translateX(${(1 - useIn(30, 30)) * 200}px) rotate(${f * 2}deg)`}} />
      </div>
    </Scene>
  );
};

// ------------------------------------------------------------------------ 2. Today
export const Today: React.FC<{dur: number}> = ({dur}) => {
  const rows = data.standings;
  const max = 80;
  const p = data.baseline.IND ?? 0;
  const tCount = useIn(140, 40);
  return (
    <Scene dur={dur}>
      <Chapter label="Where things stand" />
      <Title size={70}>India are 4th. Only the top two reach the final.</Title>
      <div style={{marginTop: 40, display: 'flex', flexDirection: 'column', gap: 12}}>
        {rows.map((r, i) => (
          <React.Fragment key={r.code}>
            <StandingRow i={i} code={r.code} pct={r.pct} max={max} played={r.played} />
            {i === 1 && <CutLine delay={70} />}
          </React.Fragment>
        ))}
      </div>
      <div style={{flex: 1}} />
      <In delay={130}>
        <Panel accent={C.india} style={{padding: '30px 36px', display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
          <div style={{maxWidth: 520}}>
            <div style={{fontFamily: F.head, fontSize: 40, fontWeight: 700, textTransform: 'uppercase', lineHeight: 1.05}}>
              India's estimated chance of reaching the final
            </div>
            <div style={{marginTop: 12, fontSize: 25, color: C.dim, lineHeight: 1.35}}>
              About 1 in 10. A model estimate on {data.meta.forecastDate}, {data.meta.forecastNote}.
            </div>
          </div>
          <Count value={p} t={tCount} fmt={(v) => pct(v)} style={{fontFamily: F.head, fontWeight: 800, fontSize: 150, color: C.india, lineHeight: 1}} />
        </Panel>
      </In>
      <In delay={150} style={{marginTop: 18, fontSize: 24, color: C.faint}}>
        Already out: Bangladesh, Pakistan, Sri Lanka, West Indies
      </In>
    </Scene>
  );
};

const StandingRow: React.FC<{i: number; code: keyof typeof NAME; pct: number; max: number; played: number}> = ({i, code, pct: v, max, played}) => {
  const t = useIn(18 + i * 8, 22);
  const bar = useIn(30 + i * 8, 34);
  const isInd = code === 'IND';
  return (
    <div
      style={{
        opacity: t, transform: `translateX(${(1 - t) * 60}px)`,
        display: 'flex', alignItems: 'center', gap: 20, height: 92, padding: '0 22px', borderRadius: 16,
        background: isInd ? 'linear-gradient(90deg, rgba(47,128,255,0.28), rgba(47,128,255,0.06))' : 'rgba(255,255,255,0.04)',
        border: isInd ? '2px solid rgba(47,128,255,0.7)' : '1px solid transparent',
      }}
    >
      <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 44, width: 34, color: C.dim}}>{i + 1}</div>
      <Flag code={code} h={42} />
      <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 46, width: 270, textTransform: 'uppercase'}}>{NAME[code]}</div>
      <div style={{flex: 1, height: 18, background: 'rgba(255,255,255,0.06)', borderRadius: 9, overflow: 'hidden'}}>
        <div style={{width: `${(v / max) * 100 * bar}%`, height: '100%', background: TEAM[code], borderRadius: 9}} />
      </div>
      <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 48, width: 150, textAlign: 'right', fontVariantNumeric: 'tabular-nums'}}>{v.toFixed(2)}%</div>
    </div>
  );
};

const CutLine: React.FC<{delay: number}> = ({delay}) => {
  const t = useIn(delay, 20);
  return (
    <div style={{display: 'flex', alignItems: 'center', gap: 14, margin: '2px 0', opacity: t}}>
      <div style={{flex: t, height: 0, borderTop: `3px dashed ${C.saffron}`}} />
      <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 28, letterSpacing: 3, color: C.saffron, whiteSpace: 'nowrap'}}>TOP 2 PLAY THE FINAL</div>
    </div>
  );
};

// --------------------------------------------------------------- 3. India's results
export const OwnResults: React.FC<{dur: number}> = ({dur}) => {
  const rows = data.indiaResults;
  const worse = rows[rows.length - 1];
  return (
    <Scene dur={dur}>
      <Chapter n="1" label="What India control" />
      <Title size={68}>Five home Tests against Australia decide almost everything</Title>
      <In delay={16} style={{marginTop: 22, fontSize: 28, color: C.dim}}>
        India's chance of reaching the final <b style={{color: C.text}}>if</b> the series ends like this
      </In>
      <div style={{marginTop: 26, display: 'flex', flexDirection: 'column', gap: 14}}>
        {rows.map((r, i) => (
          <ResultRow key={r.id} i={i} label={r.label} finish={r.indiaPct} p={r.qualifyIfPath} />
        ))}
      </div>
      <div style={{flex: 1}} />
      <In delay={200}>
        <Panel accent={C.saffron} style={{padding: '24px 30px', fontSize: 34, fontWeight: 600, lineHeight: 1.3}}>
          Even a 5-0 sweep is <span style={{color: C.saffron}}>not a guarantee</span>: India would still need New Zealand or South Africa to slip.
        </Panel>
      </In>
      <In delay={220} style={{marginTop: 14, fontSize: 23, color: C.faint}}>
        The single most likely outcome ({pct(worse.pathProbability, 0)}) is &quot;anything worse&quot;, and then the door all but closes.
      </In>
    </Scene>
  );
};

const ResultRow: React.FC<{i: number; label: string; finish: number | null; p: number}> = ({i, label, finish, p}) => {
  const t = useIn(26 + i * 16, 18);
  const g = useIn(36 + i * 16, 36);
  const best = i === 0;
  const color = p >= 0.25 ? C.india : p >= 0.02 ? '#5E8FD6' : C.faint;
  return (
    <div style={{opacity: t, transform: `translateY(${(1 - t) * 20}px)`, display: 'flex', alignItems: 'center', gap: 18, height: 90, padding: '0 22px', borderRadius: 16, background: best ? 'rgba(255,153,51,0.10)' : 'rgba(255,255,255,0.04)', border: best ? '2px solid rgba(255,153,51,0.55)' : '1px solid transparent'}}>
      <div style={{width: 330}}>
        <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 42, textTransform: 'uppercase', lineHeight: 1}}>{label}</div>
        <div style={{fontSize: 21, color: C.dim, marginTop: 4}}>{finish !== null ? `India finish on ${finish.toFixed(2)}%` : `India finish on ${data.surprise.pct.toFixed(2)}% or less`}</div>
      </div>
      <div style={{flex: 1, height: 34, background: 'rgba(255,255,255,0.06)', borderRadius: 8, overflow: 'hidden'}}>
        <div style={{width: `${p * 100 * g}%`, height: '100%', background: color, borderRadius: 8}} />
      </div>
      <div style={{width: 160, textAlign: 'right', fontFamily: F.head, fontWeight: 800, fontSize: 56, color: p > 0.01 ? C.text : C.dim, fontVariantNumeric: 'tabular-nums'}}>
        {p < 0.001 ? '<0.1%' : `${Math.round(p * 100 * g)}%`}
      </div>
    </div>
  );
};

