import React from 'react';
import {Flag} from './Flag';
import {C, Chapter, F, In, Panel, Scene, TEAM, Title, useIn} from './kit';
import {data, NAME, pct, shortDate, type Code} from './data';

const sweep = data.threat[0]; // India win 5-0

// ---------------------------------------------------------------------- 4. Rivals
export const Rivals: React.FC<{dur: number}> = ({dur}) => {
  const cards: {code: Code; role: string; left: string; line: React.ReactNode}[] = [
    {
      code: 'SA', role: 'The front-runner', left: '4 Tests left: 2 v England, 2 in Sri Lanka',
      line: <>India can only pass them if SA slip. Even after an India 5-0, SA must take <b>{sweep.thresholds.SA.maxGainStayingBelow} or fewer</b> of their last {sweep.thresholds.SA.maxPointsAvailable} points.</>,
    },
    {
      code: 'NZ', role: 'The main rival', left: '6 Tests left: 2 each v Australia, Sri Lanka, Pakistan',
      line: <>The realistic target. After an India 5-0, NZ need <b>{sweep.thresholds.NZ.minGainToFinishAbove}+ of {sweep.thresholds.NZ.maxPointsAvailable}</b> points to stay ahead.</>,
    },
    {
      code: 'AUS', role: "India's opponent", left: '7 Tests left: 2 v New Zealand, 5 in India',
      line: <>Every India win costs Australia too. If India win <b>4 or more</b>, Australia can't catch them.</>,
    },
  ];
  return (
    <Scene dur={dur}>
      <Chapter n="2" label="The rivals" />
      <Title size={70}>Three teams stand in India's way</Title>
      <div style={{marginTop: 34, display: 'flex', flexDirection: 'column', gap: 22, flex: 1}}>
        {cards.map((c, i) => (
          <In key={c.code} delay={24 + i * 34} x={80} y={0} style={{flex: 1}}>
            <Panel accent={TEAM[c.code]} style={{height: '100%', padding: '24px 30px', display: 'flex', flexDirection: 'column', justifyContent: 'center', gap: 12}}>
              <div style={{display: 'flex', alignItems: 'center', gap: 20}}>
                <Flag code={c.code} h={52} />
                <div style={{flex: 1}}>
                  <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 52, textTransform: 'uppercase', lineHeight: 1}}>{NAME[c.code]}</div>
                  <div style={{fontFamily: F.head, fontWeight: 700, fontSize: 28, letterSpacing: 2, color: TEAM[c.code], textTransform: 'uppercase'}}>{c.role}</div>
                </div>
                <div style={{textAlign: 'right'}}>
                  <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 70, lineHeight: 0.95}}>{pct(data.baseline[c.code] ?? 0, 0)}</div>
                  <div style={{fontSize: 20, color: C.dim}}>chance of the final</div>
                </div>
              </div>
              <div style={{fontSize: 25, color: C.dim}}>{c.left}</div>
              <div style={{fontSize: 29, lineHeight: 1.3}}>{c.line}</div>
            </Panel>
          </In>
        ))}
      </div>
    </Scene>
  );
};

