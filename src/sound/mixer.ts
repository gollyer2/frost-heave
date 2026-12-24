/** Every sound there is, and how many different takes of it. */
const TAKES: Record<string, string> = {
  step: 'abcdef', slide: 'abc', jump: 'ab', land: 'ab', pack: 'abcd', catch_s: 'abc', catch_m: 'abc', catch_l: 'abc', perfect: 'abc', miss: 'ab',
  whoosh_s: 'ab', whoosh_m: 'ab', whoosh_l: 'ab', throw_s: 'ab', throw_m: 'ab', throw_l: 'ab', bounce: 'abc', ice: 'abcd', crumble: '', burst_s: 'ab', burst_m: 'ab', burst_l: 'ab', bank: 'ab',
  bell: 'abcdef', cheer: 'ab', hush: '', horn: '', horn_end: '', echo: '', time_stop: '', time_tick: '', time_go: '', crystal: '', crystal_bounce: 'abc', ready: '',
  ui_move: '', ui_ok: '', ui_back: '', plate: '', unlock: '', match_won: '', match_lost: '',
};
const LOOPS = ['skid_loop', 'swing_loop', 'fly_loop', 'skim_loop', 'bells_1_loop', 'bells_2_loop', 'bells_3_loop', 'claps_1_loop', 'claps_2_loop', 'claps_3_loop', 'wind_loop', 'night_loop'];
const MUSIC = ['music_title', 'music_match_1', 'music_match_2', 'music_match_3', 'music_final_1', 'music_final_2', 'music_final_3', 'music_end'];

interface Take { b: AudioBuffer; /** Seconds before it starts and until it is loudest. */ at: number; peak: number; /** Brings every sound to the same loudness, so that the mix is made of plain numbers. */ gain: number }
interface Loop { s: AudioBufferSourceNode; g: GainNode; p: StereoPannerNode; v: number; /** The moment its first note belongs to. */ at: number }
export interface Shot { v?: number; rate?: number; spread?: number; x?: number; z?: number; pan?: number; delay?: number; wet?: number; gap?: number; dull?: number }

/** Where a sound starts, where it is loudest and how loud it seems, judged by its loudest 50 ms without the deep part nobody hears. */
function measure(b: AudioBuffer): { at: number; peak: number; gain: number } {
  const d = b.getChannelData(0), n = Math.round(b.sampleRate * 0.01), w: number[] = []; let lp = 0, first = -1, top = 0;
  const k = 1 - Math.exp((-2 * Math.PI * 130) / b.sampleRate);
  for (let i = 0; i < d.length; i++) top = Math.max(top, Math.abs(d[i]));
  for (let i = 0; i < d.length; i += n) { let s = 0; for (let j = i; j < Math.min(i + n, d.length); j++) { lp += (d[j] - lp) * k; const h = d[j] - lp * 0.75; s += h * h; if (first < 0 && Math.abs(d[j]) > top * 0.04) first = j; } w.push(s / n); }
  let best = 0, at = 0; for (let i = 0; i < w.length; i++) { let s = 0; for (let j = Math.max(0, i - 2); j <= Math.min(w.length - 1, i + 2); j++) s += w[j]; if (s > best) { best = s; at = i; } }
  return { at: Math.max(0, first / b.sampleRate - 0.002), peak: (at + 0.5) * 0.01, gain: 0.16 / Math.max(Math.sqrt(best / 5), 0.02) };
}

/** Loads, places and mixes sounds. */
export class Mixer {
  c: AudioContext | null = null; ready = false;
  vol = { all: 0.9, fx: 1, music: 0.6 };
  /** Where the listener is, and which way along x its right ear is. */
  ear = { x: 0, z: 8 };
  missing: string[] = [];
  /** Slow motion: every sound of the game is this much slower and deeper. */
  slow = 1;
  private takes = new Map<string, Take>(); private last = new Map<string, number>(); private prev = new Map<string, number>(); private live = 0;
  private master!: GainNode; private fx!: GainNode; private dull!: BiquadFilterNode; private wet!: GainNode; private music!: GainNode;
  private loops = new Map<string, Loop>(); private want = new Map<string, [number, number, number]>(); private marks: Record<string, { length: number; offset: number }> = {};
  private tracks = new Map<string, Loop>(); private mix: Record<string, number> = {}; private muffle = 0; private duck = 1;

