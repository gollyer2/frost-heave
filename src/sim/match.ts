import { buriedBy, inAir, isSliding, knock, move, newAthlete, tumble, type Athlete, type Input } from './athlete.ts';
import { aimedAt, fly, halts, launch, newBall, type Ball, type Kind, type Power } from './ball.ts';
import { ahead, other, right, type Side } from './court.ts';
import { highEnough, inReach, kindOf, lateFor, newSwing, elbow, orbit, orbitHeight, seen, strikes, turn } from './swing.ts';
import { BODY, CATCH, DT, PACK, POINTS, POWER, REST, SWING, THROW, pushOf, pushTime, radius, speedOf } from './tune.ts';

export type Why = 'hit' | 'past' | 'buried' | 'crumbled';

type Of<K extends string, O> = K extends string ? { t: K } & O : never;

export type MatchEvent =
  | Of<'pack' | 'layer' | 'miss' | 'slide' | 'jump' | 'land' | 'climb', { side: Side; value?: number }>
  | { t: 'fall'; side: Side; x: number; y: number; z: number; speed: number }
  | { t: 'catch'; side: Side; perfect: boolean; slip: boolean; value: number; off: number }
  | { t: 'pass'; side: Side; turn: number; value: number }
  | { t: 'throw'; side: Side; kind: Kind; speed: number; clean: boolean; turn: number; value: number }
  | Of<'wall' | 'bounce' | 'glass', { x: number; y: number; z: number; speed: number }>
  /** The charge is full; the ball in the mitts turns special. */
  | { t: 'ready'; side: Side }
  | { t: 'power'; side: Side; power: Power; value: number }
  /** A Time Snowball stops, ticks, goes on. An echo sets off, or falls apart in the bank. */
  | Of<'halt' | 'tick' | 'go' | 'echo' | 'fade', { side: Side; x: number; y: number; z: number; value: number }>
  /** An echo was caught. value is what the ball in the mitts is worth now, 0 with empty mitts. */
  | { t: 'merge'; side: Side; perfect: boolean; value: number; off: number; x: number; y: number; z: number }
  /** A crystal breaks at last: nobody scores. */
  | { t: 'shatter'; side: Side; value: number; x: number; y: number; z: number; vx: number; vz: number }
  | { t: 'point'; side: Side; why: Why; points: number; value: number; x: number; y: number; z: number; vx: number; vz: number; echo: boolean }
  | { t: 'serve'; side: Side }
  | { t: 'over'; side: Side };

/** One match. Nothing here draws or listens: buttons go in, events come out, always the same for the same buttons. */
export class Match {
  a: [Athlete, Athlete] = [newAthlete(0), newAthlete(1)];
  balls: Ball[] = [];
  score: [number, number] = [0, 0];
  phase: 'serve' | 'rally' | 'point' | 'over' = 'serve';
  phaseT = 0;
  server: Side;
  target: number;
  /** The specials each side carries. Several are used in turn. */
  powers: [Power[], Power[]] = [[], []];
  used: [number, number] = [0, 0];
  /** How many layers a new ball can be packed to. */
  pack: number = PACK.most;
  /** Nobody knocks this one over: what would hit them, they catch. For Oda behind her own house. */
  sure: [boolean, boolean] = [false, false];
  t = 0;
  /** What happened in the last step. */
  events: MatchEvent[] = [];
  private rest = 0;
  private down: [boolean, boolean] = [false, false];

  constructor(o: { first?: Side; target?: number } = {}) {
    this.server = o.first ?? 0;
    this.target = o.target ?? POINTS.target;
  }

  /** The same match once more, from here on. What happens in one does not touch the other. */
  copy(): Match {
    const m = new Match(), all = Object.entries(this).filter(([, v]) => typeof v !== 'function');
    return Object.assign(m, structuredClone(Object.fromEntries(all)));
  }

  /** The ball this athlete holds. */
  held(s: Side): Ball | undefined {
    return this.balls.find((b) => b.by === s && (b.state === 'held' || b.state === 'pack'));
  }

  /** Puts a ball into somebody's mitts, for lessons: as heavy as you like, special or not. */
  give(s: Side, value: number, power: Power | null = null): void {
    const a = this.a[s], b = newBall(s, value); b.state = 'held'; b.power = power; b.bands = Array.from({ length: value }, (_, k) => ((value - 1 - k) % 2 ? other(s) : s));
    b.x = a.x; b.y = 1; b.z = a.z + ahead(s) * 0.5; this.balls = [b]; this.to(a, 'hold');
    a.swing = { angle: 0, way: 1, passes: 0, sincePass: 9, gone: -1, perfect: false, slip: false, serve: false }; this.set('rally');
  }

