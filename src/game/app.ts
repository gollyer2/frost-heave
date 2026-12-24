import * as THREE from 'three';
import { Coach } from '../ai/coach.ts';
import { Partner, Still } from '../ai/home.ts';
import { Rival } from '../ai/rival.ts';
import { atLevel, LEVELS, STYLES, type Level, type Style } from '../ai/styles.ts';
import type { AthleteView, Cast } from '../draw/athlete.ts';
import { DYES, dyeOf, type Who } from '../draw/dyes.ts';
import type { QualityName, Stage } from '../draw/stage.ts';
import { Title } from '../draw/title.ts';
import { Winters } from '../draw/winters.ts';
import type { World } from '../draw/world.ts';
import { brush, dyed, forget, soon } from '../draw/yarn.ts';
import { newAthlete, noInput } from '../sim/athlete.ts';
import { newBall, POWERS, type Ball, type Power } from '../sim/ball.ts';
import type { Match, MatchEvent, Why } from '../sim/match.ts';
import { Tape, type Reel } from '../sim/tape.ts';
import { COURT, POWER } from '../sim/tune.ts';
import { MatchSound } from '../sound/game.ts';
import type { Mixer } from '../sound/mixer.ts';
import { pic, specialPicture } from '../ui/pics.ts';
import { h, Ui } from '../ui/ui.ts';
import { Again } from './again.ts';
import type { Camera, Shot } from './camera.ts';
import type { Controls } from './input.ts';
import { Lesson, type Board } from './lesson.ts';
import { FIRST, HOW, NAMES, WARM, type Course } from './lessons.ts';
import { Play } from './play.ts';
import { better, load, store, type Settings, type Won } from './save.ts';
import { TOUR, type Stop } from './tour.ts';

export interface Kit { stage: Stage; world: World; camera: Camera; controls: Controls; cast: Cast; mixer: Mixer }
const PICTURES: Partial<Record<Power, string>> = {};
const WHY = { hit: 'Hit', past: 'Past', buried: 'Buried', crumbled: 'Crumbled' } as const;
const ABOUT: Record<Power, string> = {
  avalanche: 'Gains three points on its way, faster and faster, and shoves whoever catches it far back.', time: 'Stops over the line and ticks twice. Aim again meanwhile: it flies on much faster, to where you point by then.',
  echo: 'The same throw comes again 1.1 seconds later, to where you point by then. It counts just as much.', crystal: 'Fast ice, however light it is. Once it is past them, it comes back from behind.',
};
const ODA = TOUR[TOUR.length - 1];
/** What a match is remembered by: what was good, and what most points were lost to. */
const blank = () => ({ rally: 0, heavy: 0, perfect: 0, early: 0, late: 0, past: 0, buried: 0, crumbled: 0, /** Throws the rival saw, and of how many they knew where they would go. */ saw: 0, knew: 0 });
const HELP = {
  early: (n: string) => `Your mitts were shut again ${n}. Keep the button down until you have the ball.`, late: (n: string) => `The ball hit you ${n}. Hold the button as soon as you stand in the circle.`, past: (n: string) => `It flew past you ${n}. Back to the middle after every throw, and slide with Shift when it is too far to run.`,
  buried: (n: string) => `A heavy ball pushed you into the bank ${n}. Get off the striped snow before it comes.`, crumbled: (n: string) => `Your ball fell apart ${n}. Let go before the circle at your feet is full.`,
};
/** What somebody has been taught, under the rules as they are now: whoever learned them before is shown the new ones. */
const taught = (what: string) => `${what}-2`;
/** The key that leads past a lesson, always in sight. */
const SKIP = (text: string) => [h('kbd', '', 'Enter'), text];
/** How a name and a number of points are thrown into the snow. */
const V = new THREE.Vector3(), NAME = (who: Who) => ({ size: 230, col: DYES[who] }), NUMBER = (who: Who) => ({ size: 210, col: DYES[who], thick: 160 });
const times = (n: number, one: string, many = one + 's') => `${n} ${n === 1 ? one : many}`;

/** The first look at the lake, and the northern lights before the final: from, to, seconds. */
const ARRIVE: Partial<Record<Who, [Shot, Shot, number]>> = {
  bruno: [[2.6, 9.5, 17, 0.2, 0, -2, 46], [1.1, 3.7, 9.4, 0.1, 1.5, -9, 46], 3.2],
  oda: [[1.0, 1.35, 5.0, 0.2, 9.4, -10, 58], [0.3, 1.5, 0.2, -0.3, 2.0, -9, 43], 4.2],
};

/** Leads from the title to the cup, through every match and back. */
export class App {
  ui = new Ui(); save = load(); sound: MatchSound; title: Title; winters: Winters; play: Play | null = null; stop: Stop = TOUR[0];
  where: 'title' | 'winters' | 'cup' | 'lesson' | 'intro' | 'match' | 'after' | 'home' | 'rally' = 'title'; private lesson: Lesson | null = null;
  private k: Kit; private last = 0; private t = 0; private hush = 0; private slow = 1;
  private shout = h('div', 'shout'); private under = h('div', 'under'); private mark = h('div', 'mark', this.shout, this.under); private spots: [THREE.Vector3, THREE.Vector3] = [new THREE.Vector3(), new THREE.Vector3()]; private splashes = 0; private hint = h('div', 'hint'); private name = h('div', 'name'); private panel = h('div', 'task'); private noted = h('p', 'note'); private charge = h('div', 'charge'); private charged = ''; private tale = h('div', 'tale'); private tally = h('div', 'tally');
  /** Something that goes on in every picture of a planned scene. */
  private each: ((dt: number) => void) | null = null; /** The last ball of a match, once more. */ private film: { g: Again; t: number; end: () => void } | null = null; private served = 0; /** Balls caught, and thrown again after a catch, since the game was opened. */ private gotten = 0; private sent = 0; /** Balls caught in a slide, and when the last one flew past that was too far to run to. */ private slid = 0; private wide = -9; private told = 0; private todo: { at: number; f: () => void }[] = [];
  private rally = 0; private count = blank(); /** The weakest rivals this match was played against, and how many specials you have thrown since the game was opened. */ private level: Level = 1; private used = 0; /** Matches lost to the same rival, one after the other. */ private lost = 0; /** How the last point was won. */ private why: Why = 'hit'; private missed = -9; private sets: [number, number] = [0, 0];

  constructor(k: Kit) {
    this.k = k; this.sound = new MatchSound(k.mixer); this.title = new Title(k.world, k.cast); this.winters = new Winters(k.world, k.cast); const { ui, title, controls } = this.all();
    ui.hud.append(this.tally, this.tale, this.mark, this.name, this.hint, this.panel, this.charge); ui.sound = (n) => k.mixer.play(n, { v: 0.55, spread: 0.01 });
    title.onHit = (p, x) => { k.mixer.play(p > 0.8 ? 'bank' : p > 0.1 ? 'burst_s' : 'land', { v: 0.5 + p * 0.9, pan: -x * 0.14, wet: 0.2, spread: 0.12 }); k.camera.knock(0.1 + p * 0.55); };
    title.onStep = (x, z, v) => this.sound.step(x, z, v); this.winters.onHit = title.onHit;
    addEventListener('keydown', (e) => { if (e.repeat || e.defaultPrevented || ui.open) return; if (e.code === 'Escape') this.pause(); else if (e.code.endsWith('Enter') && this.past()) e.preventDefault(); }); // Or the same press would choose the first thing on the next page.
    document.addEventListener('visibilitychange', () => { if (document.hidden) { this.pause(); k.mixer.sleep(); } else k.mixer.wake(); });
    addEventListener('mousemove', (e) => { if (this.where === 'title') title.watch((e.clientX / innerWidth) * 2 - 1, 1 - (e.clientY / innerHeight) * 2); });
    const click = () => { if (this.film && this.film.t > 0.5) this.film.g.done = true; else if (this.where === 'intro' && this.t > 0.3) this.go(); else if (this.where === 'winters' && this.t > 0.3) this.meet(); };
    // Escape gives the pointer back, and the browser keeps that key for itself: during the replay it means "skip".
    controls.onLost = () => (this.film ? click() : this.pause()); addEventListener('pointerdown', click); addEventListener('keydown', (e) => { if (((this.where === 'winters' && !e.code.endsWith('Enter')) || (this.film && ['Space', 'Enter', 'Escape'].includes(e.code))) && !e.repeat && !ui.open) click(); });
    if (k.world.stadium) k.world.stadium.board.onPlate = () => { if (this.where === 'match') k.mixer.play('plate', { x: 0, z: -13, v: 1.2, wet: 0.35, delay: 0.14 }); };
    this.apply();
  }
  private all() { return { ui: this.ui, title: this.title, controls: this.k.controls }; }

