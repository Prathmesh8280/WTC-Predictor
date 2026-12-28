/**
 * Input of the "Road to the final" video: data/roadmap.json, written by
 * `python -m wtc story` from the Phase 3 analysis. Never edit the JSON by hand.
 */
import raw from '../../data/roadmap.json';

export type Code = 'AUS' | 'BAN' | 'ENG' | 'IND' | 'NZ' | 'PAK' | 'SA' | 'SL' | 'WI';
type Res = {home: number; away: number; draw: number};

export interface Roadmap {
  meta: {forecastDate: string; forecastNote: string; checkedOn: string; checkNote: string; repoUrl: string};
  standings: {rank: number; code: Code; name: string; played: number; points: number; pct: number}[];
  baseline: Partial<Record<Code, number>>;
  eliminated: Code[];
  indiaResults: {id: string; label: string; indiaPct: number | null; pathProbability: number; qualifyIfPath: number; possible: boolean}[];
  partners: Record<'SA' | 'NZ' | 'AUS' | 'ENG', number>;
  finalPairs: {teams: [Code, Code]; probability: number}[];
  threat: {id: string; label: string; aboveIndia: Record<'SA' | 'NZ' | 'AUS', number>;
    thresholds: Record<'SA' | 'NZ' | 'AUS', {maxGainStayingBelow: number | null; minGainToFinishAbove: number | null; maxPointsAvailable: number; canFinishAboveIndia: boolean}>}[];
  australiaAboveIndia: {id: string; probability: number; canPass: boolean}[];
  // tests = Tests still to play; testsInSeries/playedSoFar/scoreSoFar describe a series already under way
  fixtures: {series: number; home: Code; away: Code; name: string; tests: number; testsInSeries: number;
    playedSoFar: {homeWins: number; awayWins: number; draws: number}; scoreSoFar: string | null;
    dates: string[]; datesConfirmed: boolean;
    support: Code | 'draw' | null; indiaIf: Res; outcomeProbability: Res; best: keyof Res; worst: keyof Res;
    seriesExpectedMovePP: number; seriesSwingPP: number; why: string}[];
  example: {indiaResult: string; probabilityOfThisExactSeason: number; finalTopTwo: Code[];
    // result = remaining-Test results when the series is under way (scoreBefore set), else the full series;
    // seriesResult is always the full-series scoreline including Tests already played
    steps: {series: number | null; label: string; home?: Code; away?: Code; result?: string; scoreBefore?: string | null;
      seriesResult?: string; remainingTests?: number; testsInSeries?: number; india: number; minor?: boolean;
      table: {code: Code; pct: number}[]}[]};
  surprise: {pct: number; threeWinsTwoLosses: {qualify: number; ausAbove: number}; twoWinsThreeDraws: {qualify: number; ausAbove: number}};
  method: {historicalTests: number; since: number; outcomes: number; matchCombinations: number; monteCarloSeasons: number;
    logLoss: Record<'base_rates' | 'strength_only' | 'elo' | 'selected', number>;
    range: {low: number; high: number; bootP5: number; bootP95: number}};
}

export const data = raw as unknown as Roadmap;

export const NAME: Record<Code, string> = {
  AUS: 'Australia', BAN: 'Bangladesh', ENG: 'England', IND: 'India', NZ: 'New Zealand',
  PAK: 'Pakistan', SA: 'South Africa', SL: 'Sri Lanka', WI: 'West Indies',
};

/** Percentage text that never shows a non-zero chance as 0. */
export const pct = (p: number, digits = 1): string => {
  const floor = Math.pow(10, -digits) / 100;
  if (p > 0 && p < floor) return `<${(floor * 100).toFixed(digits)}%`;
  return `${(p * 100).toFixed(digits)}%`;
};

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
export const shortDate = (iso: string) => {
  const [, m, d] = iso.split('-').map(Number);
  return `${d} ${MONTHS[m - 1]}`;
};
