export const theme = {
  bg: '#070B14',
  bgElevated: '#0E1524',
  surface: '#141D30',
  surfaceAlt: '#1B2740',
  line: '#24324F',
  text: '#F2F6FF',
  textDim: '#8E9CB8',
  textFaint: '#58677F',
  india: '#3E8FFF',
  indiaDeep: '#1B5FD9',
  indiaGlow: 'rgba(62, 143, 255, 0.45)',
  accent: '#FF9A3C',
  good: '#35D08A',
  bad: '#F2555A',
} as const;

export const font = {
  family: 'Inter, "Segoe UI", system-ui, sans-serif',
} as const;

export const VIDEO = {
  width: 1080,
  height: 1350,
  fps: 30,
} as const;

/** Scene boundaries in frames @30fps. */
export const SCENES = {
  hook: {from: 0, duration: 165},
  standings: {from: 165, duration: 255},
  fixtures: {from: 420, duration: 195},
  simulation: {from: 615, duration: 225},
  probability: {from: 840, duration: 285},
  scenarios: {from: 1125, duration: 255},
  closing: {from: 1380, duration: 195},
} as const;

export const TOTAL_FRAMES = SCENES.closing.from + SCENES.closing.duration; // 1575 = 52.5s

/** Probability as a percentage string; never rounds a non-zero chance down to "0%". */
export const fmtProb = (p: number, digits = 1): string => {
  const floor = Math.pow(10, -digits) / 100;
  if (p > 0 && p < floor) return `<${(floor * 100).toFixed(digits)}%`;
  return `${(p * 100).toFixed(digits)}%`;
};
