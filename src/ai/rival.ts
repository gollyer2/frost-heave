import { inAir, isSliding, noInput, type Input } from '../sim/athlete.ts';
import { aimedAt, type Ball, type Kind } from '../sim/ball.ts';
import { ahead, clamp, other, right, type Side } from '../sim/court.ts';
import { forecast, type Spot } from '../sim/forecast.ts';
import type { Match } from '../sim/match.ts';
import { Rng } from '../sim/rng.ts';
import { seen, turnOf } from '../sim/swing.ts';
import { BODY, CATCH, COURT, JUMP, PACK, POWER, PUSH, RUN, SLIDE, pushOf, radius } from '../sim/tune.ts';
import { Memory, third } from './memory.ts';
import type { Style } from './styles.ts';

const EDGE = COURT.wide - 0.4;
/** How far they step to the side where they expect the next ball, and how far to the other one to leave a gap on purpose. */
const LEAN = 1.6, GAP = 1.2;

type Stance = 'stand' | 'slide' | 'air';

/** How the next ball will be taken: where to be, when, and how. */
interface Plan { at: number; x: number; z: number; ballX: number; stance: Stance; off: number; slip: boolean }

/** What to do with the ball in the mitts. */
export interface Throw { kind: Kind; turn: number; ax: number; az: number; go: number; run: number }

/**
 * A computer player. It presses the same buttons as a person, reads a throw with a delay and misses the
 * moment by a human amount. It never looks at anything a person could not see.
 */
export class Rival {
  readonly side: Side;
  style: Style;
  protected rng: Rng;
  private readAt = -1;
  private ball: Ball | null = null;
  private plan: Plan | null = null;
  private toss: Throw | null = null;
  private lost = false; // no way to reach this one
  private hope = 0; // and how far off the hands are if it comes close after all
  private leap = false; // whether they throw themselves after it
  private down = false;
  private packFor = 0;
  private wait = 0;
  private arm = 0; // when to turn the ball special, 0 not at all
  private echo: { ball: Ball; keep: boolean } | null = null;
  private drift = 0; private driftT = 0;
  private bait = 1; // the side they stand on when they leave a gap
  /** Where the other one's balls went. */
  memory = new Memory();
  /** How wrong they were about this ball: 1 on the wrong foot, 0 no idea, -1 knew it all along. */
  private wrong = 0;
  /** How many throws they have seen, and of how many they knew where they would go. */
  saw = 0; knew = 0;
  /** What the other one likes to throw, counted. */
  habits: Record<Kind, number> = { drive: 0, curve: 0, skim: 0, lob: 0, smash: 0 };

  constructor(side: Side, style: Style, seed = 1) { this.side = side; this.style = style; this.rng = new Rng(seed); }