  open() {
    if (this.c) return;
    const c = (this.c = new AudioContext({ latencyHint: 'interactive' })), g = (v: number, to: AudioNode) => { const n = c.createGain(); n.gain.value = v; n.connect(to); return n; };
    // Nothing may clip, however much comes down at once.
    const stop = c.createDynamicsCompressor(); stop.threshold.value = -2; stop.knee.value = 1; stop.ratio.value = 20; stop.attack.value = 0.001; stop.release.value = 0.12; stop.connect(c.destination);
    this.master = g(this.vol.all, stop);
    const press = c.createDynamicsCompressor(); press.threshold.value = -14; press.knee.value = 12; press.ratio.value = 4; press.attack.value = 0.005; press.release.value = 0.18; press.connect(this.master);
    this.dull = c.createBiquadFilter(); this.dull.type = 'lowpass'; this.dull.frequency.value = 20000; this.dull.connect(press);
    this.fx = g(this.vol.fx, this.dull); this.music = g(this.vol.music, this.master);
    // The wooden stands and the ice answer quickly, the mountain late and softly.
    const n = Math.floor(c.sampleRate * 1.9), ir = c.createBuffer(2, n, c.sampleRate);
    for (let ch = 0; ch < 2; ch++) { const d = ir.getChannelData(ch); let a = 0; for (let i = 0; i < n; i++) { const t = i / c.sampleRate; a += (Math.random() * 2 - 1 - a) * (0.55 / (1 + t * 5)); let e = Math.exp(-t * 6.5) * 0.7; for (const [q, w, v] of [[0.031, 0.002, 1.1], [0.047, 0.003, 0.8], [0.52, 0.05, 0.28]]) e += Math.exp(-(((t - q - ch * 0.006) / w) ** 2)) * v; d[i] = a * e * Math.min(1, t * 400); } }
    const hall = c.createConvolver(); hall.buffer = ir; this.wet = g(0.5, hall); hall.connect(this.fx);
  }

  async load(step?: (part: number) => void) {
    this.open(); const c = this.c!;
    const get = async (n: string) => { const r = await fetch(`audio/${n}.mp3`); if (!r.ok) throw new Error(n); return c.decodeAudioData(await r.arrayBuffer()); };
    try { this.marks = await (await fetch('audio/loops.json')).json(); } catch { /* loops then run over their full length */ }
    const names = Object.entries(TAKES).flatMap(([n, t]) => (t ? [...t].map((x) => `${n}_${x}`) : [n])), all = [...names, ...LOOPS], total = all.length; let done = 0;
    const run = async () => { while (all.length) { const n = all.shift()!; try { const b = await get(n); this.takes.set(n, { b, ...measure(b) }); } catch { this.missing.push(n); } step?.(++done / total); } };
    await Promise.all([run(), run(), run(), run(), run(), run()]);
    this.ready = true;
  }
  async loadMusic() {
    for (const n of MUSIC) try { const r = await fetch(`audio/${n}.mp3`); if (!r.ok) throw 0; const b = await this.c!.decodeAudioData(await r.arrayBuffer()); this.takes.set(n, { b, at: 0, peak: 0, gain: 1 }); } catch { this.missing.push(n); }
  }

  wake() { if (this.c && this.c.state !== 'running') void this.c.resume(); }
  /** Nobody is looking: silence until they come back. */
  sleep() { if (this.c?.state === 'running') void this.c.suspend(); }
  get on() { return this.ready && this.c?.state === 'running'; }
  /** Seconds between asking for a sound and hearing it. */
  get lag() { const c = this.c; return c ? (c.outputLatency || c.baseLatency || 0.02) : 0; }

  private pick(name: string): Take | undefined {
    const t = TAKES[name]; if (!t) return this.takes.get(name);
    let k = Math.floor(Math.random() * t.length); if (t.length > 1 && k === this.prev.get(name)) k = (k + 1) % t.length; this.prev.set(name, k);
    return this.takes.get(`${name}_${t[k]}`);
  }

  /** How long before its loudest moment a sound has to be started. */
  lead(name: string): number { const t = this.takes.get(TAKES[name] ? `${name}_a` : name); return t ? Math.max(0, t.peak - t.at) : 0; }

