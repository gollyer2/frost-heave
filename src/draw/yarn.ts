import * as THREE from 'three';
import letters from './letters.json' with { type: 'json' };

const GLYPHS = letters as unknown as Record<string, [number, number[][]]>;
type Line = [number, number][];

/** The strokes of a word, one unit is a thousandth of a line. y runs down from the top of the capitals. */
export function strokes(text: string, gap = 175): { lines: Line[]; width: number } {
  const lines: Line[] = []; let x = 0;
  for (const ch of text.toUpperCase()) {
    if (ch === ' ') { x += 330; continue; }
    const g = GLYPHS[ch]; if (!g) continue;
    for (const s of g[1]) { const l: Line = []; for (let i = 0; i < s.length; i += 2) l.push([x + s[i], 700 - s[i + 1]]); lines.push(l); }
    x += g[0] + gap;
  }
  return { lines, width: Math.max(0, x - gap) };
}

/** The same line, in points an even step apart. */
export function even(l: Line, step: number): { x: number; y: number; a: number }[] {
  const out: { x: number; y: number; a: number }[] = []; let left = 0;
  for (let i = 0; i < l.length - 1; i++) {
    const [ax, ay] = l[i], [bx, by] = l[i + 1], d = Math.hypot(bx - ax, by - ay), a = Math.atan2(by - ay, bx - ax);
    while (left <= d) { out.push({ x: ax + ((bx - ax) * left) / (d || 1), y: ay + ((by - ay) * left) / (d || 1), a }); left += step; }
    left -= d;
  }
  if (!out.length) out.push({ x: l[0][0], y: l[0][1], a: 0 });
  return out;
}

const mix = (a: THREE.Color, b: THREE.Color, k: number) => '#' + a.clone().lerp(b, k).getHexString(THREE.SRGBColorSpace);

/** Smooth chance on a grid, 0 to 1. */
function cloud(seed: number) {
  const h = (x: number, y: number) => { const q = Math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453; return q - Math.floor(q); };
  return (x: number, y: number) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g); return (h(i, j) * (1 - u) + h(i + 1, j) * u) * (1 - v) + (h(i, j + 1) * (1 - u) + h(i + 1, j + 1) * u) * v; };
}

