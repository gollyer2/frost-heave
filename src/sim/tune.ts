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
  holding: 0.7, // part of the speed left while the ball swings
};

export const SLIDE = { time: 0.45, way: 4, wait: 0.7, up: 0.1, holding: 0.8 };

export const JUMP = { time: 0.8, height: 1.25, steer: 0.3 };

export const CATCH = {
  early: 0.25, // the mitts stay open as long as the button is down, and after a short press at least this long
  late: 0.12, // a press this long after the ball arrives still counts
  perfect: 0.045, // pressed this close to the moment it arrives
  reach: 1.3, // from the body to the skin of the ball, so a big ball is easier to get hold of
  stoop: 0.5, // the same for a ball along the snow: it has to come right at you
  slideReach: 1.9, // stretched out in a slide
  behind: 1.15, // an arm's length behind the back
  low: 0.2, // with less air under it than this you have to bend down
  high: 2.1,
  slideHigh: 1.2,
};

export const BODY = {
  r: 0.26, tall: 1.75, low: 0.75,
};

export const PUSH = { per: 0.13, base: 0.08, more: 0.02, bury: 0.12 };

export const SWING = {
  turns: 3,
  clean: 0.06, // letting go this close to the front makes the throw clean
  slip: 0.75, // the first turn after a slip catch takes this part of the time
  aside: 5.5, // m/s: how fast a ball that needs room takes you away from the ice
  snap: 0.05, snapMore: 0.09, // let go, and it is at the front this soon; from behind your back a little later
};

export const THROW = {
  speed: 12, per: 1.042, top: 28,
  perfect: 1.1, clean: 1.12,
  turn: 0.12, most: 2.5, // every turn round your body makes it this much faster, up to so many
  lean: 3.2, // leaning bends a ball as if you ran this fast
};

/** Where you point: a place on a line across the rival's half, this deep. A lob goes on behind it, a smash hits the snow in front of the rival. */
export const AIM = { deep: 5.5, lob: 8.2, smash: 1.7 };

export const PACK = { layer: 0.5, first: 0.25, most: 3 };

export const POINTS = { most: 9, target: 15 };

/** Special snowballs. */
export const POWER = {
  need: 3, // parts of a charge: every catch fills one, a perfect catch two
  grow: 3, from: 2, step: 2, // an Avalanche Snowball gains so many points on its way, the first after `from` metres, the others `step` metres apart
  roll: 1.08, // gets faster by this much with every one of them
  shove: 2.5, // and pushes whoever catches it this much further
  ice: 25, // ice flies at least this fast at once, however light it is and however you let go
  back: 0.6, // and comes off the bank with this part of it
  echo: 1.1, // seconds until the same throw comes a second time: enough to get from one corner to the other, if you set off at once
  beat: 0.7, // a Time Snowball hangs in the air this long; it ticks at the start and half way
  rush: 1.6, // and flies on this much faster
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
