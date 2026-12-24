import { right, type Side } from '../sim/court.ts';
import { stopOf } from '../sim/ball.ts';
import type { Match, MatchEvent } from '../sim/match.ts';
import { turnOf } from '../sim/swing.ts';
import { radius } from '../sim/tune.ts';
import type { Mixer } from './mixer.ts';

const size = (v: number) => (v <= 3 ? 's' : v <= 6 ? 'm' : 'l');
/** Bigger things sound deeper, step by step, so that the ear can count along. */
const deep = (v: number) => 1.1 - ((v - 1) % 3) * 0.09;

/** What a match sounds like: the two of them, the ball, and the people around. */
export class MatchSound {
  /** 0 nobody cares, 1 everybody is on their feet. */
  heat = 0;
  /** Behind the house there is nobody but the two of you. */
  alone = false;
  private x: Mixer; private near = 0; private said = -1; private stops = false; private quiet = 0; private hold = 0; private t = 0;

  constructor(x: Mixer) { this.x = x; }

  event(e: MatchEvent, m: Match) {
    const x = this.x, at = 'side' in e ? { x: m.a[e.side].x, z: m.a[e.side].z } : { x: 0, z: 0 };
    if (e.t === 'layer') x.play('pack', { ...at, v: 0.8, rate: 1 - (e.value! - 1) * 0.08 });
    else if (e.t === 'pack') x.play('pack', { ...at, v: 0.8 });
    else if (e.t === 'slide') x.play('slide', { ...at, v: 0.9 });
    else if (e.t === 'jump') x.play('jump', { ...at, v: 0.6 });
    else if (e.t === 'land') x.play('land', { ...at, v: 0.75 });
    else if (e.t === 'miss') x.play('miss', { ...at, v: 0.9 });
    else if (e.t === 'catch') {
      x.play(`catch_${size(e.value)}`, { ...at, v: 1.15 + e.value * 0.05, rate: deep(e.value), wet: 0.12 + e.value * 0.02 });
      if (e.perfect) x.play('perfect', { ...at, v: e.side === 0 ? 1.15 : 0.7, wet: 0.25, rate: 1 + (e.slip ? 0.06 : 0) });
      this.heat = Math.min(1, this.heat + 0.05 + e.value * 0.012 + (e.slip ? 0.15 : 0)); this.near = 0;
      // Somebody up there rings along with every catch, more of them the longer it goes on.
      if (!this.alone) for (let k = 0; k < 1 + Math.floor(e.value / 3); k++) x.play('bell', { v: 0.22 + e.value * 0.03, pan: Math.random() * 1.6 - 0.8, delay: 0.09 + Math.random() * 0.25, gap: 0, wet: 0.4, dull: 6000 });
    } else if (e.t === 'throw') x.play(`throw_${size(e.value)}`, { ...at, v: 0.95 + (e.clean ? 0.35 : 0), rate: deep(e.value) * (e.clean ? 1.05 : 1), wet: 0.1 });
    else if (e.t === 'wall') x.play('ice', { x: e.x, z: e.z, v: 1.1, wet: 0.35 });
    else if (e.t === 'bounce') x.play('bounce', { x: e.x, z: e.z, v: 1 });
    else if (e.t === 'point') {
      const p = { x: e.x, z: e.z };
      if (e.why === 'crumbled') x.play('crumble', { ...p, v: 1.1 }); else x.play(`burst_${size(e.value)}`, { ...p, v: e.why === 'past' ? 0.9 : 1.35, rate: deep(e.value), wet: 0.3 });
      this.heat = Math.min(1, this.heat + (e.why === 'past' ? 0.1 : 0.3)); if (!this.alone && (e.why !== 'past' || e.value > 4)) x.play('cheer', { v: 0.35 + e.value * 0.05, delay: 0.12, wet: 0.2, dull: 9000 });
    } else if (e.t === 'fall') x.play('bank', { x: e.x, z: e.z, v: 1.3, wet: 0.15 });
    else if (e.t === 'ready') { if (e.side === 0) x.play('ready', { v: 0.8, wet: 0.2 }); }
    else if (e.t === 'armed') { if (e.side === 0) x.play('ready', { v: 0.55, rate: 1.26, wet: 0.2, spread: 0 }); }
    // The snow that an avalanche brings down, a clock that stops, a voice from the mountain, ice.
    else if (e.t === 'power') { if (e.power === 'avalanche') { x.play('bank', { ...at, v: 0.75, rate: 1.25, wet: 0.2 }); x.play('pack', { ...at, v: 1, rate: 0.8 }); } else x.play(e.power === 'crystal' ? 'crystal' : e.power === 'echo' ? 'echo' : 'time_stop', { ...at, v: 1, rate: e.power === 'time' ? 1.12 : 1, wet: 0.3 }); }
    // With every point it gains it sounds a step deeper and louder.
    else if (e.t === 'grow') x.play('bounce', { x: e.x, z: e.z, v: 0.7 + e.value * 0.06, rate: 1.15 - e.value * 0.045, gap: 0, wet: 0.15 });
    else if (e.t === 'halt') { this.stops = false; x.play('time_tick', { x: e.x, z: e.z, v: 1.1, spread: 0, delay: 0.02 }); }
    else if (e.t === 'tick') x.play('time_tick', { x: e.x, z: e.z, v: 1.25, spread: 0 });
    else if (e.t === 'go') x.play('time_go', { x: e.x, z: e.z, v: 1.3, wet: 0.2, spread: 0 });
    else if (e.t === 'echo') x.play('echo', { x: e.x, z: e.z, v: 0.9, wet: 0.35 });
    else if (e.t === 'fade') x.play('burst_s', { x: e.x, z: e.z, v: 0.4, wet: 0.4, dull: 5000 });
    else if (e.t === 'merge') { if (e.value) { x.play(`catch_${size(e.value)}`, { ...at, v: 1.1, rate: deep(e.value) * 1.06, wet: 0.2 }); this.heat = Math.min(1, this.heat + 0.12); } else x.play('crumble', { ...at, v: 0.7 }); if (e.perfect) x.play('perfect', { ...at, v: e.side === 0 ? 1.1 : 0.6, wet: 0.25, rate: 1.06 }); }
    // Every bank it meets rings a step higher, so the ear knows how much is left in it.
    else if (e.t === 'glass') x.play(`crystal_bounce_${'abc'[Math.min(2, Math.max(0, (m.balls.find((b) => b.power === 'crystal')?.banks ?? 1) - 1))]}`, { x: e.x, z: e.z, v: 1.25, wet: 0.4, spread: 0.01 });
    else if (e.t === 'shatter') { x.play('crystal', { x: e.x, z: e.z, v: 1.2, rate: 0.8, wet: 0.4 }); x.play('burst_s', { x: e.x, z: e.z, v: 0.8 }); }
    else if (e.t === 'over' && !this.alone) x.play('horn_end', { v: 0.8, delay: 0.7, wet: 0.4 });
  }

