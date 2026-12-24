import type { QualityName } from '../draw/stage.ts';
import type { RivalName } from '../ai/styles.ts';
import type { Power } from '../sim/ball.ts';

export interface Settings { sound: number; music: number; sense: number; quality: QualityName | 'auto'; pace: number; shake: number; /** 1 for rivals on a kinder day. */ easy: 0 | 1 }
export interface Won { score: [number, number]; rally: number; easy?: boolean }
export interface Save { learned: string[]; won: Partial<Record<RivalName, Won>>; lost: Partial<Record<RivalName, number>>; power: Power | null; heaviest: number; /** Most catches in a row with Oda. */ row: number; /** Where in her bank Oda's own hole is, once there is one. */ hers: number | null; set: Settings }

const KEY = 'frost-heave-1';
const fresh = (): Save => ({ learned: [], won: {}, lost: {}, power: null, heaviest: 0, row: 0, hers: null, set: { sound: 0.8, music: 0.6, sense: 1, quality: 'auto', pace: 1, shake: 1, easy: 0 } });

/** What the game remembers on this computer. Some pages forbid that: then it lasts until the page is closed. */
export function load(): Save {
  const s = fresh();
  try {
    const q = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Partial<Save>;
    // Before rivals were hard or easy, all of them were easy.
    if (q.set && q.set.easy === undefined) for (const w of Object.values(q.won ?? {})) w.easy = true;
    return { ...s, ...q, set: { ...s.set, ...q.set } };
  } catch { return s; }
}
export function store(s: Save) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* not allowed here */ } }
/** Whether a win is worth remembering instead of the one there is: against hard rivals before easy ones, then with fewer points against you. */
export const better = (was: Won | undefined, now: Won): boolean => !was || (!was.easy !== !now.easy ? !now.easy : now.score[1] < was.score[1]);
/** Starts the cup again, settings stay. */
export function again(s: Save) { Object.assign(s, { ...fresh(), set: s.set }); store(s); }
