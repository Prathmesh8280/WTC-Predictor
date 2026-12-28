import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {font, theme} from '../theme';

/** Dark broadcast backdrop: vignette + subtle India-blue glow + grid. */
export const Backdrop: React.FC<{glow?: number}> = ({glow = 1}) => {
  const frame = useCurrentFrame();
  const drift = Math.sin(frame / 90) * 30;
  return (
    <AbsoluteFill style={{backgroundColor: theme.bg}}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(900px 700px at ${50 + drift / 10}% 18%, rgba(62,143,255,${0.17 * glow}), transparent 62%)`,
        }}
      />
      <AbsoluteFill
        style={{
          background: `radial-gradient(700px 600px at 85% 95%, rgba(255,154,60,${0.08 * glow}), transparent 60%)`,
        }}
      />
      <AbsoluteFill
        style={{
          backgroundImage: `linear-gradient(${theme.line} 1px, transparent 1px), linear-gradient(90deg, ${theme.line} 1px, transparent 1px)`,
          backgroundSize: '90px 90px',
          opacity: 0.16,
        }}
      />
      <AbsoluteFill
        style={{background: 'radial-gradient(130% 95% at 50% 50%, transparent 45%, rgba(0,0,0,0.75) 100%)'}}
      />
    </AbsoluteFill>
  );
};

/** Entrance: fade + rise, driven by a spring. Optionally fades out at the end. */
export const Reveal: React.FC<{
  delay?: number;
  y?: number;
  exitAt?: number;
  style?: React.CSSProperties;
  children: React.ReactNode;
}> = ({delay = 0, y = 34, exitAt, style, children}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = spring({frame: frame - delay, fps, config: {damping: 200, mass: 0.6}});
  const exit = exitAt === undefined ? 1 : interpolate(frame, [exitAt, exitAt + 12], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
  return (
    <div
      style={{
        opacity: s * exit,
        transform: `translateY(${(1 - s) * y}px)`,
        ...style,
      }}
    >
      {children}
    </div>
  );
};

export const Eyebrow: React.FC<{children: React.ReactNode; color?: string}> = ({children, color = theme.accent}) => (
  <div
    style={{
      fontFamily: font.family,
      fontSize: 28,
      fontWeight: 700,
      letterSpacing: 5,
      textTransform: 'uppercase',
      color,
    }}
  >
    {children}
  </div>
);

export const SceneHeading: React.FC<{eyebrow: string; title: string; delay?: number}> = ({eyebrow, title, delay = 0}) => (
  <div style={{display: 'flex', flexDirection: 'column', gap: 14}}>
    <Reveal delay={delay}>
      <Eyebrow>{eyebrow}</Eyebrow>
    </Reveal>
    <Reveal delay={delay + 5}>
      <div
        style={{
          fontFamily: font.family,
          fontSize: 62,
          fontWeight: 800,
          letterSpacing: -2,
          lineHeight: 1.04,
          color: theme.text,
        }}
      >
        {title}
      </div>
    </Reveal>
  </div>
);

/** Standard scene frame: padding + heading slot. */
export const SceneFrame: React.FC<{children: React.ReactNode}> = ({children}) => (
  <AbsoluteFill
    style={{
      padding: '96px 72px 110px',
      display: 'flex',
      flexDirection: 'column',
      fontFamily: font.family,
    }}
  >
    {children}
  </AbsoluteFill>
);

/** Progress rail pinned to the bottom of every scene. */
export const ProgressRail: React.FC<{total: number}> = ({total}) => {
  const frame = useCurrentFrame();
  const p = Math.min(1, frame / total);
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end'}}>
      <div style={{height: 6, backgroundColor: theme.surface, width: '100%'}}>
        <div
          style={{
            height: '100%',
            width: `${p * 100}%`,
            background: `linear-gradient(90deg, ${theme.indiaDeep}, ${theme.india})`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
};

export const Pill: React.FC<{children: React.ReactNode; tone?: 'india' | 'dim'}> = ({children, tone = 'dim'}) => (
  <span
    style={{
      fontSize: 24,
      fontWeight: 700,
      letterSpacing: 1.4,
      padding: '7px 16px',
      borderRadius: 999,
      color: tone === 'india' ? theme.india : theme.textDim,
      backgroundColor: tone === 'india' ? 'rgba(62,143,255,0.14)' : 'rgba(255,255,255,0.05)',
      border: `1px solid ${tone === 'india' ? 'rgba(62,143,255,0.35)' : theme.line}`,
      whiteSpace: 'nowrap',
    }}
  >
    {children}
  </span>
);

/** Eased 0..1 ramp over a frame window. */
export const useRamp = (start: number, end: number) => {
  const frame = useCurrentFrame();
  return interpolate(frame, [start, end], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: (t) => 1 - Math.pow(1 - t, 3),
  });
};

export const pctLabel = (v: number, digits = 1) => `${(v * 100).toFixed(digits)}%`;
