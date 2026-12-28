import React from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';
import {Flag} from '../roadmap/Flag';
import {C, F, TEAM, ease} from '../roadmap/kit';
import {data, NAME, pct, shortDate, type Code} from '../roadmap/data';
import {Chip} from './Story';

/** The Indian fan's watch list: two pages of three fixtures, most important first. */
export const PAGE = 240;
export const WATCH_FRAMES = 2 * PAGE;

const cl = {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'} as const;
const ramp = (f: number, a: number, d = 18) => interpolate(f, [a, a + d], [0, 1], {...cl, easing: ease});

type Fx = (typeof data.fixtures)[number];
const FX = data.fixtures.filter((f) => f.support !== null); // ordered by importance to India
const MINOR = data.fixtures.filter((f) => f.support === null);

const dateText = (f: Fx) => {
  if (!f.datesConfirmed) return 'March · dates TBC';
  if (f.tests > 2) return `${shortDate(f.dates[0])} – ${shortDate(f.dates[f.dates.length - 1])}`;
  const [a, b] = f.dates.map(shortDate);
  return a.split(' ')[1] === b.split(' ')[1] ? `${a.split(' ')[0]} & ${b}` : `${a} & ${b}`;
};
const scoreSoFar = (f: Fx) => {
  const {homeWins: h, awayWins: a, draws: d} = f.playedSoFar;
  const lead = h > a ? `${f.home} lead ${h}-${a}` : a > h ? `${f.away} lead ${a}-${h}` : `Level ${h}-${a}`;
  return lead + (d ? ` (${d} drawn)` : '');
};

export const Watch: React.FC = () => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 10, WATCH_FRAMES - 10, WATCH_FRAMES], [0, 1, 1, 0], cl);
  const page = f < PAGE ? 0 : 1;
  const lf = f - page * PAGE;
  const cards = FX.slice(page * 3, page * 3 + 3);
  return (
    <AbsoluteFill style={{opacity: o, padding: '44px 56px 110px', fontFamily: F.body, color: C.text, display: 'flex', flexDirection: 'column'}}>
      <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between', opacity: ramp(f, 0, 14)}}>
        <div style={{display: 'flex'}}>
          <div style={{background: C.saffron, color: C.bg, fontFamily: F.head, fontWeight: 800, fontSize: 30, letterSpacing: 3, padding: '3px 20px', transform: 'skewX(-14deg)'}}><div style={{transform: 'skewX(14deg)'}}>YOUR WATCH LIST</div></div>
          <div style={{background: 'rgba(255,255,255,0.08)', fontFamily: F.head, fontWeight: 800, fontSize: 30, letterSpacing: 3, padding: '3px 20px', transform: 'skewX(-14deg)'}}><div style={{transform: 'skewX(14deg)'}}>{page + 1} / 2</div></div>
        </div>
        <span style={{fontSize: 22, color: C.dim}}>Most important first</span>
      </div>
      <div style={{marginTop: 18, fontFamily: F.head, fontWeight: 800, fontSize: 64, lineHeight: 0.98, textTransform: 'uppercase', whiteSpace: 'nowrap', opacity: ramp(f, 4, 16)}}>
        Who should Indian fans cheer for?
      </div>
      <div style={{marginTop: 10, fontSize: 24, color: C.dim, opacity: ramp(f, 12, 16)}}>
        India's chance of the final if <b style={{color: C.text}}>one Test</b> goes each way ({pct(data.baseline.IND ?? 0)} on 26 Dec)
      </div>
      <div style={{marginTop: 24, display: 'flex', flexDirection: 'column', gap: 20}}>
        {cards.map((fx, k) => (
          <Card key={fx.series} fx={fx} rank={page * 3 + k + 1} lf={lf} k={k} />
        ))}
      </div>
      {page === 1 && MINOR.length > 0 && (
        <div style={{marginTop: 16, fontSize: 23, color: C.faint, opacity: ramp(lf, 110, 16)}}>
          {MINOR.map((m) => `${NAME[m.home]} v ${NAME[m.away]} (${dateText(m)})`).join(', ')}: no result there moves India's chance.
        </div>
      )}
    </AbsoluteFill>
  );
};

