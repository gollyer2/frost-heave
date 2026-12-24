import { buriedBy, inAir, isSliding, knock, move, newAthlete, tumble, type Athlete, type Input } from './athlete.ts';
import { fly, launch, newBall, type Ball, type Kind } from './ball.ts';
import { ahead, other, right, type Side } from './court.ts';
import { highEnough, inReach, kindOf, lateFor, newSwing, orbit, orbitHeight, seen, strikes, turn } from './swing.ts';
import { BODY, CATCH, DT, PACK, POINTS, REST, SWING, THROW, pushOf, pushTime, radius, speedOf } from './tune.ts';

export type Why = 'hit' | 'past' | 'buried' | 'crumbled';

type Of<K extends string, O> = K extends string ? { t: K } & O : never;

export type MatchEvent =
  | Of<'pack' | 'layer' | 'miss' | 'slide' | 'jump' | 'land' | 'climb', { side: Side; value?: number }>
  | { t: 'fall'; side: Side; x: number; y: number; z: number; speed: number }
  | { t: 'catch'; side: Side; perfect: boolean; slip: boolean; value: number; off: number }
  | { t: 'pass'; side: Side; turn: number; value: number }
  | { t: 'throw'; side: Side; kind: Kind; speed: number; clean: boolean; turn: number; value: number }
  | Of<'wall' | 'bounce', { x: number; y: number; z: number; speed: number }>
  | { t: 'point'; side: Side; why: Why; points: number; value: number; x: number; y: number; z: number; vx: number; vz: number }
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
  t = 0;
  /** What happened in the last step. */
  events: MatchEvent[] = [];
  private rest = 0;
  private down: [boolean, boolean] = [false, false];

  constructor(o: { first?: Side; target?: number } = {}) {
    this.server = o.first ?? 0;
    this.target = o.target ?? POINTS.target;
  }

  /** The ball this athlete holds. */
  held(s: Side): Ball | undefined {
    return this.balls.find((b) => b.by === s && (b.state === 'held' || b.state === 'pack'));
  }

  step(i0: Input, i1: Input): void {
    this.events = [];
    this.t += DT; this.phaseT += DT;
    const inputs = [i0, i1] as const;
    this.down = [i0.down, i1.down];
    for (const s of [0, 1] as const) if (this.a[s].hands === 'down') tumble(this.a[s], DT, this.events); else move(this.a[s], inputs[s], DT, this.events);
    for (const s of [0, 1] as const) this.hands(this.a[s], inputs[s]);
    for (const b of this.balls) if (b.state === 'fly' || b.state === 'stuck') this.flight(b);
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
        const b = this.balls.find((q) => this.comesTo(q, s) && q.since >= 0 && q.since <= lateFor(a) + 1e-9 && (q.state === 'stuck' || inReach(a, q)));
        if (b) this.catch(a, b, b.since); else this.to(a, 'reach');
      }
    }

    const b = this.held(s);
    if (a.hands === 'pack' && b) {
      const v = Math.min(PACK.most, 1 + Math.floor(a.handsT / PACK.layer + 1e-6));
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
    if (a.push > 0) {
      if (buriedBy(a)) return this.point(b, 'buried', s);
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
    a.swing = null; this.to(a, 'free');
    this.events.push({ t: 'throw', side: a.side, kind, speed, clean, turn: turnNo, value: b.value });
  }

  private comesTo = (b: Ball, s: Side) => b.by !== s && (b.state === 'fly' || b.state === 'stuck');

  private catch(a: Athlete, b: Ball, off: number): void {
    const { front } = seen(a, b), slip = off > 0 && isSliding(a) && front < 0;
    const perfect = slip || Math.abs(off) <= CATCH.perfect + 1e-9, came = b.value;
    if (b.value < POINTS.most) { b.value++; b.bands.push(a.side); }
    b.state = 'held'; b.by = a.side; b.since = -1; b.vx = b.vy = b.vz = 0;
    a.swing = newSwing(a, b, perfect, slip);
    if (!this.down[a.side]) a.swing.gone = 0;
    if (perfect) a.perfects++;
    else { a.push = pushOf(came); a.pushT = 0; a.pushAll = pushTime(came); a.vx *= 0.3; a.vz = 0; if (isSliding(a)) a.slide = -1; }
    this.to(a, 'hold');
    this.events.push({ t: 'catch', side: a.side, perfect, slip, value: b.value, off });
  }

  private flight(b: Ball): void {
    const s = other(b.by), a = this.a[s];
    const banked = b.state === 'fly' && fly(b, DT, this.events);
    if (this.phase !== 'rally') { if (banked) b.state = 'gone'; return; }
    if (b.since >= 0) b.since += DT;
    if (a.hands !== 'down') {
      const there = b.state === 'stuck' || inReach(a, b);
      if (there && b.since < 0) b.since = 0;
      if (there && a.hands === 'reach') return this.catch(a, b, -a.handsT);
      if (b.state === 'stuck') {
        b.x += a.vx * DT; b.z += a.vz * DT;
        if (b.since > CATCH.late || a.hands !== 'free') return this.point(b, 'hit', s);
      } else if (strikes(a, b, DT)) {
        // A press that comes a moment too late still counts, so the ball waits on the chest that long.
        if (a.hands === 'free' && highEnough(a, b) && b.since <= CATCH.late) { b.state = 'stuck'; if (b.since < 0) b.since = 0; }
        else return this.point(b, 'hit', s);
      }
    }
    if (banked) this.point(b, 'past', s);
  }

  /** The rally is over, `lost` by this side. */
  private point(b: Ball, why: Why, lost: Side): void {
    const by = other(lost), full = why === 'hit' || why === 'buried', points = full ? b.value : Math.ceil(b.value / 2);
    this.score[by] += points;
    this.events.push({ t: 'point', side: by, why, points, value: b.value, x: b.x, y: b.y, z: b.z, vx: b.vx, vz: b.vz });
    b.state = 'gone';
    const a = this.a[lost];
    a.swing = null; a.push = 0;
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