  /** The ball falls to powder and nobody loses anything: a lesson goes on to the next exercise. */
  drop(): void {
    for (const b of this.balls) if (b.state !== 'gone') { if (!b.echo) this.events.push({ t: 'fade', side: b.by, x: b.x, y: b.y, z: b.z, value: b.value }); b.state = 'gone'; }
    for (const a of this.a) { a.swing = null; a.push = 0; if (a.hands === 'hold' || a.hands === 'pack') this.to(a, 'free'); }
    this.balls = []; this.set('serve');
  }

  step(i0: Input, i1: Input): void {
    this.events = [];
    this.t += DT; this.phaseT += DT;
    const inputs = [i0, i1] as const;
    this.down = [i0.down, i1.down];
    for (const s of [0, 1] as const) if (this.a[s].hands === 'down') tumble(this.a[s], DT, this.events); else move(this.a[s], inputs[s], DT, this.events);
    for (const s of [0, 1] as const) this.hands(this.a[s], inputs[s]);
    for (const b of this.balls) if (b.state === 'fly' || b.state === 'stuck' || b.state === 'wait') this.flight(b);
    this.balls = this.balls.filter((b) => b.state !== 'gone');
    if (this.phase === 'point' && this.phaseT >= this.rest) this.nextServe();
  }

  private set(p: Match['phase']) { this.phase = p; this.phaseT = 0; }

  private to(a: Athlete, h: Athlete['hands']) { a.hands = h; a.handsT = 0; }

  private hands(a: Athlete, i: Input): void {
    const s = a.side;
    if (a.hands === 'locked' && a.handsT >= CATCH.locked) this.to(a, 'free');
    if (a.hands === 'reach' && a.handsT > CATCH.early) { this.to(a, 'locked'); this.events.push({ t: 'miss', side: s }); }

    if (a.hands === 'free' && i.press) {
      if (this.phase === 'serve' && this.server === s && !inAir(a) && !isSliding(a)) {
        const b = newBall(s, 1); b.state = 'pack'; b.bands = [s];
        this.balls.push(b); this.to(a, 'pack'); this.events.push({ t: 'pack', side: s, value: 1 });
      } else {
        const b = this.balls.find((q) => this.comesTo(q, s) && q.since >= 0 && (q.wait > 0 || q.since <= lateFor(a) + 1e-9) && (q.state === 'stuck' || inReach(a, q)));
        if (b) this.catch(a, b, b.since); else this.to(a, 'reach');
      }
    }

    const b = this.held(s);
    if (a.hands === 'hold' && b) {
      const own = this.powers[s];
      if (i.special && own.length && a.perfects >= POWER.need && !b.power) {
        b.power = own[this.used[s]++ % own.length]; a.perfects = 0; this.events.push({ t: 'power', side: s, power: b.power, value: b.value });
      }
      if (i.press) {
        if (a.swing && !a.swing.serve) a.swing.gone = -1; // it stays after all
        // The mitts are full, but an echo can still be taken along.
        if (a.grab > CATCH.locked) { a.grab = 0; const e = this.balls.find((q) => q.echo && this.comesTo(q, s) && q.since >= 0 && q.since <= lateFor(a) + 1e-9 && (q.state === 'stuck' || inReach(a, q))); if (e) this.merge(a, e, e.since); }
      }
    }
    if (a.hands === 'pack' && b) {
      const v = Math.min(this.pack, 1 + Math.floor(a.handsT / PACK.layer + 1e-6));
      if (v > b.value) { b.value = v; b.bands.push(s); this.events.push({ t: 'layer', side: s, value: v }); }
      b.x = a.x; b.z = a.z + ahead(s) * 0.42; b.y = 0.62;
      if (!i.down && a.handsT >= PACK.first) {
        this.to(a, 'hold'); b.state = 'held';
        a.swing = { angle: 0, way: 1, passes: 0, sincePass: 9, gone: 0, perfect: false, slip: false, serve: true };
        this.set('rally');
      }
    } else if (a.hands === 'hold' && b && a.swing) this.swinging(a, b, i);
  }

