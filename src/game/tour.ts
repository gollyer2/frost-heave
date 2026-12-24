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
  { who: 'bruno', name: 'Bruno', is: 'Fells trees all week. Swings the same way.', tip: 'He swings the ball once or twice before he throws. Enough time to get back to the middle.', beat: 'Slow on his feet. A ball with three turns is too quick for him.', mood: 'morning', target: 15, sets: 1 },
  { who: 'sanna', name: 'Sanna', is: 'Delivers the post on skates. Never stands still.', tip: 'She leans into every throw, so her ball bends out and comes back.', beat: 'High and deep is what she likes least.', mood: 'noon', target: 15, sets: 1, gives: 'time' },
  { who: 'pim', name: 'Pim', is: 'Has been sliding down this hill since he was three.', tip: 'His ball skims the snow. Stand right behind it, slide into it, or jump over it.', beat: 'He slides after anything along the barriers. Throw over him.', mood: 'day', target: 15, sets: 1, gives: 'echo' },
  { who: 'magnus', name: 'Magnus', is: 'Ferryman. Patient. Hardly ever misses.', tip: 'He throws high and deep, and his heavy balls shove you towards the snowbank.', beat: 'He remembers your throws. Never the same one twice.', mood: 'dusk', target: 15, sets: 1, gives: 'crystal' },
  { who: 'oda', name: 'Oda', is: 'Your grandmother. Champion for thirty-one winters.', tip: 'She taught you every throw, and she counts which one you like best.', beat: 'If she leaves you a gap, it is on purpose.', mood: 'night', target: 11, sets: 2 },
];
