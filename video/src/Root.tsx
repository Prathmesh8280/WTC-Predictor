import React from 'react';
import {Composition} from 'remotion';
import {SmokeTest} from './SmokeTest';
import {WTCQualification} from './WTCQualification';
import {ROADMAP_FRAMES, RoadToFinal} from './roadmap/RoadToFinal';
import {JOURNEY_FRAMES, RoadToFinalJourney} from './journey/Journey';
import {TOTAL_FRAMES, VIDEO} from './theme';
import placeholder from '../data/simulation-results.json';
import type {SimulationResults} from './types';

const data = placeholder as unknown as SimulationResults;

export const RemotionRoot: React.FC = () => (
  <>
    <Composition
      id="SmokeTest"
      component={SmokeTest}
      durationInFrames={150}
      fps={30}
      width={1080}
      height={1350}
    />
    <Composition
      id="RoadToFinalJourney"
      component={RoadToFinalJourney}
      durationInFrames={JOURNEY_FRAMES}
      fps={VIDEO.fps}
      width={VIDEO.width}
      height={VIDEO.height}
    />
    <Composition
      id="RoadToFinal"
      component={RoadToFinal}
      durationInFrames={ROADMAP_FRAMES}
      fps={VIDEO.fps}
      width={VIDEO.width}
      height={VIDEO.height}
    />
    <Composition
      id="WTCQualification"
      component={WTCQualification}
      durationInFrames={TOTAL_FRAMES}
      fps={VIDEO.fps}
      width={VIDEO.width}
      height={VIDEO.height}
      defaultProps={{data}}
    />
  </>
);
