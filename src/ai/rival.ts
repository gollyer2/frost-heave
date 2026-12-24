import { inAir, isSliding, noInput, slideWay, type Input } from '../sim/athlete.ts';
import { aimedAt, arrives, goal, launch, type Ball, type Kind } from '../sim/ball.ts';
import { ahead, clamp, other, right, type Side } from '../sim/court.ts';
import { forecast, type Spot } from '../sim/forecast.ts';
import type { Match } from '../sim/match.ts';
import { hangs, type Hang } from '../sim/meet.ts';
import { Rng } from '../sim/rng.ts';
import { armAt, inReach, orbit, seen, speedFor, turnOf } from '../sim/swing.ts';
import { BODY, CATCH, COURT, JUMP, PACK, POWER, PUSH, RUN, SLIDE, THROW, pushOf, radius } from '../sim/tune.ts';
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
  private plan: Plan | null = null; /** No plan: this place would at least have been the nearest. */ private far: { x: number; z: number } | null = null;
  private toss: Throw | null = null;
  private lost = false; // no way to reach this one
  private hope = 0; // and how far off the hands are if it comes close after all
  private leap = false; // whether they throw themselves after it
  private down = false;
  private packFor = 0;
  private wait = 0;
  private arm = 0; private which = 0; // when to turn the ball special, 0 not at all, and which kind
  /** The ball in the mitts is special or will be: that one is for the point. */
  protected special = false;
  private echo: { ball: Ball; keep: boolean; at: number } | null = null;
  /** Where the second half of their own special goes: a ball that hangs in the air, an echo that has not left. */
  private second = 0;
  /** When they point it somewhere else, and away from which place. */
  private turnAt = 0; private apart = 0;
  /** A ball hangs in the air and may go anywhere: some step to one side and hope, some watch where the other one points, and the best go up to it and take it out of the air. */
  private guess = 0; private hook: Hang | null = null; private reads = false; private marks: { t: number; x: number }[] = []; private mark = { x: 99, at: 0 };
  /** Whether they get out of the way of ice that comes back from behind. */
  private aside = false;
  /** When they last got rid of a ball. Every turn round your body gives them time to stand well and look closely: from 0 none to 1 plenty. */
  private since = -9; private calm = 0;
  /** How many turns the other one usually takes: with the usual number they are ready in time, with another one less so. */
  private rhythm = [0.5, 0.3, 0.2];
  /** The marks on the snow show the player where a ball will go that still waits. A rival has to guess. */
  protected shown = false;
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
    const s = this.side, a = m.a[s], i = noInput(s), st = this.style, f = ahead(s), craft = st.craft ?? 0.4;
    for (const e of m.events) {
      if (e.t === 'throw' && e.side === s) {
        const b = m.balls.find((q) => q.by === s && q.state === 'fly'); this.since = m.t; this.second = this.toss?.ax ?? 0; if (b?.power === 'echo') this.later(m, POWER.echo);
      } else if (e.t === 'halt' && e.side === s) this.later(m, POWER.beat);
      else if (e.t === 'halt') { this.plan = null; this.lost = false; this.readAt = 1e9; const g = this.memory.next(a.x); this.reads = this.shown || this.rng.chance((craft - 0.1) * 1.4); this.marks.length = 0; this.mark = { x: a.x, at: 99 }; this.guess = this.rng.chance(st.wit * g.sure) ? g.to : this.rng.chance(0.75) ? (this.rng.chance(0.5) ? 1 : -1) : 0; }
      else if (e.t === 'go' && e.side !== s) { this.plan = null; this.lost = false; const x = this.ball ? this.lands(this.ball) : 0; this.readAt = m.t + st.see * (this.reads ? (Math.abs(x - this.mark.x) > 0.8 ? 0.9 : 0.1) : 0.6) * this.rng.between(0.85, 1.2); this.memory.saw(x, a.x); }
      else if (e.t === 'echo' && e.side !== s && this.echo) this.echo.at = m.t + st.see * (this.reads && Math.abs(this.echo.ball.ax - this.mark.x) < 0.8 ? 0.05 : 0.7);
      else if (e.t === 'throw' && e.side !== s) {
        const total = Object.values(this.habits).reduce((q, v) => q + v, 0);
        const known = total > 4 ? this.habits[e.kind] / total : 0.2;
        this.habits[e.kind]++;
        this.ball = m.balls.find((b) => b.by !== s && b.state === 'fly') ?? null; this.plan = null; this.lost = false; this.echo = null; this.hook = this.ball && !this.shown && this.rng.chance((craft - 0.6) * 2.5) ? hangs(this.ball) : null;
        // Whoever remembers your throws sees the usual one sooner, and is on the wrong foot when you do something else.
        // If everything goes next to the ice, whichever side, that is half of what there is to know.
        const x = this.ball ? this.lands(this.ball) : 0, g = this.memory.next(a.x), sure = st.wit * g.sure, right = this.memory.fits(g, x, a.x), edge = third(x) ? st.wit * this.memory.edge : 0; this.wrong = right ? -Math.max(sure, 0.7 * edge) : sure * (1 - edge) - 0.7 * edge;
        this.saw++; if (right && g.sure > 0.35) this.knew++; const n = clamp(e.turn, 1, 3) - 1, usual = this.rhythm[n]; this.calm = clamp((m.t - this.since - 1.5) / 1.4, 0, 1) * Math.min(1, 0.35 + usual); this.rhythm = this.rhythm.map((v, q) => v + 0.22 * ((q === n ? 1 : 0) - v));
        const sooner = Math.max(0.55 * st.wit * clamp((known - 0.3) / 0.5, 0, 1), right ? 0.75 * sure : 0, 0.45 * edge);
        this.readAt = m.t + st.see * this.rng.between(0.85, 1.2) * (1 - sooner) * (right ? 1 : 1 + 0.6 * sure) * (1 - 0.12 * this.mood(m)) * (1 - 0.3 * this.calm); if (this.ball?.power !== 'time') this.memory.saw(x, a.x); this.bait = this.rng.chance(0.5) ? 1 : -1;
      } else if (e.t === 'glass') { this.readAt = m.t + st.see * 0.35; this.aside = this.rng.chance(craft * craft); }
      else if (e.t === 'point' || e.t === 'serve') { this.echo = null; this.ball = null; this.plan = null; this.toss = null; this.wait = 0; }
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
    this.toss = null; if (this.turnAt && m.t >= this.turnAt) { this.turnAt = 0; this.second = this.onto(this.second, this.apart); } i.ax = this.second;

    if (m.phase === 'serve' && m.server === s) {
      // Walks to the place it likes, breathes, and starts.
      if (!this.wait) this.wait = m.t + this.rng.between(0.7, 1.4);
      this.runTo(i, a, this.drift, -f * st.depth);
      return this.done(i, m.t > this.wait && (this.down || a.hands === 'free') && Math.abs(-a.z * f - st.depth) < 1.5);
    }
    // An echo is still on its way although the first ball is gone again.
    if (m.phase === 'rally' && (!this.ball || this.ball.state === 'gone' || aimedAt(this.ball) !== s)) { const e = m.balls.find((b) => b.echo && aimedAt(b) === s && b.state === 'fly'); if (e) { this.ball = e; this.plan = null; this.lost = false; this.readAt = m.t; } }
    if (this.ball && this.ball.state !== 'gone' && this.ball.state !== 'held' && aimedAt(this.ball) === s && m.phase === 'rally') {
      if (this.ball.banks) return this.turned(m, i, this.ball);
      if (this.ball.power === 'time' && this.ball.rush === 1) return this.hanging(m, i, this.ball);
      if (m.t >= this.readAt) return this.take(m, i);
      this.home(m, i); // still reading, already on the way back to the middle
      return this.done(i, false);
    }
    // The ball is over there: back to the middle, never quite still.
    this.home(m, i);
    return this.done(i, false);
  }

  /** Behind they pull themselves together, in front they get careless: from -1 to 1. */
  private mood(m: Match): number { return clamp((m.score[other(this.side)] - m.score[this.side]) / 8, -1, 1) * (this.style.nerve ?? 1); }

  /** Where a ball that has just left comes past them. */
  private lands(b: Ball): number { const f = ahead(this.side), way = forecast(b); return (way.find((q) => -q.z * f > 5.2) ?? way.at(-1))?.x ?? b.x; }

  private home(m: Match, i: Input) {
    const s = this.side, a = m.a[s];
    if (m.t > this.driftT) { this.driftT = m.t + this.rng.between(0.4, 1.1); this.drift = this.rng.bell(0.45) + clamp(m.a[other(s)].x * 0.1, -0.4, 0.4); }
    // An echo in the mitts over there can go to both sides. Whoever keeps a cool head leaves no gap then.
    if (this.style.nerve === 0 && m.held(other(s))?.power === 'echo') return this.runTo(i, a, 0, -ahead(s) * this.style.depth);
    // Whoever always throws into the gap gets one, on purpose. Otherwise a step to where the next one will come from habit. You can see both, and throw to the other side.
    const g = this.memory.next(a.x), trap = this.style.wit * this.memory.open, sure = this.style.wit * g.sure, gap = g.bet === 'open' || trap >= sure;
    this.runTo(i, a, gap ? this.drift * (1 - trap) + this.bait * GAP * Math.min(1, 1.5 * trap) : this.drift * (1 - sure) + (g.bet === 'me' ? 0 : g.to) * LEAN * sure, -ahead(s) * this.style.depth);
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
    if (!p) {
      // Out of reach by the book. To where it is closest, and dive for it anyway.
      this.runTo(i, a, this.far?.x ?? clamp(b.x, -EDGE, EDGE), this.far?.z ?? a.z);
      const { front, side } = seen(a, b), soon = b.since >= 0 ? -b.since : (front - BODY.r - radius(b.value)) / Math.max(1, Math.abs(b.vz));
      if (this.leap && Math.abs(side) > 1.4 && soon < 0.4) i.slide = true;
      return this.done(i, this.comes(a, b) <= -this.hope);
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
    const when = b.kind === 'lob' || b.kind === 'smash' || b.power === 'time' || b.echo ? this.comes(a, b) : eta;
    if (this.down) return this.done(i, a.hands === 'reach' ? this.keep() : false);
    return this.done(i, when <= -p.off);
  }

  private keep() { return true; }

  /** Seconds until the mitts get to it if both go on like this: a ball from above only once it has come down far enough. */
  private comes(a: Match['a'][0], b: Ball): number {
    if (b.since >= 0) return -b.since;
    for (const q of forecast(b, 0.35)) if (inReach({ ...a, x: a.x + a.vx * q.t, z: a.z + a.vz * q.t }, { ...b, x: q.x, y: q.y, z: q.z })) return q.t; return 9;
  }

  /** Ice comes back from behind, to where they stood when it met the bank: a step aside, or it takes them by surprise. */
  private turned(m: Match, i: Input, b: Ball): Input {
    const a = m.a[this.side], r = radius(b.value) + BODY.r + 0.7; if (m.t < this.readAt) return this.done(i, false);
    if (this.aside) i.mx = Math.abs(a.vx) > 1 && Math.abs(a.x + Math.sign(a.vx) * r) < EDGE ? Math.sign(a.vx) : a.x > 0 ? -1 : 1;
    return this.done(i, false);
  }

  /** A Time Snowball stops, or will in a moment. Into the middle; then a step to one side in the last moment, or after the mark of the one who threw it, as late as the eyes are. */
  private hanging(m: Match, i: Input, b: Ball): Input {
    const a = m.a[this.side], f = ahead(this.side), z = -f * (this.style.depth + 0.6);
    // Up to it, as near as this one needs. Nobody gets a lob that hangs over their heads: for that they wait further back.
    const h = this.hook; if (h) { if (m.t >= this.since + 0.1) this.runTo(i, a, clamp(h.x, -EDGE, EDGE), h.z - f * (h.r + Math.min(0.71, h.reach - h.r - 0.14)), 0.02); return this.done(i, b.wait > 0 && (Math.hypot(a.x - b.x, a.z - b.z) < h.reach - 0.04 || b.wait < 0.08)); }
    let x = b.wait > 0 && b.wait < 0.24 && !this.reads ? this.guess * 2 : 0;
    if (b.wait > 0 && this.reads) {
      const ax = this.late(m, b.ax);
      if (ax !== null) { if (Math.abs(ax - this.mark.at) > 0.05) this.mark = { at: ax, x: this.lands({ ...b, ax }) }; const dx = this.mark.x - a.x; x = a.x + Math.sign(dx) * Math.max(0, Math.abs(dx) - CATCH.reach * 0.5); }
    }
    this.runTo(i, a, clamp(x, -EDGE, EDGE), z); return this.done(i, false);
  }

  /** Their own ball goes on in `time` seconds. Whoever is good at it points somewhere else at the last moment. */
  private later(m: Match, time: number) { const you = m.a[other(this.side)]; this.apart = time === POWER.beat ? you.x + you.vx * 0.2 : this.second; this.turnAt = m.t + time * clamp(((this.style.craft ?? 0.4) - 0.3) * 1.6, 0.01, 0.8) * this.rng.between(0.7, 1); }

  /** Where the other one pointed a moment ago, as late as the eyes are. Nothing yet if they have only just begun to look. */
  private late(m: Match, ax: number): number | null {
    this.marks.push({ t: m.t, x: ax }); while (this.marks.length > 1 && this.marks[1].t <= m.t - this.style.see) this.marks.shift(); const q = this.marks[0]; return q.t <= m.t - this.style.see ? q.x : null;
  }

  /** The first ball is in the mitts and the same throw comes again: into its way, and hold on. */
  private follow(m: Match, i: Input, e: Ball) {
    const a = m.a[this.side], f = ahead(this.side), r = radius(e.value); let ax: number | null = e.ax;
    if (this.style.nerve === 0) return this.coolly(i, a, e);
    if (e.state === 'wait') { if (!this.reads || (ax = this.late(m, e.ax)) === null) return; this.mark.x = ax; if (e.wait > 0.22) return this.runTo(i, a, this.lands({ ...e, ax }) * 0.3, -f * Math.min(4.5, -a.z * f)); } else if (m.t < this.echo!.at) return;
    // Where along its way it is easiest to get to: often a few steps towards the line, before the ways have spread.
    const v = RUN.holding * this.style.legs; let least = 9, to = { x: a.x, z: a.z, y: 0, dx: 0 };
    for (const [k, q] of forecast({ ...e, ax }).entries()) {
      const z = q.z - f * (BODY.r + r), mine = -z * f, dx = q.x - a.x; if (k % 3 || q.y > CATCH.high || mine < COURT.line || mine > COURT.half - 0.6) continue;
      const step = Math.sign(dx) * Math.max(0, Math.abs(dx) - CATCH.reach * 0.7), need = Math.hypot(step / (RUN.side * v), (z - a.z) / (RUN.front * v)) / Math.max(q.t - 0.05, 0.02); if (need < least) { least = need; to = { x: a.x + step, z, y: q.y, dx }; }
    }
    this.runTo(i, a, clamp(to.x, -EDGE, EDGE), to.z, 0.05); if (least > 0.95 && least < 9 && to.y < CATCH.slideHigh && a.push <= 0 && a.slideWait <= 0 && !isSliding(a) && (e.state !== 'wait' || e.wait < 0.3)) this.dive(i, to.dx, to.z - a.z);
  }

  /** Straight at it, however fast they still run the other way. */
  private dive(i: Input, dx: number, dz: number) { const d = Math.hypot(dx, dz); if (d > 0.01) { i.mx = dx / d; i.mz = dz / d; } i.slide = true; }

  /** The same without any nerves: stays in the middle until it has set off, for until then it may still go anywhere, and then takes the way that really gets there. */
  private coolly(i: Input, a: Match['a'][0], e: Ball) {
    const f = ahead(this.side), r = radius(e.value), v = RUN.holding * this.style.legs, ready = a.push <= 0 && a.slideWait <= 0 && !isSliding(a), glide = (t: number) => slideWay(Math.min(t, SLIDE.time)) * SLIDE.holding;
    if (e.state === 'wait') return this.runTo(i, a, 0, -f * Math.min(4.5, -a.z * f));
    const run = { need: 9, x: a.x, z: a.z, now: false }, dive = { need: 9, x: a.x, z: a.z, now: false, dx: 0, dz: 0 };
    for (const q of forecast(e)) {
      const z = q.z - f * (BODY.r + r), mine = -z * f, dx = q.x - a.x, t = Math.max(q.t - 0.04, 0.02); if (q.y > CATCH.high || mine < COURT.line || mine > COURT.half - 0.6) continue;
      const on = (arm: number) => Math.sign(dx) * Math.max(0, Math.abs(dx) - arm - r + 0.3), step = on(armAt(q.y, r)), need = Math.hypot(step / (RUN.side * v), (z - a.z) / ((mine < -a.z * f ? RUN.front : RUN.back) * v)) / t;
      if (need < run.need - 0.02) Object.assign(run, { need, x: a.x + step, z });
      if (!ready) continue;
      // A low ball is taken in the slide itself, at the end of the way. For a high one they have to be back on their feet: slide first, then run.
      const low = q.y <= CATCH.slideHigh, late = Math.max(0, t - SLIDE.time - (low ? 0 : SLIDE.up)); if (!low && t < SLIDE.time + SLIDE.up) continue;
      const side = low ? on(CATCH.slideReach) : step, much = Math.hypot(side, z - a.z) / (glide(t) + late * RUN.side * v); if (much < dive.need - 0.02) Object.assign(dive, { need: much, x: a.x + side, z, now: !low || t <= SLIDE.time + 0.02, dx, dz: z - a.z });
    }
    const to = run.need <= 0.95 || run.need <= dive.need ? run : dive; this.runTo(i, a, clamp(to.x, -EDGE, EDGE), to.z, 0.05);
    if (to === dive && dive.now) this.dive(i, dive.dx, dive.dz);
  }

  /** Looks along the way of the ball for the best place to take it. */
  private think(m: Match, b: Ball): Plan | null {
    const a = m.a[this.side], f = ahead(this.side), st = this.style, way: Spot[] = forecast(b), v = arrives(b), craft = st.craft ?? 0.4;
    let best: Plan | null = null, least = 1e9, close = 9; this.far = null;
    const heavy = PUSH.per * v * (b.power === 'avalanche' ? POWER.shove : 1), dives = this.rng.chance(st.dive + 0.4 * st.wit * this.memory.edge); let strain = 0;
    /** How far the arms get to the side of a ball this high and this big. */
    const arms = (stance: Stance, { y, r }: Spot) => (stance === 'slide' ? (y <= CATCH.slideHigh ? CATCH.slideReach : -9) : stance === 'air' ? (y - r >= 1.05 && y <= CATCH.high + 1 ? CATCH.reach : -9) : y > CATCH.high ? -9 : y - r >= CATCH.low ? CATCH.reach : CATCH.stoop);
    for (let k = 4; k < way.length; k += 2) {
      const q = way[k], z = q.z - f * (BODY.r + q.r); // the ball in front of the chest, as big as it is by then
      const mine = -z * f; // metres from the line
      if (mine < COURT.line || mine > COURT.half - 0.4) continue;
      for (const stance of ['stand', 'slide', 'air'] as Stance[]) {
        const most = arms(stance, q); if (most < 0 || (stance === 'slide' && !dives)) continue;
        if (stance === 'air' && (q.t < 0.34 || inAir(a))) continue;
        if (stance === 'slide' && (a.slideWait > q.t - 0.15)) continue;
        // Close enough is enough: the arms do the rest.
        const arm = Math.max(0.1, most * (b.kind === 'curve' ? 0.5 : 0.8)), dx = clamp(q.x - a.x, -99, 99), step = Math.sign(dx) * Math.max(0, Math.abs(dx) - arm), x = clamp(a.x + step, -EDGE, EDGE);
        const dz = z - a.z, t = Math.max(q.t - (stance === 'slide' ? 0.03 : 0.08), 0.01);
        // A slide is quicker than running but goes straight.
        const slid = Math.min(t, SLIDE.time), far = stance === 'slide' ? 11.8 * slid * (1 - 0.55 * slid) + Math.max(0, t - SLIDE.time) * RUN.side * st.legs : t * RUN.side * st.legs;
        const need = Math.hypot(step / far, dz / (t * (stance === 'slide' ? 2 : RUN.back * st.legs))); if (need < close) { close = need; this.far = { x, z }; } if (need > 1) continue;
        const wall = Math.max(0, heavy + 0.5 - (COURT.half - 0.35 - mine));
        const cost = Math.abs(dz) * 0.35 + Math.abs(step) * 0.2 + (stance === 'stand' ? 0 : stance === 'slide' ? 1.1 : 1.3) + wall * 1.5 + (b.kind === 'lob' && mine > 8 ? 0.6 : 0) + q.t * 0.4;
        if (cost < least) { least = cost; strain = need; best = { at: m.t + q.t, x, z, ballX: q.x, stance, off: 0, slip: false }; }
      }
    }
    if (!best) return null;
    // The moment that counts is the first one in reach from there, not the most comfortable one.
    const stance = best.stance;
    const first = way.find((q) => (q.z - best!.z) * f <= BODY.r + q.r && Math.abs(q.x - best!.x) <= q.r + arms(stance, q));
    if (first) best.at = m.t + first.t;
    // The mitts open a little early. Sometimes they do not open in time: a heavy or a fast ball, one they only just get to, one they did not expect, one that stops in the air or grows on its way. Whoever has had time to set their feet drops less.
    const fast = Math.hypot(b.vx, b.vz), odds = st.fumble * (0.06 + 0.0165 * v ** 2) * (1 + Math.max(0, fast - 13) * (0.05 - 0.02 * craft)) * (1 - 0.45 * this.calm) * (1 + Math.max(0, strain - 0.5)) * (1 + 0.9 * this.wrong) * (1 - 0.35 * this.mood(m)) * (b.power === 'time' || b.power === 'avalanche' ? 1.6 : b.kind === 'drive' || b.kind === 'lob' ? 1 : 1.25);
    best.off = this.rng.chance(Math.min(0.75, odds)) ? CATCH.late + this.rng.between(0.05, 0.15) : this.rng.bell(st.hand) - (st.early ?? st.hand);
    if (best.stance === 'stand' && !b.power && !b.echo && (b.kind === 'drive' || b.kind === 'curve') && a.slideWait <= 0 && Math.abs(best.ballX - a.x) < 1.1 && this.rng.chance(st.slip * (heavy > 1 ? 1.4 : 0.7))) {
      best.slip = true; best.x = clamp(best.ballX, -4, 4); best.off = 0.05 + this.rng.bell(st.hand * 0.5);
    }
    return best;
  }

  // ---- giving it back

  private swing(m: Match, i: Input): Input {
    const a = m.a[this.side], w = a.swing!, b = m.held(this.side)!, st = this.style;
    if (!this.toss) { this.arm = a.charge >= POWER.need && !b.power && this.wants(m, b) ? m.t + this.rng.between(0.08, 0.25) : 0; this.special = !!b.power || !!this.arm; this.toss = this.choose(m, b); }
    if (this.arm && m.t >= this.arm) { i.special = true; i.pick = this.which; this.arm = 0; }
    const e = m.balls.find((x) => x.echo && aimedAt(x) === this.side && (x.state === 'fly' || x.state === 'wait' || x.state === 'stuck'));
    if (e && this.waits(m, e)) { this.follow(m, i, e); i.ax = this.toss.ax; i.az = this.toss.az; return this.done(i, true); }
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

  /** One ball in the mitts, and its echo still coming: whoever thinks of it holds on. */
  private waits(m: Match, e: Ball): boolean {
    const k = this.style.craft ?? 0.4; if (this.echo?.ball !== e) { this.echo = { ball: e, keep: this.rng.chance(k), at: e.state === 'wait' ? 1e9 : m.t + this.style.see * 0.5 }; this.reads = this.shown || this.rng.chance((k - 0.1) * 1.4); this.marks.length = 0; this.mark = { x: 99, at: 99 }; }
    return this.echo.keep;
  }

  /** Is this the ball to make special, and into which kind? What grows is best while there is still room to grow, everything else the heavier the ball is. */
  private wants(m: Match, b: Ball): boolean {
    const own = m.powers[this.side], k = this.rng.chance(0.5) && b.value <= 6 && own.includes('avalanche') ? own.indexOf('avalanche') : Math.floor(this.rng.next() * own.length), grows = own[k] === 'avalanche'; this.which = k + 1;
    return this.rng.chance((grows ? (b.value > 1 && b.value < 8 ? 0.8 : 0.3) : 0.2 + 0.12 * b.value) * (0.3 + 0.9 * (this.style.craft ?? 0.4)));
  }

  /** Where the second half of a special goes, away from `from`. Whoever is not good at it lets it go the same way as the first. */
  protected onto(first: number, from: number): number {
    const k = this.style.craft ?? 0.4; if (!this.rng.chance(0.25 + 0.75 * k)) return first; const way = Math.abs(from) > 0.4 ? -Math.sign(from) : this.rng.chance(0.5) ? 1 : -1;
    return clamp(from + way * this.rng.between(1.5, 2.2 + 5 * k), -EDGE, EDGE);
  }

  /** Takes the hand off the button, whatever it was about to do. */
  protected free() { this.down = false; }

  /** Thinks of a few throws and takes the one that is hardest to get. */
  protected choose(m: Match, b: Ball): Throw {
    let best = this.idea(m, b), most = -9; const n = this.style.looks ?? 1; if (n < 2) return best;
    for (let k = 0, q = best; k < n; k++, q = this.idea(m, b)) { const v = this.hurts(m, b, q) * this.rng.between(0.75, 1.25); if (v > most) { most = v; best = q; } }
    return best;
  }

  /** How much of what the other one can run it takes to get there, 1 for all of it. */
  private hurts(m: Match, b: Ball, q: Throw): number {
    const me = m.a[this.side], you = m.a[other(this.side)], f = ahead(this.side), w = me.swing, r = radius(b.value), T = w ? turnOf(w, b.value) : 0.5, left = Math.max(0, w ? (q.turn - w.passes) * T - (w.angle / (Math.PI * 2)) * T : 0);
    // Until it leaves you are on your way back to the middle.
    const back = Math.max(0, left - 0.15) * 5, x = Math.abs(you.x) <= back ? 0 : you.x - Math.sign(you.x) * back, c: Ball = { ...b, bands: [], power: null, x: me.x, y: 1, z: me.z + f * orbit(b.value) };
    launch(c, q.kind, ...goal(q.kind, this.side, q.ax, q.az, you.z), w ? speedFor(w, b.value, q.turn, false) : THROW.speed, q.kind === 'curve' ? q.run * THROW.lean : 0); let least = 9;
    for (const p of forecast(c)) { const deep = p.z * f, arm = p.y > CATCH.high ? -1 : p.y - r > CATCH.low ? CATCH.reach : CATCH.stoop; if (deep < 1.5 || deep > 9.6 || arm < 0) continue; const t = Math.max(0.05, p.t - 0.22); least = Math.min(least, Math.max((Math.abs(p.x - x) - arm - r) / (t * RUN.side), Math.abs(p.z - you.z) / (t * RUN.back))); }
    // A slide or a run takes them off their place, and a quick answer finds them there.
    return Math.max(0, least) - (q.kind === 'skim' ? 0.4 : q.kind === 'curve' ? 0.22 : 0) * clamp(((this.style.looks ?? 1) - 2) / 5, 0, 1);
  }

  private idea(m: Match, b: Ball): Throw {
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
    const bury = b.value >= 5 && deep + pushOf(b.value) > COURT.half - 0.6 && rng.chance(st.wit), goes = rng.chance(this.special ? 0.2 + 0.9 * (st.craft ?? 0.4) : st.attack * (0.3 + 0.7 * clamp((b.value - 1) / 6, 0, 1)) * (1 + 0.35 * this.mood(m)));
    const ax = clamp(bury ? soon + rng.bell(0.25) : goes ? away * rng.between(3.1, EDGE) : soon * 0.5 + rng.bell(1.3), -EDGE, EDGE);
    const az = kind === 'lob' ? f * rng.between(6.8, 9.3) : kind === 'smash' ? f * clamp(deep - rng.between(0.8, 2.4), 1.8, 8.6) : f * clamp(deep, 3, 9);
    // Clean throws need the moment of the whoosh, the rest just lets go somewhere in the turn.
    const go = rng.chance(0.35 + st.wit * 0.4 + ((st.looks ?? 1) - 1) * 0.05) ? rng.bell(st.letGo) : rng.between(0.07, 0.2);
    const run = Math.abs(me.x) > 2.6 ? -Math.sign(me.x) : rng.chance(0.5) ? 1 : -1;
    return { kind, turn, ax, az, go, run: run * right(this.side) * right(this.side) };
  }
}