  /** Snow blows over the picture, and behind it the place or the people change. */
  private blow = { v: 0, f: null as (() => void) | null, T: 0.15 };
  private swap(f: () => void, T = 0.15) { this.blow.f = f; this.blow.T = T; }
  /** What was about to change changes now. */
  private settle() { const { blow } = this, f = blow.f; if (f) { blow.f = null; blow.v = 1; f(); } }

  /** Later, in seconds of this screen. */
  private then(s: number, f: () => void) { this.todo.push({ at: this.t + s, f }); }
  private enter(w: App['where']) { this.where = w; this.t = 0; this.todo.length = 0; this.each = null; this.tell(''); this.tally.classList.toggle('in', w === 'rally'); if (w !== 'lesson') { this.lesson = null; this.panel.classList.remove('in'); this.k.world.guide.spot(null); } }

  apply() {
    const s = this.save.set, { mixer, controls, stage, camera } = this.k; mixer.vol.fx = s.sound; mixer.vol.music = s.music; controls.sense = s.sense; camera.shaky = s.shake; this.slow = s.pace; if (this.lesson) this.lesson.slow = s.pace; else if (this.play) { this.play.pace = s.pace; if (this.where === 'match' || this.where === 'cup') { const st = this.style(this.stop); (this.play.players[1].brain as Rival).style = st; this.play.match.powers[1] = st.powers ?? []; this.level = this.where === 'cup' ? s.level : (Math.min(this.level, s.level) as Level); } }
    if (s.quality === 'auto') stage.watch = true; else { stage.watch = false; stage.set(s.quality); }
    store(this.save);
  }

  // ---- title

  toTitle(quick = false) {
    const { camera, world } = this.k, set = () => { this.enter('title'); this.leave(); world.go('lake'); this.title.start(quick); world.mood('day'); this.hud(false); camera.show([0.35, 1.5, 3.0, -0.2, 1.36, 10, 35], [-0.25, 1.42, 3.5, -0.25, 1.24, 10, 35], 7); };
    if (this.play) this.swap(set, 0.2); else set();
    const learned = this.save.learned.includes(taught('first')), began = Object.keys(this.save.won).length > 0;
    this.ui.show('title', [this.ui.menu([began ? { text: 'Go on', go: () => this.toCup(), first: true } : { text: 'Play', go: () => this.first(), first: true }, ...(learned && !began ? [{ text: 'Cup', go: () => this.toCup() }] : []), ...(learned ? [{ text: 'Rally with Oda', go: () => this.together() }] : []), ...(began ? [{ text: 'Lesson', go: () => this.first() }] : []), { text: 'Settings', go: () => this.settings(() => this.toTitle(true)) }], 'row')]);
  }

  /** Puts the match away. */
  private leave() { this.cut(); this.play?.dispose(); this.play = null; this.title.stop(); this.winters.stop(); }

  // ---- the cup

  private open(i: number) { return i === 0 || !!this.save.won[TOUR[i - 1].who]; }

  toCup(at?: Stop) {
    const next = TOUR.find((s) => !this.save.won[s.who]) ?? TOUR[TOUR.length - 1], pick = at ?? next; this.settle(); this.enter('cup'); this.sets = [0, 0]; this.hud(false); this.k.controls.live = false; this.k.controls.free(); // Here the mouse is needed to choose.
    const about = h('div', 'about'); let fresh = true;
    const show = (s: Stop) => {
      if (this.stop !== s) this.lost = 0;
      if (this.stop !== s || !this.play || fresh) { fresh = false; this.stop = s; this.swap(() => { this.prepare(s); this.face(); }); }
      const w = this.save.won[s.who]; about.style.setProperty('--them', DYES[s.who]); about.replaceChildren(h('p', '', h('b', '', s.is)), h('p', '', `${s.tip} ${s.beat}`), h('p', 'soft', w ? `You won ${w.score[0]} : ${w.score[1]} on ${LEVELS[w.level]}. Longest rally: ${w.rally}.` : s.sets > 1 ? 'The final. Best of three.' : `First to ${s.target}.`));
    };
    const home = !!this.save.won.oda && this.save.hers === null, list = this.ui.menu([...(home ? [{ text: 'Go home', first: true, go: () => this.home() }] : []), ...TOUR.map((s, i) => { const w = this.save.won[s.who]; return { text: s.name, note: this.open(i) ? h('span', 'days', ...LEVELS.map((t, k) => { const d = h('i', w && k <= w.level ? 'on' : ''); d.title = w && k <= w.level ? `Beaten on ${t}` : `Not beaten on ${t}`; return d; })) : ' ', off: !this.open(i), first: s === pick && !home, cls: 'who', go: () => { show(s); this.begin(); }, on: () => show(s) }; })]);
    // How strong everybody is today.
    const days = h('div', 'pick levels', ...LEVELS.map((text, k) => this.ui.button({ text, go: () => { this.save.set.level = k as Level; this.apply(); mark(); } }))), mark = () => [...days.children].forEach((b, k) => b.classList.toggle('on', k === this.save.set.level)); mark();
    // What you carry: all of it. The one you choose comes first.
    const own = this.own(), said = h('p'), tell = (p: Power) => said.replaceChildren(h('b', '', `${NAMES[p]}.`), ` ${ABOUT[p]}`), first = () => own[this.first_(own)];
    const balls = own.map((p, k) => { const b = this.ui.button({ text: '', on: () => tell(p), go: () => { this.save.power = p; store(this.save); if (this.play) this.play.match.chosen[0] = k; this.k.controls.picked = k; lit(); } }), im = h('img'); im.src = PICTURES[p] ??= specialPicture(p); im.alt = NAMES[p]; b.replaceChildren(im, ...(own.length > 1 ? [h('kbd', '', `${k + 1}`)] : [])); b.addEventListener('mouseleave', () => tell(first())); b.addEventListener('blur', () => tell(first())); return b; }), lit = () => balls.forEach((b, k) => b.classList.toggle('on', own[k] === first())); lit(); tell(first());
    this.ui.show('cup sheet', [h('div', 'in-sheet', h('h2', '', 'Midwinter Cup'), days, list, about, h('div', 'bag', ...balls, said, h('p', 'soft', HOW, own.length > 1 ? ' Number keys or the wheel choose which one.' : '')))], () => this.toTitle(true));
    show(pick);
  }

  /** The rival, face to face. */
  private face() { this.k.camera.show([-1.05, 1.42, -2.75, -0.95, 1.02, -6, 36], [-0.95, 1.36, -2.95, -0.95, 1.02, -6, 36], 5); this.play!.players[1].figure.play?.('stand', true); }

  /** The special snowballs you carry: Oda's, and those you have won. */
  private own(): Power[] { return ['avalanche', ...TOUR.filter((s) => s.gives && this.save.won[s.who]).map((s) => s.gives!)]; }
  /** Which of them comes first: the one you chose, or else the newest. */
  private first_(own: Power[]) { const k = own.indexOf(this.save.power!); return k < 0 ? own.length - 1 : k; }

