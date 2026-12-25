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
  hook: {from: 0, duration: 120},
  standings: {from: 120, duration: 255},
  fixtures: {from: 375, duration: 195},
  simulation: {from: 570, duration: 225},
  probability: {from: 795, duration: 255},
  scenarios: {from: 1050, duration: 240},
  closing: {from: 1290, duration: 180},
} as const;

export const TOTAL_FRAMES = SCENES.closing.from + SCENES.closing.duration; // 1470 = 49s