  input(m: Match): Input {
    const s = this.side, a = m.a[s], i = noInput(s), st = this.style, f = ahead(s);
    for (const e of m.events) {
      if (e.t === 'throw' && e.side !== s) {
        const total = Object.values(this.habits).reduce((q, v) => q + v, 0);
        const known = total > 4 ? this.habits[e.kind] / total : 0.2;
        this.habits[e.kind]++;
        this.ball = m.balls.find((b) => b.by !== s && b.state === 'fly') ?? null; this.plan = null; this.lost = false; this.echo = null;
        // Whoever remembers your throws sees the usual one sooner, and is on the wrong foot when you do something else.
        // If everything goes next to the ice, whichever side, that is half of what there is to know.
        const x = this.ball ? this.lands(this.ball) : 0, g = this.memory.next(a.x), sure = st.wit * g.sure, right = g.to === third(x), edge = third(x) ? st.wit * this.memory.edge : 0; this.wrong = right ? -Math.max(sure, 0.7 * edge) : sure * (1 - edge) - 0.7 * edge;
        this.saw++; if (right && g.sure > 0.35) this.knew++;
        const sooner = Math.max(0.55 * st.wit * clamp((known - 0.3) / 0.5, 0, 1), right ? 0.75 * sure : 0, 0.45 * edge);
        this.readAt = m.t + st.see * this.rng.between(0.85, 1.2) * (1 - sooner) * (right ? 1 : 1 + 0.6 * sure) * (1 - 0.12 * this.mood(m)); this.memory.saw(x, a.x); this.bait = this.rng.chance(0.5) ? 1 : -1;
      } else if (e.t === 'glass') { this.ball = m.balls.find((b) => b.power === 'crystal' && b.state === 'fly') ?? this.ball; this.plan = null; this.lost = false; this.readAt = m.t + st.see * 0.6; }
      else if (e.t === 'point' || e.t === 'serve' || e.t === 'shatter') { this.echo = null; this.ball = null; this.plan = null; this.toss = null; this.wait = 0; }
      else if (e.t === 'catch' && e.side === s) { this.toss = null; this.plan = null; }
    }
    if (a.hands === 'down' || m.phase === 'over') return this.done(i, false);

    if (a.hands === 'pack') {
      if (!this.packFor) { const n = +this.rng.pick({ 1: st.pack[0], 2: st.pack[1], 3: st.pack[2] }); this.packFor = (n - 1) * PACK.layer + 0.3 + this.rng.next() * 0.15; }
      // A serve goes off as soon as the hand opens, so the aim has to be there before that.
      const q = (this.toss ??= this.choose(m, m.held(s)!)); i.ax = q.ax; i.az = q.az; if (q.kind === 'curve') i.lean = q.run;
      return this.done(i, a.handsT < this.packFor);
    }
    this.packFor = 0;
    if (a.hands === 'hold') return this.swing(m, i);
    this.toss = null;

    if (m.phase === 'serve' && m.server === s) {
      // Walks to the place it likes, breathes, and starts.
      if (!this.wait) this.wait = m.t + this.rng.between(0.7, 1.4);
      this.runTo(i, a, this.drift, -f * st.depth);
      return this.done(i, m.t > this.wait && (this.down || a.hands === 'free') && Math.abs(-a.z * f - st.depth) < 1.5);
    }
    // An echo is still on its way although the first ball is gone again.
    if (m.phase === 'rally' && (!this.ball || this.ball.state === 'gone' || aimedAt(this.ball) !== s)) { const e = m.balls.find((b) => b.echo && aimedAt(b) === s && b.state === 'fly'); if (e) { this.ball = e; this.plan = null; this.lost = false; this.readAt = m.t; } }
    if (this.ball && this.ball.state !== 'gone' && this.ball.state !== 'held' && aimedAt(this.ball) === s && m.phase === 'rally') {
      if (m.t >= this.readAt) return this.take(m, i);
      this.home(m, i); // still reading, already on the way back to the middle
      return this.done(i, false);
    }
    // The ball is over there: back to the middle, never quite still.
    this.home(m, i);
    return this.done(i, false);
  }

  /** Behind they pull themselves together, in front they get careless: from -1 to 1. */
  private mood(m: Match): number { return clamp((m.score[other(this.side)] - m.score[this.side]) / 8, -1, 1); }

  /** Where a ball that has just left comes past them. */
  private lands(b: Ball): number { const f = ahead(this.side), way = forecast(b); return (way.find((q) => -q.z * f > 5.2) ?? way.at(-1))?.x ?? b.x; }

  private home(m: Match, i: Input) {
    const s = this.side, a = m.a[s];
    if (m.t > this.driftT) { this.driftT = m.t + this.rng.between(0.4, 1.1); this.drift = this.rng.bell(0.45) + clamp(m.a[other(s)].x * 0.1, -0.4, 0.4); }
    // Whoever always throws into the gap gets one, on purpose. Otherwise a step to where the next one will come from habit. You can see both, and throw to the other side.
    const g = this.memory.next(a.x), trap = this.style.wit * this.memory.open, sure = this.style.wit * g.sure, gap = g.bet === 'open' || trap >= sure;
    this.runTo(i, a, gap ? this.drift * (1 - trap) + this.bait * GAP * Math.min(1, 1.5 * trap) : this.drift * (1 - sure) + g.to * LEAN * sure, -ahead(s) * this.style.depth);
  }

  private done(i: Input, down: boolean): Input {
    i.down = down; i.press = down && !this.down; i.release = !down && this.down; this.down = down;
    return i;
  }

  private runTo(i: Input, a: Match['a'][0], x: number, z: number, near = 0.08) {
    const dx = x - a.x - a.vx * 0.05, dz = z - a.z - a.vz * 0.05, d = Math.hypot(dx, dz);
    if (d > near) { const k = Math.min(1, d / 0.5) * this.style.legs; i.mx = (dx / d) * k; i.mz = (dz / d) * k; }
  }

  // ---- taking a ball