  private style(s: Stop): Style { return atLevel(STYLES[s.who], this.save.set.level); }

  private prepare(s: Stop, yard = false, keep = false) {
    const { world, cast, camera, controls } = this.k; this.leave(); this.stop = s; if (!keep) { world.clear(); this.winters.reset(); } if (yard) { this.winters.row(); if (this.save.hers !== null) this.winters.hers(this.save.hers); } this.sound.alone = yard; world.yard?.away(); world.go(yard ? 'yard' : 'lake'); const you = cast.get('you', dyeOf('you')), them = cast.get(s.who, dyeOf(s.who));
    const p = (this.play = new Play(world, camera, controls, [{ figure: you, dye: dyeOf('you'), brain: null }, { figure: them, dye: dyeOf(s.who), brain: new Rival(1, this.style(s), Math.floor(Math.random() * 1e6)) }], { first: 0, target: s.target })); world.mood(yard ? 'dawn' : s.mood);
    const own = this.own(), begun = this.sets[0] + this.sets[1] > 0; p.match.powers = [own, this.style(s).powers ?? []]; p.match.chosen[0] = controls.picked = this.first_(own); controls.picks = own.length; this.level = (begun ? Math.min(this.level, this.save.set.level) : this.save.set.level) as Level;
    forget(DYES.you, DYES[s.who]); soon(s.name, NAME(s.who)); if (!yard) for (let i = 1; i <= 9; i++) for (const w of ['you', s.who] as Who[]) soon(`+${i}`, NUMBER(w));
    p.hold = true; p.pace = this.slow; p.tape = yard ? null : new Tape(); p.onEvent = (e, m) => this.event(e, m); p.onStep = (_, x, z, v) => this.sound.step(x, z, v); world.stadium?.dyes(dyeOf('you'), dyeOf(s.who)); this.rally = 0; if (!this.sets[0] && !this.sets[1]) this.count = blank(); controls.clear(); this.wide = -9; world.guide.stretch = false;
  }

  // ---- the lesson

  /** How it all began, until somebody has won a match; then the lesson with Oda, behind the house. */
  first() {
    this.ui.close(); if (Object.keys(this.save.won).length) return this.swap(() => { this.prepare(ODA, true); this.lessonOne(); }, 0.25);
    this.swap(() => { const { world, camera, controls } = this.k; this.enter('winters'); this.leave(); soon('Oda', NAME('oda')); world.go('yard'); this.winters.start(); world.mood('dawn'); this.hud(true); this.say(SKIP('Skip the lesson')); void controls.lock(); camera.run(() => this.winters.shot()); }, 0.25);
  }

  /** A line of the story, or none. */
  private tell(text: string, dye = '') { if (text === this.tale.dataset.said) return; this.tale.dataset.said = text; this.tale.classList.toggle('in', !!text); if (text) { this.tale.textContent = text; this.tale.style.color = dye; } }

  /** The one who threw all those snowballs. */
  private meet() {
    if (this.where !== 'winters') return; this.enter('intro'); this.tell('');
    this.swap(() => {
      this.prepare(ODA, true, true); const { camera } = this.k; this.hud(true); this.play!.players[1].figure.play?.('wave');
      camera.show([-1.7, 1.1, -2.7, -0.95, 1.2, -7, 38], [-0.7, 1.45, -2.4, -0.95, 1.2, -7, 40], 3.6); this.name.replaceChildren(dyed('Oda', NAME('oda')), h('p', '', 'Your grandmother. Nobody has ever put her into her own bank.')); this.name.classList.add('in');
      this.then(3.6, () => this.go());
    }, 0.2);
  }

  private lessonOne() { this.say(null); this.teach(FIRST, () => { this.know('first'); this.toCup(); }); }

  private know(what: string) { const id = taught(what); if (!this.save.learned.includes(id)) this.save.learned.push(id); store(this.save); }

  private teach(c: Course, after: () => void) {
    this.enter('lesson'); this.ui.close(); const { camera, controls } = this.k, p = this.play!, coach = new Coach(1, Math.floor(Math.random() * 1e6)); this.hud(true); void controls.lock();
    p.players[1].brain = coach; p.match.target = 1e9; p.match.chosen[0] = controls.picks = 0; if (c === FIRST) { p.match.powers = [[], []]; p.match.sure[1] = this.save.hers === null; } const l = (this.lesson = new Lesson(p, coach, c)); p.onEvent = (e, m) => { this.sound.event(e, m); l.event(e, m); };
    l.show = (b) => this.exercise(c, b); l.note = (text, good) => { this.noted.textContent = text; this.noted.className = `note ${good ? 'good' : ''}`; void this.noted.offsetWidth; this.noted.classList.add('in'); if (good) this.k.mixer.play('plate', { v: 0.5, spread: 0.02 }); };
    l.over = () => { const end = () => { this.lesson = null; this.panel.classList.remove('in'); controls.live = false; controls.clear(); after(); }; this.panel.replaceChildren(h('p', 'text', c.end)); p.players[1].figure.play?.('win_a'); this.then(2.4, end); this.skip = end; };
    this.skip = () => { l.over = () => {}; after(); };
    l.slow = this.slow; camera.glide(1.6); camera.mode = 'play'; camera.jump(p.match.a[0]); controls.clear();
    this.then(1.3, () => { controls.live = true; p.hold = false; l.start(); });
  }
  private skip: () => void = () => {};
  /** Enter: on to what comes after the lesson, from the first picture of the story to its last word. */
  private past(): boolean {
    if (this.where === 'winters' || (this.where === 'intro' && this.k.world.here === 'yard')) { this.settle(); this.say(null); this.k.controls.clear(); this.know('first'); this.toCup(); return true; }
    if (this.where !== 'lesson') return false; const f = this.skip; this.skip = () => {}; this.k.controls.live = false; this.k.controls.clear(); f(); return true;
  }

  /** What to do, with pictures of what your hands do. */
  private exercise(c: Course, b: Board) {
    const k = b.task, balls = h('div', 'dots'); this.hint.classList.toggle('big', b.now); this.say(b.now ? [pic('press'), 'Now!'] : null);
    if (k.kinds) for (const [i, q] of k.kinds.entries()) balls.append(h('span', b.ticks[i] ? 'kind on' : 'kind', h('i', b.ticks[i] ? 'dot on' : 'dot'), pic(q.pic), q.name)); else if (b.of > 1) for (let i = 0; i < b.of; i++) balls.append(h('i', i < b.done ? 'dot on' : 'dot'));
    if (k.kinds) balls.classList.add('list');
    this.panel.replaceChildren(h('p', 'soft', c.title), ...(k.kinds ? [] : [h('div', 'pics', ...k.pics.map(pic))]), h('p', 'text', k.text), ...(k.more ? [h('p', 'soft', k.more)] : []), balls, this.noted, h('p', 'soft skip', ...SKIP(c === FIRST ? 'Skip the lesson' : 'Skip the warm-up'))); this.panel.classList.add('in');
    if (b.done === 0 && !b.now) this.noted.classList.remove('in');
  }

  // ---- one match

  /** What there is to learn comes first. */
  begin() {
    this.settle(); const s = this.stop, c = WARM[s.who]; this.sets = [0, 0]; this.count = blank(); this.ui.close();
    if (c && !this.save.learned.includes(taught(s.who))) this.teach(c, () => { this.know(s.who); this.swap(() => { this.prepare(s); this.intro(true); }); }); else this.intro(true);
  }

  /** The same rival again, for a new match or for the next set. */
  private again(from0 = false) { const s = this.stop; this.ui.close(); if (from0) this.sets = [0, 0]; this.swap(() => { this.prepare(s); this.intro(); }); }

