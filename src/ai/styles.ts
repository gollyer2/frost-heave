import type { Kind, Power } from '../sim/ball.ts';

/** What makes a rival different is what they like to do, how well they see and how hard they run. The rules are the same for everyone. */
export interface Style {
  /** Seconds until a throw is read. */
  see: number;
  /** How far off the hands are, in seconds, as the width of a bell curve. */
  hand: number;
  /** Seconds the mitts open before the ball is there; left out, as much as the hands are off. */
  early?: number;
  /** Odds of being too late for a ball of middling weight right at them. A heavy one, a fast one, one they only just reach or did not expect makes it likelier; light ones hardly ever slip away. */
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
  /** Odds of going for the point with a heavy ball: next to the ice, where you are not. With a light one it is a third of that. */
  attack: number;
  /** Layers they pack when they serve. */
  pack: [number, number, number];
  /** 0 throws anywhere and remembers nothing; 1 picks the throw that hurts and knows your habits. */
  wit: number;
  /** Special snowballs they know. */
  powers?: Power[];
}

export const STYLES = {
  /** Winds up two or three turns, stands his ground. */
  bruno: { see: 0.3, hand: 0.055, fumble: 0.27, legs: 0.96, dive: 0.5, turns: [0.45, 0.45, 0.1], body: { drive: 0.86, curve: 0.04, skim: 0, lob: 0.1, smash: 0 }, depth: 5.5, slip: 0, letGo: 0.09, attack: 0.75, pack: [0.1, 0.3, 0.6], wit: 0.6 },
  /** Never stands still, bends everything. */
  sanna: { see: 0.26, hand: 0.05, fumble: 0.18, legs: 1, dive: 0.65, turns: [0.7, 0.25, 0.05], body: { drive: 0.12, curve: 0.72, skim: 0.06, lob: 0.06, smash: 0.04 }, depth: 5.3, slip: 0.05, letGo: 0.07, attack: 1, pack: [0.6, 0.3, 0.1], wit: 0.65, powers: ['time'] },
  /** Low and quick. */
  pim: { see: 0.27, hand: 0.048, fumble: 0.29, legs: 0.95, dive: 0.95, turns: [0.8, 0.18, 0.02], body: { drive: 0.2, curve: 0.12, skim: 0.56, lob: 0.02, smash: 0.1 }, depth: 4.8, slip: 0.25, letGo: 0.06, attack: 0.7, pack: [0.8, 0.15, 0.05], wit: 0.75, powers: ['echo'] },
  /** Deep, patient, buries people. */
  magnus: { see: 0.23, hand: 0.042, fumble: 0.14, legs: 1, dive: 0.6, turns: [0.5, 0.4, 0.1], body: { drive: 0.3, curve: 0.08, skim: 0.06, lob: 0.34, smash: 0.22 }, depth: 6.5, slip: 0.05, letGo: 0.05, attack: 1, pack: [0.1, 0.2, 0.7], wit: 0.85, powers: ['crystal'] },
  /** Everything, and she waits for your favourite. */
  oda: { see: 0.24, hand: 0.038, fumble: 0.2, legs: 1, dive: 0.8, turns: [0.6, 0.28, 0.12], body: { drive: 0.26, curve: 0.22, skim: 0.2, lob: 0.16, smash: 0.16 }, depth: 5.5, slip: 0.15, letGo: 0.04, attack: 1, pack: [0.3, 0.3, 0.4], wit: 1, powers: ['time', 'echo', 'crystal'] },
} satisfies Record<string, Style>;

export type RivalName = keyof typeof STYLES;

/** The same person on a kinder day: slower eyes, colder hands, goes for the point less often and does not pay so much attention to your habits. Asked for in the settings, or offered after a defeat. */
export const easier = (st: Style): Style => ({ ...st, see: st.see * 1.3, fumble: st.fumble * 2, legs: st.legs * 0.92, dive: st.dive * 0.5, attack: st.attack * 0.55, wit: st.wit * 0.5 });
