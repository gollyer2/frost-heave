// Lets two computer players play many matches and prints what the sport looks like in numbers.
//   node tools/bout.ts bruno pim 200
import { STYLES, type RivalName, type Style } from '../src/ai/styles.ts';
import { Rival } from '../src/ai/rival.ts';
import type { Power } from '../src/sim/ball.ts';
import { Match } from '../src/sim/match.ts';

/** A person of middling skill: sees 0.28 s late, lets a ball through now and then, throws a bit of everything. */
export const PERSON: Style = { see: 0.28, hand: 0.06, fumble: 0.09, legs: 1, dive: 0.2, turns: [0.75, 0.2, 0.05], body: { drive: 0.6, curve: 0.18, skim: 0.09, lob: 0.06, smash: 0.07 }, depth: 5.5, slip: 0.02, letGo: 0.1, atBody: 0.35, wide: 0.8, pack: [0.4, 0.3, 0.3], wit: 0.35 };
/** Somebody who plays for the first time: reads late, runs late, aims at the rival as often as past them, and only throws straight. */
export const BEGINNER: Style = { ...PERSON, see: 0.36, hand: 0.09, fumble: 0.17, legs: 0.9, dive: 0, turns: [0.8, 0.18, 0.02], body: { drive: 0.92, curve: 0.03, skim: 0.01, lob: 0.03, smash: 0.01 }, slip: 0, letGo: 0.2, atBody: 0.5, wide: 0.7, pack: [0.7, 0.2, 0.1], wit: 0 };

export function bouts(a: Style, b: Style, n: number, seed = 1, own: Power[] = []) {
  const r = { powers: {} as Record<string, number>, wins: 0, time: 0, rallies: 0, catches: 0, perfect: 0, slips: 0, best: 0, why: {} as Record<string, number>, kinds: {} as Record<string, number>, out: {} as Record<string, number>, lengths: [] as number[], endless: 0, points: [0, 0], left: 0 };
  for (let k = 0; k < n; k++) {
    const m = new Match({ first: (k % 2) as 0 | 1 }), p = new Rival(0, a, seed + k * 2), q = new Rival(1, b, seed + 777 + k * 2); m.powers = [own, b.powers ?? []];
    let len = 0, kind = '';
    while (m.phase !== 'over' && m.t < 900) {
      m.step(p.input(m), q.input(m));
      for (const e of m.events) {
        if (e.t === 'catch') { r.catches++; len++; if (e.perfect) r.perfect++; if (e.slip) r.slips++; }
        else if (e.t === 'throw') { r.kinds[e.kind] = (r.kinds[e.kind] ?? 0) + 1; kind = e.kind; }
        else if (e.t === 'point') { r.why[e.why] = (r.why[e.why] ?? 0) + 1; if (e.why === 'hit' || e.why === 'past') r.out[kind] = (r.out[kind] ?? 0) + 1; r.rallies++; r.lengths.push(len); r.best = Math.max(r.best, len); len = 0; }
        else if (e.t === 'power') { const w = `${e.side ? 'their' : 'my'} ${e.power}`; r.powers[w] = (r.powers[w] ?? 0) + 1; }
        else if (e.t === 'merge' || e.t === 'shatter' || e.t === 'fade' || e.t === 'glass') { r.powers[e.t] = (r.powers[e.t] ?? 0) + 1; if (e.t === 'shatter') { r.rallies++; len = 0; } }
        else if (e.t === 'over' && e.side === 0) r.wins++;
      }
    }
    if (m.phase !== 'over') r.endless++;
    r.time += m.t; r.points[0] += m.score[0]; r.points[1] += m.score[1];
  }
  return r;
}

if (process.argv[1]?.endsWith('bout.ts')) {
  const [, , an = 'person', bn = 'bruno', ns = '100', own = ''] = process.argv, n = +ns, t0 = performance.now();
  const S = { ...STYLES, person: PERSON, beginner: BEGINNER } as Record<RivalName | 'person' | 'beginner', Style>;
  const r = bouts(S[an as RivalName], S[bn as RivalName], n, 1, own ? (own.split(',') as Power[]) : []);
  const pc = (o: Record<string, number>) => { const s = Object.values(o).reduce((a, b) => a + b, 0) || 1; return Object.entries(o).sort((x, y) => y[1] - x[1]).map(([k, v]) => `${k} ${Math.round((v / s) * 100)}%`).join(', '); };
  const l = r.lengths.sort((x, y) => x - y);
  console.log(`${an} beats ${bn} in ${Math.round((r.wins / n) * 100)}% of ${n}; ${(r.time / n).toFixed(0)} s a match, ${(r.rallies / n).toFixed(1)} rallies, points ${(r.points[0] / n).toFixed(1)} : ${(r.points[1] / n).toFixed(1)}${r.endless ? `, ${r.endless} NEVER END` : ''}`);
  console.log(`catches a rally: middle ${l[l.length >> 1]}, a tenth over ${l[Math.floor(l.length * 0.9)]}, longest ${r.best}; perfect ${Math.round((r.perfect / r.catches) * 100)}%, slip ${((r.slips / r.catches) * 100).toFixed(1)}%`);
  console.log(`rallies end by: ${pc(r.why)}\nthrows: ${pc(r.kinds)}\nthrows nobody caught: ${pc(r.out)}${Object.keys(r.powers).length ? '\nspecials a match: ' + Object.entries(r.powers).map(([k, v]) => `${k} ${(v / n).toFixed(1)}`).join(', ') : ''}   (${((performance.now() - t0) / 1000).toFixed(1)} s)`);
}
