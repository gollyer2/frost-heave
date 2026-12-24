// Serves the finished game from dist/ and opens it in your usual browser. "Play Frost Heave.cmd" runs this.
//   node tools/play.mjs [--quiet]     --quiet opens no browser
import { spawn } from 'node:child_process';
import { createReadStream, existsSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join, normalize, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = fileURLToPath(new URL('../dist/', import.meta.url)), PORT = 5192, address = `http://localhost:${PORT}/`;
const KIND = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json', '.glb': 'model/gltf-binary', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.ogg': 'audio/ogg', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4', '.wav': 'audio/wav' };
const show = () => { if (!process.argv.includes('--quiet')) spawn('cmd', ['/c', 'start', '', address], { stdio: 'ignore', windowsHide: true }); };
if (!existsSync(join(dir, 'index.html'))) { console.log('The finished game is missing. Run "npm run build" first.'); process.exit(1); }

const server = createServer((q, a) => {
  let f = ''; try { f = normalize(join(dir, decodeURIComponent(new URL(q.url, address).pathname))); } catch { /* not an address */ }
  if (f.endsWith(sep)) f += 'index.html';
  if (!f.startsWith(dir) || !existsSync(f) || statSync(f).isDirectory()) { a.writeHead(404).end(); return; }
  a.writeHead(200, { 'content-type': KIND[extname(f)] ?? 'application/octet-stream', 'content-length': statSync(f).size, 'cache-control': 'no-cache' }); createReadStream(f).pipe(a);
});
server.on('error', async (e) => {
  // Started twice: the first one still serves the game, so only show it.
  const text = e.code === 'EADDRINUSE' ? await fetch(address).then((r) => r.text(), () => '') : '';
  if (text.includes('<title>Frost Heave')) { show(); process.exit(0); }
  console.log(`The game could not start: ${e.message}`); process.exit(1);
});
server.listen(PORT, 'localhost', () => { console.log(`\n  Frost Heave is running at ${address}\n\n  Keep this window open while you play. Close it to stop.\n`); show(); });
