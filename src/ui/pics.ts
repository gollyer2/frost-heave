import type { Power } from '../sim/ball.ts';
import { DYES } from '../draw/dyes.ts';
import { paintBall } from '../draw/snowball.ts';

/** What your hands do, as small drawings: a mouse whose button goes down, keys to press. */
export type Pic = 'press' | 'hold' | 'let' | 'right' | 'move' | 'run' | 'side' | 'lean' | 'shift' | 'space' | 'back' | 'front';

const L = 'M18.6 21.5V3.6C9.9 4.2 3.6 10.6 3.6 19.4v2.1Z', R = 'M21.4 21.5V3.6c8.7.6 15 7 15 15.8v2.1Z';
const BODY = 'M20 3.2c9.6 0 16.6 6.8 16.6 16.2v17.2c0 9.4-7 16.2-16.6 16.2S3.4 46 3.4 36.6V19.4C3.4 10 10.4 3.2 20 3.2Z';
const mouse = (what: string) => `<svg class="mouse ${what}" viewBox="0 0 40 56" aria-hidden="true"><path class="body" d="${BODY}"/>${what === 'move' ? '<path class="go" d="M9 34h22M9 34l5-5M9 34l5 5M31 34l-5-5M31 34l-5 5"/>' : `<path class="fill" d="${what === 'right' ? R : L}"/>`}<path class="line" d="${BODY}"/>${what === 'move' ? '' : '<path class="line" d="M20 3.4v18.4M3.6 21.8h32.8"/>'}</svg>`;
const key = (k: string, cls = '') => `<kbd class="${cls}">${k}</kbd>`;

export function pic(what: Pic): HTMLElement {
  const e = document.createElement('span'); e.className = 'pic';
  e.innerHTML = what === 'run' ? `<span class="wasd">${key('W', 'w')}${key('A')}${key('S')}${key('D')}</span>` : what === 'side' ? key('A') + key('D') : what === 'lean' ? key('Q') + key('E') : what === 'back' ? key('S') : what === 'front' ? key('W') : what === 'shift' ? key('Shift', 'long') : what === 'space' ? key('Space', 'long') : mouse(what);
  return e;
}

/** A special snowball as a small picture. */
export function specialPicture(what: Power, px = 160): string {
  const c = document.createElement('canvas'); c.width = c.height = px; const g = c.getContext('2d')!, m = px / 2, r = px * 0.3;
  if (what === 'avalanche') {
    // The same ball three times: it rolls, and it grows.
    paintBall(g, m - r * 1.12, m + r * 0.64, r * 0.42, [DYES.you]); paintBall(g, m - r * 0.54, m + r * 0.36, r * 0.68, [DYES.bruno, DYES.you]); paintBall(g, m + r * 0.42, m - r * 0.12, r * 1.08, [DYES.you, DYES.bruno, DYES.you]);
  } else if (what === 'time') {
    paintBall(g, m, m, r, [DYES.you, DYES.sanna]); g.fillStyle = DYES.sanna;
    for (let i = 0; i < 12; i++) { const a = (i / 12) * Math.PI * 2; g.beginPath(); g.arc(m + Math.sin(a) * px * 0.42, m - Math.cos(a) * px * 0.42, px * (i % 3 ? 0.022 : 0.042), 0, 7); g.fill(); }
  } else if (what === 'echo') {
    // The double behind it is only belts.
    const b = document.createElement('canvas'); b.width = b.height = px; const q = b.getContext('2d')!; q.lineWidth = r * 0.2; q.save(); q.translate(m - r * 0.42, m - r * 0.1); q.beginPath(); q.arc(0, 0, r * 0.94, 0, 7); q.clip();
    for (const [col, turn] of [[DYES.pim, -0.5], [DYES.you, 0.63]] as const) { q.save(); q.rotate(turn); q.strokeStyle = col; q.beginPath(); q.ellipse(0, 0, r * 0.95, r * 0.42, 0, 0, 7); q.stroke(); q.restore(); } q.restore();
    g.globalAlpha = 0.75; g.drawImage(b, 0, 0); g.globalAlpha = 1; paintBall(g, m + r * 0.42, m + r * 0.16, r, [DYES.pim, DYES.you]);
  } else {
    g.save(); g.beginPath(); g.arc(m, m, r * 1.2, 0, 7); g.clip(); const f = g.createRadialGradient(m - r * 0.2, m + r * 0.35, r * 0.1, m, m, r * 1.2); f.addColorStop(0, '#ffffff'); f.addColorStop(0.45, '#d4ecf8'); f.addColorStop(0.8, '#86bfe0'); f.addColorStop(1, '#2f6f9e'); g.fillStyle = f; g.fillRect(0, 0, px, px);
    g.lineWidth = r * 0.22; for (const [col, turn] of [[DYES.magnus, -0.55], [DYES.you, 0.7]] as const) { g.save(); g.translate(m, m); g.rotate(turn); g.strokeStyle = col; g.globalAlpha = 0.85; g.beginPath(); g.ellipse(0, 0, r * 0.92, r * 0.34, 0, 0.05, Math.PI - 0.05); g.stroke(); g.globalAlpha = 0.28; g.beginPath(); g.ellipse(0, 0, r * 0.92, r * 0.34, 0, Math.PI, Math.PI * 2); g.stroke(); g.restore(); }
    g.fillStyle = 'rgba(255,255,255,.95)'; g.beginPath(); g.ellipse(m - r * 0.5, m - r * 0.62, r * 0.26, r * 0.14, -0.7, 0, 7); g.fill(); g.restore();
  }
  return c.toDataURL();
}
