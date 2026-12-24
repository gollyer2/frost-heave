import type { Drill } from '../ai/coach.ts';
import type { RivalName } from '../ai/styles.ts';
import type { Kind, Power } from '../sim/ball.ts';
import type { Match, MatchEvent } from '../sim/match.ts';
import { POWER } from '../sim/tune.ts';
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
}
export interface Course { title: string; tasks: Task[]; end: string }

const mine = (e: MatchEvent) => e.t === 'catch' && e.side === 0;
const lostBy = (e: MatchEvent) => (e.t === 'point' && e.side === 1 ? e.why : null);
/** Closer to the line than this, a hanging Time Snowball is within an arm's length. */
const FRONT = 2.6;
/** A catch is a catch; pressing just as the ring closes makes it a perfect one. */
const caught = (e: MatchEvent) => (e.t === 'catch' && e.side === 0 ? (e.perfect ? 'Perfect!' : 'Caught.') : false);
const timing = (e: MatchEvent) => (e.t === 'catch' && e.side === 0 ? (e.perfect ? 'Perfect!' : e.off < 0 ? 'Good. You pressed a little early.' : 'Good. You pressed a little late.') : false);
export const NAMES: Record<Power, string> = { avalanche: 'Avalanche Snowball', time: 'Time Snowball', echo: 'Echo Snowball', crystal: 'Crystal Snowball' };
/** How to get one and when to use it: the same words everywhere. */
export const HOW = 'Every catch fills a dot, a perfect one two. With three dots the right button works at any time.';
/** Your own special, again and again, until you have really used it. */
const tryIt = (p: Power, text: string, ok: Task['ok'], no: Task['no'], more: Partial<Task> = {}): Task => ({
  pics: ['right'], text, more: HOW, drill: { gives: { kind: 'drive', value: 2 }, takes: false }, charged: p, times: 2, pace: 0.9, ok,
  no: (e, m) => (e.t === 'throw' && e.side === 0 && !m.balls.some((b) => b.by === 0 && b.power === p) ? 'Right button first, then let go.' : no?.(e, m)), ...more,
});
/** It counts when you have pointed somewhere else while your ball waited. */
function aimed(off: 'go' | 'echo'): [Task['ok'], Task['no']] {
  let from = 0; const at = (m: Match) => m.balls.find((b) => b.by === 0 && (off === 'echo' ? b.echo : b.power === 'time'))?.ax ?? from, moved = (m: Match) => Math.abs(at(m) - from) > 1.2, gone = (e: MatchEvent) => e.t === off && e.side === 0;
  return [(e, m) => { if (e.t === 'throw' && e.side === 0) from = at(m); return gone(e) && moved(m) && 'Nobody sees that coming.'; }, (e, m) => (gone(e) && !moved(m) ? 'Move the mouse while it waits.' : null)];
}