  play(name: string, o: Shot = {}) {
    if (!this.on) return;
    const c = this.c!, now = c.currentTime; if (now - (this.last.get(name) ?? -9) < (o.gap ?? 0.03)) return;
    let v = o.v ?? 1, pan = o.pan ?? 0, dull = o.dull ?? 20000, late = o.delay ?? 0;
    if (o.x !== undefined && o.z !== undefined) { const dx = o.x - this.ear.x, dz = o.z - this.ear.z, d = Math.hypot(dx, dz, 1.5); v *= 1 / (1 + (d / 15) ** 1.5); pan = Math.max(-1, Math.min(1, dx / (d + 1.5))) * 0.75; dull = Math.min(dull, 20000 / (1 + (d / 26) ** 2)); }
    if (v < 0.01 || this.live > 48) return;
    const t = this.pick(name); if (!t) return; this.last.set(name, now);
    const s = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(); s.buffer = t.b; s.playbackRate.value = (o.rate ?? 1) * this.slow * (1 + (Math.random() * 2 - 1) * (o.spread ?? 0.04)); g.gain.value = v * t.gain; p.pan.value = pan;
    s.connect(g); let out: AudioNode = g; if (dull < 15000) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = Math.max(400, dull); g.connect(f); out = f; }
    out.connect(p); p.connect(this.fx); if (o.wet) { const w = c.createGain(); w.gain.value = o.wet; p.connect(w); w.connect(this.wet); }
    s.start(now + late, t.at); this.live++; s.onended = () => { this.live--; p.disconnect(); };
  }

  /** A sound that goes on: asked for with every picture, how loud, how high, how far to the side. */
  loop(name: string, v: number, rate = 1, pan = 0) { this.want.set(name, [Math.max(0, v || 0), rate || 1, pan || 0]); }

  private begin(name: string, to: AudioNode, when = 0, from = 0): Loop | null {
    const t = this.takes.get(name), c = this.c!; if (!t) return null;
    const s = c.createBufferSource(), g = c.createGain(), p = c.createStereoPanner(), m = this.marks[name], a = m?.offset ?? 0; s.buffer = t.b; s.loop = name !== 'music_end'; s.loopStart = a; s.loopEnd = m ? a + m.length : t.b.duration; g.gain.value = 0;
    s.connect(g); g.connect(p); p.connect(to); s.start(when, a + from); return { s, g, p, v: 0, at: when - from };
  }

  /** Which pieces of music play, and how loud. Layers of one piece start together and stay in step. */
  score(mix: Record<string, number>) { this.mix = mix; }
  /** 0 clear, 1 as if you had snow in your ears. */
  under(k: number) { this.muffle = k; }

  frame(dt: number) {
    if (!this.on) { this.want.clear(); return; }
    const c = this.c!, now = c.currentTime, soft = (a: number, b: number, k: number) => a + (b - a) * (1 - Math.exp(-k * dt));
    for (const [n, [v, rate, pan]] of this.want) {
      let l = this.loops.get(n) ?? null; if (!l && v > 0.004) { l = this.begin(n, this.fx); if (l) this.loops.set(n, l); } if (!l) continue;
      l.v = soft(l.v, v * (this.takes.get(n)?.gain ?? 1), n.startsWith('swing') || n.startsWith('fly') ? 26 : 5); l.g.gain.setTargetAtTime(l.v, now, 0.012); l.s.playbackRate.setTargetAtTime(rate * this.slow, now, 0.02); l.p.pan.setTargetAtTime(Math.max(-1, Math.min(1, pan)), now, 0.015);
    }
    for (const [n, l] of this.loops) if (!this.want.has(n)) { l.v = soft(l.v, 0, 8); l.g.gain.setTargetAtTime(l.v, now, 0.02); }
    this.want.clear();
    const fresh = Object.keys(this.mix).filter((n) => !this.tracks.has(n) && this.takes.has(n)); if (fresh.length) {
      // A layer that comes late, because it was still loading or still fading out, joins where the others are.
      const at = now + 0.06, on = Object.keys(this.mix).map((n) => this.tracks.get(n)).find((t) => t);
      for (const n of fresh) { const t = this.begin(n, this.music, at, on ? (at - on.at) % (this.marks[n]?.length ?? Infinity) : 0); if (t) this.tracks.set(n, t); }
    }
    for (const [n, t] of this.tracks) { const v = this.mix[n]; t.v = soft(t.v, v ?? 0, v === undefined ? 1.1 : 1.6); t.g.gain.setTargetAtTime(t.v, now, 0.03); if (v === undefined && t.v < 0.004) { t.s.stop(); t.p.disconnect(); this.tracks.delete(n); } }
    this.dull.frequency.setTargetAtTime(20000 * (1 - this.muffle) ** 2 + 520 * this.muffle, now, 0.03);
    this.duck = soft(this.duck, 1 - this.muffle * 0.5, 6); this.master.gain.setTargetAtTime(this.vol.all, now, 0.03); this.fx.gain.setTargetAtTime(this.vol.fx, now, 0.03); this.music.gain.setTargetAtTime(this.vol.music * this.duck, now, 0.03);
  }
}
