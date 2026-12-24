import { POWERS, type Kind, type Power } from '../sim/ball.ts';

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
  /** How well they use a special snowball and deal with one, 0 to 1. */
  craft?: number;
  /** How many throws they think of before they take the one that is hardest to get. */
  looks?: number;
  /** How much the score gets to them: 1 like anybody, 0 not at all. */
  nerve?: number;
}

export const STYLES = {
  /** Winds up two or three turns, stands his ground. */
  bruno: { see: 0.3, hand: 0.055, fumble: 0.27, legs: 0.96, dive: 0.5, turns: [0.45, 0.45, 0.1], body: { drive: 0.86, curve: 0.04, skim: 0, lob: 0.1, smash: 0 }, depth: 5.5, slip: 0, letGo: 0.09, attack: 0.75, pack: [0.1, 0.3, 0.6], wit: 0.6, powers: ['avalanche'] },
  /** Never stands still, bends everything. */
  sanna: { see: 0.265, hand: 0.05, fumble: 0.21, legs: 1, dive: 0.65, turns: [0.7, 0.25, 0.05], body: { drive: 0.12, curve: 0.72, skim: 0.06, lob: 0.06, smash: 0.04 }, depth: 5.3, slip: 0.05, letGo: 0.07, attack: 1, pack: [0.6, 0.3, 0.1], wit: 0.65, powers: ['time'] },
  /** Low and quick. */
  pim: { see: 0.258, hand: 0.046, fumble: 0.225, legs: 0.98, dive: 0.95, turns: [0.8, 0.18, 0.02], body: { drive: 0.2, curve: 0.12, skim: 0.56, lob: 0.02, smash: 0.1 }, depth: 4.8, slip: 0.25, letGo: 0.06, attack: 0.7, pack: [0.8, 0.15, 0.05], wit: 0.75, powers: ['echo'] },
  /** Deep, patient, buries people. */
  magnus: { see: 0.255, hand: 0.045, fumble: 0.19, legs: 1, dive: 0.6, turns: [0.5, 0.4, 0.1], body: { drive: 0.3, curve: 0.08, skim: 0.06, lob: 0.36, smash: 0.18 }, depth: 6.5, slip: 0.05, letGo: 0.06, attack: 0.9, pack: [0.1, 0.2, 0.7], wit: 0.85, powers: ['crystal'] },
  /** Everything, and she waits for your favourite. */
  oda: { see: 0.245, hand: 0.038, fumble: 0.2, legs: 1, dive: 0.8, turns: [0.6, 0.28, 0.12], body: { drive: 0.26, curve: 0.22, skim: 0.2, lob: 0.16, smash: 0.16 }, depth: 5.5, slip: 0.15, letGo: 0.04, attack: 1, pack: [0.3, 0.3, 0.4], wit: 1, powers: ['avalanche', 'time', 'echo', 'crystal'] },
} satisfies Record<string, Style>;

export type RivalName = keyof typeof STYLES;

/** From a kind day to the worst one. */
export const LEVELS = ['Easy', 'Normal', 'Hard', 'Very hard', 'Near impossible'] as const;
export type Level = 0 | 1 | 2 | 3 | 4;

/** What a day changes. Factors for see, hand, letGo, fumble and attack; early in widths of the hand; from 0 to 1 how much is missing to the best there is for dive and wit, below 0 how much is gone; spin moves throws from one turn to three. */
const DAYS: { see: number; hand: number; early: number; fumble: number; legs: number; dive: number; attack: number; wit: number; spin: number; craft: number; looks: number; nerve: number }[] = [
  { see: 1.2, hand: 1.1, early: 1.1, fumble: 1.5, legs: 0.96, dive: -0.35, attack: 0.65, wit: -0.35, spin: 0, craft: 0.15, looks: 1, nerve: 1 },
  { see: 0.92, hand: 0.92, early: 0.9, fumble: 0.75, legs: 1, dive: 0.2, attack: 1.15, wit: 0.2, spin: 0.15, craft: 0.45, looks: 1, nerve: 1 },
  { see: 0.82, hand: 0.8, early: 0.75, fumble: 0.5, legs: 1, dive: 0.45, attack: 1.3, wit: 0.45, spin: 0.2, craft: 0.65, looks: 2, nerve: 0.8 },
  { see: 0.7, hand: 0.6, early: 0.55, fumble: 0.28, legs: 1, dive: 0.75, attack: 1.6, wit: 0.7, spin: 0.3, craft: 0.85, looks: 3, nerve: 0.5 },
  { see: 0.33, hand: 0.2, early: 0, fumble: 0, legs: 1, dive: 1, attack: 9, wit: 1, spin: 0.7, craft: 1, looks: 8, nerve: 0 },
];

const ANY: Record<Kind, number> = { drive: 0.32, curve: 0.18, skim: 0.2, lob: 0.12, smash: 0.18 };

/** The same person on such a day. What they like to throw, where they stand and what you both are able to do stays the same: only eyes, hands and head differ. */
export function atLevel(st: Style, level: Level): Style {
  const d = DAYS[level], up = (p: number, k: number) => (k < 0 ? p * (1 + k) : p + (1 - p) * k), [one, two, three] = st.turns, gone = one * d.spin;
  // On the worst day nobody sticks to what they like best: they throw whatever hurts.
  const all = [0, 0, 0, 0.3, 0.7][level], body = Object.fromEntries((Object.keys(st.body) as Kind[]).map((k) => [k, st.body[k] * (1 - all) + ANY[k] * all])) as Record<Kind, number>;
  // And everybody knows every special snowball.
  const powers = level === 4 ? POWERS : level === 3 && st.powers && !st.powers.includes('avalanche') ? ['avalanche' as Power, ...st.powers] : st.powers;
  return { ...st, body, powers, depth: st.depth * (1 - all) + 5.4 * all, see: st.see * d.see, hand: st.hand * d.hand, early: (st.early ?? st.hand) * d.early, fumble: st.fumble * d.fumble, legs: level === 4 ? 1 : st.legs * d.legs, dive: up(st.dive, d.dive), letGo: st.letGo * d.hand, attack: st.attack * d.attack, wit: up(st.wit, d.wit), turns: [one - gone, two + gone * 0.4, three + gone * 0.6], craft: d.craft, looks: d.looks, nerve: d.nerve };
}
