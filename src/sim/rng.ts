/** Chance that comes out the same every time for the same seed. */
export class Rng {
  private s: number;
  constructor(seed = 1) { this.s = seed >>> 0 || 1; }
  next(): number {
    let t = (this.s += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }
  between(a: number, b: number) { return a + (b - a) * this.next(); }
  chance(p: number) { return this.next() < p; }
  /** Bell curve, never further out than 2.6 times its width. */
  bell(width: number) {
    let v = 0;
    do v = Math.sqrt(-2 * Math.log(1 - this.next())) * Math.cos(2 * Math.PI * this.next()); while (Math.abs(v) > 2.6);
    return v * width;
  }
  /** Picks a key by its weight. */
  pick<K extends string>(w: Partial<Record<K, number>>): K {
    const e = Object.entries(w) as [K, number][];
    let r = this.next() * e.reduce((s, [, v]) => s + Math.max(v, 0), 0);
    for (const [k, v] of e) if ((r -= Math.max(v, 0)) < 0) return k;
    return e[e.length - 1][0];
  }
}
