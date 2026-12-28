/**
 * Contract between the WTC simulation engine and the Remotion video.
 * The engine writes a JSON file matching `SimulationResults`;
 * the video reads it. See video/SCHEMA.md for field-by-field docs.
 */

export type VenueKind = 'home' | 'away' | 'neutral';

export interface Meta {
  schemaVersion: string;
  cycle: string;
  generatedAt: string;
  dataAsOf: string;
  isPlaceholder: boolean;
  repoUrl: string;
  methodology: string;
}

export interface TeamRef {
  code: string;
  name: string;
}

export interface StandingsRow {
  rank: number;
  code: string;
  name: string;
  played: number;
  won: number;
  lost: number;
  drawn: number;
  points: number;
  pointsAvailable: number;
  /** Percentage of points won, 0-100. */
  pct: number;
}

export interface Fixture {
  opponentCode: string;
  opponentName: string;
  venue: VenueKind;
  tests: number;
  window: string;
}

export interface FinishBucket {
  rank: number;
  /** 0-1 */
  probability: number;
}

export interface Simulation {
  iterations: number;
  /** 0-1 */
  qualificationProbability: number;
  finishDistribution: FinishBucket[];
}

export interface Scenario {
  id: string;
  label: string;
  detail: string;
  /** 0-1 */
  probability: number;
}

/**
 * Mathematical possibility, kept apart from estimated probability (schema 1.1.0).
 * "Possible" is a fact of the ICC table; "probability" is a model estimate.
 */
export interface Possibility {
  /** Can the focus team still finish top two in at least one outcome? */
  stillPossible: boolean;
  /** The best result for the focus team in its remaining Tests, e.g. "5-0". */
  bestCaseDetail: string;
  /** The focus team's final PCT (0-100) with that best result. */
  bestCasePct: number;
  /** 0-1: estimated chance of reaching the final with that best result. */
  bestCaseProbability: number;
  /** True only if the best result alone guarantees a place in the final. */
  bestCaseGuaranteed: boolean;
}

export interface SimulationResults {
  meta: Meta;
  focusTeam: TeamRef;
  standings: StandingsRow[];
  remainingFixtures: Fixture[];
  simulation: Simulation;
  possibility: Possibility;
  scenarios: Scenario[];
  takeaway: string;
}