  private take(m: Match, i: Input): Input {
    const a = m.a[this.side], b = this.ball!, f = ahead(this.side);
    if (!this.plan && !this.lost) { this.plan = this.think(m, b); this.lost = !this.plan; this.hope = this.rng.bell(this.style.hand * 1.2); this.leap = this.rng.chance(this.style.dive); }
    const p = this.plan;
    if (!p && (b.power === 'crystal' || b.echo)) { this.dodge(a, b, i); return this.done(i, false); } // past me costs nothing
    if (!p) {
      // Out of reach by the book. Dive for it anyway.
      this.runTo(i, a, clamp(b.x, -EDGE, EDGE), a.z);
      const { front, side } = seen(a, b), eta = b.since >= 0 ? -b.since : (front - BODY.r - radius(b.value)) / Math.max(1, Math.abs(b.vz));
      if (this.leap && Math.abs(side) > 1.4 && eta < 0.4) i.slide = true;
      const near = Math.abs(side + (b.vx - a.vx) * right(this.side) * Math.max(eta, 0)) < CATCH.slideReach + radius(b.value);
      return this.done(i, near && eta <= -this.hope);
    }
    const left = p.at - m.t, dx = p.x - a.x;

    if (p.stance === 'slide') {
      const need = Math.abs(dx) / 10;
      if (!isSliding(a) && !inAir(a) && a.slideWait <= 0 && left < clamp(need + 0.06, 0.12, SLIDE.time)) { i.slide = true; i.mx = Math.sign(dx) || 1; }
      else if (!isSliding(a)) this.runTo(i, a, p.x - Math.sign(dx) * Math.min(Math.abs(dx), 1.6), p.z);
    } else if (p.stance === 'air') {
      if (left > 0.32) this.runTo(i, a, p.x, p.z); else if (!inAir(a) && left > 0) i.jump = true;
    } else if (p.slip) {
      this.runTo(i, a, p.x, p.z);
      if (left < 0.085 && a.slideWait <= 0 && !isSliding(a)) { i.slide = true; i.mx = a.x > 2 ? -1 : a.x < -2 ? 1 : this.rng.chance(0.5) ? 1 : -1; i.mz = 0; }
    } else this.runTo(i, a, p.x, p.z);

    // The hands go by what the eyes see: how long until it is there.
    const { front } = seen(a, b), gate = BODY.r + radius(b.value), v = Math.max(1, -(b.vz - a.vz) * f);
    const eta = b.since >= 0 ? -b.since : (front - gate) / v;
    const when = b.kind === 'lob' || b.kind === 'smash' || b.power === 'time' || b.echo ? left : eta;
    if (this.down) return this.done(i, a.hands === 'reach' ? this.keep() : false);
    return this.done(i, when <= -p.off);
  }

  private keep() { return true; }

  /** Out of the way of a ball that only counts when it hits. */
  private dodge(a: Match['a'][0], b: Ball, i: Input) {
    const r = radius(b.value) + BODY.r + 0.4, near = forecast(b, 1.4).filter((q) => Math.abs(q.z - a.z) < 0.9); if (!near.length) return;
    const x = near[near.length >> 1].x, room = (q: number) => Math.abs(q) < EDGE; if (Math.abs(x - a.x) > r) return;
    const way = !room(x + r) ? -1 : !room(x - r) ? 1 : Math.sign(a.x - x) || 1; this.runTo(i, a, clamp(x + way * (r + 0.15), -EDGE, EDGE), a.z, 0.03);
  }

