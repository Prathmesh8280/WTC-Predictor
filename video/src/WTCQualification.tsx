import React from 'react';
import {AbsoluteFill, Sequence} from 'remotion';
import {SCENES, TOTAL_FRAMES, font} from './theme';
import {Backdrop, ProgressRail} from './components/ui';
import {Hook} from './scenes/Hook';
import {Standings} from './scenes/Standings';
import {Fixtures} from './scenes/Fixtures';
import {Simulation} from './scenes/Simulation';
import {Probability} from './scenes/Probability';
import {Scenarios} from './scenes/Scenarios';
import {Closing} from './scenes/Closing';
import type {SimulationResults} from './types';

export const WTCQualification: React.FC<{data: SimulationResults}> = ({data}) => {
  const scenes = [
    {key: 'hook', cfg: SCENES.hook, El: Hook},
    {key: 'standings', cfg: SCENES.standings, El: Standings},
    {key: 'fixtures', cfg: SCENES.fixtures, El: Fixtures},
    {key: 'simulation', cfg: SCENES.simulation, El: Simulation},
    {key: 'probability', cfg: SCENES.probability, El: Probability},
    {key: 'scenarios', cfg: SCENES.scenarios, El: Scenarios},
    {key: 'closing', cfg: SCENES.closing, El: Closing},
  ] as const;

  return (
    <AbsoluteFill style={{fontFamily: font.family, backgroundColor: '#070B14'}}>
      <Backdrop />
      {scenes.map(({key, cfg, El}) => (
        <Sequence key={key} from={cfg.from} durationInFrames={cfg.duration} name={key}>
          <El data={data} duration={cfg.duration} />
        </Sequence>
      ))}
      <ProgressRail total={TOTAL_FRAMES} />
    </AbsoluteFill>
  );
};
