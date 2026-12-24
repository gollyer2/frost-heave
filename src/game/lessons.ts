import type { Drill } from '../ai/coach.ts';
import type { RivalName } from '../ai/styles.ts';
import type { Kind, Power } from '../sim/ball.ts';
import type { Match, MatchEvent } from '../sim/match.ts';
import type { Pic } from '../ui/pics.ts';

/** One exercise: what you read, what the coach does, and when it counts. */
export interface Task {
  pics: Pic[]; text: string; more?: string;
  drill: Drill;
  /** Who has the ball when a rally starts. */
  serve?: 0 | 1;
  times: number;
  /** Does this count? A word instead of true counts as well and says so. */
  ok: (e: MatchEvent, m: Match) => boolean | string;
  /** A word about what went wrong. */
  no?: (e: MatchEvent, m: Match) => string | null | undefined;
  /** The game runs this fast meanwhile. */
  pace?: number;
  /** The first time the world stands still until you press. */
  waits?: boolean;
  /** Places to run to. */
  spots?: [number, number][];
  /** Every one of these throws once, instead of a number of times. */
  kinds?: { name: string; pic: Pic; of: Kind[] }[];
  /** You get this special with a full charge, again and again. */
  charged?: Power;
  /** Counts up to this value instead. */
  grow?: number;
  /** Where you stand at the start. */
  stand?: number;
}
export interface Course { title: string; tasks: Task[]; end: string }

const mine = (e: MatchEvent) => e.t === 'catch' && e.side === 0;
const lostBy = (e: MatchEvent) => (e.t === 'point' && e.side === 1 ? e.why : null);
const timing = (e: MatchEvent) => (e.t === 'catch' && e.side === 0 ? (e.perfect ? 'Perfect!' : e.off < 0 ? 'Good. A little early.' : 'Good. A little late.') : false);
export const NAMES: Record<Power, string> = { time: 'Time Snowball', echo: 'Echo Snowball', crystal: 'Crystal Snowball' };
const tryIt = (p: Power, what: string): Task => ({ pics: ['right'], text: `The ${NAMES[p]} is yours now. ${what}`, more: 'Three perfect catches fill it. Then press the right button while the ball is in your mitts.', drill: { gives: { kind: 'drive', value: 2 } }, charged: p, times: 2, pace: 0.9, ok: (e) => e.t === 'power' && e.side === 0, no: (e) => (e.t === 'throw' && e.side === 0 ? 'Right button before you let go.' : null) });

/** Behind the house, with Oda: everything you need for a match. */
export const FIRST: Course = {
  title: 'Behind the house', end: 'That will do. They are waiting for you down at the lake.',
  tasks: [
    { pics: ['run'], text: 'Feet first. Run to the ring.', drill: { gives: null }, times: 2, spots: [[-3, 4], [2.6, 6.5]], ok: () => false },
    { pics: ['press'], text: 'A ring closes round you as the ball comes. Press when it is closed.', drill: { gives: { kind: 'drive', value: 1 } }, times: 3, pace: 0.8, waits: true, ok: timing, no: (e) => (e.t === 'miss' && e.side === 0 ? 'Too early.' : lostBy(e) ? 'Stand in its way, and press when the ring is closed.' : null) },
    { pics: ['hold'], text: 'Keep the button down, and the ball swings round you. Let go, and it leaves at the front.', more: 'Every turn makes it faster. After the third it falls apart.', drill: { gives: { kind: 'drive', value: 1 } }, times: 2, pace: 0.85, ok: (e) => e.t === 'throw' && e.side === 0 && e.turn >= 2 && (e.clean ? 'Exactly at the front: that is the fastest.' : true), no: (e) => (lostBy(e) === 'crumbled' ? 'That was a turn too many.' : e.t === 'throw' && e.side === 0 && e.turn < 2 ? 'Hold on for one more turn.' : null) },
    { pics: ['hold', 'move'], text: 'Your ball. Hold to pack it, let go to throw. The mouse aims: get it past me.', drill: { gives: null, takes: 'near' }, serve: 0, times: 2, ok: (e) => e.t === 'point' && e.side === 0 && (e.why === 'past' ? `Past me: half of ${e.value}.` : `You hit me! That counts all ${e.value}.`), no: (e) => (e.t === 'catch' && e.side === 1 ? 'Further away from me.' : null) },
    { pics: ['side'], text: 'Too heavy? Step aside. A ball that gets past you counts half.', more: 'Reach for it and miss, and it takes you along. Then it counts in full.', drill: { gives: { kind: 'drive', value: 8 } }, times: 1, pace: 0.85, ok: (e) => (lostBy(e) === 'past' ? 'Four instead of eight.' : mine(e) ? 'You caught that? Well. That is the other way.' : false), no: (e) => (lostBy(e) === 'hit' ? 'All eight. Hands down, and out of its way.' : null) },
    { pics: ['side', 'shift', 'space'], text: 'Now the heart of it: the ball does what your body does when it leaves.', drill: { gives: { kind: 'drive', value: 1 } }, times: 3, pace: 0.9, kinds: [{ name: 'Run sideways: it bends', pic: 'side', of: ['curve'] }, { name: 'Slide: it skims the snow', pic: 'shift', of: ['skim'] }, { name: 'Jump: it goes high, or slams down', pic: 'space', of: ['lob', 'smash'] }], ok: () => false },
    { pics: ['press'], text: 'Every catch makes the ball heavier, and worth one more. How big can we make it?', drill: { gives: { kind: 'drive', value: 1, spread: 1.4 } }, times: 1, grow: 7, pace: 0.95, ok: () => false, no: (e) => (e.t === 'point' ? `That was a ${e.value}. Again.` : null) },
  ],
};

