import * as THREE from 'three';
import type { Input } from '../sim/athlete.ts';
import { clamp } from '../sim/court.ts';
import { COURT } from '../sim/tune.ts';

type What = 'down' | 'up' | 'slide' | 'jump' | 'special';
const RUN: Record<string, [number, number]> = { KeyW: [0, -1], KeyS: [0, 1], KeyA: [-1, 0], KeyD: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };

/**
 * Mouse and keys. Every press keeps the moment it was made, and the match takes it in the step it belongs to:
 * the timing of a catch does not depend on how many pictures a second the screen shows.
 */
export class Controls {
  /** Where you point, on the snow of the other half. Past the ice means: off the ice. */
  aim = new THREE.Vector2(0, -6);
  sense = 1;
  locked = false;
  /** Only while a rally is played: outside of it the mouse belongs to the menus. */
  live = false;
  /** Presses of the button do not count: the lesson waits for the right moment. */
  mute = false;
  onLost: () => void = () => {}; /** Tell it also while nobody is playing. */ tell = false;
  private keys = new Set<string>(); private queue: { t: number; what: What }[] = []; private isDown = false;
  private el: HTMLElement; private cam: THREE.PerspectiveCamera; private v = new THREE.Vector3(); private o = new THREE.Vector3();

  constructor(el: HTMLElement, cam: THREE.PerspectiveCamera) {
    this.el = el; this.cam = cam;
    const add = (t: number, what: What) => { if (this.live) this.queue.push({ t, what }); };
    addEventListener('keydown', (e) => {
      if (!this.live) return;
      if (e.code in RUN || e.code === 'Space' || e.code === 'Tab') e.preventDefault();
      if (e.repeat) return;
      this.keys.add(e.code);
      if (e.code === 'Space') add(e.timeStamp, 'jump'); else if (e.code === 'ShiftLeft' || e.code === 'ShiftRight') add(e.timeStamp, 'slide'); else if (e.code === 'KeyE') add(e.timeStamp, 'special');
    });
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => { this.keys.clear(); if (this.isDown) { this.isDown = false; add(performance.now(), 'up'); } });
    el.addEventListener('mousedown', (e) => { if (!this.live) return; if (!this.locked) this.lock(); if (e.button === 0) { if (this.mute) return; this.isDown = true; add(e.timeStamp, 'down'); } else if (e.button === 2) add(e.timeStamp, 'special'); });
    addEventListener('mouseup', (e) => { if (e.button === 0 && this.isDown) { this.isDown = false; add(e.timeStamp, 'up'); } });
    el.addEventListener('contextmenu', (e) => e.preventDefault());
    addEventListener('mousemove', (e) => { if (!this.live) return; if (this.locked) this.nudge(e.movementX, e.movementY); else this.point(e.clientX, e.clientY); });
    document.addEventListener('pointerlockchange', () => { const was = this.locked; this.locked = document.pointerLockElement === el; if (was && !this.locked && (this.live || this.tell)) this.onLost(); });
  }

  async lock() {
    // Without the system's acceleration where the browser can do that. Some pages forbid it all: then the plain pointer aims.
    try { await (this.el.requestPointerLock as (o?: object) => Promise<void>).call(this.el, { unadjustedMovement: true }); } catch { try { await this.el.requestPointerLock(); } catch { /* the plain pointer it is */ } }
  }
  free() { if (document.pointerLockElement) document.exitPointerLock(); }

  /** Moves the marker as far over the screen as the mouse moved. */
  private nudge(dx: number, dy: number) {
    const h = innerHeight, k = this.sense * 1.0;
    this.v.set(this.aim.x, 0, this.aim.y).project(this.cam);
    this.ray(this.v.x + (dx * k * 2) / innerWidth, this.v.y - (dy * k * 2) / h);
  }
  private point(x: number, y: number) { const r = this.el.getBoundingClientRect(); this.ray(((x - r.left) / r.width) * 2 - 1, 1 - ((y - r.top) / r.height) * 2); }
  private ray(nx: number, ny: number) {
    const c = this.cam; this.v.set(nx, Math.min(ny, 0.98), 0.5).unproject(c); this.o.setFromMatrixPosition(c.matrixWorld); this.v.sub(this.o);
    // Above the horizon the pointer stays at the far bank.
    const far = this.v.y < -1e-4 ? -this.o.y / this.v.y : 1e4;
    let x = this.o.x + this.v.x * far, z = this.o.z + this.v.z * far;
    if (z < -COURT.half) { const q = (-COURT.half - this.o.z) / this.v.z; x = this.o.x + this.v.x * q; z = -COURT.half; }
    this.aim.set(clamp(x, -COURT.wide * 1.9, COURT.wide * 1.9), clamp(z, -COURT.half, -1));
  }

  /** Buttons for one step that ends at `until` on the clock of the page. */
  step(until: number, to: Input): Input {
    let mx = 0, mz = 0;
    for (const k of this.keys) { const d = RUN[k]; if (d) { mx += d[0]; mz += d[1]; } }
    to.mx = clamp(mx, -1, 1); to.mz = clamp(mz, -1, 1); to.ax = this.aim.x; to.az = this.aim.y;
    to.press = to.release = to.slide = to.jump = to.special = false;
    while (this.queue.length && this.queue[0].t <= until) {
      const e = this.queue[0];
      // Two clicks never melt into one step.
      if (e.what === 'down' && (to.press || to.release)) break;
      this.queue.shift();
      if (e.what === 'down') { to.press = true; to.down = true; } else if (e.what === 'up') { to.release = true; to.down = false; } else to[e.what] = true;
    }
    return to;
  }
  /** Has the button gone down since the last step? */
  get pressed() { return this.queue.some((e) => e.what === 'down'); }
  clear() { this.queue.length = 0; this.keys.clear(); this.isDown = false; }
}