  private swinging(a: Athlete, b: Ball, i: Input): void {
    const w = a.swing!, s = a.side;
    if (!i.down && w.gone < 0) w.gone = 0;
    // Nobody can swing a ball through the ice: a heavy one takes you a step away from it.
    const over = Math.abs(a.x) - elbow(b.value); if (over > 0) { a.x -= Math.sign(a.x) * Math.min(over, SWING.aside * DT); if (a.vx * a.x > 0) a.vx = 0; }
    if (a.push > 0) {
      if (buriedBy(a) && !this.sure[s]) return this.point(b, 'buried', s);
    } else {
      const passed = turn(w, b.value, DT);
      if (passed) this.events.push({ t: 'pass', side: s, turn: w.passes, value: b.value });
      const near = w.passes > 0 && w.sincePass <= SWING.clean + 1e-9;
      if (w.gone >= 0 && near) return this.heave(a, b, i, !w.serve && (w.gone <= SWING.clean + 1e-9 || w.gone < w.sincePass));
      if (w.passes >= SWING.turns && !near) return this.point(b, 'crumbled', s);
    }
    // Round the body: from the place it was caught to its proper distance.
    const at = Math.min(a.handsT / 0.1, 1), d = a.push > 0 ? BODY.r + radius(b.value) : orbit(b.value);
    const x = a.x + Math.sin(w.angle) * w.way * d * right(s), z = a.z + Math.cos(w.angle) * d * ahead(s), y = a.push > 0 ? a.y + 1.1 : orbitHeight(a, b.value);
    b.x += (x - b.x) * at; b.y += (y - b.y) * Math.min(at, 0.35); b.z += (z - b.z) * at;
  }

  private heave(a: Athlete, b: Ball, i: Input, clean: boolean): void {
    const w = a.swing!, kind = kindOf(a), turnNo = w.passes;
    const speed = Math.min(speedOf(b.value) * (w.perfect ? THROW.perfect : 1) * (clean ? THROW.clean : 1) * (1 + THROW.turn * (turnNo - 1)), THROW.top);
    b.x = a.x; b.z = a.z + orbit(b.value) * ahead(a.side);
    launch(b, kind, i.ax, i.az, speed, a.vx);
    if (b.power === 'echo') this.shadow(b);
    a.swing = null; this.to(a, 'free');
    this.events.push({ t: 'throw', side: a.side, kind, speed, clean, turn: turnNo, value: b.value });
  }

  private comesTo = (b: Ball, s: Side) => aimedAt(b) === s && (b.state === 'fly' || b.state === 'stuck');

  /** The same throw once more, a moment later. */
  shadow(b: Ball): void { this.balls.push({ ...b, bands: [...b.bands], state: 'wait', wait: POWER.echo, echo: true, power: null }); }

  private perfect(a: Athlete): void { if (a.perfects < POWER.need && ++a.perfects === POWER.need) this.events.push({ t: 'ready', side: a.side }); }

  /** An echo melts into the ball in the mitts, or falls apart in them. */
  private merge(a: Athlete, e: Ball, off: number): void {
    const b = this.held(a.side), perfect = Math.abs(off) <= CATCH.perfect + 1e-9;
    e.state = 'gone'; a.grab = 9; if (perfect) this.perfect(a);
    if (b) { if (b.value < POINTS.most) { b.value++; b.bands.push(a.side); } if (a.swing && !this.down[a.side]) a.swing.gone = 0; } else this.to(a, 'free');
    this.events.push({ t: 'merge', side: a.side, perfect, value: b?.value ?? 0, off, x: e.x, y: e.y, z: e.z });
  }

  private catch(a: Athlete, b: Ball, off: number): void {
    if (b.echo) return this.merge(a, b, off);
    const { front } = seen(a, b), slip = off > 0 && isSliding(a) && front < 0 && b.dir !== ahead(a.side);
    const perfect = slip || Math.abs(off) <= CATCH.perfect + 1e-9, came = b.value;
    if (b.value < POINTS.most) { b.value++; b.bands.push(a.side); }
    if (!perfect) b.power = null; // only a perfect catch keeps the power in
    b.state = 'held'; b.by = a.side; b.since = -1; b.vx = b.vy = b.vz = 0; b.wait = b.banks = 0; b.rush = 1;
    a.swing = newSwing(a, b, perfect, slip);
    if (!this.down[a.side]) a.swing.gone = 0;
    if (perfect) this.perfect(a);
    else { a.push = pushOf(came); a.pushT = 0; a.pushAll = pushTime(came); a.vx *= 0.3; a.vz = 0; if (isSliding(a)) a.slide = -1; }
    this.to(a, 'hold');
    this.events.push({ t: 'catch', side: a.side, perfect, slip, value: b.value, off });
  }

