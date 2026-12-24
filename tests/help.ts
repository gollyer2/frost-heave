import { noInput, type Input } from '../src/sim/athlete.ts';
import { launch, newBall, type Ball, type Kind } from '../src/sim/ball.ts';
import { other, type Side } from '../src/sim/court.ts';
import { Match, type MatchEvent } from '../src/sim/match.ts';
import { DT, speedOf } from '../src/sim/tune.ts';

/** What a person does over time: the button is down in these spans, the rest as given. */
export interface Plan { hold?: [number, number][]; at?: (t: number, m: Match) => Partial<Input> }

export class Player {
  private was = false;
  private side: Side;
  plan: Plan;
  constructor(side: Side, plan: Plan = {}) { this.side = side; this.plan = plan; }
  input(t: number, m: Match): Input {
    const down = (this.plan.hold ?? []).some(([a, b]) => t >= a - 1e-9 && t < b - 1e-9);
    const i = { ...noInput(this.side), ...this.plan.at?.(t, m), down, press: down && !this.was, release: !down && this.was };
    this.was = down;
    return i;
  }
}

/** Runs a match and collects what happened, with the time of each event. */
export function play(m: Match, seconds: number, p0: Plan = {}, p1: Plan = {}, each?: (t: number) => void) {
  const a = new Player(0, p0), b = new Player(1, p1), log: (MatchEvent & { at: number })[] = [];
  for (let k = 0; k < Math.round(seconds / DT); k++) {
    const t = k * DT;
    m.step(a.input(t, m), b.input(t, m));
    for (const e of m.events) log.push({ ...e, at: t + DT });
    each?.(t + DT);
  }
  return log;
}

/** A rally in which a ball is on its way to `to`, who stands at x 0 and `z` metres behind the line. */
export function incoming(o: { to?: Side; value?: number; kind?: Kind; aim?: number; z?: number; speed?: number; from?: number; y?: number; run?: number } = {}): { m: Match; b: Ball; arrives: number } {
  const to = o.to ?? 0, by = other(to), m = new Match({ first: by });
  const s = to === 0 ? 1 : -1, z = o.z ?? 6, value = o.value ?? 3;
  m.a[to].z = z * s; m.a[by].z = -7 * s; m.a[by].x = 4.5;
  const b = newBall(by, value);
  b.x = o.from ?? o.aim ?? 0; b.y = o.y ?? 1.05; b.z = -5 * s; b.state = 'fly'; b.bands = Array(value).fill(by);
  launch(b, o.kind ?? 'drive', o.aim ?? 0, z * s, o.speed ?? speedOf(value), o.run ?? 0);
  m.balls = [b]; m.phase = 'rally';
  // When it arrives is measured on a copy that nobody disturbs.
  const c = new Match({ first: by }); c.a[to].z = z * s; c.a[by].z = -7 * s; c.a[by].x = 4.5; c.balls = [{ ...b, bands: [...b.bands] }]; c.phase = 'rally';
  let arrives = -1;
  play(c, 2.5, {}, {}, (t) => { if (arrives < 0 && c.balls[0] && c.balls[0].since >= 0) arrives = t; });
  return { m, b, arrives };
}

export const find = <K extends MatchEvent['t']>(log: (MatchEvent & { at: number })[], t: K) => log.find((e) => e.t === t) as (Extract<MatchEvent, { t: K }> & { at: number }) | undefined;
export const count = (log: MatchEvent[], t: MatchEvent['t']) => log.filter((e) => e.t === t).length;