const Card: React.FC<{fx: Fx; rank: number; lf: number; k: number}> = ({fx, rank, lf, k}) => {
  const d = 14 + k * 26;
  const t = ramp(lf, d, 18);
  const tOut = ramp(lf, PAGE - 14, 12);
  const sup = fx.support as Code;
  const other = (sup === fx.home ? fx.away : fx.home) as Code;
  const pSup = fx.indiaIf[fx.best];
  const pOther = fx.indiaIf[fx.worst];
  const reason = fx.watchNote ?? fx.why;
  const supCol = TEAM[sup] === '#C9D2DE' ? C.text : TEAM[sup];
  return (
    <div style={{opacity: t * (1 - tOut), transform: `translateX(${(1 - t) * 80 - tOut * 80}px)`, padding: '22px 24px', borderRadius: 20, background: 'linear-gradient(90deg, rgba(255,255,255,0.08), rgba(255,255,255,0.03))', border: `1px solid ${C.line}`, borderLeft: `10px solid ${TEAM[sup]}`, boxSizing: 'border-box'}}>
      <div style={{display: 'flex', alignItems: 'center', gap: 12}}>
        <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 30, color: C.faint, width: 30}}>{rank}</span>
        <Flag code={fx.home} h={32} />
        <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 42, textTransform: 'uppercase'}}>{NAME[fx.home]} <span style={{textTransform: 'none', color: C.dim}}>v</span> {NAME[fx.away]}</span>
        <Flag code={fx.away} h={32} />
      </div>
      <div style={{display: 'flex', alignItems: 'center', gap: 12, marginTop: 6, marginLeft: 42, fontSize: 24, color: C.dim}}>
        <span>{fx.testsInSeries > fx.tests ? `Last ${fx.tests} of ${fx.testsInSeries} Tests` : `${fx.tests} Tests`} · {dateText(fx)}</span>
        {fx.scoreSoFar && <Chip kind="actual" style={{fontSize: 19}}>● {scoreSoFar(fx)}</Chip>}
      </div>
      <div style={{display: 'flex', alignItems: 'center', gap: 20, marginTop: 12}}>
        <div style={{flex: 1}}>
          <div style={{display: 'flex', alignItems: 'center', gap: 12}}>
            <span style={{fontSize: 21, letterSpacing: 2, fontWeight: 800, color: C.dim}}>CHEER FOR</span>
            <Flag code={sup} h={34} />
            <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 52, lineHeight: 1, textTransform: 'uppercase', color: supCol}}>{NAME[sup]}</span>
            {fx.watchNote && <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 30, color: C.saffron}}>*</span>}
          </div>
          <div style={{fontSize: 26, lineHeight: 1.3, marginTop: 8, color: fx.watchNote ? C.text : C.dim}}>
            {fx.watchNote ? <><b style={{color: C.saffron}}>* </b>{reason}</> : reason}
          </div>
        </div>
        <div style={{width: 230, fontSize: 23, lineHeight: 1.25}}>
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}>
            <span style={{color: C.dim}}>{fx.home === sup || fx.away === sup ? `${sup} win` : 'Draw'}</span>
            <b style={{fontFamily: F.head, fontSize: 46, color: C.green}}>{pct(pSup)}</b>
          </div>
          <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'baseline'}}>
            <span style={{color: C.dim}}>{fx.worst === 'draw' ? 'Draw' : `${other} win`}</span>
            <b style={{fontFamily: F.head, fontSize: 46, color: C.red}}>{pct(pOther)}</b>
          </div>
        </div>
      </div>
    </div>
  );
};
