// Builds the game and packs it for itch.io:  node tools/pack.mjs   ->  frost-heave.zip
// Then checks the zip the way itch.io needs it: index.html at the top, no absolute addresses, no stray files.
import { execFileSync } from 'node:child_process';
import { readFileSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import { crc32, deflateRawSync } from 'node:zlib';

const OUT = 'frost-heave.zip', run = (...a) => execFileSync(process.execPath, a, { stdio: 'inherit' });
if (!process.argv.includes('--keep')) { rmSync('dist', { recursive: true, force: true }); run('node_modules/typescript/bin/tsc', '--noEmit'); run('node_modules/vite/bin/vite.js', 'build', '--logLevel', 'warn'); }

const files = []; (function walk(d) { for (const n of readdirSync(d).sort()) { const p = join(d, n); if (statSync(p).isDirectory()) walk(p); else files.push(p); } })('dist');
const now = new Date(), stamp = [(now.getHours() << 11) | (now.getMinutes() << 5) | (now.getSeconds() >> 1), ((now.getFullYear() - 1980) << 9) | ((now.getMonth() + 1) << 5) | now.getDate()];
const parts = [], list = []; let at = 0;
for (const p of files) {
  const raw = readFileSync(p), name = Buffer.from(relative('dist', p).replaceAll('\\', '/')), small = deflateRawSync(raw, { level: 9 }), packed = small.length < raw.length * 0.98, data = packed ? small : raw;
  const h = Buffer.alloc(26); h.writeUInt16LE(20, 0); h.writeUInt16LE(0x800, 2); h.writeUInt16LE(packed ? 8 : 0, 4); h.writeUInt16LE(stamp[0], 6); h.writeUInt16LE(stamp[1], 8); h.writeUInt32LE(crc32(raw), 10); h.writeUInt32LE(data.length, 14); h.writeUInt32LE(raw.length, 18); h.writeUInt16LE(name.length, 22);
  const tail = Buffer.alloc(14); tail.writeUInt32LE(at, 10);
  parts.push(Buffer.from('PK\x03\x04', 'latin1'), h, name, data); list.push(Buffer.from('PK\x01\x02\x14\x00', 'latin1'), h, tail, name); at += 30 + name.length + data.length;
}
const dir = Buffer.concat(list), end = Buffer.alloc(18); end.writeUInt16LE(files.length, 4); end.writeUInt16LE(files.length, 6); end.writeUInt32LE(dir.length, 8); end.writeUInt32LE(at, 12);
writeFileSync(OUT, Buffer.concat([...parts, dir, Buffer.from('PK\x05\x06', 'latin1'), end]));

const names = files.map((p) => relative('dist', p).replaceAll('\\', '/')), bad = [];
if (!names.includes('index.html')) bad.push('index.html is not at the top');
if (names.length > 1000) bad.push('more than 1000 files'); if (names.some((n) => n.length > 240 || /[^\w./-]/.test(n))) bad.push('a file name that itch.io may not like');
if (names.some((n) => /\.map$|\.ts$|\.py$|\.blend/.test(n))) bad.push('files that do not belong to the game');
const page = readFileSync('dist/index.html', 'utf8'); for (const m of page.matchAll(/(?:src|href)="([^"]+)"/g)) if (!/^(\.\/|data:|#)/.test(m[1])) bad.push('address that is not relative: ' + m[1]);
for (const p of files) if (/\.(js|css|html|json)$/.test(p)) for (const m of readFileSync(p, 'utf8').matchAll(/https?:\/\/[\w.-]+/g)) if (!/www\.w3\.org|jcgt\.org|threejs\.org|github\.com|en\.wikipedia\.org|registry\.khronos\.org|iquilezles\.org/.test(m[0])) bad.push(`${p} names ${m[0]}`);
console.log(`${OUT}: ${names.length} files, ${(statSync(OUT).size / 1e6).toFixed(1)} MB`); console.log(bad.length ? 'NOT READY:\n  ' + [...new Set(bad)].join('\n  ') : 'ready to upload'); process.exitCode = bad.length ? 1 : 0;
