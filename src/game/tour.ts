import type { RivalName } from '../ai/styles.ts';
import type { MoodName } from '../draw/light.ts';
import type { Power } from '../sim/ball.ts';

export interface Stop {
  who: RivalName; name: string;
  /** Who that is, what to watch for, and what they like least. */
  is: string; tip: string; beat: string;
  mood: MoodName; target: number;
  /** Matches to win. */
  sets: number;
  gives?: Power;
}

/** The cup, from the first match to the last. */
export const TOUR: Stop[] = [
  { who: 'bruno', name: 'Bruno', is: 'Fells trees all week. Swings the same way.', tip: 'Winds up, then throws hard. His Avalanche Snowball shoves you far back.', beat: 'He is slow on his feet: make him run.', mood: 'morning', target: 15, sets: 1 },
  { who: 'sanna', name: 'Sanna', is: 'Postwoman on skates. Never stands still.', tip: 'Her ball bends out and comes back. Her Time Snowball stops in the air.', beat: 'High and deep is what she likes least.', mood: 'noon', target: 15, sets: 1, gives: 'time' },
  { who: 'pim', name: 'Pim', is: 'Sliding down this hill since he was three.', tip: 'His ball skims the snow. His Echo Snowball comes twice.', beat: 'He slides after far balls. Throw right at him.', mood: 'day', target: 15, sets: 1, gives: 'echo' },
  { who: 'magnus', name: 'Magnus', is: 'Ferryman. Patient. Hardly ever misses.', tip: 'Throws high and deep. His Crystal Snowball comes back from behind.', beat: 'He remembers your throws. Never the same one twice.', mood: 'dusk', target: 15, sets: 1, gives: 'crystal' },
  { who: 'oda', name: 'Oda', is: 'Your grandmother. 31 winters unbeaten.', tip: 'Has all four special snowballs, and counts which throw you like best.', beat: 'If she leaves you a gap, it is on purpose.', mood: 'night', target: 11, sets: 2 },
];