  private intro(first = false) {
    this.enter('intro'); this.ui.close(); const { camera, controls, mixer } = this.k, s = this.stop, way = first && !this.save.won[s.who] ? ARRIVE[s.who] : undefined; void controls.lock(); this.hud(true); mixer.play('horn', { v: 0.75, wet: 0.45 });
    const meet = (glide: number) => {
      camera.show([0.9, 1.05, -3.5, -0.55, 1.1, -6, 34], [-2.1, 1.75, -2.6, -0.8, 0.95, -6, 42], 3.2, glide);
      this.name.replaceChildren(dyed(s.name, NAME(s.who)), h('p', '', s.beat)); this.name.classList.add('in'); this.then(3.1, () => this.go());
    };
    if (way) { camera.show(way[0], way[1], way[2]); this.then(way[2], () => meet(0.8)); } else meet(0.45);
  }

  private go() {
    if (this.where !== 'intro') return; this.name.classList.remove('in'); if (this.k.world.here === 'yard') return this.lessonOne(); this.enter('match'); this.name.classList.remove('in'); const { camera, controls } = this.k; camera.glide(1.15); camera.mode = 'play'; camera.jump(this.play!.match.a[0]);
    controls.clear(); this.then(0.8, () => { controls.live = true; this.play!.hold = false; });
  }

  private serveHint = [pic('hold'), 'Your ball. Hold to pack snow, aim with the mouse, let go.']; private catchHint = [pic('hold'), 'Into the circle, and hold.']; private threwHint = [pic('let'), 'Let go to throw along the blue lane.']; private slideHint = [pic('shift'), 'Too far to run? Slide there, with the button down.'];
  private hud(on: boolean) { this.ui.hud.style.display = on ? '' : 'none'; if (!on) { this.hint.classList.remove('in'); this.under.classList.remove('in'); this.shout.classList.remove('in'); this.name.classList.remove('in'); } }
  private say(kids: (Node | string)[] | null) { if (kids && kids[0] !== this.hint.firstChild) this.hint.replaceChildren(...kids); if (kids) this.hint.classList.toggle('aside', this.where === 'winters'); this.hint.classList.toggle('in', !!kids); }

  private event(e: MatchEvent, m: Match) {
    this.sound.event(e, m); const { play } = this;
    // Any ball that can end the match may be shown again, on the snow as it was before.
    if ((e.t === 'pack' || e.t === 'catch' || e.t === 'merge') && play!.tape) { const v = e.t === 'pack' ? m.pack : m.balls.reduce((q, b) => Math.max(q, b.value), 0); if (Math.max(...m.score) + v + 1 >= m.target) this.k.world.keep(`${play!.tape.n % 2}`); }
    if (e.t === 'throw' && e.side === 0) { this.served++; if (this.rally > 0) this.sent++; } if (e.t === 'catch' && e.side === 0) { this.gotten++; if (e.slid) this.slid++; }
    if (e.t === 'point' && e.side === 1 && e.why === 'past' && Math.abs(e.x - m.a[0].x) > 1.7 && this.slid < 2 && this.told < 3) { this.wide = m.t; this.told++; }
    if (e.t === 'miss' && e.side === 0) this.missed = m.t;
    if (e.t === 'point' && e.side === 1) this.count[e.why === 'buried' || e.why === 'crumbled' ? e.why : m.t - this.missed < 0.6 ? 'early' : e.why === 'hit' ? 'late' : 'past']++;
    if (e.t === 'catch') { this.rally++; this.count.rally = Math.max(this.count.rally, this.rally); this.count.heavy = Math.max(this.count.heavy, e.value); if (e.perfect && e.side === 0) this.count.perfect++; }
    if (e.t === 'point') {
      this.why = e.why; this.rally = 0; const who = e.side === 0 ? 'you' : this.stop.who, mine = e.side === 0;
      const half = (e.why === 'past' || e.why === 'crumbled') && e.value > 1, them = m.a[1]; this.splash(`+${e.points}`, `${WHY[e.why]}${half ? `,\nhalf of ${e.value}` : ''}`, who, 1.6, them.fell?.x1 ?? (mine && e.why === 'past' ? e.x : them.x));
      const f = play!.players[mine ? 0 : 1].figure; this.then(0.55, () => { if (this.where !== 'title') f.play?.(Math.random() < 0.5 && f.has?.('win_b') ? 'win_b' : 'win_a'); });
    }
    // Whoever turns a ball special says so, in snow on the bank.
    if (e.t === 'power') { if (e.side === 0) { this.used++; this.save.power = e.power; } this.splash('', NAMES[e.power], e.side === 0 ? 'you' : this.stop.who, 1.3, m.a[1].x); }
    if (e.t === 'over') this.over(e.side === 0);
  }

  /** Numbers are splashed on the bank behind the rival, on the side where nobody is: they must not cover whoever flies into it. */
  private splash(number: string, words: string, who: Who, long: number, x: number) {
    const { shout, under } = this, [me] = this.play!.match.a, own = me.fell?.x1 ?? me.x, out = words.length > 22 ? 2.85 : 2.35; this.spots[1].set((Math.abs(x) > 0.4 ? -Math.sign(x) : who === 'you' ? -1 : 1) * out, 1.72, -COURT.half);
    // The camera turns round to show you in your own bank. There it stands beside you.
    this.spots[0].set(own + (own > 0 ? -2.05 : 2.05), 1.75, COURT.half);
    shout.style.setProperty('--long', `${long}s`); shout.replaceChildren(...(number ? [dyed(number, NUMBER(who))] : [])); shout.classList.remove('in'); void shout.offsetWidth; shout.classList.add('in');
    under.textContent = words; under.style.color = DYES[who]; under.classList.add('in'); const n = ++this.splashes; this.then(long - 0.15, () => { if (n === this.splashes) under.classList.remove('in'); }); this.then(long, () => { if (n === this.splashes) shout.classList.remove('in'); });
  }
  /** They stay where they are when the camera moves on. */
  private place(cam: THREE.Camera) {
    if (!this.shout.classList.contains('in') && !this.under.classList.contains('in')) return; const v = V.copy(this.spots[cam.getWorldDirection(V).z > 0 ? 0 : 1]).project(cam); if (v.z > 1) return;
    this.mark.style.transform = `translate(${(Math.max(-0.76, Math.min(0.76, v.x)) + 1) * 50}vw, ${(1 - Math.max(-0.6, Math.min(0.72, v.y))) * 50}vh)`;
  }

  /** The special that comes next: how full its charge is, when it works and what to press. Always in the same place, near where you look. */
  private fill() {
    const p = this.play, m = p?.match, own = m?.powers[0] ?? [], on = !!m && own.length > 0 && m.phase !== 'over' && (this.where === 'match' || this.where === 'lesson') && this.ui.hud.style.display !== 'none', a = m?.a[0], held = m?.held(0), waits = m?.balls.find((b) => b.by === 0 && b.wait > 0);
    const at = Math.min(m?.chosen[0] ?? 0, own.length - 1), n = a?.charge ?? 0, now = !on ? '' : waits ? 'again' : held?.power ? 'mitts' : a!.armed ? 'armed' : n >= POWER.need ? (held ? 'use' : 'ready') : 'fill', which = waits ? waits.power ?? 'echo' : held?.power ?? own[at], new_ = this.used < 3, key = on ? `${now} ${which} ${n} ${at} ${own.length} ${new_}` : '';
    if (key === this.charged) return; const was = this.charged; this.charged = key; this.charge.classList.toggle('in', on); if (!on) return;
    const im = h('img'), again = which === 'time' || which === 'echo'; im.src = PICTURES[which] ??= specialPicture(which); im.alt = '';
    // The first few times it says what to do; later the pictures are enough.
    const words = { fill: this.used ? [] : [h('span', '', 'Every catch fills a dot, a perfect one two.')], ready: [pic('right'), h('span', '', new_ ? 'Right button: your next throw.' : '')], use: [pic('right'), h('span', '', new_ ? 'Right button: this throw.' : '')], armed: [h('span', '', 'Your next ball turns into it.')], mitts: [h('span', '', again ? 'Throw it, then aim again.' : 'Throw it.')], again: [pic('move'), h('span', '', 'Aim again!')] }[now as 'fill'];
    this.charge.className = `charge in ${now}`; this.charge.replaceChildren(h('div', 'ball', im, h('div', 'three', ...[0, 1, 2].map((i) => h('i', i < n ? 'dot on' : 'dot')))), h('div', 'words', h('b', '', NAMES[which]), h('div', 'do', ...words), own.length > 1 ? h('div', 'which', ...own.map((q, i) => { const e = h('span', i === at ? 'on' : ''), k = h('img'); k.src = PICTURES[q] ??= specialPicture(q); k.alt = NAMES[q]; e.append(k, h('kbd', '', `${i + 1}`)); return e; })) : null));
    if (was && /^(ready|use)/.test(now) && /^fill/.test(was)) { void this.charge.offsetWidth; this.charge.classList.add('pop'); }
  }

