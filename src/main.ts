import { STYLES, type RivalName } from './ai/styles.ts';
import { Rival } from './ai/rival.ts';
import { DYES } from './draw/dyes.ts';
import { Cast } from './draw/athlete.ts';
import { loadParts } from './draw/place.ts';
import { paintBall } from './draw/snowball.ts';
import { Stage, type QualityName } from './draw/stage.ts';
import { World } from './draw/world.ts';
import { App } from './game/app.ts';
import { Camera } from './game/camera.ts';
import { Controls } from './game/input.ts';
import { TOUR } from './game/tour.ts';
import { Mixer } from './sound/mixer.ts';
import './ui/style.css';

const q = new URLSearchParams(location.search), box = document.querySelector<HTMLElement>('#load')!, pen = box.querySelector('canvas')!.getContext('2d')!, said = box.querySelector<HTMLElement>('.said')!;
const wait = (ms: number) => new Promise((f) => setTimeout(f, ms)), next = () => new Promise((f) => requestAnimationFrame(f));

// Nothing in here scrolls, and the page around the game (itch.io shows it in a frame) has to stay where it is as well.
addEventListener('wheel', (e) => e.preventDefault(), { passive: false }); addEventListener('mousedown', (e) => { if (e.button === 1) e.preventDefault(); });
addEventListener('keydown', (e) => { if (/^(Arrow|Page|Home|End|Space)/.test(e.code) && !(e.target instanceof HTMLInputElement)) e.preventDefault(); });

// The ball grows as the game comes in, a belt for every step.
const parts = [0, 0, 0, 0], weigh = [0.42, 0.08, 0.32, 0.18]; let shown = 0, rolling = true;
const roll = () => { const want = parts.reduce((s, p, i) => s + p * weigh[i], 0); shown += (want - shown) * 0.09; pen.clearRect(0, 0, 440, 440); const n = Math.floor(shown * 8.99), r = 26 + shown * 150; pen.fillStyle = 'rgba(70,95,160,.16)'; pen.beginPath(); pen.ellipse(232, 226 + r * 0.98, r * 0.9, r * 0.13, 0, 0, 7); pen.fill(); paintBall(pen, 220, 220, r, Array.from({ length: Math.min(n, 6) }, (_, i) => (i % 2 ? DYES.bruno : DYES.you)), shown * 5); if (rolling) requestAnimationFrame(roll); };
void Promise.race([document.fonts.load('400 20px Frost'), wait(1500)]).then(() => { said.textContent = 'Packing snow'; roll(); });

const fail = (e: unknown) => { rolling = false; said.textContent = 'This browser could not start the game. It needs WebGL 2; please try a current Firefox, Chrome or Edge.'; console.error(e); };
try {
  const canvas = document.querySelector<HTMLCanvasElement>('#view')!, stage = new Stage(canvas, (q.get('quality') as QualityName) ?? 'high'), world = new World(stage), camera = new Camera(stage.cam), controls = new Controls(canvas, stage.cam), mixer = new Mixer(), cast = new Cast();
  const [court, people, yard] = await Promise.all([loadParts('models/court.glb', (p) => (parts[0] = p)), loadParts('models/crowd.glb', (p) => (parts[1] = p)), loadParts('models/yard.glb'), cast.load((p) => (parts[2] = p)), mixer.load((p) => (parts[3] = p))]);
  parts.fill(1); world.build(court, people, yard); world.mood('day');
  const app = new App({ stage, world, camera, controls, cast, mixer });
  for (const w of ['pointerdown', 'keydown']) addEventListener(w, () => mixer.wake());
  if (import.meta.env.DEV) Object.assign(window, { fh: { app, get play() { return app.play; }, stage, world, camera, controls, mixer, get sound() { return app.sound; } } });
  // The next picture is ordered first: whatever may go wrong in this one, the match goes on.
  const loop = (now: number) => { requestAnimationFrame(loop); app.frame(now); };
  if (import.meta.env.DEV && (q.has('still') || q.has('bot') || q.has('rival')) && !q.has('menu')) {
    // Straight into a match, for films and measurements.
    const stop = TOUR.find((s) => s.who === ((q.get('rival') ?? 'bruno') as RivalName))!, seed = +(q.get('seed') ?? 1); app.toCup(stop); app.begin(); const p = app.play!;
    (app as unknown as { go(): void }).go(); p.hold = false; controls.live = !q.has('bot'); p.players[1].brain = new Rival(1, STYLES[stop.who], seed + 50); if (q.has('bot')) { p.players[0].brain = new Rival(0, { ...STYLES.oda, wit: 0.4 }, seed); p.controls = null; }
    if (q.has('still')) camera.glide(0.001);
    rolling = false; box.remove(); if (!q.has('still')) requestAnimationFrame(loop);
  } else {
    await app.warm(); app.toTitle(); await next(); app.frame(performance.now()); rolling = false;
    if (!q.has('still')) requestAnimationFrame(loop);
    said.innerHTML = '<b>Click to begin</b>'; await new Promise<void>((f) => { const go = () => { removeEventListener('pointerdown', go); removeEventListener('keydown', go); f(); }; addEventListener('pointerdown', go); addEventListener('keydown', go); });
    mixer.wake(); box.classList.add('out'); setTimeout(() => box.remove(), 600); app.toTitle(); void mixer.loadMusic();
  }
} catch (e) { fail(e); }