  /** Looks along the way of the ball for the best place to take it. */
  private think(m: Match, b: Ball): Plan | null {
    const a = m.a[this.side], f = ahead(this.side), st = this.style, r = radius(b.value), gate = BODY.r + r, way: Spot[] = forecast(b);
    let best: Plan | null = null, least = 1e9;
    const heavy = PUSH.per * b.value, dives = this.rng.chance(st.dive + 0.4 * st.wit * this.memory.edge); let strain = 0;
    /** How far the arms get to the side of a ball this high. */
    const arms = (stance: Stance, y: number) => (stance === 'slide' ? (y <= CATCH.slideHigh ? CATCH.slideReach : -9) : stance === 'air' ? (y - r >= 1.05 && y <= CATCH.high + 1 ? CATCH.reach : -9) : y > CATCH.high ? -9 : y - r >= CATCH.low ? CATCH.reach : CATCH.stoop);
    for (let k = 4; k < way.length; k += 2) {
      const q = way[k], z = q.z - f * gate; // the ball in front of the chest
      if (q.vz * f > 0) { if (b.power === 'crystal') continue; } // never from behind
      const mine = -z * f; // metres from the line
      if (mine < COURT.line || mine > COURT.half - 0.4) continue;
      for (const stance of ['stand', 'slide', 'air'] as Stance[]) {
        const most = arms(stance, q.y); if (most < 0 || (stance === 'slide' && !dives)) continue;
        if (stance === 'air' && (q.t < 0.34 || inAir(a))) continue;
        if (stance === 'slide' && (a.slideWait > q.t - 0.15)) continue;
        // Close enough is enough: the arms do the rest.
        const arm = Math.max(0.1, most * (b.kind === 'curve' ? 0.5 : 0.8)), dx = clamp(q.x - a.x, -99, 99), step = Math.sign(dx) * Math.max(0, Math.abs(dx) - arm), x = clamp(a.x + step, -EDGE, EDGE);
        const dz = z - a.z, t = Math.max(q.t - (stance === 'slide' ? 0.03 : 0.08), 0.01);
        // A slide is quicker than running but goes straight.
        const slid = Math.min(t, SLIDE.time), far = stance === 'slide' ? 11.8 * slid * (1 - 0.55 * slid) + Math.max(0, t - SLIDE.time) * RUN.side * st.legs : t * RUN.side * st.legs;
        const need = Math.hypot(step / far, dz / (t * (stance === 'slide' ? 2 : RUN.back * st.legs))); if (need > 1) continue;
        const wall = Math.max(0, heavy + 0.5 - (COURT.half - 0.35 - mine));
        const cost = Math.abs(dz) * 0.35 + Math.abs(step) * 0.2 + (stance === 'stand' ? 0 : stance === 'slide' ? 1.1 : 1.3) + wall * 1.5 + (b.kind === 'lob' && mine > 8 ? 0.6 : 0) + q.t * 0.4;
        if (cost < least) { least = cost; strain = need; best = { at: m.t + q.t, x, z, ballX: q.x, stance, off: 0, slip: false }; }
      }
    }
    if (!best) return null;
    // The moment that counts is the first one in reach from there, not the most comfortable one.
    const stance = best.stance;
    const first = way.find((q) => (q.z - best!.z) * f <= gate && Math.abs(q.x - best!.x) <= r + arms(stance, q.y));
    if (first) best.at = m.t + first.t;
    // The mitts open a little early. Sometimes they do not open in time: a heavy or a fast ball, one they only just get to, one they did not expect, a stop in the air that spoils the rhythm.
    const fast = Math.hypot(b.vx, b.vz), odds = st.fumble * (0.06 + 0.0165 * b.value ** 2) * (1 + Math.max(0, fast - 13) * 0.05) * (1 + Math.max(0, strain - 0.5)) * (1 + 0.9 * this.wrong) * (1 - 0.35 * this.mood(m)) * (b.power === 'time' ? 1.6 : b.kind === 'drive' || b.kind === 'lob' ? 1 : 1.25);
    best.off = this.rng.chance(Math.min(0.75, odds)) ? CATCH.late + this.rng.between(0.05, 0.15) : this.rng.bell(st.hand) - (st.early ?? st.hand);
    if (best.stance === 'stand' && !b.power && !b.echo && (b.kind === 'drive' || b.kind === 'curve') && a.slideWait <= 0 && Math.abs(best.ballX - a.x) < 1.1 && this.rng.chance(st.slip * (heavy > 1 ? 1.4 : 0.7))) {
      best.slip = true; best.x = clamp(best.ballX, -4, 4); best.off = 0.05 + this.rng.bell(st.hand * 0.5);
    }
    return best;
  }

  // ---- giving it back

