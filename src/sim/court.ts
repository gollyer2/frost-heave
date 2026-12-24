export type Side = 0 | 1;

/** Which way along z this side looks. Side 0 plays at z > 0. */
export const ahead = (s: Side) => (s === 0 ? -1 : 1);

/** Which way along x its right hand is. */
export const right = (s: Side) => (s === 0 ? 1 : -1);

export const other = (s: Side): Side => (s === 0 ? 1 : 0);

export const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
