/** A snowball with its belts, drawn flat for the page: the loading ball, the ball that rolls through the menus, the dots in the list. */
export function paintBall(g: CanvasRenderingContext2D, x: number, y: number, r: number, bands: string[], turn = 0) {
  g.save(); g.translate(x, y); g.beginPath(); g.arc(0, 0, r, 0, 7); g.clip();
  const b = g.createRadialGradient(-r * 0.35, -r * 0.45, r * 0.1, 0, 0, r * 1.15); b.addColorStop(0, '#ffffff'); b.addColorStop(0.55, '#eef2fb'); b.addColorStop(0.85, '#c3d0ec'); b.addColorStop(1, '#93a8d6'); g.fillStyle = b; g.fillRect(-r, -r, r * 2, r * 2);
  g.rotate(turn);
  bands.forEach((c, i) => {
    g.save(); g.rotate(-0.5 + i * 1.13); const bow = r * (0.34 - (i % 3) * 0.28); g.strokeStyle = c; g.lineWidth = r * 0.3; g.beginPath(); g.moveTo(-r * 1.1, 0); g.quadraticCurveTo(0, bow * 2, r * 1.1, 0); g.stroke();
    // Wool: short stitches across the belt.
    g.strokeStyle = 'rgba(255,255,255,.35)'; g.lineWidth = Math.max(0.6, r * 0.035); for (let k = -8; k <= 8; k++) { const u = k / 8, px = u * r, py = bow * 2 * (1 - u * u) * 0.5; g.beginPath(); g.moveTo(px - r * 0.05, py - r * 0.12); g.lineTo(px + r * 0.03, py); g.lineTo(px - r * 0.05, py + r * 0.12); g.stroke(); }
    g.restore();
  });
  g.rotate(-turn); const d = g.createRadialGradient(-r * 0.3, -r * 0.4, r * 0.3, 0, 0, r); d.addColorStop(0, 'rgba(30,50,110,0)'); d.addColorStop(0.7, 'rgba(30,50,110,.05)'); d.addColorStop(1, 'rgba(30,50,110,.42)'); g.fillStyle = d; g.fillRect(-r, -r, r * 2, r * 2);
  g.restore();
}

/** The same as a picture for the style sheet. */
export function ballPicture(bands: string[], px = 96): string {
  const c = document.createElement('canvas'); c.width = c.height = px; paintBall(c.getContext('2d')!, px / 2, px / 2, px / 2 - 1, bands); return c.toDataURL();
}