  private swing(m: Match, i: Input): Input {
    const a = m.a[this.side], w = a.swing!, b = m.held(this.side)!, st = this.style;
    if (!this.toss) { this.toss = this.choose(m, b); this.arm = a.perfects >= POWER.need && !b.power && this.rng.chance(0.35 + 0.1 * b.value) ? m.t + this.rng.between(0.08, 0.25) : 0; }
    if (this.arm && m.t >= this.arm) { i.special = true; this.arm = 0; }
    const e = m.balls.find((x) => x.echo && aimedAt(x) === this.side && (x.state === 'fly' || x.state === 'wait' || x.state === 'stuck'));
    if (e && this.waits(e)) { i.ax = this.toss.ax; i.az = this.toss.az; return this.done(i, true); }
    const q = this.toss, T = turnOf(w, b.value), full = Math.PI * 2;
    i.ax = q.ax; i.az = q.az;
    // Seconds until the hand opens. What the body does in that moment is the throw, so it begins in time.
    const left = (w.passes >= q.turn ? -w.sincePass : (a.push > 0 ? a.pushAll - a.pushT : 0) + ((full - w.angle) / full) * T + (q.turn - 1 - w.passes) * T) - q.go;
    if (q.kind === 'curve') { if (left < 0.4) { i.mx = q.run * st.legs; i.lean = q.run; } else this.runTo(i, a, clamp(-q.run * 1.5, -4, 4), -ahead(this.side) * st.depth); }
    else if (q.kind === 'skim') { if (left < 0.2) { i.slide = true; i.mx = q.run; } else this.runTo(i, a, clamp(-q.run, -4, 4), -ahead(this.side) * st.depth); }
    else if (q.kind === 'lob') { if (left < 0.22) i.jump = true; else this.runTo(i, a, 0, -ahead(this.side) * st.depth); }
    else if (q.kind === 'smash') { if (left < JUMP.time * 0.72) i.jump = true; else this.runTo(i, a, 0, -ahead(this.side) * st.depth); }
    else if (Math.abs(a.vx) > 1.5 || left > 0.25) this.runTo(i, a, clamp(a.x * 0.7, -3, 3), -ahead(this.side) * st.depth, 0.5);
    return this.done(i, left > 0);
  }

  /** One ball in the mitts, and its echo still coming: whoever thinks of it stands still and holds on. */
  private waits(e: Ball): boolean {
    if (this.echo?.ball !== e) this.echo = { ball: e, keep: this.rng.chance(0.55 + 0.4 * this.style.wit) };
    return this.echo.keep;
  }

  /** Takes the hand off the button, whatever it was about to do. */
  protected free() { this.down = false; }

  protected choose(m: Match, b: Ball): Throw {
    const st = this.style, you = m.a[other(this.side)], me = m.a[this.side], f = ahead(this.side), rng = this.rng;
    const deep = -you.z * ahead(other(this.side)), w = { ...st.body };
    if (rng.chance(st.wit)) {
      if (deep < 4) { w.lob *= 2.6; w.smash *= 0.7; }
      if (deep > 7) { w.drive *= 1.4; w.smash *= 1.4; w.lob *= 0.5; }
      if (you.slideWait > 0.2) w.skim *= 2.2;
      if (Math.abs(you.vx) > 3) w.curve *= 1.5;
      if (b.value >= 6 && deep > 6.5) w.drive *= 1.8; // bury
    }
    if (me.slideWait > 0.6) w.skim *= 0.2;
    const kind = rng.pick(w);
    let turn = +rng.pick({ 1: st.turns[0], 2: st.turns[1], 3: st.turns[2] });
    if (b.value >= 7 && turn > 1 && rng.chance(0.5)) turn--;
    if (kind === 'smash' && turn === 1 && !(me.swing?.angle ?? 0)) turn = rng.chance(0.6) ? 1 : 2;
    // At first the two of you build the ball up. The heavier it is, the likelier they go for the point: next to the ice, where you are not. Or at you, when that puts you into the bank.
    const soon = you.x + you.vx * 0.25, away = Math.abs(soon) > 0.3 ? -Math.sign(soon) : rng.chance(0.5) ? 1 : -1;
    const bury = b.value >= 5 && deep + pushOf(b.value) > COURT.half - 0.6 && rng.chance(st.wit), goes = rng.chance(st.attack * (0.3 + 0.7 * clamp((b.value - 1) / 6, 0, 1)) * (1 + 0.35 * this.mood(m)));
    const ax = clamp(bury ? soon + rng.bell(0.25) : goes ? away * rng.between(3.1, EDGE) : soon * 0.5 + rng.bell(1.3), -EDGE, EDGE);
    const az = kind === 'lob' ? f * rng.between(6.8, 9.3) : kind === 'smash' ? f * clamp(deep - rng.between(0.8, 2.4), 1.8, 8.6) : f * clamp(deep, 3, 9);
    // Clean throws need the moment of the whoosh, the rest just lets go somewhere in the turn.
    const go = rng.chance(0.35 + st.wit * 0.4) ? rng.bell(st.letGo) : rng.between(0.07, 0.2);
    const run = Math.abs(me.x) > 2.6 ? -Math.sign(me.x) : rng.chance(0.5) ? 1 : -1;
    return { kind, turn, ax, az, go, run: run * right(this.side) * right(this.side) };
  }
}