/** Behind the house, with Oda: everything you need for a match. */
export const FIRST: Course = {
  title: 'Behind the house', end: 'That will do. They are waiting for you down at the lake.',
  tasks: [
    { pics: ['run'], text: 'Feet first. Run to the ring.', drill: { gives: null }, times: 2, spots: [[3, 4.2], [-2.2, 2.2]], ok: () => false },
    { pics: ['run', 'hold'], text: 'Stand in the circle and hold the button. Your mitts stay open, and the ball sticks.', drill: { gives: { kind: 'drive', value: 1, spread: 2 } }, times: 3, pace: 0.85, waits: true, ok: caught, no: (e) => (lostBy(e) ? 'Into the circle, and keep the button down.' : null) },
    { pics: ['side', 'shift', 'hold'], text: 'Too far to run? Slide there, with the button down. It reaches as far as the dashed circle.', drill: { gives: { kind: 'drive', value: 3, beside: 3.9, away: true } }, times: 2, pace: 0.9, ok: (e) => e.t === 'catch' && e.side === 0 && e.slid && 'Got it.', no: (e) => (mine(e) ? 'On your feet. Now with a slide: Shift and a direction.' : lostBy(e) ? 'Shift and a direction, with the button down.' : null) },
    { pics: ['move', 'let'], text: 'Your ball. Hold to pack it, and aim with the mouse: it flies straight along the blue lane. Let go, and get it past me.', drill: { gives: null, takes: 'near' }, serve: 0, times: 2, ok: (e) => e.t === 'point' && e.side === 0 && (e.why === 'past' ? `Past me: half of ${e.value}.` : `You hit me! That counts all ${e.value}.`), no: (e) => (e.t === 'catch' && e.side === 1 ? 'Further away from me.' : null) },
    { pics: ['hold'], text: 'Keep holding, and the ball swings round you. Every turn makes it faster.', more: 'The circle at your feet counts them. When it is full, the ball falls apart.', drill: { gives: { kind: 'drive', value: 1 } }, times: 2, pace: 0.9, ok: (e) => e.t === 'throw' && e.side === 0 && e.turn >= 2, no: (e) => (lostBy(e) === 'crumbled' ? 'That was a turn too many.' : e.t === 'throw' && e.side === 0 && e.turn < 2 ? 'Hold on a little longer.' : null) },
    { pics: ['lean', 'shift', 'space'], text: 'Now the heart of it: the ball does what your body does when you let go.', drill: { gives: { kind: 'drive', value: 1 } }, times: 3, pace: 0.9, kinds: [{ name: 'Lean: it bends, and still ends where you aim', pic: 'lean', of: ['curve'] }, { name: 'Slide: it skims the snow', pic: 'shift', of: ['skim'] }, { name: 'Jump: it goes high, or slams down', pic: 'space', of: ['lob', 'smash'] }], ok: () => false },
    { pics: ['side'], text: 'You need not catch everything. A ball that gets past you counts only half.', drill: { gives: { kind: 'drive', value: 8 } }, times: 1, pace: 0.85, ok: (e) => (lostBy(e) === 'past' ? 'Four instead of eight.' : mine(e) ? 'You caught that? Well. That is the other way.' : false), no: (e) => (lostBy(e) === 'hit' ? 'All eight. Out of its way, or hold.' : null) },
    { pics: ['press'], text: 'A last thing: press in the very moment the outer ring meets the circle, and the catch is perfect. It does not push you, and your throw is faster.', drill: { gives: { kind: 'drive', value: 2 } }, times: 3, pace: 0.9, ok: timing, no: (e) => (lostBy(e) ? 'Better too early than not at all.' : null) },
    { pics: ['hold'], text: 'Every catch makes the ball heavier, and worth one more. How big can we make it?', drill: { gives: { kind: 'drive', value: 1, spread: 1.4 } }, times: 1, grow: 7, pace: 0.95, ok: () => false, no: (e) => (e.t === 'point' ? `That was a ${e.value}. Again.` : null) },
  ],
};