// ----------------------------------------------------- 5. Who joins India + Australia
export const Partners: React.FC<{dur: number}> = ({dur}) => {
  const segs: {code: Code; v: number}[] = [
    {code: 'SA', v: data.partners.SA}, {code: 'NZ', v: data.partners.NZ}, {code: 'AUS', v: data.partners.AUS},
  ];
  const g = useIn(30, 40);
  const ausRows = [
    {label: 'Win 4 or 5', v: Math.max(...data.australiaAboveIndia.slice(0, 3).map((r) => r.probability)), note: "can't catch India"},
    {label: 'Win 3, draw 2', v: data.australiaAboveIndia[3].probability, note: "can't catch India"},
    {label: 'Win 3, draw 1, lose 1', v: data.australiaAboveIndia[4].probability, note: ''},
    {label: 'Win 3, lose 2', v: data.australiaAboveIndia[5].probability, note: ''},
  ];
  return (
    <Scene dur={dur}>
      <Chapter n="2" label="The rivals" />
      <Title size={64}>If India make it, who joins them?</Title>
      <In delay={14} style={{marginTop: 14, fontSize: 26, color: C.dim}}>Share of India's qualifying seasons, by the other finalist</In>
      <div style={{marginTop: 22, display: 'flex', height: 86, borderRadius: 16, overflow: 'hidden', background: 'rgba(255,255,255,0.05)'}}>
        {segs.map((s) => (
          <div key={s.code} style={{width: `${s.v * 100 * g}%`, background: TEAM[s.code], display: 'flex', alignItems: 'center', paddingLeft: 18, color: C.bg, fontFamily: F.head, fontWeight: 800, fontSize: 46, overflow: 'hidden', whiteSpace: 'nowrap'}}>
            {s.v > 0.1 ? `${Math.round(s.v * 100)}%` : ''}
          </div>
        ))}
      </div>
      <div style={{marginTop: 16, display: 'flex', gap: 30}}>
        {segs.map((s, i) => (
          <In key={s.code} delay={50 + i * 8} y={10} style={{display: 'flex', alignItems: 'center', gap: 10, fontSize: 28, fontWeight: 600}}>
            <Flag code={s.code} h={28} /> {NAME[s.code]} <span style={{color: C.dim}}>{s.v < 0.02 ? `${(s.v * 100).toFixed(0)}%` : `${Math.round(s.v * 100)}%`}</span>
          </In>
        ))}
      </div>
      <In delay={70} style={{marginTop: 18, fontSize: 30, lineHeight: 1.35}}>
        Usually India take <b>New Zealand's</b> place. Knocking out <b>South Africa</b> instead needs SA to drop points against England and in Sri Lanka.
      </In>
      <div style={{height: 2, background: C.line, margin: '30px 0 24px'}} />
      <In delay={110}>
        <div style={{fontFamily: F.head, fontWeight: 800, fontSize: 48, textTransform: 'uppercase', lineHeight: 1}}>
          <span style={{color: TEAM.AUS}}>Australia</span> get stronger every time India slip
        </div>
        <div style={{marginTop: 10, fontSize: 25, color: C.dim}}>Chance Australia finish above India, by India's series result</div>
      </In>
      <div style={{marginTop: 18, display: 'flex', flexDirection: 'column', gap: 12}}>
        {ausRows.map((r, i) => (
          <AusBar key={r.label} i={i} {...r} />
        ))}
      </div>
    </Scene>
  );
};

const AusBar: React.FC<{i: number; label: string; v: number; note: string}> = ({i, label, v, note}) => {
  const t = useIn(130 + i * 14, 16);
  const g = useIn(138 + i * 14, 30);
  return (
    <div style={{opacity: t, display: 'flex', alignItems: 'center', gap: 18, height: 62}}>
      <div style={{width: 330, fontFamily: F.head, fontWeight: 700, fontSize: 36, textTransform: 'uppercase'}}>{label}</div>
      <div style={{flex: 1, height: 30, background: 'rgba(255,255,255,0.06)', borderRadius: 8, overflow: 'hidden', position: 'relative'}}>
        <div style={{width: `${v * 100 * g}%`, height: '100%', background: TEAM.AUS}} />
        {note && <div style={{position: 'absolute', left: 14, top: 0, lineHeight: '30px', fontSize: 21, color: C.dim}}>{note}</div>}
      </div>
      <div style={{width: 110, textAlign: 'right', fontFamily: F.head, fontWeight: 800, fontSize: 46}}>{Math.round(v * 100 * g)}%</div>
    </div>
  );
};

// ---------------------------------------------------------------- 6. Rooting guide
const dateText = (f: (typeof data.fixtures)[number]) => {
  if (!f.datesConfirmed) return 'March · dates & venue TBC';
  if (f.tests === 5) return `${shortDate(f.dates[0])} – ${shortDate(f.dates[4])}`;
  const [a, b] = f.dates.map(shortDate);
  return a.split(' ')[1] === b.split(' ')[1] ? `${a.split(' ')[0]} & ${b}` : `${a} & ${b}`;
};

// score so far in a series already under way, e.g. "NZ lead 1-0 (1 drawn)"
const shortScore = (f: (typeof data.fixtures)[number]) => {
  const {homeWins: h, awayWins: a, draws: d} = f.playedSoFar;
  const lead = h > a ? `${f.home} lead ${h}-${a}` : a > h ? `${f.away} lead ${a}-${h}` : `Level ${h}-${a}`;
  return lead + (d ? ` (${d} drawn)` : '');
};

