import React from 'react';
import {AbsoluteFill, Easing, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {loadFont as loadBarlow} from '@remotion/google-fonts/BarlowCondensed';
import {loadFont as loadInter} from '@remotion/google-fonts/Inter';

const barlow = loadBarlow('normal', {weights: ['600', '700', '800'], subsets: ['latin']});
const inter = loadInter('normal', {weights: ['400', '500', '600', '700', '800'], subsets: ['latin']});

export const F = {
  head: `${barlow.fontFamily}, "Arial Narrow", sans-serif`,
  body: `${inter.fontFamily}, "Segoe UI", sans-serif`,
};

export const C = {
  bg: '#06101F',
  panel: '#0D1B30',
  panel2: '#13253F',
  line: 'rgba(255,255,255,0.10)',
  text: '#F4F7FC',
  dim: '#9DAECB',
  faint: '#5F7394',
  india: '#2F80FF',
  saffron: '#FF9933',
  green: '#2BC48A',
  red: '#F0525B',
  gold: '#FFC83D',
};

/** Team accent colours for bars and badges. */
export const TEAM: Record<string, string> = {
  IND: '#2F80FF', SA: '#1FA36B', NZ: '#C9D2DE', AUS: '#FFC83D', ENG: '#E0474F',
  SL: '#2C5CC5', PAK: '#1B8F4A', BAN: '#E8464F', WI: '#9B2B4B',
};

export const ease = Easing.bezier(0.22, 1, 0.36, 1);

export const useIn = (delay = 0, dur = 18) => {
  const f = useCurrentFrame();
  return interpolate(f, [delay, delay + dur], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
};

export const usePop = (delay = 0) => {
  const f = useCurrentFrame();
  const {fps} = useVideoConfig();
  return spring({frame: f - delay, fps, config: {damping: 16, stiffness: 140, mass: 0.7}});
};

/** Fade/slide in at `delay`. */
export const In: React.FC<{delay?: number; x?: number; y?: number; style?: React.CSSProperties; children: React.ReactNode}> = ({
  delay = 0, x = 0, y = 28, style, children,
}) => {
  const t = useIn(delay);
  return <div style={{opacity: t, transform: `translate(${(1 - t) * x}px, ${(1 - t) * y}px)`, ...style}}>{children}</div>;
};

/** Stadium-night backdrop with floodlight glows and a faint pitch strip. */
export const Backdrop: React.FC = () => {
  const f = useCurrentFrame();
  const drift = Math.sin(f / 120) * 4;
  return (
    <AbsoluteFill style={{backgroundColor: C.bg}}>
      <AbsoluteFill style={{background: `radial-gradient(800px 520px at ${18 + drift}% -4%, rgba(47,128,255,0.26), transparent 65%)`}} />
      <AbsoluteFill style={{background: `radial-gradient(700px 520px at ${86 - drift}% -6%, rgba(255,153,51,0.14), transparent 65%)`}} />
      <AbsoluteFill style={{background: 'radial-gradient(900px 500px at 50% 112%, rgba(43,196,138,0.12), transparent 70%)'}} />
      <AbsoluteFill
        style={{
          backgroundImage: 'repeating-linear-gradient(115deg, rgba(255,255,255,0.018) 0 2px, transparent 2px 26px)',
        }}
      />
      <AbsoluteFill style={{background: 'radial-gradient(120% 90% at 50% 45%, transparent 55%, rgba(0,0,0,0.6) 100%)'}} />
    </AbsoluteFill>
  );
};

/** Each scene fades in and out so cuts never jump. */
export const Scene: React.FC<{dur: number; children: React.ReactNode; pad?: string}> = ({dur, children, pad = '78px 64px 110px'}) => {
  const f = useCurrentFrame();
  const o = interpolate(f, [0, 10, dur - 10, dur], [0, 1, 1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  const lift = interpolate(f, [0, 14], [18, 0], {extrapolateRight: 'clamp', easing: ease});
  return (
    <AbsoluteFill style={{opacity: o, transform: `translateY(${lift}px)`, padding: pad, display: 'flex', flexDirection: 'column', fontFamily: F.body, color: C.text}}>
      {children}
    </AbsoluteFill>
  );
};

/** Broadcast-style chapter tag: skewed saffron block + label. */
export const Chapter: React.FC<{n?: string; label: string; delay?: number}> = ({n, label, delay = 0}) => {
  const t = useIn(delay, 14);
  return (
    <div style={{display: 'flex', alignItems: 'center', gap: 0, opacity: t, transform: `translateX(${(1 - t) * -40}px)`}}>
      {n && (
        <div style={{background: C.saffron, color: C.bg, fontFamily: F.head, fontWeight: 800, fontSize: 34, padding: '4px 18px', transform: 'skewX(-14deg)'}}>
          <div style={{transform: 'skewX(14deg)'}}>{n}</div>
        </div>
      )}
      <div style={{background: 'rgba(255,255,255,0.08)', color: C.text, fontFamily: F.head, fontWeight: 700, fontSize: 32, letterSpacing: 3, padding: '4px 22px', textTransform: 'uppercase', transform: 'skewX(-14deg)'}}>
        <div style={{transform: 'skewX(14deg)'}}>{label}</div>
      </div>
    </div>
  );
};

export const Title: React.FC<{children: React.ReactNode; delay?: number; size?: number; style?: React.CSSProperties}> = ({children, delay = 4, size = 76, style}) => (
  <In delay={delay} style={{marginTop: 18, ...style}}>
    <div style={{fontFamily: F.head, fontWeight: 800, fontSize: size, lineHeight: 0.98, textTransform: 'uppercase', letterSpacing: 0.5}}>{children}</div>
  </In>
);

/** Red cricket ball with seam, optionally spinning. */
export const Ball: React.FC<{size?: number; spin?: number; style?: React.CSSProperties}> = ({size = 120, spin = 0, style}) => (
  <svg width={size} height={size} viewBox="0 0 100 100" style={style}>
    <defs>
      <radialGradient id="ballg" cx="35%" cy="30%" r="75%">
        <stop offset="0%" stopColor="#E8434B" />
        <stop offset="60%" stopColor="#A3141E" />
        <stop offset="100%" stopColor="#5A070D" />
      </radialGradient>
    </defs>
    <circle cx={50} cy={50} r={47} fill="url(#ballg)" />
    <g transform={`rotate(${spin} 50 50)`}>
      <path d="M22,12 C42,36 42,64 22,88" stroke="#F6E7C8" strokeWidth={2.2} fill="none" />
      <path d="M30,8 C50,34 50,66 30,92" stroke="#F6E7C8" strokeWidth={2.2} fill="none" />
      {Array.from({length: 11}).map((_, i) => {
        const y = 14 + i * 7;
        return <line key={i} x1={30 + Math.sin((y / 100) * Math.PI) * 10} y1={y} x2={38 + Math.sin((y / 100) * Math.PI) * 10} y2={y + 1.5} stroke="#F6E7C8" strokeWidth={1.4} />;
      })}
    </g>
    <ellipse cx={36} cy={28} rx={14} ry={8} fill="rgba(255,255,255,0.18)" />
  </svg>
);

/** Rounded panel. */
export const Panel: React.FC<{children: React.ReactNode; style?: React.CSSProperties; accent?: string}> = ({children, style, accent}) => (
  <div
    style={{
      background: `linear-gradient(180deg, ${C.panel2}, ${C.panel})`,
      borderRadius: 22,
      border: `1px solid ${C.line}`,
      borderLeft: accent ? `8px solid ${accent}` : `1px solid ${C.line}`,
      boxShadow: '0 18px 40px rgba(0,0,0,0.35)',
      ...style,
    }}
  >
    {children}
  </div>
);

/** Animated number. */
export const Count: React.FC<{value: number; from?: number; t: number; fmt: (v: number) => string; style?: React.CSSProperties}> = ({value, from = 0, t, fmt, style}) => (
  <span style={{fontVariantNumeric: 'tabular-nums', ...style}}>{fmt(from + (value - from) * t)}</span>
);
