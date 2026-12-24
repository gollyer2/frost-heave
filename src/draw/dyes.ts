import * as THREE from 'three';

/** The dye each athlete's wool was boiled in. The only strong colours on the court. */
export const DYES = { you: '#2456c9', bruno: '#e8741c', sanna: '#1f8a5b', pim: '#7a45c8', magnus: '#23262e', oda: '#d42a78' } as const;
export type Who = keyof typeof DYES;
export const dyeOf = (w: Who) => new THREE.Color(DYES[w]);