  /** A word for whoever has not done it yet. */
  private nudge(m: Match) {
    if (this.t < 1.2) return null; if (m.t - this.wide > 0.3 && m.t - this.wide < 4 && (m.phase === 'point' || m.phase === 'serve') && m.a[0].hands === 'free') return this.slideHint; if (m.phase === 'serve') return m.server === 0 && this.served < 2 ? this.serveHint : null; if (m.phase !== 'rally' || this.stop.who !== 'bruno' || this.save.won.bruno) return null;
    if (m.held(0)?.state === 'held') return this.sent < 2 && !m.a[0].swing?.sent ? this.threwHint : null; return this.gotten < 2 && m.balls.some((b) => b.state === 'fly' && b.by === 1) ? this.catchHint : null;
  }

  /** Does this rally decide the match? */
  private big(m: Match) { const v = m.balls.reduce((q, b) => Math.max(q, b.value), 0); return m.phase === 'rally' && v > 1 && m.score.some((s) => s + v >= m.target); }

  private over(won: boolean) {
    const { controls, camera, mixer } = this.k, p = this.play!, m = p.match, s = this.stop, last = p.tape && this.why !== 'crumbled' ? p.tape.last() : null; this.enter('after'); this.missed = -9; controls.live = false; controls.clear(); this.say(null); this.then(1.45, () => this.under.classList.remove('in')); this.sets[won ? 0 : 1]++; const mind = p.players[1].brain as Rival | null; if (mind) { this.count.saw += mind.saw; this.count.knew += mind.knew; } const done = Math.max(...this.sets) >= s.sets, gift = won && done && s.gives && !this.save.won[s.who] ? s.gives : null; if (gift) this.save.power = gift;
    if (done) this.lost = won ? 0 : this.lost + 1;
    if (!done) { /* the next set decides */ } else if (won) { const w: Won = { score: [...(s.sets > 1 ? this.sets : m.score)], rally: this.count.rally, level: this.level }; if (better(this.save.won[s.who], w)) this.save.won[s.who] = w; } else this.save.lost[s.who] = (this.save.lost[s.who] ?? 0) + 1;
    this.save.heaviest = Math.max(this.save.heaviest, this.count.heavy); store(this.save);
    const a = m.a[won ? 0 : 1], f = won ? -1 : 1, film = done && last, bow = (glide: number) => { camera.show([a.x - 1.3 * f, 1.1, a.z + 3.3 * f, a.x, 1.05, a.z, 40], [a.x + 0.9 * f, 1.5, a.z + 3.0 * f, a.x, 1.12, a.z, 38], 3, glide); p.players[won ? 0 : 1].figure.play?.('win_a'); mixer.play(won ? 'match_won' : 'match_lost', { v: 0.8, delay: 0.1 }); this.sound.heat = 1;
      this.then(0.8, () => p.players[won ? 1 : 0].figure.play?.('lose')); this.then(1.7, () => p.players[won ? 0 : 1].figure.play?.('win_b'));
      this.then(2.5, () => { controls.free(); this.hud(false); camera.show([-13, 18, -10.5, 0, 0, -8.8, 45], [-11.5, 20, -9.6, 0.6, 0, -8.8, 45], 14, 2.2); if (done) this.result(won, m, gift); else this.between(won, m); });
    };
    this.then(film ? 1.2 : 1.6, () => { this.shout.classList.remove('in'); if (film) this.under.classList.remove('in'); }); if (film) this.then(1.3, () => this.swap(() => this.once(film, won ? 0 : 1, () => bow(0)), 0.22)); else this.then(1.7, () => bow(0.7));
  }

  /** The last ball once more, slowly and from the side. */
  private once(reel: Reel, winner: 0 | 1, end: () => void) {
    const { world, camera } = this.k, p = this.play!; world.keep('end'); world.give(`${reel.n % 2}`); world.powder.clear(); this.sound.alone = true;
    const g = new Again(world, camera, p.players, reel, winner); g.play.onEvent = (e, m) => { if (e.t !== 'over') this.sound.event(e, m); }; g.play.onStep = p.onStep; this.film = { g, t: 0, end }; this.k.controls.tell = true;
    this.say([pic('press'), 'Skip']);
  }
  /** Back to the match as it ended. */
  private cut() {
    if (!this.film) return; const { world, mixer } = this.k, p = this.play!, { g } = this.film; this.film = null; this.k.controls.tell = false; g.play.dispose(); this.sound.alone = false; mixer.slow = 1; this.say(null);
    world.powder.clear(); world.give('end'); for (const q of p.players) q.figure.fresh?.(); p.enter();
  }

  /** Between two sets of the final. */
  private between(won: boolean, m: Match) {
    const [a, b] = this.sets, s = this.stop, last = a === b;
    this.ui.show('sheet', [h('div', 'in-sheet', h('div', '', h('p', 'soft', won ? 'This set is yours' : `${s.name} takes this set`), h('div', 'big', `${m.score[0]} : ${m.score[1]}`)), h('p', '', last ? 'One set each. The next one decides.' : won ? 'One more like that.' : 'You need the next two.'), this.advice(won),
      this.ui.menu([{ text: last ? 'The last set' : 'Next set', go: () => this.again(), first: true }, { text: 'Back to the cup', go: () => this.toCup(s) }]))], () => this.toCup(s));
  }

  /** What would have helped most, after a match that went wrong. */
  private advice(won: boolean) { if (won) return null; const c = this.count; if (c.saw >= 8 && c.knew > c.saw * 0.3) return h('p', 'tip', `${this.stop.name} knew where ${c.knew} of your ${c.saw} throws would go. Aim somewhere else now and then.`); const [k] = (Object.keys(HELP) as (keyof typeof HELP)[]).sort((a, b) => c[b] - c[a]); return c[k] < 2 ? null : h('p', 'tip', HELP[k](times(c[k], 'time'))); }