/** A word as if dye had been thrown into snow: torn edges, grains that stayed white, drops all around. */
export function dyed(text: string, o: { size: number; col: string; thick?: number; drops?: number }): HTMLCanvasElement {
  const k = o.size / 700, w = (o.thick ?? 150) * k, pad = Math.ceil(w * 1.35), { lines, width } = strokes(text, 185 + (o.thick ?? 150) * 0.4), c = document.createElement('canvas');
  const W = (c.width = Math.ceil(width * k + w + pad * 2)), H = (c.height = Math.ceil(o.size + w + pad * 2)), g = c.getContext('2d', { willReadFrequently: true })!, ox = pad + w / 2, oy = pad + w / 2, S = Math.random() * 99;
  g.lineCap = g.lineJoin = 'round'; g.strokeStyle = g.fillStyle = '#fff';
  const trace = (wide: number, a: number) => { g.globalAlpha = a; g.lineWidth = wide; for (const l of lines) { g.beginPath(); l.forEach(([x, y], i) => (i ? g.lineTo(ox + x * k, oy + y * k + (l.length === 2 && l[0][0] === x && i ? 0.1 : 0)) : g.moveTo(ox + x * k, oy + y * k))); g.stroke(); } };
  for (let i = 0; i < 7; i++) trace(w * (1.42 - i * 0.13), 0.24);
  const all = lines.flatMap((l) => even(l, 40)); g.globalAlpha = 0.95;
  for (let i = 0; i < (o.drops ?? 9 * text.length); i++) { const p = all[Math.floor(Math.random() * all.length)], a = Math.random() * 6.3, d = w * (0.72 + Math.random() ** 2 * 0.75), r = w * (0.025 + Math.random() ** 2 * 0.1); g.beginPath(); g.arc(ox + p.x * k + Math.cos(a) * d, oy + p.y * k + Math.sin(a) * d, r, 0, 7); g.fill(); }
  const im = g.getImageData(0, 0, W, H), d = im.data, m = new Float32Array(W * H); for (let i = 0; i < m.length; i++) m[i] = d[i * 4 + 3] / 255;
  const n1 = cloud(S), n2 = cloud(S + 5), n3 = cloud(S + 9), col = new THREE.Color(o.col), R = (v: number) => Math.round(255 * Math.min(1, Math.max(0, v <= 0.0031308 ? v * 12.92 : 1.055 * v ** (1 / 2.4) - 0.055))), st = (a: number, b: number, x: number) => { const u = Math.min(1, Math.max(0, (x - a) / (b - a))); return u * u * (3 - 2 * u); }, q = 9 / w;
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = y * W + x, v = m[i], f = n1(x * q, y * q) * 0.45 + n2(x * q * 2.7, y * q * 2.7) * 0.35 + n3(x * q * 6.5, y * q * 6.5) * 0.2, a = v <= 0.01 ? 0 : st(0.42, 0.6, v + (f - 0.5) * 0.85 * (1 - st(0.75, 1, v)) + (f - 0.5) * 0.12);
    // Pressed in: dark where the light does not reach, bright on the far edge, and grains of clean snow.
    const e = 3, up = m[Math.max(0, y - e) * W + Math.max(0, x - e)], dn = m[Math.min(H - 1, y + e) * W + Math.min(W - 1, x + e)], bevel = (dn - up) * 0.5, white = st(0.66, 0.86, n3(x * q * 5, y * q * 5) * 0.55 + n2(x * q * 9, y * q * 9) * 0.45) * 0.5, lit = 0.86 + (f - 0.5) * 0.5 - bevel * 0.55;
    const mix = (z: number) => R((z * lit) * (1 - white) + 0.86 * white); d[i * 4] = mix(col.r); d[i * 4 + 1] = mix(col.g); d[i * 4 + 2] = mix(col.b); d[i * 4 + 3] = a * 255;
  }
  g.putImageData(im, 0, 0);
  return c;
}

/** A number painted on a wooden plate with a broad brush. */
export function plate(what: string, col: string, base: HTMLImageElement | ImageBitmap | null): THREE.Texture {
  const c = document.createElement('canvas'); c.width = 448; c.height = 608; const g = c.getContext('2d')!;
  if (base) g.drawImage(base as CanvasImageSource, 0, 0, c.width, c.height); else { g.fillStyle = '#d9d2c2'; g.fillRect(0, 0, c.width, c.height); }
  if (what) {
    const { lines, width } = strokes(what), k = 0.53, ox = (c.width - width * k) / 2, oy = (c.height - 700 * k) / 2 + 8, w = 78;
    // One coat of paint, laid on in one go, so strokes that cross do not double.
    const coat = document.createElement('canvas'); coat.width = c.width; coat.height = c.height; const q = coat.getContext('2d')!; q.lineCap = q.lineJoin = 'round'; q.strokeStyle = col; q.lineWidth = w;
    for (const l of lines) { q.beginPath(); l.forEach(([x, y], i) => (i ? q.lineTo(ox + x * k, oy + y * k) : q.moveTo(ox + x * k, oy + y * k))); q.stroke(); }
    g.globalCompositeOperation = 'multiply'; g.globalAlpha = 0.96; g.drawImage(coat, 0, 0); g.globalCompositeOperation = 'source-over'; g.lineCap = g.lineJoin = 'round'; const dark = mix(new THREE.Color(col), new THREE.Color('#0b1430'), 0.3); g.strokeStyle = dark;
    for (const l of lines) {
      // Bristles: the paint lies thicker along some of them.
      for (let j = 0; j < 9; j++) { const d = (j / 8 - 0.5) * w * 0.9; g.globalAlpha = 0.10 + Math.random() * 0.22; g.lineWidth = 2 + Math.random() * 5; g.beginPath(); even(l, 18).forEach((p, i) => { const x = ox + p.x * k - Math.sin(p.a) * d, y = oy + p.y * k + Math.cos(p.a) * d; if (i) g.lineTo(x, y); else g.moveTo(x, y); }); g.stroke(); }
    }
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; t.anisotropy = 8; return t;
}
