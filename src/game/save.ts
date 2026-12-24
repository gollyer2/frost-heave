import type { QualityName } from '../draw/stage.ts';
import type { Level, RivalName } from '../ai/styles.ts';
import type { Power } from '../sim/ball.ts';

export interface Settings { sound: number; music: number; sense: number; quality: QualityName | 'auto'; pace: number; shake: number; /** How strong the rivals are, 0 to 4. */ level: Level }
export interface Won { score: [number, number]; rally: number; level: Level }
export interface Save { learned: string[]; won: Partial<Record<RivalName, Won>>; lost: Partial<Record<RivalName, number>>; power: Power | null; heaviest: number; /** Most catches in a row with Oda. */ row: number; /** Where in her bank Oda's own hole is, once there is one. */ hers: number | null; set: Settings }

/** The first two held wins against rivals who were far too easy. Of those only mouse, sound and picture are taken over, and that somebody knows how to throw and catch. */
const KEY = 'frost-heave-3', BEFORE = ['frost-heave-2', 'frost-heave-1'], KNOWN = 'first-2';
const fresh = (): Save => ({ learned: [], won: {}, lost: {}, power: null, heaviest: 0, row: 0, hers: null, set: { sound: 0.8, music: 0.6, sense: 1, quality: 'auto', pace: 1, shake: 1, level: 1 } });

/** What the game remembers on this computer. Some pages forbid that: then it lasts until the page is closed. */
export function load(): Save {
  const s = fresh(), read = (key: string) => { try { return JSON.parse(localStorage.getItem(key) ?? 'null') as Partial<Save> | null; } catch { return null; } };
  const q = read(KEY); if (q) return { ...s, ...q, set: { ...s.set, ...q.set } };
  const [last, first] = BEFORE.map(read), { sound, music, sense, quality, shake } = { ...s.set, ...(last ?? first)?.set }, learned = Array.isArray(last?.learned) && last.learned.includes(KNOWN) ? [KNOWN] : [];
  return { ...s, learned, set: { ...s.set, sound, music, sense, quality, shake } };
}
export function store(s: Save) { try { localStorage.setItem(KEY, JSON.stringify(s)); } catch { /* not allowed here */ } }
/** Whether a win is worth remembering instead of the one there is: against stronger rivals first, then with fewer points against you. */
export const better = (was: Won | undefined, now: Won): boolean => !was || (was.level !== now.level ? now.level > was.level : now.score[1] < was.score[1]);
/** Starts the cup again, settings stay. */
export function again(s: Save) { Object.assign(s, { ...fresh(), set: s.set }); store(s); }