  private flight(b: Ball): void {
    const at = { side: b.by, x: b.x, y: b.y, z: b.z, value: b.value };
    if (b.state === 'wait') { b.wait -= DT; if (b.wait <= 1e-9) { b.wait = 0; b.state = 'fly'; this.events.push({ t: 'echo', ...at }); } return; }
    if (b.wait > 0) {
      const was = b.wait; b.wait -= DT;
      if (was > POWER.beat / 2 && b.wait <= POWER.beat / 2) this.events.push({ t: 'tick', ...at });
      if (b.wait > 1e-9) { if (this.phase === 'rally') this.touch(b, DT, false); return; }
      b.wait = 0; b.rush = POWER.rush; this.events.push({ t: 'go', ...at });
    }
    for (let k = 0; k < b.rush && b.state !== 'held' && b.state !== 'gone' && b.wait <= 0; k++) {
      const z0 = b.z, banked = b.state === 'fly' && fly(b, DT, this.events);
      if (this.phase === 'rally' && halts(b, z0)) this.events.push({ t: 'halt', side: b.by, x: b.x, y: b.y, z: b.z, value: b.value });
      if (this.phase !== 'rally') { if (banked) b.state = 'gone'; continue; }
      if (this.touch(b, k ? 0 : DT, true)) return;
      if (banked) this.ends(b);
    }
  }

  /** What the receiver does about it, `dt` seconds after the last look. True if that was the end of it. */
  private touch(b: Ball, dt: number, moves: boolean): boolean {
    const s = aimedAt(b), a = this.a[s];
    if (b.since >= 0) b.since += dt;
    if (a.hands === 'down') return false;
    const there = b.state === 'stuck' || inReach(a, b);
    if (there && b.since < 0) b.since = 0;
    if (there && a.hands === 'reach') { this.catch(a, b, -a.handsT); return true; }
    if (there && b.echo && a.hands === 'hold' && a.grab <= CATCH.early) { this.merge(a, b, -a.grab); return true; }
    if (!moves) return false; // it hangs in the air: nobody is hurt, but it can be plucked
    const open = a.hands === 'free' || (b.echo && a.hands === 'hold');
    if (b.state === 'stuck') {
      b.x += a.vx * dt; b.z += a.vz * dt;
      if (b.since > CATCH.late || !open) return this.struck(a, b);
    } else if (strikes(a, b, DT)) {
      // A press that comes a moment too late still counts, so the ball waits on the chest that long.
      if (open && highEnough(a, b) && b.since <= CATCH.late) { b.state = 'stuck'; if (b.since < 0) b.since = 0; }
      else return this.struck(a, b);
    }
    return false;
  }

  private struck(a: Athlete, b: Ball): true { if (this.sure[a.side]) this.catch(a, b, CATCH.late); else this.point(b, 'hit', a.side); return true; }

  /** In the bank for good. */
  private ends(b: Ball): void {
    const at = { side: b.by, x: b.x, y: b.y, z: b.z, value: b.value };
    if (b.echo) { b.state = 'gone'; this.events.push({ t: 'fade', ...at }); return; }
    if (b.power !== 'crystal') return this.point(b, 'past', aimedAt(b));
    b.state = 'gone'; this.events.push({ t: 'shatter', ...at, vx: b.vx, vz: b.vz });
    this.rest = REST.past; this.server = b.by; this.set('point');
  }

  /** The rally is over, `lost` by this side. */
  private point(b: Ball, why: Why, lost: Side): void {
    const by = other(lost), full = why === 'hit' || why === 'buried', points = full && !b.echo ? b.value : Math.ceil(b.value / 2);
    this.score[by] += points;
    this.events.push({ t: 'point', side: by, why, points, value: b.value, x: b.x, y: b.y, z: b.z, vx: b.vx, vz: b.vz, echo: b.echo });
    b.state = 'gone';
    // What is still in the mitts falls apart, and so does an echo that has not left.
    for (const q of this.balls) if (q.state === 'held' || q.state === 'wait') q.state = 'gone';
    for (const q of this.a) { q.swing = null; q.push = 0; if (q.hands === 'hold') this.to(q, 'free'); }
    const a = this.a[lost];
    if (full) knock(a, why === 'hit' ? b.vx * 0.06 : 0); else this.to(a, 'free');
    this.rest = full ? REST.hit : REST.past;
    this.server = lost;
    if (this.score[by] >= this.target) { this.set('over'); this.events.push({ t: 'over', side: by }); } else this.set('point');
  }

  private nextServe(): void {
    this.balls = [];
    this.set('serve');
    this.events.push({ t: 'serve', side: this.server });
  }
}