export const Rooting: React.FC<{dur: number}> = ({dur}) => {
  const fx = data.fixtures.filter((f) => f.support !== null);
  return (
    <Scene dur={dur}>
      <Chapter n="3" label="Who to cheer for" />
      <Title size={70}>The Indian fan's watch list</Title>
      <In delay={14} style={{marginTop: 12, fontSize: 25, color: C.dim}}>
        Most important first · India's chance if one Test goes each way (today {pct(data.baseline.IND ?? 0)})
      </In>
      <div style={{marginTop: 20, display: 'flex', flexDirection: 'column', gap: 12}}>
        {fx.map((f, i) => (
          <FixtureCard key={f.series} f={f} i={i} />
        ))}
      </div>
      <div style={{flex: 1}} />
      <In delay={40 + fx.length * 30} style={{fontSize: 22, color: C.faint, lineHeight: 1.35}}>
        * If India lose a home Test to Australia, they no longer want Australia to win this series.
        Bangladesh v England doesn't move India's chances.
      </In>
    </Scene>
  );
};

const FixtureCard: React.FC<{f: (typeof data.fixtures)[number]; i: number}> = ({f, i}) => {
  const delay = 30 + i * 30;
  const t = useIn(delay, 16);
  const sup = f.support as Code;
  const other = (sup === f.home ? f.away : f.home) as Code;
  const pSup = f.indiaIf[f.best];
  const pOther = f.indiaIf[f.worst];
  const why = sup === 'IND' ? 'Every win counts' : `${NAME[other]} drop points${f.series === 21 ? '*' : ''}`;
  return (
    <div style={{opacity: t, transform: `translateX(${(1 - t) * 70}px)`, display: 'flex', alignItems: 'center', gap: 18, padding: '14px 22px', borderRadius: 18, background: 'linear-gradient(90deg, rgba(255,255,255,0.07), rgba(255,255,255,0.03))', border: `1px solid ${C.line}`, borderLeft: `8px solid ${TEAM[sup]}`}}>
      <div style={{width: 268}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 8}}>
          <Flag code={f.home} h={28} /> <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 34}}>{f.home} v {f.away}</span> <Flag code={f.away} h={28} />
        </div>
        <div style={{fontSize: 20, color: C.dim, marginTop: 4}}>
          {f.testsInSeries > f.tests ? `Last ${f.tests} of ${f.testsInSeries}` : `${f.tests} Tests`} · {dateText(f)}
        </div>
        {f.scoreSoFar && <div style={{fontSize: 20, color: C.text, fontWeight: 700, marginTop: 2}}>{shortScore(f)}</div>}
      </div>
      <div style={{flex: 1}}>
        <div style={{fontSize: 18, letterSpacing: 2, color: C.dim, fontWeight: 700}}>CHEER FOR</div>
        <div style={{display: 'flex', alignItems: 'center', gap: 10, marginTop: 2}}>
          <Flag code={sup} h={30} />
          <span style={{fontFamily: F.head, fontWeight: 800, fontSize: 40, textTransform: 'uppercase', color: TEAM[sup] === '#C9D2DE' ? C.text : TEAM[sup]}}>{NAME[sup]}</span>
        </div>
        <div style={{fontSize: 20, color: C.dim}}>{why}</div>
      </div>
      <div style={{width: 250, fontSize: 24, lineHeight: 1.45}}>
        <div style={{display: 'flex', justifyContent: 'space-between'}}>
          <span style={{color: C.dim}}>{f.best === 'draw' ? 'Draw' : `${f[f.best as 'home' | 'away']} win`}</span>
          <b style={{color: C.green, fontFamily: F.head, fontSize: 34}}>{pct(pSup)}</b>
        </div>
        <div style={{display: 'flex', justifyContent: 'space-between'}}>
          <span style={{color: C.dim}}>{f.worst === 'draw' ? 'Draw' : `${f[f.worst as 'home' | 'away']} win`}</span>
          <b style={{color: C.red, fontFamily: F.head, fontSize: 34}}>{pct(pOther)}</b>
        </div>
      </div>
    </div>
  );
};
