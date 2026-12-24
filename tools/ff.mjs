// Plays the game in the Firefox that is installed here, with real mouse and key events: no window, a profile of its own that is thrown away.
//   node tools/ff.mjs NAME "steps" [width height] [address]
// PRE=file.js runs that script in the page before the game's own.
// Steps, one after the other, divided by ";":  wait 3 | until TEXT | key Enter | down KeyA | up KeyA | click .5 .5 | move .5 .5 | wheel 400 | press | release | shot NAME | js CODE | js @FILE | fps 5
// frame: from here on everything happens inside the page's first frame (tools/frame.mjs --serve); outer CODE runs in the page around it.
// follow 600: for at most that many seconds, prints what the page writes into window.report and photographs whenever it sets window.snap, until window.done (tools/whole.js does that).
import { spawn } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const [name, steps, w = '1280', h = '720', url = 'http://localhost:5191/'] = process.argv.slice(2), dir = mkdtempSync(join(tmpdir(), 'frost-heave-ff-')), port = 9300 + Math.floor(Math.random() * 500);
const prefs = { 'browser.shell.checkDefaultBrowser': false, 'app.update.enabled': false, 'datareporting.policy.dataSubmissionEnabled': false, 'toolkit.telemetry.enabled': false, 'browser.startup.homepage_override.mstone': 'ignore', 'media.autoplay.default': 0, 'media.volume_scale': '0.0', 'network.captive-portal-service.enabled': false, 'network.connectivity-service.enabled': false, 'extensions.getAddons.cache.enabled': false, 'app.normandy.enabled': false, 'focusmanager.testmode': true };
writeFileSync(join(dir, 'user.js'), Object.entries(prefs).map(([k, v]) => `user_pref(${JSON.stringify(k)}, ${JSON.stringify(v)});`).join('\n'));
const fox = spawn(join(process.env.ProgramFiles, 'Mozilla Firefox', 'firefox.exe'), ['--headless', '--no-remote', '--profile', dir, '--remote-debugging-port', String(port), '--width', w, '--height', h, 'about:blank'], { stdio: 'ignore' });
const wait = (ms) => new Promise((f) => setTimeout(f, ms)), bad = []; let ws, id = 0; const open = new Map(), t0 = Date.now();
const say = (...l) => console.log(((Date.now() - t0) / 1000).toFixed(1).padStart(5), ...l);
for (let k = 0; k < 80 && !ws; k++) { await wait(250); ws = await new Promise((ok) => { const s = new WebSocket(`ws://127.0.0.1:${port}/session`); s.onopen = () => ok(s); s.onerror = () => ok(null); }); }
if (!ws) { console.log('Firefox did not answer'); fox.kill(); process.exit(1); }
ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) { const q = open.get(d.id); open.delete(d.id); if (d.type === 'error') q[1](new Error(`${d.error}: ${d.message}`)); else q[0](d.result); } else if (d.method === 'log.entryAdded' && ['error', 'warn'].includes(d.params.level)) bad.push(`${d.params.level} ${d.params.text}`.slice(0, 400)); };
const send = (method, params = {}) => new Promise((ok, no) => { open.set(++id, [ok, no]); ws.send(JSON.stringify({ id, method, params })); });
try {
  await send('session.new', { capabilities: {} }); await send('session.subscribe', { events: ['log.entryAdded'] });
  const top = (await send('browsingContext.getTree')).contexts[0].context; let context = top; await send('browsingContext.setViewport', { context, viewport: { width: +w, height: +h } });
  const js = async (expression, where = context) => { const r = await send('script.evaluate', { expression: `(async()=>{${expression}})()`, target: { context: where }, awaitPromise: true, userActivation: true }); if (r.type === 'exception') throw new Error(r.exceptionDetails.text); return r.result.value; };
  const act = (type, actions) => send('input.performActions', { context, actions: [{ type, id: type === 'key' ? 'k' : 'm', ...(type === 'pointer' ? { parameters: { pointerType: 'mouse' } } : {}), actions }] });
  const KEYS = { Enter: '\uE006', Escape: '\uE00C', Space: ' ', ShiftLeft: '\uE008', ArrowUp: '\uE013', ArrowDown: '\uE015', ArrowLeft: '\uE012', ArrowRight: '\uE014', PageDown: '\uE00F', End: '\uE010' }, code = (k) => KEYS[k] ?? k.replace(/^Key/, '').toLowerCase();
  const shoot = async (a) => { const r = await send('browsingContext.captureScreenshot', { context, format: { type: 'image/jpeg', quality: 0.85 } }); mkdirSync('shots/ff', { recursive: true }); writeFileSync(`shots/ff/${name}_${a}.jpg`, Buffer.from(r.data, 'base64')); say(`shots/ff/${name}_${a}.jpg`); };
  if (process.env.PRE) await send('script.addPreloadScript', { functionDeclaration: `() => {${readFileSync(process.env.PRE, 'utf8')}}` });
  await send('browsingContext.navigate', { context, url, wait: 'complete' });
  for (const s of steps.split(/;\s*(?=(?:wait|until|key|down|up|click|move|wheel|press|release|shot|js|fps|follow|frame|outer)\b)/).map((q) => q.trim()).filter(Boolean)) {
    const [what, ...rest] = s.split(' '), a = rest.join(' ');
    if (what === 'wait') await wait(+a * 1000);
    else if (what === 'frame') { for (let k = 0; k < 100 && context === top; k++) { context = (await send('browsingContext.getTree')).contexts[0].children[0]?.context ?? top; await wait(50); } }
    else if (what === 'outer') { const r = await js(a, top); if (r !== undefined) say(typeof r === 'string' ? r : JSON.stringify(r)); }
    else if (what === 'until') { const t = Date.now(); while (!(await js(`return document.body.innerText.includes(${JSON.stringify(a)})`))) { if (Date.now() - t > 40000) throw new Error(`never saw ${a}`); await wait(60); } say('saw', a); }
    else if (what === 'key') await act('key', [{ type: 'keyDown', value: code(a) }, { type: 'keyUp', value: code(a) }]);
    else if (what === 'down') await act('key', [{ type: 'keyDown', value: code(a) }]); else if (what === 'up') await act('key', [{ type: 'keyUp', value: code(a) }]);
    else if (what === 'move' || what === 'click') { const x = Math.round(+rest[0] * +w), y = Math.round(+rest[1] * +h); await act('pointer', [{ type: 'pointerMove', x, y }, ...(what === 'click' ? [{ type: 'pointerDown', button: 0 }, { type: 'pointerUp', button: 0 }] : [])]); }
    else if (what === 'wheel') await send('input.performActions', { context, actions: [{ type: 'wheel', id: 'w', actions: [{ type: 'scroll', x: Math.round(+w / 2), y: Math.round(+h / 2), deltaX: 0, deltaY: +a }] }] });
    else if (what === 'press') await act('pointer', [{ type: 'pointerDown', button: 0 }]); else if (what === 'release') await act('pointer', [{ type: 'pointerUp', button: 0 }]);
    else if (what === 'follow') { let n = 0; const end = Date.now() + +a * 1000; for (;;) { const r = JSON.parse(await js(`const s=window.snap; window.snap=null; return JSON.stringify({l:window.report.slice(${n}),s,d:window.done})`)); n += r.l.length; for (const l of r.l) console.log(l); if (r.s) await shoot(r.s); if (r.d || Date.now() > end) { say(r.d ? 'done' : 'time is up'); break; } await wait(300); } }
    else if (what === 'js') { const r = await js(a.startsWith('@') ? readFileSync(a.slice(1), 'utf8') : a); if (r !== undefined) say(typeof r === 'string' ? r : JSON.stringify(r)); }
    else if (what === 'fps') say('pictures', await js(`const T=${+a}*1000, d=[]; let last=await new Promise(requestAnimationFrame); const t0=last; while(last-t0<T){ const n=await new Promise(requestAnimationFrame); d.push(n-last); last=n; } d.sort((x,y)=>x-y); return (d.length/${+a}).toFixed(0)+' a second, median '+d[d.length>>1].toFixed(1)+' ms, 99 % under '+d[Math.floor(d.length*.99)].toFixed(1)+' ms, worst '+d[d.length-1].toFixed(0)+' ms';`));
    else if (what === 'shot') await shoot(a);
  }
} catch (e) { say('FAILED', String(e.message ?? e).slice(0, 700)); process.exitCode = 1; }
for (const b of [...new Set(bad)].slice(0, 8)) console.log('!', b);
try { await Promise.race([send('browser.close'), wait(1500)]); } catch { /* gone already */ }
ws.close(); fox.kill(); await wait(400); try { rmSync(dir, { recursive: true, force: true, maxRetries: 8, retryDelay: 200 }); } catch { /* still in use: the system cleans it up */ } process.exit();
