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
function even(l: Line, step: number): { x: number; y: number; a: number }[] {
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

/** A word laid out of one thick strand of two-ply wool, lit from the upper left. */
export function yarn(text: string, o: { size: number; col: string; thick?: number; pad?: number }): HTMLCanvasElement {
  const k = o.size / 700, w = (o.thick ?? 150) * k, pad = o.pad ?? w * 1.1, { lines, width } = strokes(text, 190 + (o.thick ?? 150) * 0.35), c = document.createElement('canvas');
  c.width = Math.ceil(width * k + w + pad * 2); c.height = Math.ceil(o.size + w + pad * 2);
  const g = c.getContext('2d')!, col = new THREE.Color(o.col), black = new THREE.Color('#0b1430'), white = new THREE.Color('#ffffff'), ox = pad + w / 2, oy = pad + w / 2;
  g.lineCap = g.lineJoin = 'round';
  const trace = (l: Line, dx = 0, dy = 0) => { g.beginPath(); l.forEach(([x, y], i) => (i ? g.lineTo(ox + x * k + dx, oy + y * k + dy) : g.moveTo(ox + x * k + dx, oy + y * k + dy))); if (l.length === 2 && Math.abs(l[0][1] - l[1][1]) < 2 && l[0][0] === l[1][0]) g.lineTo(ox + l[1][0] * k + 0.1, oy + l[1][1] * k); };
  g.save(); g.shadowColor = 'rgba(20,35,80,.45)'; g.shadowBlur = w * 0.45; g.shadowOffsetX = w * 0.14; g.shadowOffsetY = w * 0.24; g.strokeStyle = mix(col, black, 0.45); g.lineWidth = w; for (const l of lines) { trace(l); g.stroke(); } g.restore();
  for (const l of lines) {
    // Body with a dark lower and a light upper side, then the twist of the two plies, then loose fibres.
    g.strokeStyle = mix(col, black, 0.38); g.lineWidth = w; trace(l); g.stroke(); g.strokeStyle = o.col; g.lineWidth = w * 0.8; trace(l, -w * 0.03, -w * 0.06); g.stroke(); g.strokeStyle = mix(col, white, 0.2); g.lineWidth = w * 0.4; trace(l, -w * 0.1, -w * 0.15); g.stroke();
    const step = (w * 0.36) / k;
    for (const p of even(l, step)) {
      const x = ox + p.x * k, y = oy + p.y * k, a = p.a + 0.95; g.save(); g.translate(x, y); g.rotate(a);
      g.strokeStyle = mix(col, black, 0.5); g.globalAlpha = 0.62; g.lineWidth = w * 0.075; g.beginPath(); g.moveTo(-w * 0.5, 0); g.bezierCurveTo(-w * 0.25, -w * 0.1, w * 0.25, w * 0.1, w * 0.5, 0); g.stroke();
      g.strokeStyle = mix(col, white, 0.42); g.globalAlpha = 0.5; g.lineWidth = w * 0.06; g.beginPath(); g.moveTo(-w * 0.4, w * 0.09); g.bezierCurveTo(-w * 0.2, 0, w * 0.15, w * 0.16, w * 0.4, w * 0.09); g.stroke(); g.restore();
    }
    g.globalAlpha = 0.5; g.lineWidth = Math.max(0.6, w * 0.018); g.strokeStyle = mix(col, white, 0.35);
    for (const p of even(l, (w * 0.2) / k)) { const r = Math.random, a = r() * 6.3, x = ox + p.x * k + Math.cos(a) * w * 0.45, y = oy + p.y * k + Math.sin(a) * w * 0.45; g.beginPath(); g.moveTo(x, y); g.quadraticCurveTo(x + Math.cos(a + 0.8) * w * 0.12, y + Math.sin(a + 0.8) * w * 0.12, x + Math.cos(a + 1.3) * w * 0.17, y + Math.sin(a + 1.3) * w * 0.17); g.stroke(); }
    g.globalAlpha = 1;
  }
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