/** A few throws with the rival before the match, whenever there is something new to answer. */
export const WARM: Partial<Record<RivalName, Course>> = {
  sanna: { title: 'Warming up with Sanna', end: 'Ready.', tasks: [
    { pics: ['side', 'press'], text: 'Her ball bends out and comes back. Go where it will be.', drill: { gives: { kind: 'curve', value: 2, spread: 1 } }, times: 2, ok: timing, no: (e) => (lostBy(e) ? 'It always comes back to where it was aimed.' : null) },
    { pics: ['press'], text: 'Her Time Snowball stops in the air, ticks twice, and flies on twice as fast.', more: 'The crumbs around it count down.', drill: { gives: { kind: 'drive', value: 2, power: 'time' } }, times: 2, ok: timing, no: (e) => (lostBy(e) ? 'The wait is always the same. Trust the ring.' : null) },
  ] },
  pim: { title: 'Warming up with Pim', end: 'Ready.', tasks: [
    tryIt('time', 'It stops in the air and throws them off their rhythm.'),
    { pics: ['side', 'shift', 'press'], text: 'Too low for standing mitts. Slide into it.', more: 'Or jump over it. That costs you half.', drill: { gives: { kind: 'skim', value: 2, beside: 1.6 } }, times: 2, pace: 0.9, ok: timing, no: (e) => (lostBy(e) ? 'Shift and a direction, then press when the ring is closed.' : null) },
    { pics: ['hold', 'press'], text: 'His Echo Snowball is the same throw twice. Catch the first, then press again for the second.', more: 'The second one melts into the ball you hold.', drill: { gives: { kind: 'drive', value: 2, power: 'echo' } }, times: 1, pace: 0.9, ok: (e) => e.t === 'merge' && e.side === 0 && (e.value ? 'Two in one.' : 'Caught. With a ball in your mitts it would have been worth one more.'), no: (e) => (e.t === 'point' && e.side === 1 && e.echo ? 'And there is the second.' : null) },
  ] },
  magnus: { title: 'Warming up with Magnus', end: 'Ready.', tasks: [
    tryIt('echo', 'Your throw comes twice.'),
    { pics: ['front', 'press'], text: 'A heavy ball shoves you back, and into the bank if you stand too deep.', more: 'Go up to the line for it. A perfect catch does not shove you at all.', drill: { gives: { kind: 'drive', value: 7 } }, times: 1, pace: 0.9, stand: 8, ok: (e) => e.t === 'pass' && e.side === 0 && e.turn === 1 && 'You stood your ground.', no: (e) => (lostBy(e) === 'buried' ? 'Right into the bank. Closer to the line.' : null) },
    { pics: ['back', 'press'], text: 'He throws high and deep. Run back under it.', drill: { gives: { kind: 'lob', value: 3 } }, times: 1, ok: timing },
    { pics: ['side'], text: 'His Crystal Snowball comes back off the banks. It only counts if it hits you.', more: 'From behind as well. Watch the marks on the snow.', drill: { gives: { kind: 'drive', value: 3, power: 'crystal', beside: 1 } }, times: 1, ok: (e) => (e.t === 'shatter' ? 'Broken. Nobody scores.' : mine(e) ? 'Caught. Now it is yours.' : false), no: (e) => (lostBy(e) === 'hit' ? 'It is still there after the bank.' : null) },
  ] },
  oda: { title: 'Warming up', end: 'She is ready.', tasks: [tryIt('crystal', 'It comes back off the banks and counts only when it hits. You can be hit as well.')] },
};
