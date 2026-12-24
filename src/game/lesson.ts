import type { Coach } from '../ai/coach.ts';
import { aimedAt, type Kind } from '../sim/ball.ts';
import type { Match, MatchEvent } from '../sim/match.ts';
import { inReach } from '../sim/swing.ts';
import { POWER } from '../sim/tune.ts';
import type { Course, Task } from './lessons.ts';
import type { Play } from './play.ts';

/** What the page shows about the exercise. */
export interface Board { task: Task; done: number; of: number; ticks: boolean[]; now: boolean }

/** Leads through a course, one exercise after the other. The game goes on underneath. */
export class Lesson {
  at = -1; private n = 0; private t = 0; private read = 0; private cool = -1; private got = new Set<number>(); private waited = false; private standing = false;
  private play: Play; private coach: Coach; course: Course; private own = 1;
  show: (b: Board) => void = () => {}; note: (text: string, good: boolean) => void = () => {}; over: () => void = () => {};

  constructor(play: Play, coach: Coach, course: Course) { this.play = play; this.coach = coach; this.course = course; }

  /** How fast you like the game: every exercise is slowed down from there. */
  set slow(v: number) { this.own = v; this.play.pace = (this.task?.pace ?? 1) * v; }

  get task(): Task | undefined { return this.course.tasks[this.at]; }
  start() { this.at = -1; this.next(); }

  private next() {
    const m = this.play.match; this.at++; this.n = 0; this.cool = -1; this.got.clear(); this.waited = false; this.standing = false; const k = this.task;
    this.play.world.guide.spot(null); if (!k) { this.coach.drill = { gives: null }; this.play.pace = this.own; this.over(); return; }
    this.coach.drill = k.drill; this.coach.rest = true; this.read = this.t + 1.0 + (k.text.length + (k.more?.length ?? 0)) * 0.016; this.play.pace = (k.pace ?? 1) * this.own; m.server = k.serve ?? 1;
    if (k.spots) this.play.world.guide.spot(k.spots[0]); this.tell();
  }
  private tell(now = false) { const k = this.task; if (k) this.show({ task: k, done: this.n, of: k.times, ticks: (k.kinds ?? []).map((_, i) => this.got.has(i)), now }); }

  private count(word: boolean | string) {
    const k = this.task!; this.n++; this.note(typeof word === 'string' ? word : 'Good.', true); this.tell();
    if (this.n >= k.times) this.cool = this.t + (typeof word === 'string' ? 1.3 : 0.8);
  }

  event(e: MatchEvent, m: Match) {
    const k = this.task; m.score[0] = m.score[1] = 0;
    if (e.t === 'serve' && k) m.server = k.serve ?? 1;
    // The exercise is done: the coach takes the last ball and lets it fall.
    if (this.cool >= 0) return;
    if (!k) return;
    const word = k.ok(e, m); if (word) return this.count(word);
    if (k.kinds && e.t === 'throw' && e.side === 0) { const i = k.kinds.findIndex((q) => q.of.includes(e.kind as Kind)); if (i >= 0 && !this.got.has(i)) { this.got.add(i); return this.count(k.kinds[i].name.split(':')[1].trim().replace(/^./, (c) => c.toUpperCase()) + '.'); } }
    if (k.grow && e.t === 'catch') { if (e.value >= k.grow) return this.count(`${e.value}!`); this.note(`${e.value}`, true); }
    const no = k.no?.(e, m); if (no) this.note(no, false);
  }

  /** The best moment has come and nobody has pressed: the world stands still until you do. */
  private hold(m: Match) {
    const k = this.task, c = this.play.controls; if (!c) return; const first = !!k?.waits && !this.waited && this.n === 0; c.mute = first && !this.play.still;
    if (!first) return;
    const b = m.balls.find((q) => (q.state === 'fly' || q.state === 'stuck') && aimedAt(q) === 0); if (this.play.still) return;
    if (b && b.since >= 0 && m.a[0].hands === 'free' && (b.state === 'stuck' || inReach(m.a[0], b))) { c.mute = false; this.play.still = true; this.tell(true); }
  }

  frame(dt: number) {
    if (this.play.paused) return; this.t += dt; const m = this.play.match, k = this.task, me = m.a[0]; if (!k) return;
    this.hold(m); if (k.waits && this.n > 0 && !this.waited) { this.waited = true; this.tell(); }
    if (k.charged) { m.powers[0] = [k.charged]; if (me.perfects < POWER.need) me.perfects = POWER.need; }
    if (this.coach.rest && this.t > this.read && this.cool < 0) this.coach.rest = false;
    if (k.spots && this.cool < 0) { const s = k.spots[this.n]; if (s && Math.hypot(me.x - s[0], me.z - s[1]) < 0.75) { this.count(true); this.play.world.guide.spot(k.spots[this.n] ?? null); } }
    if (this.cool >= 0 && this.t > this.cool) {
      // Not while the ball is in the air: that would look as if it vanished.
      const held = m.held(1) ?? m.held(0), quiet = m.phase === 'serve' && !held; if (held || quiet || m.phase === 'point') { if (held) { const n = m.events.length; m.drop(); for (const e of m.events.slice(n)) this.play.tell(e); } if (m.phase === 'point') return; this.next(); }
    }
  }
}
