import { ballPicture } from '../draw/snowball.ts';
import { DYES } from '../draw/dyes.ts';

type Kid = Node | string | null | undefined | false;

/** Makes a piece of the page. */
export function h<K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', ...kids: Kid[]): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag); if (cls) e.className = cls; for (const k of kids) if (k) e.append(k); return e;
}

export interface Item { text: string; go: () => void; note?: string | Node; off?: boolean; first?: boolean; cls?: string; on?: () => void }

/** Everything that lies over the picture: menus, words, hints. Arrow keys, Enter and Escape work wherever the mouse does. */
export class Ui {
  root = document.querySelector<HTMLElement>('#ui')!;
  hud = h('div', 'hud');
  sound: (what: 'ui_move' | 'ui_ok' | 'ui_back') => void = () => {};
  private screen: HTMLElement | null = null; private back: (() => void) | null = null; private quiet = false;

  constructor() {
    this.root.append(this.hud); this.root.style.setProperty('--ball', `url(${ballPicture([DYES.you])})`);
    addEventListener('keydown', (e) => {
      if (!this.screen) return;
      const all = [...this.screen.querySelectorAll<HTMLElement>('button:not([disabled]),input,select')], i = all.indexOf(document.activeElement as HTMLElement), side = document.activeElement instanceof HTMLInputElement;
      const step = (d: number) => { e.preventDefault(); all[(i + d + all.length) % all.length]?.focus(); };
      if (e.code === 'ArrowDown' || e.code === 'KeyS' || (e.code === 'ArrowRight' && !side)) step(1); else if (e.code === 'ArrowUp' || e.code === 'KeyW' || (e.code === 'ArrowLeft' && !side)) step(i < 0 ? 0 : -1);
      else if (e.code === 'Escape' && this.back && !e.repeat) { e.preventDefault(); this.sound('ui_back'); this.back(); }
      else if ((e.code === 'Enter' || e.code === 'NumpadEnter' || e.code === 'Space') && !e.repeat && !side) { e.preventDefault(); (all[i] ?? this.main())?.click(); }
    });
    // A click beside the words does not take the choice away.
    addEventListener('mousedown', (e) => { if (this.screen && !(e.target as HTMLElement).closest?.('button,input')) e.preventDefault(); });
  }

  get open() { return !!this.screen; }
  private main() { return this.screen?.querySelector<HTMLElement>('button.first') ?? this.screen?.querySelector<HTMLElement>('button:not([disabled])') ?? null; }

  /** Shows a screen instead of the one before. back is what Escape does. */
  show(cls: string, kids: Kid[], back: (() => void) | null = null): HTMLElement {
    this.close(); const s = h('div', `screen ${cls}`, ...kids); this.root.append(s); this.screen = s; this.back = back;
    const m = this.main(); this.quiet = true; m?.focus({ preventScroll: true });
    // In a frame the page may not have the focus yet: the choice shows all the same.
    if (!document.hasFocus()) m?.dispatchEvent(new FocusEvent('focusin', { bubbles: true })); this.quiet = false;
    requestAnimationFrame(() => s.classList.add('in'));
    return s;
  }
  close() { const s = this.screen; if (!s) return; this.screen = null; this.back = null; s.classList.remove('in'); s.classList.add('out'); s.inert = true; setTimeout(() => s.remove(), 260); }

  button(o: Item): HTMLButtonElement {
    const b = h('button', `${o.first ? 'first ' : ''}${o.cls ?? ''}`, h('span', '', o.text), o.note ? h('small', '', o.note) : null); b.type = 'button'; b.disabled = !!o.off;
    b.addEventListener('mouseenter', () => { if (!b.disabled && document.activeElement !== b) b.focus({ preventScroll: true }); });
    b.addEventListener('focus', () => { if (!this.quiet) this.sound('ui_move'); o.on?.(); });
    b.addEventListener('click', () => { this.sound('ui_ok'); o.go(); });
    return b;
  }

  /** A list to choose from. A snowball rolls to whatever is chosen. */
  menu(items: Item[], cls = ''): HTMLElement {
    const ball = h('i', 'roll'), n = h('nav', cls, ball, ...items.map((i) => this.button(i))); let x = 0, y = 0, turn = 0, set = false;
    n.addEventListener('focusin', (e) => {
      const b = (e.target as HTMLElement).closest('button'); if (!b) return; for (const q of n.querySelectorAll('.here')) q.classList.remove('here'); b.classList.add('here');
      const row = n.classList.contains('row'), tx = row ? b.offsetLeft + b.offsetWidth / 2 : b.offsetLeft, ty = row ? b.offsetTop + b.offsetHeight : b.offsetTop + b.offsetHeight / 2;
      turn += ((row ? tx - x : ty - y) / (ball.offsetWidth || 20)) * 115; x = tx; y = ty; ball.style.transition = set ? '' : 'none'; set = true; ball.style.transform = `translate(${x}px,${y}px) translate(-50%,-50%) rotate(${turn}deg)`;
    });
    return n;
  }
}