  private result(won: boolean, m: Match, gift: Power | null) {
    const s = this.stop, i = TOUR.findIndex((q) => q.who === s.who), next = TOUR[i + 1], c = this.count, end = s.sets > 1 ? this.sets : m.score;
    const go = won && !next ? { text: 'Go home', go: () => this.home(), first: true } : won && next ? { text: `Next: ${next.name}`, go: () => this.toCup(next), first: true } : { text: 'Once more', go: () => this.again(true), first: true };
    // After a clear win one level up, after a defeat one down, and at the bottom of them all more time to see the ball. Nobody has to take it, and nothing happens behind your back.
    const set = this.save.set, lv = set.level, clear = won && (s.sets > 1 ? !end[1] : end[1] <= 9), up = clear && lv < 4 ? ((lv + 1) as Level) : null, down = !won && lv > 0 ? ((lv - 1) as Level) : null, slower = won || lv > 0 || this.lost < 2 || set.pace <= 0.7 ? 0 : set.pace > 0.85 ? 0.85 : 0.7;
    const over = (put: () => void) => () => { put(); this.apply(); store(this.save); this.lost = 0; this.again(true); };
    this.ui.show('sheet', [h('div', 'in-sheet', h('div', '', h('p', 'soft', won ? `You beat ${s.name} on ${LEVELS[this.level]}` : `${s.name} wins this one, on ${LEVELS[this.level]}`), h('div', 'big', `${end[0]} : ${end[1]}`)),
      h('div', 'stats', h('span', '', 'Longest rally'), h('b', '', times(c.rally, 'catch', 'catches')), h('span', '', 'Heaviest ball'), h('b', '', `${c.heavy}`), h('span', '', 'Perfect catches'), h('b', '', `${c.perfect}`)), this.advice(won),
      gift ? this.special(gift, `${s.name} gives you the ${NAMES[gift]}`, 'You carry all of yours. Number keys or the wheel choose which one comes next.') : null,
      this.ui.menu([go, ...(up !== null ? [next ? { text: `${next.name}, but on ${LEVELS[up]}`, go: () => { set.level = up; this.apply(); this.toCup(next); } } : { text: `Once more, on ${LEVELS[up]}`, go: over(() => { set.level = up; }) }] : []), ...(won ? [{ text: 'Once more', go: () => this.again(true) }] : []), ...(down !== null ? [{ text: `Once more, on ${LEVELS[down]}`, go: over(() => { set.level = down; }) }] : slower ? [{ text: 'Once more, but slower', note: `${Math.round(slower * 100)} %`, go: over(() => { set.pace = slower; }) }] : []), { text: 'Back to the cup', go: () => this.toCup(s) }]))], () => this.toCup(s));
  }

  /** A special snowball with its picture and what it does. */
  private special(p: Power, title: string, more = '') { const im = h('img'); im.src = PICTURES[p] ??= specialPicture(p); im.alt = ''; return h('div', 'special', im, h('div', '', h('b', '', title), h('p', '', ABOUT[p]), more ? h('p', 'soft', more) : null)); }

  // ---- home again

  /** The morning after the final: one last ball, and this one she does not catch. */
  private home() {
    this.ui.close(); this.swap(() => {
      this.ended = false; this.save.hers = null; this.prepare(ODA, true); this.enter('home'); this.hud(true); const { camera, controls, world } = this.k, p = this.play!, m = p.match, oda = p.players[1].figure as AthleteView; void controls.lock();
      m.target = 1e9; m.pack = 9; m.powers = [[], []]; controls.picks = 0; p.players[1].brain = new Still(); let arms = 0;
      this.each = (dt) => { arms += ((m.phase === 'rally' && !m.held(0) || m.a[1].fell ? 1 : 0) - arms) * (1 - Math.exp(-dt * 11)); oda.star = m.a[1].fell?.stage === 'climb' ? 0 : arms * 0.95; };
      camera.show([4.4, 4.2, 14.2, -0.5, 1.3, -7, 40], [2.8, 3.6, 12.6, -0.3, 1.2, -7, 41], 3.8); this.tell('The next morning, behind the house.');
      this.then(3.4, () => { this.tell(''); camera.glide(1.5); camera.mode = 'play'; camera.jump(m.a[0]); });
      this.then(4.4, () => { this.tell('“One more. As big as you can make it.”', DYES.oda); oda.play('beckon'); });
      this.then(5.0, () => { controls.live = true; p.hold = false; }); this.then(7.2, () => { if (!m.balls.some((b) => b.state === 'fly') && !m.a[1].fell) { this.tell(''); this.say([pic('hold'), 'Hold to pack snow, and keep holding. Let go to throw it at her.']); } });
      p.onEvent = (e) => {
        this.sound.event(e, m);
        if (e.t === 'throw') { this.say(null); this.tell(''); }
        if (e.t !== 'point') return;
        if (e.side === 0 && e.why === 'hit') return this.fallen(p, oda);
        m.server = 0; this.tell(e.side === 0 ? '“I am over here!”' : '“Let go of it!”', DYES.oda); this.then(0.4, () => oda.play('laugh')); this.then(2.6, () => { if (m.phase === 'serve') { this.tell(''); oda.play('beckon'); } });
      };
      this.skip = () => { this.swap(() => { if (this.save.hers === null) { this.save.hers = 0; store(this.save); this.winters.hers(0); } const x = this.save.hers; p.match.drop(); p.put(0, x + 0.05, -7.3); p.put(1, x, -8.5); p.hold = true; p.onEvent = () => {}; (p.players[0].figure as AthleteView).play('stand', true); oda.play('laugh', true); this.theEnd(p, oda); }); };
    }, 0.3);
  }

  /** Her first hole in her own bank. */
  private fallen(p: Play, oda: AthleteView) {
    const { camera, controls, world } = this.k, m = p.match, x = m.a[1].x; this.save.hers = m.a[1].fell?.x1 ?? x; store(this.save); controls.live = false; controls.clear(); this.ended = true; const side = x > 0 ? -1 : 1;
    camera.show([x + 2.5 * side, 1.7, -5.4, x, 1.2, -10, 42], [x + 1.5 * side, 1.35, -5.9, x, 1.1, -10, 40], 3, 0.4);
    this.then(1.0, () => this.tell('Nobody had ever put her into her own bank.'));
    this.then(2.55, () => { p.hold = true; oda.play('laugh', true); camera.show([x + 1.4 * side, 1.3, -5.6, x + 0.2 * side, 1.15, -9, 36], [x + 0.9 * side, 1.35, -5.5, x + 0.2 * side, 1.15, -9, 34], 3, 0.8); });
    this.then(5.2, () => { this.tell(''); this.swap(() => {
      const you = p.players[0].figure as AthleteView; p.put(0, x + 0.05, -7.3); p.put(1, x, -8.5); for (const f of [you, oda]) f.fresh(); oda.play('give', true); you.play('stand', true);
      const mitts = world.yard?.mitts; if (mitts) { mitts.position.set(0, 0.943, 0.45); mitts.quaternion.identity(); oda.group.add(mitts); }
      camera.show([x + 3.5, 1.45, -7.0, x - 0.1, 1.06, -8.25, 38], [x + 2.9, 1.35, -7.3, x - 0.1, 1.08, -8.2, 36], 8);
      this.then(0.9, () => this.tell('“The old mittens are yours now.', DYES.oda)); this.then(4.0, () => this.tell('Somebody small will need a lesson next winter.”', DYES.oda)); this.then(7.8, () => this.theEnd(p, oda));
    }, 0.25); });
  }
  private ended = false;

  private theEnd(p: Play, oda: AthleteView) {
    void oda; const { camera, controls } = this.k, x = p.match.a[1].x; this.ended = true; this.tell(''); controls.free(); this.hud(false); camera.show([x + 3.6, 1.8, -5.4, x - 2.7, 1.5, -9.4, 44], [x + 4.6, 3.6, 0.4, x - 5.2, 1.7, -13, 44], 14, 2);
    const won = Object.values(this.save.won), row = (a: string, b: string) => [h('span', '', a), h('b', '', b)];
    this.ui.show('sheet end', [h('div', 'in-sheet', h('h2', '', 'The cup is yours'), h('div', 'stats', ...row('Longest rally', times(Math.max(0, ...won.map((w) => w.rally)), 'catch', 'catches')), ...row('Heaviest ball', `${this.save.heaviest}`), ...row('Holes in her bank', '1')),
      h('p', '', this.save.won.oda && this.save.won.oda.level < 4 ? `Too easy? She can do better: ${LEVELS[this.save.won.oda.level + 1]} is waiting.` : 'Near impossible, and you did it.'),
      h('p', 'soft', 'Frost Heave was made for Winter GenJam 2026. Every figure, sound and tune was made for this game.'),
      this.ui.menu([{ text: 'Rally with Oda', go: () => this.together(), first: true }, { text: 'Back to the cup', go: () => this.toCup() }, { text: 'Title', go: () => this.toTitle() }]))], () => this.toTitle());
  }

