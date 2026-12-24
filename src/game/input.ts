import * as THREE from 'three';
import type { Input } from '../sim/athlete.ts';
import { clamp } from '../sim/court.ts';
import { AIM, COURT } from '../sim/tune.ts';

type What = 'down' | 'up' | 'slide' | 'jump' | 'special' | 'pick';
const RUN: Record<string, [number, number]> = { KeyW: [0, -1], KeyS: [0, 1], KeyA: [-1, 0], KeyD: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
/** Leaning to one side bends the ball that way. */
const LEAN: Record<string, number> = { KeyQ: -1, KeyE: 1 };
/** Fingers do not let go in the same moment: for so many milliseconds after the key you still lean. */
const LINGER = 100;
/** How far to the side anybody can aim, and how far the marker goes for one unit of mouse on a screen one unit high: as far as a pointer would. */
const MOST = COURT.wide - 0.45, PER = 2 * 16.4 * Math.tan((23 * Math.PI) / 180);

/**
 * Mouse and keys. Every press keeps the moment it was made, and the match takes it in the step it belongs to:
 * the timing of a catch does not depend on how many pictures a second the screen shows. It also keeps where the marker was
 * and how you leaned: a hand that flies on after letting go does not take the ball along.
 */
export class Controls {
  /** Where you point: metres from the middle, on a line across the other half. Only left and right count, and nothing but your hand moves it. */
  aim = 0;
  sense = 1;
  locked = false;
  /** Only while a rally is played: outside of it the mouse belongs to the menus. */
  live = false;
  /** How many special snowballs you carry and which one comes next. Number keys and the wheel choose it. */
  picks = 0; picked = 0; private rolled = { sum: 0, t: -1e9 };
  onLost: () => void = () => {}; /** Tell it also while nobody is playing. */ tell = false;
  private keys = new Set<string>(); private queue: { t: number; what: What; aim: number; lean: number; n?: number }[] = []; private leans: string[] = []; private leant = { way: 0, t: -1e9 }; private isDown = false; private px: number | null = null;
  private el: HTMLElement; private cam: THREE.PerspectiveCamera; private m = new THREE.Matrix4();

  constructor(el: HTMLElement, cam: THREE.PerspectiveCamera) {
    this.el = el; this.cam = cam;
    const add = (t: number, what: What) => { if (this.live) this.queue.push({ t, what, aim: this.aim, lean: this.leaning(t) }); };
    const pick = (t: number, n: number) => { if (!this.live || n < 0 || n >= this.picks) return; this.picked = n; this.queue.push({ t, what: 'pick', aim: this.aim, lean: 0, n: n + 1 }); };
    addEventListener('keydown', (e) => {
      if (!this.live) return;
      if (e.code in RUN || e.code in LEAN || e.code === 'Space' || e.code === 'Tab') e.preventDefault();
      if (e.repeat) return;
      this.keys.add(e.code); if (e.code in LEAN) this.leans.push(e.code);
      if (e.code === 'Space') add(e.timeStamp, 'jump'); else if (e.code === 'ShiftLeft' || e.code === 'ShiftRight') add(e.timeStamp, 'slide'); else if (e.code === 'KeyF') add(e.timeStamp, 'special'); else { const n = /^(?:Digit|Numpad)([1-9])$/.exec(e.code); if (n) pick(e.timeStamp, +n[1] - 1); }
    });
    // One notch of a wheel is one step; where it has no notches, many small ones add up. Firefox counts in lines.
    addEventListener('wheel', (e) => {
      if (!this.live || this.picks < 2) return; const r = this.rolled; if (e.timeStamp - r.t > 200) r.sum = 0; r.t = e.timeStamp; r.sum += e.deltaY * (e.deltaMode ? 33 : 1);
      if (Math.abs(r.sum) >= 50) { pick(e.timeStamp, (this.picked + Math.sign(r.sum) + this.picks) % this.picks); r.sum = 0; }
    });
    addEventListener('keyup', (e) => { this.keys.delete(e.code); if (this.leans.includes(e.code)) { this.leans = this.leans.filter((k) => k !== e.code); this.leant = { way: LEAN[e.code], t: e.timeStamp }; } });
    addEventListener('blur', () => { this.keys.clear(); this.leans = []; if (this.isDown) { this.isDown = false; add(performance.now(), 'up'); } });
    el.addEventListener('mousedown', (e) => { if (!this.live) return; if (!this.locked) this.lock(); if (e.button === 0) { this.isDown = true; add(e.timeStamp, 'down'); } else if (e.button === 2) add(e.timeStamp, 'special'); });
    addEventListener('mouseup', (e) => { if (e.button === 0 && this.isDown) { this.isDown = false; add(e.timeStamp, 'up'); } });
    el.addEventListener('contextmenu', (e) => e.preventDefault());
    addEventListener('mousemove', (e) => { if (!this.live) return; if (this.locked) this.nudge(e.movementX); else { this.px = e.clientX; this.look(); } });
    document.addEventListener('pointerlockchange', () => { const was = this.locked; this.locked = document.pointerLockElement === el; if (was && !this.locked && (this.live || this.tell)) this.onLost(); });
  }

  async lock() {
    // Without the system's acceleration where the browser can do that. Some pages forbid it all: then the plain pointer aims.
    try { await (this.el.requestPointerLock as (o?: object) => Promise<void>).call(this.el, { unadjustedMovement: true }); } catch { try { await this.el.requestPointerLock(); } catch { /* the plain pointer it is */ } }
  }
  free() { if (document.pointerLockElement) document.exitPointerLock(); }

  /** The same way of the hand is always the same way of the marker, wherever you stand and whatever you do. */
  private nudge(dx: number) { this.aim = clamp(this.aim + ((dx * PER) / innerHeight) * this.sense, -MOST, MOST); }

  /** Without the mouse to itself: the marker is right under or above the pointer, also while the camera goes along with you. */
  look() {
    if (this.locked || this.px === null) return; const c = this.cam, r = this.el.getBoundingClientRect(), e = this.m.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse).elements, X = ((this.px - r.left) / r.width) * 2 - 1, z = -AIM.deep;
    this.aim = clamp((X * (e[11] * z + e[15]) - (e[8] * z + e[12])) / (e[0] - X * e[3]), -MOST, MOST);
  }

  /** Which way you lean at that moment: the key pressed last, or the one that has only just come up. */
  private leaning(t: number): number { const k = this.leans.at(-1); return k ? LEAN[k] : t - this.leant.t < LINGER ? this.leant.way : 0; }

  /** Buttons for one step that ends at `until` on the clock of the page. */
  step(until: number, to: Input): Input {
    let mx = 0, mz = 0;
    for (const k of this.keys) { const d = RUN[k]; if (d) { mx += d[0]; mz += d[1]; } }
    to.mx = clamp(mx, -1, 1); to.mz = clamp(mz, -1, 1); to.ax = this.aim; to.az = 0; to.lean = this.leaning(until);
    to.press = to.release = to.slide = to.jump = to.special = false; to.pick = 0;
    while (this.queue.length && this.queue[0].t <= until) {
      const e = this.queue[0];
      // Two clicks never melt into one step.
      if (e.what === 'down' && (to.press || to.release)) break;
      this.queue.shift();
      if (e.what === 'down') { to.press = true; to.down = true; } else if (e.what === 'up') { to.release = true; to.down = false; to.ax = e.aim; to.lean = e.lean; } else if (e.what === 'pick') to.pick = e.n!; else to[e.what] = true;
    }
    return to;
  }
  /** Has the button gone down since the last step? */
  get pressed() { return this.queue.some((e) => e.what === 'down'); }
  clear() { this.queue.length = 0; this.keys.clear(); this.leans = []; this.leant.t = -1e9; this.isDown = false; }
}
