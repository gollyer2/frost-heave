// Every number of the sport in one place. Metres, seconds.

export const DT = 1 / 120;

export const COURT = {
  half: 10, // from the line to the bank
  wide: 4.75, // from the middle to the ice
  line: 0.5, // nobody gets closer to the line than this
};

export const RUN = {
  front: 7, side: 6.5, back: 5.5,
  gain: 7 / 0.12, // m/s per second: full speed in 0.12 s
  holding: 0.6, // part of the speed left while the ball swings
  locked: 0.55, // and after clapping on nothing
};

export const SLIDE = { time: 0.45, way: 4, wait: 0.7, up: 0.1, holding: 0.8 };

export const JUMP = { time: 0.8, height: 1.25, steer: 0.3 };

export const CATCH = {
  early: 0.13, // the mitts stay open this long after a press
  late: 0.07, // and a press this long after the ball arrives still counts
  slip: 0.12, // the same while sliding: the ball may already be behind you
  perfect: 0.035,
  reach: 1.15, // from the body to the skin of the ball, so a big ball is easier to get hold of
  slideReach: 1.65, // stretched out in a slide
  behind: 1.15, // an arm's length behind the back
  locked: 0.42,
  low: 0.2, // standing, the ball must have this much air under it
  high: 2.1,
  slideHigh: 1.2,
};

export const BODY = {
  r: 0.26, tall: 1.75, low: 0.75,
  arms: 0.8, // as wide as this for a ball you reached for and missed
};

export const PUSH = { per: 0.25, base: 0.1, more: 0.03, bury: 0.12 };

export const SWING = {
  turns: 3,
  clean: 0.06, // letting go this close to the front makes the throw clean
  slip: 0.75, // the first turn after a slip catch takes this part of the time
  aside: 5.5, // m/s: how fast a ball that needs room takes you away from the ice
};

export const THROW = {
  speed: 13.5, per: 1.045, top: 30,
  perfect: 1.1, clean: 1.12, turn: 0.1,
  curveFrom: 2.2, // running sideways faster than this bends the ball
};

export const PACK = { layer: 0.5, first: 0.25, most: 3 };

export const POINTS = { most: 9, target: 15 };

/** Special snowballs. */
export const POWER = {
  need: 3, // perfect catches for one
  echo: 0.6, // seconds until the same throw comes again
  beat: 0.7, // a Time Snowball hangs in the air this long; it ticks at the start and half way
  rush: 2, // and flies on this much faster
  banks: 3, // a Crystal Snowball breaks when it meets a bank for the third time
};

export const REST = { hit: 2.4, past: 1.6 };

/** Knocked over: flies into the bank, lies there, climbs out again. */
export const FALL = { speed: 13, least: 0.14, most: 0.68, rise: 0.5, deep: 0.3, climb: 1.1, out: 0.9 };

const part = (value: number) => (Math.min(Math.max(value, 1), POINTS.most) - 1) / (POINTS.most - 1);

export const radius = (value: number) => 0.16 + 0.39 * part(value);
export const turnTime = (value: number) => 0.5 + 0.25 * part(value);
export const speedOf = (value: number) => THROW.speed * THROW.per ** (Math.min(value, POINTS.most) - 1);
export const pushOf = (value: number) => PUSH.per * value;
export const pushTime = (value: number) => PUSH.base + PUSH.more * value;