  /** A boot in the snow. */
  step(x: number, z: number, v: number) { this.x.play('step', { x, z, v: 0.3 + v * 0.035, gap: 0.04 }); }

  /** ear: where the camera stands. big: this point can decide the match. pace: how fast the game runs, because a sound does not wait for it. */
  frame(m: Match, dt: number, ear: { x: number; z: number }, big: boolean, pace = 1) {
    const x = this.x; x.ear = ear; this.t += dt;
    for (const s of [0, 1] as Side[]) {
      const a = m.a[s], k = s === 0 ? 1 : 0.35;
      if (a.push > 0) x.loop('skid_loop', 0.9 * k, 0.9 + a.push * 0.1);
      const w = a.swing, b = m.held(s);
      if (w && b && a.push <= 0) {
        const T = turnOf(w, b.value), left = ((1 - w.angle / (Math.PI * 2)) * T) / pace, name = `whoosh_${size(b.value)}`, id = w.passes + (s + 1) * 100 + Math.round(b.value) * 1000;
        // Started so early that it is loudest in the moment the ball comes past the front.
        if (left <= x.lead(name) + x.lag && this.said !== id) { this.said = id; x.play(name, { v: s === 0 ? 1.1 : 0.45, rate: deep(b.value), pan: s === 0 ? 0 : a.x * 0.1, delay: Math.max(0, left - x.lead(name) - x.lag), wet: 0.08 }); }
        if (s === 0) x.loop('swing_loop', 0.3 + radius(b.value) * 0.55 + 0.25 * Math.max(0, Math.cos(w.angle)), 1.25 - radius(b.value) * 0.8, Math.sin(w.angle) * w.way * right(0) * 0.9);
        else x.loop('swing_loop', 0.13 + radius(b.value) * 0.2, 1.2 - radius(b.value) * 0.8, a.x * 0.1);
      }
    }
    const f = m.balls.find((b) => b.state === 'fly' && b.wait <= 0);
    if (f && m.phase === 'rally') {
      const d = Math.hypot(f.x - ear.x, f.z - ear.z + 3), near = 1 / (1 + (d / 4.5) ** 2), v = Math.hypot(f.vx, f.vz);
      x.loop(f.kind === 'skim' ? 'skim_loop' : 'fly_loop', 0.1 + near * 1.1, (0.75 + v * 0.022) * (f.by === 1 ? 1 + near * 0.25 : 1) * (f.rush > 1 ? 1.35 : 1), (f.x - ear.x) / 6);
    }
    // The rush of a Time Snowball breaks off in the very moment it stops, so it has to begin before that.
    if (f && m.phase === 'rally' && f.power === 'time' && f.rush === 1 && f.z * f.dir < stopOf(f)) {
      const way = (stopOf(f) - f.z * f.dir) / Math.abs(f.vz), left = way / pace, need = x.lead('time_stop') + x.lag;
      if (!this.stops && left <= need) { this.stops = true; x.play('time_stop', { x: f.x + f.vx * way, z: stopOf(f) * f.dir, v: 1.2, wet: 0.25, spread: 0, delay: Math.max(0, left - need) }); }
    } else this.stops = false;
    // The people. They go quiet when everything hangs on one ball.
    this.quiet += ((big && m.phase === 'rally' ? 1 : 0) - this.quiet) * (1 - Math.exp(-dt * 3));
    this.heat += (0.1 - this.heat) * (1 - Math.exp(-dt * (m.phase === 'rally' ? 0.05 : 0.35)));
    this.hold += ((m.a[0].swing ? 1 : 0) - this.hold) * (1 - Math.exp(-dt * 9)); const soft = this.alone ? 0 : 1 - this.hold * 0.38, h = this.heat * (1 - this.quiet * 0.92), L = (a: number, b: number) => Math.max(0, Math.min(1, (h - a) / (b - a)));
    x.loop('claps_1_loop', soft * (0.16 + 0.2 * L(0, 0.3) * (1 - L(0.45, 0.7)))); x.loop('claps_2_loop', soft * (0.42 * L(0.3, 0.55) * (1 - L(0.7, 0.9)))); x.loop('claps_3_loop', soft * (0.55 * L(0.65, 0.95)));
    x.loop('bells_1_loop', soft * (0.1 * L(0.05, 0.25) * (1 - L(0.4, 0.6)))); x.loop('bells_2_loop', soft * (0.24 * L(0.35, 0.6) * (1 - L(0.75, 0.95)))); x.loop('bells_3_loop', soft * (0.34 * L(0.7, 1)));
    x.loop('wind_loop', 0.16 + this.quiet * 0.2);
  }

  /** A match ball: everybody holds their breath. */
  hush() { this.x.play('hush', { v: 0.7 }); }
}
