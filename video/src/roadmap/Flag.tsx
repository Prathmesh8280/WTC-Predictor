import React from 'react';
import type {Code} from './data';

/** Simplified national flags (3:2), drawn in SVG so nothing depends on emoji fonts. */

const star = (cx: number, cy: number, r: number, points = 5, inner = 0.45) => {
  const pts: string[] = [];
  for (let i = 0; i < points * 2; i++) {
    const rad = i % 2 === 0 ? r : r * inner;
    const a = (Math.PI * i) / points - Math.PI / 2;
    pts.push(`${cx + rad * Math.cos(a)},${cy + rad * Math.sin(a)}`);
  }
  return pts.join(' ');
};

const UnionCanton: React.FC<{id: string}> = ({id}) => (
  <g clipPath={`url(#${id})`}>
    <rect width={30} height={20} fill="#012169" />
    <path d="M0,0 L30,20 M30,0 L0,20" stroke="#fff" strokeWidth={4} />
    <path d="M0,0 L30,20 M30,0 L0,20" stroke="#C8102E" strokeWidth={1.4} />
    <path d="M15,0 V20 M0,10 H30" stroke="#fff" strokeWidth={6} />
    <path d="M15,0 V20 M0,10 H30" stroke="#C8102E" strokeWidth={3.4} />
  </g>
);

const body = (code: Code, uid: string): React.ReactNode => {
  switch (code) {
    case 'IND':
      return (
        <>
          <rect width={60} height={13.34} fill="#FF9933" />
          <rect y={13.33} width={60} height={13.34} fill="#FFFFFF" />
          <rect y={26.66} width={60} height={13.34} fill="#138808" />
          <circle cx={30} cy={20} r={5.2} fill="none" stroke="#000080" strokeWidth={1} />
          {Array.from({length: 12}).map((_, i) => {
            const a = (Math.PI * i) / 12;
            return <line key={i} x1={30 - 5 * Math.cos(a)} y1={20 - 5 * Math.sin(a)} x2={30 + 5 * Math.cos(a)} y2={20 + 5 * Math.sin(a)} stroke="#000080" strokeWidth={0.5} />;
          })}
        </>
      );
    case 'ENG':
      return (
        <>
          <rect width={60} height={40} fill="#FFFFFF" />
          <rect x={25} width={10} height={40} fill="#CE1124" />
          <rect y={15} width={60} height={10} fill="#CE1124" />
        </>
      );
    case 'AUS':
      return (
        <>
          <rect width={60} height={40} fill="#012169" />
          <UnionCanton id={uid} />
          <polygon points={star(15, 30, 6, 7, 0.42)} fill="#fff" />
          {[[45, 33, 2.6], [38, 19, 2.6], [45, 7, 2.6], [52, 16, 2.6], [47.5, 22, 1.5]].map(([x, y, r], i) => (
            <polygon key={i} points={star(x, y, r, i === 4 ? 5 : 7, 0.45)} fill="#fff" />
          ))}
        </>
      );
    case 'NZ':
      return (
        <>
          <rect width={60} height={40} fill="#012169" />
          <UnionCanton id={uid} />
          {[[45, 32, 3.2], [38, 19, 2.8], [45, 8, 2.8], [52, 16, 2.6]].map(([x, y, r], i) => (
            <g key={i}>
              <polygon points={star(x, y, r + 0.9)} fill="#fff" />
              <polygon points={star(x, y, r)} fill="#C8102E" />
            </g>
          ))}
        </>
      );
    case 'SA':
      return (
        <>
          <rect width={60} height={20} fill="#E03C31" />
          <rect y={20} width={60} height={20} fill="#001489" />
          <path d="M0,0 L26,20 L60,20 M0,40 L26,20" stroke="#FFFFFF" strokeWidth={13.3} fill="none" />
          <path d="M0,0 L26,20 L60,20 M0,40 L26,20" stroke="#007749" strokeWidth={8} fill="none" />
          <polygon points="0,5 0,35 20,20" fill="#FFB81C" />
          <polygon points="0,8.5 0,31.5 15.5,20" fill="#000000" />
        </>
      );
    case 'SL':
      return (
        <>
          <rect width={60} height={40} fill="#FFBE29" />
          <rect x={3} y={3} width={8} height={34} fill="#00534E" />
          <rect x={11} y={3} width={8} height={34} fill="#EB7400" />
          <rect x={22} y={3} width={35} height={34} fill="#8D153A" />
          {[[26, 7], [53, 7], [26, 33], [53, 33]].map(([x, y], i) => (
            <circle key={i} cx={x} cy={y} r={1.6} fill="#FFBE29" />
          ))}
          <path d="M33,28 q2,-12 8,-14 q5,-1 6,4 q-1,4 -4,5 l3,5 z" fill="#FFBE29" />
        </>
      );
    case 'PAK':
      return (
        <>
          <rect width={60} height={40} fill="#01411C" />
          <rect width={15} height={40} fill="#FFFFFF" />
          <circle cx={37} cy={21} r={10.5} fill="#FFFFFF" />
          <circle cx={40} cy={18.5} r={9.2} fill="#01411C" />
          <polygon points={star(43.5, 15, 3.2)} fill="#FFFFFF" transform="rotate(-20 43.5 15)" />
        </>
      );
    case 'BAN':
      return (
        <>
          <rect width={60} height={40} fill="#006A4E" />
          <circle cx={27} cy={20} r={11} fill="#F42A41" />
        </>
      );
    case 'WI':
      return (
        <>
          <rect width={60} height={40} fill="#7B1E3B" />
          <circle cx={30} cy={20} r={9} fill="#F6B40E" />
        </>
      );
  }
};

export const Flag: React.FC<{code: Code; h?: number; style?: React.CSSProperties}> = ({code, h = 40, style}) => {
  const uid = `canton-${code}-${h}`;
  return (
    <svg
      width={h * 1.5}
      height={h}
      viewBox="0 0 60 40"
      style={{borderRadius: h * 0.12, boxShadow: '0 4px 14px rgba(0,0,0,0.45), 0 0 0 1.5px rgba(255,255,255,0.18)', flexShrink: 0, ...style}}
    >
      <defs>
        <clipPath id={uid}>
          <rect width={30} height={20} />
        </clipPath>
      </defs>
      {body(code, uid)}
    </svg>
  );
};