/** A few throws with the rival before the match, whenever there is something new to answer. */
export const WARM: Partial<Record<RivalName, Course>> = {
  bruno: { title: 'Warming up with Bruno', end: 'Ready.', tasks: [
    tryIt('avalanche', 'Oda gave you the Avalanche Snowball. Press the right button, then throw: it gains three points on its way.', (e, m) => { const b = e.t === 'grow' && m.balls.find((q) => q.power === 'avalanche' && q.by === 0); return !!b && b.grown === POWER.grow && `From ${b.value - b.grown} to ${b.value}.`; }, () => null),
    { pics: ['back'], text: 'Go right back to your bank for a moment.', drill: { gives: null }, times: 1, spots: [[0.4, 9.15]], ok: () => false },
    { pics: ['front', 'hold'], text: 'He has one as well. A ball shoves whoever catches it, and this one most of all. From the striped snow you would end in the bank. Step forward, off the stripes.', more: 'A perfect catch does not shove you at all.', drill: { gives: { kind: 'drive', value: 3, power: 'avalanche' } }, times: 1, pace: 0.9, ok: (e) => e.t === 'throw' && e.side === 0 && 'You stood your ground.', no: (e) => (lostBy(e) === 'buried' ? 'Right into the bank. Off the stripes.' : lostBy(e) ? 'Into the circle, with the button down.' : null) },
  ] },
  sanna: { title: 'Warming up with Sanna', end: 'Ready.', tasks: [
    { pics: ['side', 'hold'], text: 'Her ball bends out and comes back. Go to the circle, not to the ball.', drill: { gives: { kind: 'curve', value: 2, spread: 1 } }, times: 2, ok: caught, no: (e) => (lostBy(e) ? 'It always comes back to the circle.' : null) },
    { pics: ['front', 'hold'], text: 'Her Time Snowball stops in the air and ticks twice. Run up to the front circle, and take it while it hangs.', more: 'The crumbs around it count down.', drill: { gives: { kind: 'drive', value: 2, power: 'time' } }, times: 1, pace: 0.85, ok: (e, m) => mine(e) && m.a[0].z < FRONT && 'Plucked out of the air.', no: (e) => (mine(e) ? 'Caught. Now once while it hangs.' : lostBy(e) ? 'Up to the front circle, with the button down.' : null) },
    { pics: ['side', 'hold'], text: 'Too far to run? Then wait in the middle. It flies on much faster, to where she aims last.', drill: { gives: { kind: 'drive', value: 2, power: 'time', then: 2.2 } }, times: 1, pace: 0.9, ok: caught, no: (e) => (lostBy(e) ? 'The circle moves until it flies on.' : null) },
  ] },
  pim: { title: 'Warming up with Pim', end: 'Ready.', tasks: [
    tryIt('time', 'The Time Snowball is yours now. It stops over the line. Move the mouse while it hangs: it flies on to where you aim by then.', ...aimed('go'), { pics: ['right', 'move'] }),
    { pics: ['side', 'shift', 'hold'], text: 'His ball skims the snow. Stand right behind it, or slide: a slide reaches as far as the dashed circle.', more: 'Or jump over it. That costs you half.', drill: { gives: { kind: 'skim', value: 2, beside: 1.7 } }, times: 2, pace: 0.9, ok: caught, no: (e) => (lostBy(e) ? 'Shift and a direction, with the button down.' : null) },
    { pics: ['hold', 'side'], text: 'His Echo Snowball is the same throw twice, 1.1 seconds apart. Catch the first and throw it back. Then run to the circle of the second.', drill: { gives: { kind: 'drive', value: 2, power: 'echo', then: 2.4 } }, times: 1, pace: 0.9, ok: (e) => e.t === 'merge' && e.side === 0 && 'Both of them.', no: (e) => (e.t === 'point' && e.side === 1 ? (e.echo ? 'The second one was still coming. Look for its circle.' : 'Catch the first one, then the second.') : null) },
  ] },
  magnus: { title: 'Warming up with Magnus', end: 'Ready.', tasks: [
    tryIt('echo', 'The Echo Snowball is yours now. Your throw comes again 1.1 seconds later. Move the mouse meanwhile: the second one goes where you aim by then.', ...aimed('echo'), { pics: ['right', 'move'], drill: { gives: { kind: 'drive', value: 2 } } }),
    { pics: ['back', 'hold'], text: 'He throws high and deep. The circle lies where it comes down.', drill: { gives: { kind: 'lob', value: 3 } }, times: 1, ok: caught },
    { pics: ['side'], text: 'His Crystal Snowball is fast ice. If it gets past you, it comes back from your bank, straight at you. Nobody can catch it from behind: step aside.', drill: { gives: { kind: 'drive', value: 3, power: 'crystal', beside: 2.8, away: true } }, times: 1, ok: (e) => (e.t === 'shatter' ? 'Broken. Half its points instead of all.' : mine(e) ? 'Caught before it got past. Even better.' : false), no: (e) => (lostBy(e) === 'hit' ? 'Step aside as soon as it hits the bank.' : null) },
  ] },
  oda: { title: 'Warming up', end: 'She is ready.', tasks: [tryIt('crystal', 'The Crystal Snowball is yours now. It is fast, however light. Throw it past me: then it comes back from behind.', (e) => e.t === 'glass' && 'And back it comes.', (e) => (e.t === 'point' && e.side === 0 && e.why === 'hit' ? 'A hit. Now once past me.' : null))] },
};
