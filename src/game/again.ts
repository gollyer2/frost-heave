import * as THREE from 'three';
import { ahead, type Side } from '../sim/court.ts';
import type { MatchEvent } from '../sim/match.ts';
import type { Reel } from '../sim/tape.ts';
import { COURT, DT } from '../sim/tune.ts';
import type { World } from '../draw/world.ts';
import type { Camera, Shot } from './camera.ts';
import { Play, type Player } from './play.ts';

const S = (seconds: number) => Math.round(seconds / DT);
/** Shown before the throw; shown of a long flight; shown after somebody lies in the snow. */
const BEFORE = 0.95, FLIGHT = 0.85, AFTER = 0.42;

/**
 * The last ball of a match once more, slowly, from where you could not see it.
 * This is no film: the rules give the same for the same presses, so the match plays that exchange again.
 */
export class Again {
  play: Play; done = false;
  private reel: Reel; private n: number; private end: number; private cut: number; private t = 0; private open = 0; private over = false; private loser: Side; private at = new THREE.Vector3(); private to = new THREE.Vector3(); private eye = new THREE.Vector3(); private look = new THREE.Vector3();

  constructor(world: World, camera: Camera, players: [Player, Player], reel: Reel, winner: Side) {
    this.reel = reel; this.loser = winner === 0 ? 1 : 0; this.n = Math.max(0, reel.thrown - S(BEFORE)); this.cut = reel.thrown + S(0.07);
    const m = reel.from.copy(); for (let k = 0; k < this.n; k++) m.step(...reel.presses[k]);
    // Looks ahead to where it will end, so that the second camera stands in the right place.
    const c = m.copy(); let end = reel.struck; for (let k = this.n; k < reel.presses.length; k++) { c.step(...reel.presses[k]); for (const e of c.events as MatchEvent[]) { if (e.t === 'point') { const l = c.a[this.loser]; this.at.set(l.x, l.y, l.z); this.to.set(e.x, 1, e.z); } if (e.t === 'fall' && e.side === this.loser) { this.to.set(e.x, 1, e.z); end = k + 1; } } }
    this.end = Math.min(reel.presses.length - 1, end + S(AFTER));
    const press = (s: Side) => reel.presses[Math.min(this.n, reel.presses.length - 1)][s];
    for (const q of players) q.figure.fresh?.();
    this.play = new Play(world, camera, null, [{ ...players[0], brain: { input: () => press(0) } }, { ...players[1], brain: { input: () => { const i = press(1); this.n++; return i; } } }], { match: m });
    this.play.guide = { path: false, ring: false }; this.play.pace = 0.8; this.aim(0); camera.run(() => [this.eye.x, this.eye.y, this.eye.z, this.look.x, this.look.y, this.look.z, this.n < this.cut ? 44 : 47] as Shot);
  }

  /** First the thrower from the front, past whom the ball swings; then the other one from the side, between ball and bank. */
  private aim(dt: number) {
    const wide = COURT.wide - 0.35, soft = (a: number, b: number) => a + (b - a) * (dt ? 1 - Math.exp(-dt * 7) : 1);
    if (this.n < this.cut) {
      const p = this.play.players[this.reel.by].figure.group.position, a = dt ? p : this.play.match.a[this.reel.by], f = ahead(this.reel.by); if (!this.open) this.open = a.x > 0 ? -1 : 1;
      this.look.set(soft(this.look.x, a.x + this.open * 0.15), soft(this.look.y, 1.12 + a.y * 0.6), soft(this.look.z, a.z));
      this.eye.set(Math.max(-wide, Math.min(wide, this.look.x + this.open * (2.3 - this.t * 0.22))), 0.78 + this.t * 0.08 + a.y * 0.3, this.look.z + f * (3.25 - this.t * 0.1));
    } else {
      const { at, to } = this, out = Math.sign(to.z) || 1, side = at.x > 0 ? -1 : 1, near = Math.min(0.5, this.t * 0.12);
      this.eye.set(Math.max(-wide, Math.min(wide, at.x + side * (4.5 - near))), 1.3 + at.y * 0.15, at.z - out * (1.7 - near));
      // It opens on whoever is about to be hit, wherever they still are, and swings round with them.
      const x = at.x * 0.55 + to.x * 0.45, y = 1.05 + at.y * 0.5, z = at.z * 0.55 + to.z * 0.45, p = this.play.players[this.loser].figure.group.position, k = this.over ? 1 - Math.exp(-dt * 3) : 1;
      this.look.set(this.look.x + (x - this.look.x) * k, this.look.y + (y - this.look.y) * k, this.look.z + (z - this.look.z) * k); if (!this.over) { this.over = true; this.look.x += (p.x - x) * 0.72; this.look.z += (p.z - z) * 0.72; }
    }
  }

  frame(dt: number, now: number) {
    const { thrown, struck } = this.reel, near = (k: number, before: number, after: number) => this.n > k - S(before) && this.n < k + S(after), was = this.n < this.cut;
    const pace = near(struck, 0.1, 0.24) ? 0.17 : near(thrown, 0.17, 0.03) ? 0.38 : 0.85; this.t += dt; this.play.pace += (pace - this.play.pace) * (1 - Math.exp(-dt * 16));
    this.play.frame(now);
    if (was && this.n >= this.cut) { this.t = 0; if (struck - this.n > S(FLIGHT)) this.play.leap(struck - this.n - S(FLIGHT)); }
    this.aim(dt); if (this.n >= this.end) this.done = true;
  }
}
