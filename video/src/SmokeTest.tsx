import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

export const SmokeTest: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();

  const scale = spring({frame, fps, config: {damping: 14}});
  const progress = frame / durationInFrames;

  return (
    <AbsoluteFill style={{backgroundColor: '#0A0E1A', alignItems: 'center', justifyContent: 'center'}}>
      <div
        style={{
          transform: `scale(${scale})`,
          color: '#4DA3FF',
          fontFamily: 'sans-serif',
          fontSize: 96,
          fontWeight: 800,
          letterSpacing: -2,
        }}
      >
        REMOTION OK
      </div>
      <div style={{marginTop: 24, color: '#9AA6BF', fontFamily: 'sans-serif', fontSize: 32}}>
        frame {frame} · {Math.round(progress * 100)}%
      </div>
      <div
        style={{
          marginTop: 48,
          width: interpolate(progress, [0, 1], [0, 700]),
          height: 10,
          borderRadius: 5,
          backgroundColor: '#FF9933',
        }}
      />
    </AbsoluteFill>
  );
};
