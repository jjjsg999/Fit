// app.js: the menu, the sessions, and everything the buttons and the TV remote's keys do.
import { makeRoom } from './room.js';
import { player } from './player.js';
import { sound, LEVELS } from './sound.js';
import { SESSIONS, ORDER, CLOSE } from './sessions.js';
import { P } from './poses.js';
const $ = i => document.getElementById(i), get = (k, d) => { try { return localStorage.getItem('ir.' + k) || d; } catch { return d; } }, put = (k, v) => { try { localStorage.setItem('ir.' + k, v); } catch { /* private window */ } };
const TRAINERS = [['woman', 'Hana'], ['man', 'Ren']], GARDENS = [['summer', 'Summer'], ['autumn', 'Autumn']], page = p => document.body.dataset.page = p, tall = () => innerWidth < innerHeight;
let who = get('who', 'woman'), season = get('season', 'summer'), plan = [], picked = null, paused = false, last = 0, clock = 0, wake = null, quietAt = 0; if (!TRAINERS.some(t => t[0] === who)) who = 'woman'; if (!GARDENS.some(g => g[0] === season)) season = 'summer';
// A browser that cannot draw 3D, or a connection that drops, gets a plain sentence instead of an endless wait.
const sorry = t => { $('loading').firstElementChild.textContent = t; $('loading').classList.add('sorry'); page('load'); }; let ready = false; for (const n of ['error', 'unhandledrejection']) addEventListener(n, () => { if (!ready && !$('loading').classList.contains('sorry')) sorry('The room could not be loaded. Check your connection, then open this page again.'); });
{ const c = document.createElement('canvas'); if (!c.getContext('webgl2')) { sorry('This browser cannot draw the room. Please open this page in Chrome, Edge or Safari.'); throw new Error('no 3D'); } }
const room = await makeRoom($('view')), body = player();
/* ---- how long things take ---- */
const GAP = .35, len = (s, w) => { const v = s.say ? sound.length(w, s.say) + GAP + (s.pause || 0) : 0; return Math.max(s.t || 0, s.d || 0, v); }, stepsOf = ids => ids.flatMap((id, n) => SESSIONS[id].steps.map(s => ({ ...s, id, n }))).concat(ids.length > 1 ? CLOSE.map(s => ({ ...s, id: ids.at(-1), n: ids.length - 1 })) : []), minutes = ids => Math.max(1, Math.round(stepsOf(ids).reduce((a, s) => a + len(s, who), 0) / 60));
/* ---- the menu ---- */
function menu() {
  $('poses').replaceChildren(...ORDER.map(id => { const s = SESSIONS[id], b = document.createElement('button'), n = document.createElement('b'), g = document.createElement('small'), m = document.createElement('i'); n.textContent = s.name; g.textContent = s.good; m.textContent = `${s.kind}, ${minutes([id])} min`; b.append(n, g, m); b.onclick = () => pick([id]); return b; })); $('allmin').textContent = `${minutes(ORDER)} min`;
  const row = (f, list, now, set) => { const l = $(f).firstElementChild; $(f).replaceChildren(l, ...list.map(([k, t]) => { const b = document.createElement('button'); b.textContent = t; b.setAttribute('aria-pressed', k === now()); b.onclick = () => { set(k); $(f).querySelectorAll('button').forEach((x, i) => x.setAttribute('aria-pressed', list[i][0] === k)); }; return b; })); };
  $('season').hidden = GARDENS.length < 2;
  row('who', TRAINERS, () => who, k => { who = k; put('who', k); room.trainer(k); }); row('season', GARDENS, () => season, k => { season = k; put('season', k); room.season(k); });
}
const place = () => { const home = document.body.dataset.page !== 'play'; room.look(...(home ? tall() ? [0, -.36, 1] : [-.34, 0, 1] : tall() ? [0, -.10, 1] : [0, 0, 1])); };
function home() { page('home'); $('home').hidden = false; $('play').hidden = true; paused = false; sound.pause(false); sound.hush(); body.stop(); place(); sleepOk(); }
/* ---- a session ---- */
function pick(ids) { picked = ids; sound.wake(); if (get('ready', '')) begin(); else $('before').showModal(); }
async function begin() {
  put('ready', '1'); const raw = stepsOf(picked), w = who; $('home').hidden = true; page('play'); $('play').hidden = false; $('title').textContent = SESSIONS[picked[0]].name; $('words').classList.add('off'); $('ring').classList.add('off'); $('bar').firstElementChild.style.width = '0'; place(); awake(); go.token = {}; const mine = go.token;
  await Promise.race([Promise.all([sound.voices(w, [...new Set(raw.map(s => s.say).filter(Boolean))]), room.trainer(w)]), new Promise(r => setTimeout(r, 12000))]); if (mine !== go.token || document.body.dataset.page !== 'play') return;
  plan = raw.map(s => ({ ...s, len: len(s, w) })); let sum = 0; for (const s of plan) { s.at = sum; sum += s.len; } plan.total = sum; plan.who = w; sound.bell(); quietAt = clock + 4; go(0);
}
function go(k) { body.start([...(k ? [] : [{ p: P.stand, t: 2, len: 2.6, id: plan[0].id, at: 0, lead: true }]), ...plan.slice(k)], { step: said, done: finish }); }
function said(s) { $('title').textContent = SESSIONS[s.id].name; const w = $('words'); if (s.say) { w.textContent = s.say; w.classList.remove('off'); sound.say(plan.who, s.say); } else if (!s.b) w.classList.add('off'); else w.classList.add('off'); $('bar').firstElementChild.style.width = 100 * (s.at || 0) / plan.total + '%'; }
function finish() { $('bar').firstElementChild.style.width = '100%'; $('words').classList.add('off'); sound.bell(); const m = Math.max(1, Math.round(plan.total / 60)); $('donetext').textContent = picked.length > 1 ? `You finished all four poses in ${m} minutes.` : `You finished ${SESSIONS[picked[0]].name} in ${m} ${m > 1 ? 'minutes' : 'minute'}.`; setTimeout(() => { if (document.body.dataset.page === 'play' && !body.playing) $('done').showModal(); }, 1200); }
function pause() { if (paused || document.body.dataset.page !== 'play' || $('done').open) return; paused = true; sound.pause(true); document.querySelector('#rest [data-do=next]').hidden = !(body.step && body.step.n < picked.length - 1); $('rest').showModal(); }
const carry = () => { paused = false; sound.pause(false); }, from = n => { const k = plan.findIndex(s => s.n === n); sound.hush(); carry(); go(Math.max(0, k)); };
document.addEventListener('click', e => { const d = e.target.closest('[data-do]')?.dataset.do; if (!d) return; const n = body.step?.n || 0, box = e.target.closest('dialog'); box.returnValue = d; box.close(); if (d === 'begin') begin(); if (d === 'on') carry(); if (d === 'home') home(); if (d === 'next') from(n + 1); if (d === 'again') box.id === 'done' ? begin() : from(n); });
$('rest').addEventListener('cancel', () => carry()); $('done').addEventListener('cancel', () => home());
$('all').onclick = () => pick(ORDER); $('hold').onclick = pause; $('view').onclick = $('play').onclick = e => { if (document.body.dataset.page === 'play' && !e.target.closest('button')) pause(); };
$('soundbtn').onclick = () => { sound.wake(); $('sound').showModal(); }; for (const k of ['voice', 'music', 'garden']) { const r = $('v-' + k); r.value = LEVELS[k]; r.oninput = () => sound.level(k, +r.value); }
const root = document.documentElement, canFull = root.requestFullscreen || root.webkitRequestFullscreen; $('full').hidden = !canFull || matchMedia('(display-mode: fullscreen), (display-mode: standalone)').matches; $('full').onclick = () => { sound.wake(); if (document.fullscreenElement || document.webkitFullscreenElement) (document.exitFullscreen || document.webkitExitFullscreen).call(document); else canFull.call(root)?.catch?.(() => {}); }; for (const n of ['fullscreenchange', 'webkitfullscreenchange']) document.addEventListener(n, () => $('full').textContent = document.fullscreenElement || document.webkitFullscreenElement ? 'Leave full screen' : 'Full screen');
/* ---- keys: arrows move, Enter chooses, Space or Escape pauses ---- */
addEventListener('keydown', e => {
  quietAt = clock + 4; const open = document.querySelector('dialog[open]'); if (document.body.dataset.page === 'play' && !open && [' ', 'Escape', 'Enter', 'MediaPlayPause'].includes(e.key)) { e.preventDefault(); pause(); return; }
  if (!/^Arrow/.test(e.key) || e.target.type === 'range' && /Left|Right/.test(e.key)) return; const all = [...(open || $('home')).querySelectorAll('button, input')].filter(b => b.offsetParent), now = document.activeElement; if (!all.length) return; e.preventDefault(); if (!all.includes(now)) { all[0].focus(); return; }
  const a = now.getBoundingClientRect(), x = a.x + a.width / 2, y = a.y + a.height / 2, [dx, dy] = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key]; let best = null, score = 1e9; for (const b of all) { if (b === now) continue; const r = b.getBoundingClientRect(), vx = r.x + r.width / 2 - x, vy = r.y + r.height / 2 - y, on = vx * dx + vy * dy, gap = (p, q, u, v) => Math.max(0, u - q, p - v), off = dx ? gap(a.top, a.bottom, r.top, r.bottom) : gap(a.left, a.right, r.left, r.right), mid = Math.abs(vx * dy) + Math.abs(vy * dx); if (on < 4) continue; const s = on + off * 4 + mid * .15; if (s < score) { score = s; best = b; } } best?.focus();
});
for (const n of ['pointermove', 'pointerdown']) addEventListener(n, () => quietAt = clock + 4, { passive: true });
/* ---- the screen stays on during a session, and a hidden page waits ---- */
async function awake() { try { if (!wake && navigator.wakeLock) { wake = await navigator.wakeLock.request('screen'); wake.addEventListener('release', () => wake = null); } } catch { /* not allowed right now */ } } function sleepOk() { wake?.release().catch(() => {}); }
document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); else if (document.body.dataset.page === 'play') awake(); }); addEventListener('resize', place);
/* ---- every frame ---- */
const ring = $('ring'), fill = ring.querySelector('.fill'), word = ring.querySelector('b');
function frame(ms) {
  requestAnimationFrame(frame); const dt = Math.min(.25, (ms - last) / 1000 || 0); last = ms; tick(dt);
}
function tick(dt) {
  if (!paused) { clock += dt; if (room.who) body.tick(dt, room.who.fig, [0, 0]); } const r = body.ring; ring.classList.toggle('off', !r); if (r) { fill.style.transform = `scale(${(.42 + .58 * r.full).toFixed(4)})`; const w = r.way === 'in' ? 'in' : 'out'; if (word.textContent !== w) word.textContent = w; }
  document.body.classList.toggle('idle', document.body.dataset.page === 'play' && clock > quietAt && !tall()); room.draw(dt, clock);
}
await Promise.all([room.season(season), room.trainer(who)]); ready = true; menu(); place(); room.snap(); home(); room.snap(); if (!/[?&]still/.test(location.search)) requestAnimationFrame(frame); room.trainer(who === 'woman' ? 'man' : 'woman').then(() => room.trainer(who));
globalThis.RETREAT = { room, body, tick, go, begin, get plan() { return plan; }, pick: ids => { picked = ids; }, P };