  // ---- as long as you can

  /** No points: how many catches can the two of you make? */
  together() {
    this.ui.close(); this.swap(() => {
      this.prepare(ODA, true); this.enter('rally'); this.hud(true); const { camera, controls } = this.k, p = this.play!, m = p.match, oda = new Partner(Math.floor(Math.random() * 1e6)); void controls.lock();
      m.target = 1e9; m.powers = [[], []]; controls.picks = 0; m.server = 1; m.sure[1] = this.save.hers === null; p.players[1].brain = oda; const paint = () => { this.tally.replaceChildren(h('b', '', `${oda.n}`), h('span', '', this.save.row ? `Best ${this.save.row}` : 'catches in a row')); }; paint();
      p.onEvent = (e) => {
        this.sound.event(e, m);
        if (e.t === 'catch') { oda.n++; soon(`${oda.n + 1}`, NUMBER(oda.n < this.save.row ? 'you' : 'oda')); p.pace = this.slow * (1 + Math.min(0.5, Math.max(0, oda.n - 10) * 0.0125)); paint(); this.tally.classList.remove('pop'); void this.tally.offsetWidth; this.tally.classList.add('pop'); }
        if (e.t === 'point') {
          const best = oda.n > this.save.row && oda.n > 1; if (best) { this.save.row = oda.n; store(this.save); }
          this.splash(oda.n > 1 ? `${oda.n}` : '', best ? 'Your longest\nrally so far' : `Best ${this.save.row}`, best ? 'oda' : 'you', 2, m.a[1].fell?.x1 ?? m.a[1].x);
          if (best) this.then(0.5, () => p.players[1].figure.play?.('win_a')); oda.n = 0; m.server = 1; p.pace = this.slow; this.then(1.9, paint);
        }
      };
      camera.show([-1.7, 1.2, -2.7, -0.4, 1.15, -7, 40], [-1.2, 1.7, -0.6, -0.2, 1.1, -7, 42], 1.8); p.players[1].figure.play?.('beckon'); this.then(1.5, () => { camera.glide(1.3); camera.mode = 'play'; camera.jump(m.a[0]); }); this.then(2.7, () => { controls.live = true; p.hold = false; });
    }, 0.25);
  }

  // ---- pause and settings

  pause() {
    if (!['match', 'lesson', 'home', 'rally'].includes(this.where) || this.ui.open || !this.play || this.play.paused) return; const lesson = this.lesson; const { controls, mixer } = this.k, p = this.play!; p.paused = true; controls.live = false; controls.clear(); controls.free(); mixer.under(0.55); this.hud(false);
    const on = () => { this.ui.close(); mixer.under(0); this.hud(true); p.paused = false; controls.live = true; void controls.lock(); if (lesson) { lesson.slow = this.slow; return; } p.pace = this.slow * 0.12; const t0 = this.t; const up = () => { if (this.play !== p) return; const u = Math.min(1, (this.t - t0) / 0.9); p.pace = this.slow * (0.12 + 0.88 * u * u); if (u < 1) this.then(0.02, up); }; up(); };
    const key = (k: string, what: string) => [h('b', '', k), h('span', '', what)];
    this.ui.show('veil', [h('div', 'mid', h('h2', '', 'Pause'), h('div', 'two', this.ui.menu([{ text: 'Play on', go: on, first: true }, { text: 'Settings', go: () => this.settings(() => { this.ui.close(); this.pause2(on); }) }, ...(this.where === 'home' ? [{ text: 'Skip', go: () => { mixer.under(0); p.paused = false; this.ui.close(); this.skip(); } }, { text: 'Leave', go: () => { mixer.under(0); this.toTitle(true); } }] : this.where === 'rally' ? [{ text: 'Leave', go: () => { mixer.under(0); this.toTitle(true); } }] : lesson ? [{ text: 'Skip the lesson', go: () => { mixer.under(0); p.paused = false; this.ui.close(); this.skip(); } }, { text: 'Leave', go: () => { mixer.under(0); this.toTitle(true); } }] : [{ text: 'Start this match again', go: () => { mixer.under(0); this.again(true); } }, { text: 'Leave the match', go: () => { mixer.under(0); this.toCup(this.stop); } }])]), h('div', 'keys', ...key('W A S D', 'run'), ...key('Mouse', 'aim, left and right'), ...key('Left button', 'hold to catch, let go to throw'), ...key('Q E', 'lean: your throw bends'), ...key('Shift', 'slide: a long reach, a low throw'), ...key('Space', 'jump: a high throw, or a slam'), ...(p.match.powers[0].length ? key('Right button', 'special snowball, any time its three dots are full') : []), ...(p.match.powers[0].length > 1 ? key('1 2 3 4', 'or the wheel: which special comes next') : []), ...key('Esc', 'pause'))))], on);
  }
  private pause2(on: () => void) { void on; this.ui.close(); const p = this.play!; p.paused = false; this.pause(); }

  settings(back: () => void) {
    const s = this.save.set, ui = this.ui;
    const slide = (name: string, get: number, lo: number, hi: number, put: (v: number) => void, say: (v: number) => string) => { const i = h('input'), out = h('span', 'soft', say(get)); i.type = 'range'; i.min = `${lo}`; i.max = `${hi}`; i.step = '0.05'; i.value = `${get}`; i.setAttribute('aria-label', name); const at = () => i.style.setProperty('--at', `${((+i.value - lo) / (hi - lo)) * 100}%`); at(); i.addEventListener('input', () => { put(+i.value); out.textContent = say(+i.value); at(); this.apply(); }); i.addEventListener('change', () => ui.sound('ui_move')); return [h('span', '', name), i, out]; };
    const pick = <T extends string | number>(name: string, all: [T, string][], get: () => T, put: (v: T) => void) => { const box = h('div', 'pick'), paint = () => [...box.children].forEach((b, i) => b.classList.toggle('on', all[i][0] === get())); for (const [v, text] of all) box.append(ui.button({ text, go: () => { put(v); this.apply(); paint(); } })); paint(); return [h('span', '', name), box]; };
    const pc = (v: number) => `${Math.round(v * 100)} %`;
    ui.show('veil', [h('div', 'mid', h('h2', '', 'Settings'), h('div', 'set',
      ...slide('Sound', s.sound, 0, 1, (v) => (s.sound = v), pc), ...slide('Music', s.music, 0, 1, (v) => (s.music = v), pc), ...slide('Mouse speed', s.sense, 0.3, 2.5, (v) => (s.sense = v), pc), ...slide('Shaking picture', s.shake, 0, 1, (v) => (s.shake = v), pc),
      ...pick<QualityName | 'auto'>('Picture', [['auto', 'By itself'], ['high', 'High'], ['medium', 'Medium'], ['low', 'Low']], () => s.quality, (v) => (s.quality = v)),
      ...pick('Rivals', LEVELS.map((t, k) => [k, t] as [number, string]), () => s.level, (v) => (s.level = v as Level)),
      // Whoever has won the cup may want more.
      ...pick('Speed of the game', [...(this.save.won.oda ? [[1.15, '115 %'] as [number, string]] : []), [1, 'Full'], [0.85, '85 %'], [0.7, '70 %']], () => s.pace, (v) => (s.pace = v))),
      ui.menu([{ text: 'Done', go: back, first: true }]))], back);
  }

