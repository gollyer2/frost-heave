import type { Kind, Power } from '../sim/ball.ts';

/** What makes a rival different is what they like to do, how well they see and how hard they run. The rules are the same for everyone. */
export interface Style {
  /** Seconds until a throw is read. */
  see: number;
  /** How far off the hands are, in seconds, as the width of a bell curve. */
  hand: number;
  /** Odds of being too late for a ball of middling weight right at them. A heavy one, a fast one or one they had to run for makes it likelier. */
  fumble: number;
  /** Part of full speed they run at: a ball where they are not gets past slow legs. */
  legs: number;
  /** Odds of throwing themselves into a slide for a ball. */
  dive: number;
  /** Odds of letting go on the first, second and third turn. */
  turns: [number, number, number];
  /** Taste for each throw. */
  body: Record<Kind, number>;
  /** Where they like to stand, metres from the line. */
  depth: number;
  /** How often they try to slip a ball. */
  slip: number;
  /** How far off the whoosh they let go. */
  letGo: number;
  /** Odds of throwing at the body instead of past it. */
  atBody: number;
  /** How close to the ice they aim when they throw past you: 0 the middle, 1 the ice. */
  wide: number;
  /** Layers they pack when they serve. */
  pack: [number, number, number];
  /** 0 throws anywhere, 1 looks where you are and picks the throw that hurts. */
  wit: number;
  /** Special snowballs they know. */
  powers?: Power[];
}

export const STYLES = {
  /** Winds up two or three turns, stands his ground. */
  bruno: { see: 0.34, hand: 0.058, fumble: 0.28, legs: 0.74, dive: 0.05, turns: [0.45, 0.45, 0.1], body: { drive: 0.86, curve: 0.04, skim: 0, lob: 0.1, smash: 0 }, depth: 5.5, slip: 0, letGo: 0.09, atBody: 0.65, wide: 0.45, pack: [0.1, 0.3, 0.6], wit: 0.25 },
  /** Never stands still, bends everything. */
  sanna: { see: 0.31, hand: 0.057, fumble: 0.23, legs: 0.8, dive: 0.15, turns: [0.7, 0.25, 0.05], body: { drive: 0.12, curve: 0.72, skim: 0.06, lob: 0.06, smash: 0.04 }, depth: 5, slip: 0.05, letGo: 0.07, atBody: 0.55, wide: 0.42, pack: [0.6, 0.3, 0.1], wit: 0.45, powers: ['time'] },
  /** Low and quick. */
  pim: { see: 0.29, hand: 0.05, fumble: 0.22, legs: 0.76, dive: 0.6, turns: [0.8, 0.18, 0.02], body: { drive: 0.2, curve: 0.12, skim: 0.56, lob: 0.02, smash: 0.1 }, depth: 4, slip: 0.25, letGo: 0.06, atBody: 0.6, wide: 0.48, pack: [0.8, 0.15, 0.05], wit: 0.55, powers: ['echo'] },
  /** Deep, patient, buries people. */
  magnus: { see: 0.27, hand: 0.042, fumble: 0.17, legs: 0.76, dive: 0.25, turns: [0.5, 0.4, 0.1], body: { drive: 0.3, curve: 0.08, skim: 0.06, lob: 0.34, smash: 0.22 }, depth: 6.5, slip: 0.05, letGo: 0.05, atBody: 0.6, wide: 0.5, pack: [0.1, 0.2, 0.7], wit: 0.75, powers: ['crystal'] },
  /** Everything, and she waits for your favourite. */
  oda: { see: 0.25, hand: 0.038, fumble: 0.14, legs: 0.82, dive: 0.45, turns: [0.6, 0.28, 0.12], body: { drive: 0.26, curve: 0.22, skim: 0.2, lob: 0.16, smash: 0.16 }, depth: 5.2, slip: 0.15, letGo: 0.04, atBody: 0.55, wide: 0.55, pack: [0.3, 0.3, 0.4], wit: 1, powers: ['time', 'echo', 'crystal'] },
} satisfies Record<string, Style>;

export type RivalName = keyof typeof STYLES;