  /** Shows everything once behind the loading picture, so that nothing has to be prepared in the middle of a rally. */
  async warm() {
    const { world, stage, camera } = this.k, next = () => new Promise((f) => requestAnimationFrame(f)); this.prepare(TOUR[0]); const p = this.play!, m = p.match, B = (by: 0 | 1, state: 'fly' | 'held', kind: Ball['kind']) => { const b = newBall(by, 4); b.state = state; b.kind = kind; b.bands = [0, 1, 0, 1]; b.x = by ? 1 : -1; b.y = 1; b.z = by ? -2 : 2; b.vz = by ? 9 : -9; return b; };
    const special = POWERS.map((power, i) => Object.assign(B(i % 2 ? 1 : 0, 'fly', 'drive'), { power, x: i - 1.5, echo: power === 'echo' }));
    m.balls.push(B(0, 'fly', 'curve'), B(1, 'fly', 'drive'), ...special); m.phase = 'rally'; world.marks.splash(0, 0, 1, 1, 1, dyeOf('bruno')); world.marks.boot(1, 1, 0); world.marks.groove(0, 0, 1, 1, 0.2, 0.05); world.later(() => { world.banks[0].dent(world.r, 0, 1, 0.3); world.banks[1].shape(world.r, p.players[1].figure.group); world.banks[0].write(world.r, 'I', 0, 1, 0.5, 0.1); });
    world.guide.all = true; const all = TOUR.slice(1).map((s, i) => { const v = this.k.cast.get(s.who, dyeOf(s.who)); v.update(newAthlete(1), { x: i - 1.5, y: 0, z: -3, angle: 0 }, null, 0, 1 / 60); world.scene.add(v.group); return v; }); world.mood('day');
    // Everything that has to be compiled is asked for at once and before the first picture; the graphics card then works on all of it side by side.
    m.step(noInput(0), noInput(1)); p.advance(9, performance.now()); p.draw(1 / 60); world.stadium?.update(0, 0.5, 0); stage.prepare(); await stage.ready();
    for (let i = 0; i < 4; i++) { world.powder.lump(0, 1, 0, 0, 1, 0, 8, 1, 0.1, dyeOf('bruno')); world.powder.puff(0, 1, 0, 0, 1, 0, 1, 1); camera.show(i % 2 ? [-9, 7, 14, 0, 0, -6, 60] : [0, 4, -13, 0, 1, 8, 60]); p.match.step(noInput(0), noInput(1)); p.advance(9, performance.now()); p.draw(1 / 60); world.stadium?.update(1 / 60, 0.5, 0); stage.render(0); await next(); }
    for (const n of ['0', '1', 'end']) world.keep(n); world.give('end'); world.update(0, stage.cam.position); await next();
    world.mood('night'); stage.render(0); await next(); world.go('yard'); world.mood('dawn'); for (let i = 0; i < 2; i++) { stage.render(0); await next(); } world.go('lake'); world.mood('day');
    for (const v of all) world.scene.remove(v.group); world.guide.all = false;
    // Sheets, captions and the panel of the lesson as well: a browser takes its time over the first of each kind, and once more when it has come to rest.
    const cover = document.querySelector<HTMLElement>('#load'); if (cover) cover.style.opacity = '0.99'; this.hud(true); this.tell('Winter'); this.panel.replaceChildren(h('p', 'soft', 'Ball'), h('div', 'pics', pic('run'), pic('press')), h('p', 'text', 'Ball'), h('div', 'dots', h('i', 'dot'), h('i', 'dot on'))); this.panel.classList.add('in'); this.ui.show('cup sheet', [h('div', 'in-sheet', h('h2', '', 'Ball'), h('p', '', 'Ball'))]);
    await new Promise((f) => setTimeout(f, 480)); await next(); await next(); this.ui.close(); this.panel.classList.remove('in'); this.tell(''); this.hud(false); if (cover) cover.style.opacity = '';
    this.leave(); world.clear();
  }

  /** Music follows what happens: another layer the longer the ball lives, and silence for the ball that can decide it. */
  private tune() {
    const x = this.k.mixer, w = this.where, m = this.play?.match; if (w === 'title' || !m) return x.score({ music_title: w === 'winters' ? 0.7 : 1 }); if (w === 'home') return x.score(this.ended ? { music_end: 1 } : { music_title: 0.35 }); if (w === 'rally') { const v = this.tally.firstChild ? +(this.tally.firstChild.textContent ?? 0) : 0; return x.score({ music_match_1: 0.7, music_match_2: Math.min(1, v / 8), music_match_3: Math.max(0, Math.min(1, (v - 8) / 8)) }); } if (w === 'cup' || w === 'lesson') return x.score({ music_title: w === 'cup' ? 0.75 : 0.4 });
    if (w === 'after' && this.t > 1.2) return x.score({ music_title: this.t > 4 && !this.film ? 0.6 : 0 });
    const n = this.stop.sets > 1 ? 'music_final' : 'music_match', v = m.phase === 'rally' ? m.balls.reduce((q, b) => Math.max(q, b.value), 0) : 0, up = (a: number, b: number) => Math.max(0, Math.min(1, (v - a) / (b - a)));
    x.score({ [`${n}_1`]: this.hush ? 0 : 0.8, [`${n}_2`]: this.hush ? 0 : up(2, 4), [`${n}_3`]: this.hush ? 0 : up(4, 6) });
  }

  // ---- every picture

  frame(now: number) {
    const { stage, world, camera, mixer } = this.k, dt = Math.min(0.1, Math.max(0, (now - (this.last || now)) / 1000)); this.last = now; const p = this.play;
    if (!p?.paused) { this.t += dt; for (let i = 0; i < this.todo.length; i++) if (this.todo[i].at <= this.t) { const [q] = this.todo.splice(i--, 1); q.f(); } }
    if (this.where === 'title') { this.title.frame(dt); camera.update({ x: 0, y: 0, z: 0 }, 1, dt, null); world.update(dt, stage.cam.position); mixer.loop('wind_loop', 0.3); }
    else if (this.where === 'winters' && !this.play) { const q = this.winters; q.frame(dt); this.tell(['', 'Every winter since you could walk,', 'she has thrown you into this bank.'][q.words]); camera.update({ x: 0, y: 0, z: 0 }, 1, dt, null); world.update(dt, stage.cam.position); mixer.loop('wind_loop', 0.3); if (q.done) this.meet(); }
    else if (this.film) {
      const q = this.film, { g } = q; q.t += dt; this.hush = 1; g.frame(dt, now); mixer.slow = 0.45 + 0.5 * g.play.pace; this.sound.frame(g.play.match, dt, { x: stage.cam.position.x, z: stage.cam.position.z }, true, g.play.pace);
      if (g.done && !this.blow.f) this.swap(() => { this.cut(); q.end(); }, 0.22);
    } else if (this.play) { this.lesson?.frame(dt); this.each?.(this.play.paused ? 0 : dt); this.play.frame(now); this.fill(); const m = this.play.match, big = this.where === 'match' && this.big(m); if (this.where === 'match') this.say(this.nudge(m)); if (big && !this.hush) this.sound.hush(); this.hush = big ? 1 : 0; this.sound.frame(m, dt, { x: stage.cam.position.x, z: stage.cam.position.z }, big, this.play.pace); const s = world.stadium; if (s) s.board.show(m.score[0], m.score[1], m.balls.reduce((q, b) => Math.max(q, b.value), 0)); }
    this.tune(); brush(0.7); this.place(stage.cam);
    const { blow } = this; if (blow.f) { blow.v += dt / blow.T; if (blow.v >= 1) this.settle(); } else blow.v = Math.max(0, blow.v - dt / (blow.T * 1.8)); stage.u.uFade.value = blow.f ? blow.v : blow.v > 0 ? 2 - blow.v : 0;
    world.stadium?.update(dt, this.where === 'title' ? 0.05 : this.sound.heat, this.hush); mixer.frame(dt); stage.render(now / 1000, dt);
  }
}
