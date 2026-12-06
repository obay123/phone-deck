const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const get = k => { try { return localStorage.getItem(k); } catch (e) { return null; } };
const put = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };
const buzz = n => navigator.vibrate && navigator.vibrate(n || 12);
const portrait = matchMedia('(orientation:portrait)');

/* ---------- icons (24x24 strokes) ---------- */
const IC = {
  bell: 'M6 16V11a6 6 0 0 1 12 0v5l2 2H4zM10 21h4', bat: 'M3 7h15v10H3zM21 10v4M6 10v4M9 10v4', wifi: 'M2 9a15 15 0 0 1 20 0M5.500 12.500a10 10 0 0 1 13 0M9 16a5 5 0 0 1 6 0M12 19.500h.01',
  down: 'M5 9l7 7 7-7', tools: 'M5 5h5v5H5zM14 5h5v5h-5zM5 14h5v5H5zM16.500 14v5M14 16.500h5', pc: 'M3 4h18v12H3zM8 20h8M12 16v4', zoom: 'M11 4a7 7 0 1 1 0 14 7 7 0 0 1 0-14zM16 16l5 5M11 8v6M8 11h6',
  deck: 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h6v6h-6z', apps: 'M12 3l9 5-9 5-9-5zM3 13l9 5 9-5', mix: 'M6 4v16M12 4v16M18 4v16M3 9h6M9 15h6M15 8h6',
  tasks: 'M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01', mouse: 'M12 3a6 6 0 0 1 6 6v6a6 6 0 0 1-12 0V9a6 6 0 0 1 6-6zM12 7v4', more: 'M5 12h.01M12 12h.01M19 12h.01',
  prev: 'M19 5L9 12l10 7zM5 5v14', next: 'M5 5l10 7-10 7zM19 5v14', play: 'M7 4l13 8-13 8z', pause: 'M8 5v14M16 5v14',
  back10: 'M4 4v5h5M4 9a8 8 0 1 1 0 6', fwd10: 'M20 4v5h-5M20 9a8 8 0 1 0 0 6',
  vol: 'M4 9v6h4l5 4V5L8 9zM16 9a4 4 0 0 1 0 6M19 6a8 8 0 0 1 0 12', mute: 'M4 9v6h4l5 4V5L8 9zM17 9l5 6M22 9l-5 6',
  mic: 'M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5 11a7 7 0 0 0 14 0M12 18v3', micoff: 'M9 9v2a3 3 0 0 0 5 2M15 10V6a3 3 0 0 0-6-1M5 11a7 7 0 0 0 11 6M19 11v1M12 18v3M3 3l18 18',
  rocket: 'M5 15c-2 1-2 5-2 5s4 0 5-2M9 13a16 16 0 0 1 11-9 16 16 0 0 1-9 11zM9 13l2 2M9 13H5l3-4h3M11 15v4l4-3v-3', ok: 'M4 12l6 6L20 6',
  swap: 'M4 8h15l-4-4M20 16H5l4 4', desk: 'M3 4h18v12H3zM8 20h8M12 16v4', view: 'M3 5h8v6H3zM13 5h8v6h-8zM3 15h18v4H3z',
  snip: 'M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4M9 9h6v6H9z', copy: 'M9 9h11v11H9zM5 15H4V4h11v1', paste: 'M8 4h8v4H8zM8 6H5v15h14V6h-3',
  undo: 'M9 14L4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3', save: 'M4 3h12l4 4v14H4zM8 3v5h7M8 21v-7h8v7', close: 'M6 6l12 12M18 6L6 18',
  full: 'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5', lock: 'M5 11h14v10H5zM8 11V7a4 4 0 0 1 8 0v4', moon: 'M20 14A8 8 0 1 1 10 4a7 7 0 0 0 10 10z',
  tab: 'M3 6h7l2 3h9v10H3zM12 12v5M9.5 14.500h5', tabx: 'M3 6h7l2 3h9v10H3zM10 13l4 4M14 13l-4 4', reload: 'M20 4v5h-5M20 9a8 8 0 1 0 0 6',
  left: 'M15 5l-7 7 7 7', right: 'M9 5l7 7-7 7', up: 'M5 15l7-7 7 7', chart: 'M4 20V10M10 20V4M16 20v-7M21 20H3', space: 'M4 10v5h16v-5',
  bolt: 'M13 3L5 14h6l-1 7 8-11h-6z', sun: 'M12 8a4 4 0 1 1 0 8 4 4 0 0 1 0-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.500L19 5', text: 'M5 6V4h14v2M12 4v16M9 20h6', web: 'M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18zM3 12h18M12 3c5 5 5 13 0 18M12 3c-5 5-5 13 0 18', kb: 'M2 6h20v12H2zM6 10h.01M10 10h.01M14 10h.01M18 10h.01M7 14h10', hand: 'M7 12V6a1.5 1.5 0 0 1 3 0v5V4a1.5 1.5 0 0 1 3 0v7V5a1.5 1.5 0 0 1 3 0v8V9a1.5 1.5 0 0 1 3 0v6a6 6 0 0 1-6 6h-2c-3 0-4-2-7-7a1.5 1.5 0 0 1 3-2', timer: 'M12 6a8 8 0 1 1 0 16 8 8 0 0 1 0-16zM12 10v4l3 2M9 2h6', screen: 'M3 4h18v12H3zM9 20h6', edit: 'M4 20h4L20 8l-4-4L4 16z', plus: 'M12 5v14M5 12h14', power: 'M12 3v9M6 7a8 8 0 1 0 12 0', sleep: 'M5 6h7l-7 9h7M15 12h5l-5 7h5', stop: 'M7 7h10v10H7z',
};
IC.folder = 'M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z';
IC.home = 'M3 11l9-8 9 8M5 10v10h14V10';
function svg(n) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg'), p = document.createElementNS(s.namespaceURI, 'path');
  s.setAttribute('viewBox', '0 0 24 24'); p.setAttribute('d', IC[n] || IC.stop); s.append(p); return s;
}
/* write only when it changed: every write makes the phone lay out the page again */
const txt = (e, v) => { v = String(v); if (e && e.textContent !== v) e.textContent = v; };
const cls = (e, c, on) => { on = !!on; if (e && e.classList.contains(c) !== on) e.classList.toggle(c, on); };
const prop = (e, k, v) => { v = String(v); if (e && e.style.getPropertyValue(k) !== v) e.style.setProperty(k, v); };
function face(b, icon, name, emoji, img) {
  const i = el('span', 'i');
  if (img) { const m = el('img'); m.src = img; m.alt = ''; i.append(m); } else if (emoji) i.textContent = emoji; else i.append(svg(icon));
  b.replaceChildren(i, el('span', 'n', name)); return b;
}

/* ---------- connection ---------- */
const qs = new URLSearchParams(location.search);
let KEY = qs.get('k') || get('deckKey') || '';
if (qs.get('k')) { put('deckKey', KEY); history.replaceState(null, '', location.pathname); }
let toastT;
function toast(m, bad) { const t = $('#toast'); t.replaceChildren(svg(bad ? 'close' : 'ok'), el('span', '', m)); t.className = 'on' + (bad ? ' err' : ''); clearTimeout(toastT); toastT = setTimeout(() => t.className = t.className.replace('on', ''), bad ? 3200 : 2000); }
async function raw(path, body) {
  const o = { headers: { 'X-Key': KEY, 'Content-Type': 'application/json' } };
  if (body !== undefined) { o.method = 'POST'; o.body = JSON.stringify(body); }
  const r = await fetch(path, o);
  if (r.status === 401) { if (window.DeckApp) DeckApp.badKey(); else $('#login').classList.add('on'); throw Error('key'); }
  return r;
}
const api = async (p, b) => (await raw(p, b)).json();
const send = (n, b) => instant(n, b || {}) || api('/api/do/' + n, b || {});
/* ---------- instant input: one open line to the PC, no waiting for answers ---------- */
const INSTANT = new Set(['touch', 'mouse', 'scroll', 'zoom', 'click', 'button', 'livetype', 'keyhold', 'pad', 'keys', 'media', 'volume', 'volstep', 'mute', 'mic']);
let iws = null, iOk = false, iPong = 0, iWait = 1000, iTry = 0;
const iSay = o => { if (iOk) iws.send(JSON.stringify(o)); };
const iPage = () => !document.hidden && KEY && (page === 'deck' || page === 'screen' || page === 'pad' || !!window.padOpen);  /* deck keys use the open link too */
function instant(n, b) {
  if (!iOk || !INSTANT.has(n) || iws.readyState !== 1) return null;
  iSay({ a: n, b }); return Promise.resolve({ ok: true });
}
function openInput() {
  if (iws || !iPage() || Date.now() < iTry) return;
  const w = iws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/input`);
  w.onopen = () => w.send(JSON.stringify({ k: KEY }));
  w.onmessage = e => {
    if (iws !== w) return; const m = JSON.parse(e.data); iPong = Date.now();
    if (m.ok) { iOk = true; iWait = 1000; iSay({ show: page === 'screen' }); }
    if (m.c) pointerAt(m.c); if (m.e) toast(m.e, 1);
  };
  w.onclose = () => { if (iws !== w) return; iws = null; iOk = false; iTry = Date.now() + iWait; iWait = Math.min(15000, iWait * 2); pointerAt([0, 0, 0]); };
}
function closeInput() { const w = iws; iws = null; iOk = false; if (w) w.close(); pointerAt([0, 0, 0]); }
function startInput() {
  setInterval(() => {
    if (!iPage()) { if (iws) closeInput(); return; }
    if (iOk && Date.now() - iPong > 6000) closeInput();  /* dead line: do not queue clicks in it */
    iSay({ p: 1 }); openInput();
  }, 1500);
}
async function act(n, b, ok) {
  buzz();
  try {
    const r = await send(n, b);
    if (!r.ok) toast(r.error || 'That did not work', 1); else if (ok) toast(ok);
    setTimeout(refresh, 200); return r;
  } catch (e) { toast('PC not reachable', 1); return { ok: false }; }
}
$('#keyGo').onclick = () => { KEY = $('#keyIn').value.trim(); put('deckKey', KEY); $('#login').classList.remove('on'); boot(); };
$('#forget').onclick = () => { if (window.DeckApp) return DeckApp.forget(); KEY = ''; put('deckKey', ''); $('#login').classList.add('on'); };

/* ---------- dialogs ---------- */
let sheetDone = () => {};
function sheet(title, text, body, btns) {
  return new Promise(res => {
    $('#shT').textContent = title; $('#shP').textContent = text || ''; $('#shP').style.display = text ? '' : 'none';
    $('#shBody').replaceChildren(...(body ? [body] : []));
    sheetDone = v => { $('#sheet').classList.remove('on'); res(v); };
    $('#shBtns').replaceChildren(...btns.map(([l, v, c]) => { const b = el('button', 'btn ' + (c || ''), l); b.onclick = () => sheetDone(v); return b; }));
    $('#sheet').onclick = e => { if (e.target.id === 'sheet') sheetDone(null); };
    $('#sheet').classList.add('on');
  });
}
const ask = (t, p, yes) => { buzz(15); return sheet(t, p, null, [['Cancel', false], [yes, true, 'go']]); };
/* dangerous things: the finger stays down for a second while the bar fills */
function holdAsk(t, p, yes) {
  const b = el('button', 'hold'); let h, k; buzz(15); b.append(el('i'), el('span', '', 'Hold to ' + yes[0].toLowerCase() + yes.slice(1)));
  const off = () => { clearTimeout(h); clearInterval(k); b.classList.remove('go'); };
  b.onpointerdown = e => { b.setPointerCapture(e.pointerId); b.classList.add('go'); let n = 4; k = setInterval(() => buzz(n += 3), 150); h = setTimeout(() => { off(); buzz(60); sheetDone(true); }, 900); };
  b.onpointerup = b.onpointercancel = off; b.oncontextmenu = e => e.preventDefault();
  return sheet(t, p, b, [['Cancel', false]]);
}

/* ---------- navigation ---------- */
let page = 'deck', remote = get('deckRemote') === 'pad' ? 'pad' : 'screen';
const NAV = [['deck', 'deck', 'Deck'], ['mix', 'mix', 'Sound'], ['tasks', 'pc', 'PC'], ['remote', 'mouse', 'Remote'], ['more', 'tools', 'Tools']], ORDER = ['deck', 'mix', 'tasks', 'screen', 'pad', 'more'];
NAV.forEach(([p, i, n]) => { const b = el('button'); b.dataset.p = p; b.append(svg(i), el('span', '', n)); b.onclick = () => { buzz(8); go(p === 'remote' ? remote : p); }; $('#nav').append(b); });
function go(p) {
  if (p !== 'screen') $('#app').classList.remove('imm');
  $('main').style.setProperty('--dir', ORDER.indexOf(p) >= ORDER.indexOf(page) ? 1 : -1);
  const far = p === 'screen' || p === 'pad'; if (far) put('deckRemote', remote = p); page = p;
  const n = NAV.findIndex(([x]) => x === (far ? 'remote' : p)); $('#pill').style.setProperty('--n', n); window.navCurve?.();
  $$('#nav button').forEach((b, i) => b.classList.toggle('on', i === n));
  $$('.page').forEach(s => s.classList.toggle('on', s.id === 'p-' + p));
  document.body.classList.toggle('deckp', p === 'deck'); document.body.classList.toggle('remote', far);
  if (p === 'mix') loadMix(); if (p === 'tasks') loadTasks(); if (p === 'screen') { vFail = 0; screenLoop(); } openInput(); iSay({ show: p === 'screen' });
}
$('#fsBtn').append(svg('full')); $('#editBtn').append(svg('edit')); $('#tRef').append(svg('reload'));
$('#micBadge').append(svg('micoff'), el('span', '', 'Mic off'));
face($('#toPad'), 'mouse', 'Mouse'); face($('#toScr'), 'screen', 'Screen'); $('#toPad').onclick = () => { buzz(8); go('pad'); }; $('#toScr').onclick = () => { buzz(8); go('screen'); };
$$('[data-i]').forEach(b => b.append(svg(b.dataset.i)));
async function horizontal() {
  if (window.DeckApp) return DeckApp.landscape();
  try { if (!document.fullscreenElement) await document.documentElement.requestFullscreen({ navigationUI: 'hide' }); } catch (e) {}
  try { await screen.orientation.lock('landscape'); } catch (e) { if (portrait.matches) toast('Turn on auto-rotate, then turn the phone sideways', 1); }
  try { await navigator.wakeLock?.request('screen'); } catch (e) {}
}
$('#fsBtn').onclick = $('#fs2').onclick = () => window.DeckApp ? toast(DeckApp.toggleTurn() ? 'Stays horizontal' : 'Turns with the phone') : document.fullscreenElement ? document.exitFullscreen() : horizontal();
$('#turn').onclick = horizontal;

/* ---------- keys ---------- */
let apps = [], deck = [], custom = [], colors = {}, icons = {}, iconCol = {}, vkeys = [], st = {}, editing = false, smart = get('deckSmart') === '1', prof = null;
const K = (n, i, c) => ({ n, i, run: () => act('keys', { combo: c }) });
const P = (n, i, c, q) => ({ n, i, danger: !!q, run: async () => { if (!q || await holdAsk(n + ' the PC?', q + ' Unsaved work in open apps is lost.', n)) return act('power', { cmd: c }); } });
const CAT = {
  system: { n: 'Start system', i: 'rocket', run: async () => {
    if (await ask('Start system', st.system_running ? 'It is already running. This stops it and starts it again.' : 'This runs start-system.bat on the PC.', st.system_running ? 'Restart' : 'Start')) { const r = await act('start_system', {}, 'Starting system'); if (r?.ok && !st.system_running) setBusy('system', 60000); return r; } } },
  snip: K('Snip', 'snip', 'win+shift+s'), desktop: K('Desktop', 'desk', 'win+d'), alttab: K('Last window', 'swap', 'alt+tab'), taskview: K('Task view', 'view', 'win+tab'),
  copy: K('Copy', 'copy', 'ctrl+c'), paste: K('Paste', 'paste', 'ctrl+v'), undo: K('Undo', 'undo', 'ctrl+z'), save: K('Save', 'save', 'ctrl+s'),
  newtab: K('New tab', 'tab', 'ctrl+t'), closetab: K('Close tab', 'tabx', 'ctrl+w'), retab: K('Reopen tab', 'undo', 'ctrl+shift+t'),
  nexttab: K('Next tab', 'right', 'ctrl+tab'), prevtab: K('Previous tab', 'left', 'ctrl+shift+tab'), reload: K('Reload', 'reload', 'f5'),
  dleft: K('Desktop left', 'left', 'ctrl+win+left'), dright: K('Desktop right', 'right', 'ctrl+win+right'), maxi: K('Maximize', 'up', 'win+up'),
  f11: K('Full screen', 'full', 'f11'), space: K('Space', 'space', 'space'), esc: K('Esc', 'close', 'esc'), taskmgr: K('Task Manager', 'chart', 'ctrl+shift+esc'),
  closewin: { n: 'Close window', i: 'close', danger: true, run: () => act('keys', { combo: 'alt+f4' }) },
  play: { n: 'Play', i: 'play', run: () => act('media', { cmd: 'play' }) }, next: { n: 'Next song', i: 'next', run: () => act('media', { cmd: 'next' }) }, prev: { n: 'Previous song', i: 'prev', run: () => act('media', { cmd: 'prev' }) },
  mute: { n: 'Sound', i: 'vol', run: () => act('mute') }, mic: { n: 'Mic', i: 'mic', run: () => act('mic') },
  lock: P('Lock', 'lock', 'lock'), screenoff: P('Screen off', 'moon', 'screen_off'), sleep: P('Sleep', 'sleep', 'sleep', 'The PC goes to sleep now.'),
  restart: P('Restart', 'reload', 'restart', 'The PC restarts in 5 seconds.'), shutdown: P('Shut down', 'power', 'shutdown', 'The PC shuts down in 5 seconds.'), cancel: P('Cancel shutdown', 'stop', 'cancel'),
  timer: { n: 'Timer', i: 'timer', run: () => askTimer() }, output: { n: 'Sound output', i: 'vol', run: () => nextOutput() },
};
const DEF = ['system', 'snip', 'desktop', 'alttab', 'taskview', 'app:Brave', 'app:Cursor', 'app:Warp', 'app:Explorer', 'app:YouTube Music', 'copy', 'paste', 'undo', 'lock', 'screenoff',
  'newtab', 'closetab', 'retab', 'prevtab', 'nexttab', 'reload', 'f11', 'space', 'esc', 'save', 'dleft', 'dright', 'maxi', 'taskmgr', 'closewin'];
const openApp = async (name, fresh) => { const r = await act('launch', { name, new: !!fresh }); if (!r?.ok) return r; toast(r.msg); if (st.running?.includes(name)) return r; setBusy('app:' + name, 4000); };
function item(id) {
  if (id.startsWith('app:')) {
    const n = id.slice(4), a = apps.find(x => x.name === n);
    return a ? { n, i: 'apps', e: a.icon, img: icons[n], run: () => openApp(n), hold: () => openApp(n, true) } : null;
  }
  if (id.startsWith('go:')) {  /* a folder key: jumps to one of the deck's pages, like a Stream Deck folder */
    const n = id.slice(3), home = groups()[0]?.name === n;
    return { n: home ? 'Back' : n, i: home ? 'home' : 'folder', run: () => goPage(n) };
  }
  if (id.startsWith('c:')) {
    const c = custom.find(x => x.id === id);
    return c ? { n: c.name, i: { keys: 'bolt', text: 'text', url: 'web', app: 'apps', wait: 'bolt', volume: 'vol', sound: 'vol', media: 'play' }[c.steps[0].t], e: c.icon, run: () => act('custom_run', { id }) } : null;
  }
  return CAT[id] || null;
}

/* smart actions: the toolbar follows the program in front on the PC */
const S = (...l) => l.map(([n, i, c]) => K(n, i, c));
const BROWSER = [['New tab', 'tab', 'ctrl+t'], ['Close tab', 'tabx', 'ctrl+w'], ['Reopen tab', 'undo', 'ctrl+shift+t'], ['Previous tab', 'left', 'ctrl+shift+tab'], ['Next tab', 'right', 'ctrl+tab'],
  ['Back', 'left', 'alt+left'], ['Forward', 'right', 'alt+right'], ['Reload', 'reload', 'f5'], ['Address bar', 'web', 'ctrl+l'], ['Find', 'view', 'ctrl+f'], ['Zoom in', 'plus', 'ctrl+equals'], ['Zoom out', 'mix', 'ctrl+minus'], ['Full screen', 'full', 'f11'], ['Downloads', 'save', 'ctrl+j'], ['Dev tools', 'chart', 'f12']];
const PROFILES = {
  YouTube: S(['Play or pause', 'play', 'k'], ['Back 10 s', 'back10', 'j'], ['Forward 10 s', 'fwd10', 'l'], ['Next video', 'next', 'shift+n'], ['Full screen', 'full', 'f'], ['Theater', 'desk', 't'], ['Mute video', 'mute', 'm'], ['Captions', 'text', 'c'], ['Slower', 'left', 'shift+comma'], ['Faster', 'right', 'shift+period'], ['Mini player', 'copy', 'i'], ['Previous tab', 'left', 'ctrl+shift+tab'], ['Next tab', 'right', 'ctrl+tab'], ['New tab', 'tab', 'ctrl+t'], ['Close tab', 'tabx', 'ctrl+w']),
  Browser: S(...BROWSER),
  Code: S(['Open file', 'view', 'ctrl+p'], ['Commands', 'bolt', 'ctrl+shift+p'], ['Search all', 'web', 'ctrl+shift+f'], ['Terminal', 'space', 'ctrl+backquote'], ['Side bar', 'left', 'ctrl+b'], ['Save', 'save', 'ctrl+s'], ['Format', 'text', 'shift+alt+f'], ['Comment', 'tasks', 'ctrl+slash'], ['Definition', 'right', 'f12'], ['Go back', 'left', 'alt+left'], ['Rename', 'edit', 'f2'], ['Undo', 'undo', 'ctrl+z'], ['Next editor', 'swap', 'ctrl+tab'], ['Close editor', 'close', 'ctrl+w'], ['Debug', 'play', 'f5']),
  Terminal: S(['Stop command', 'stop', 'ctrl+c'], ['Last command', 'up', 'up'], ['Enter', 'ok', 'enter'], ['Clear', 'close', 'ctrl+l'], ['Complete', 'right', 'tab'], ['New tab', 'tab', 'ctrl+shift+t'], ['Paste', 'paste', 'ctrl+v'], ['Escape', 'undo', 'esc']),
  Explorer: S(['New folder', 'tab', 'ctrl+shift+n'], ['Rename', 'edit', 'f2'], ['Up a folder', 'up', 'alt+up'], ['Back', 'left', 'alt+left'], ['Forward', 'right', 'alt+right'], ['Copy', 'copy', 'ctrl+c'], ['Paste', 'paste', 'ctrl+v'], ['Undo', 'undo', 'ctrl+z'], ['Select all', 'view', 'ctrl+a'], ['Reload', 'reload', 'f5']),
  Discord: S(['Mute', 'micoff', 'ctrl+shift+m'], ['Deafen', 'mute', 'ctrl+shift+d'], ['Find chat', 'view', 'ctrl+k'], ['Escape', 'undo', 'esc']),
};
function profile() {
  const a = st.active; if (!smart || editing || !a) return null;
  const n = a.name.replace('.exe', '');
  if (['brave', 'chrome', 'msedge', 'firefox', 'opera', 'firefox-bin', 'chromium', 'brave-browser', 'microsoft-edge'].includes(n)) return / - YouTube( |$)/.test(a.title) ? 'YouTube' : 'Browser';
  return { cursor: 'Code', code: 'Code', warp: 'Terminal', windowsterminal: 'Terminal', powershell: 'Terminal', cmd: 'Terminal', explorer: 'Explorer', discord: 'Discord',
    'gnome-terminal-server': 'Terminal', kgx: 'Terminal', ptyxis: 'Terminal', konsole: 'Terminal', tilix: 'Terminal', kitty: 'Terminal', alacritty: 'Terminal', ghostty: 'Terminal', nautilus: 'Explorer' }[n] || null;
}
function smartUI() {
  const b = $('#smartBtn'); b.classList.toggle('on', smart); b.setAttribute('aria-pressed', smart); if (!b.firstChild) b.append(svg('bolt'));
  const t = prof ? prof + ' actions' : 'Actions', d = $('#dockB'); if (d.t !== t) { d.t = t; d.replaceChildren(svg('up'), el('span', '', t)); }
  $('#fams').style.display = prof ? 'none' : '';
}
$('#smartBtn').onclick = () => { buzz(8); smart = !smart; put('deckSmart', smart ? '1' : '0'); toast(smart ? 'The toolbar follows the program in front on the PC' : 'Smart actions off'); drawActs(); if (smart) dock(true); };

/* tap and long press; the key shows whether it worked */
function flash(b, r) {
  if (!r || typeof r !== 'object' || !('ok' in r)) return;
  const c = r.ok ? 'good' : 'fail'; b.classList.add(c); buzz(r.ok ? [10, 40, 10] : 60); setTimeout(() => b.classList.remove(c), 600);
}
function bind(b, tap, hold) {
  let t, held = false, x = 0, y = 0;
  b.onclick = async e => { if (held) { held = false; return; } flash(b, await tap(e)); };
  if (!hold) return;
  b.onpointerdown = e => { held = false; x = e.clientX; y = e.clientY; clearTimeout(t); t = setTimeout(() => { held = true; buzz(20); hold(); }, 480); };
  b.onpointermove = e => { if (Math.hypot(e.clientX - x, e.clientY - y) > 10) clearTimeout(t); };
  b.onpointerup = b.onpointercancel = b.onpointerleave = () => clearTimeout(t);
  b.oncontextmenu = e => e.preventDefault();
}
/* a ring of light until the program is up */
const busyK = {};
function setBusy(id, ms) { busyK[id] = Date.now() + ms; markBusy(); setTimeout(markBusy, ms + 50); for (let t = 600; t < ms; t += 700) setTimeout(() => busyK[id] && refresh(), t); }
function markBusy() { $$('#p-deck .key[data-id]').forEach(b => b.classList.toggle('busy', (busyK[b.dataset.id] || 0) > Date.now())); }
function busyDone(id) {
  if (!((busyK[id] || 0) > Date.now())) return; delete busyK[id]; markBusy(); $$(`#p-deck .key[data-id]`).filter(b => b.dataset.id === id).forEach(b => flash(b, { ok: true }));
}
const FAM = {}, FAMS = [['win', 'Windows', 'snip desktop taskview alttab maxi dleft dright taskmgr closewin'], ['edit', 'Edit', 'copy paste undo save space esc'], ['web', 'Browser', 'newtab closetab retab prevtab nexttab reload f11'], ['pow', 'PC', 'lock screenoff sleep restart shutdown cancel'], ['snd', 'Sound', 'play next prev mute mic output timer']];
FAMS.forEach(([f, , l]) => l.split(' ').forEach(id => FAM[id] = f)); FAM.system = 'sys';
const tint = id => window.xTint?.(id) || (colors[id] ? '' : id.startsWith('app:') ? iconCol[id.slice(4)] || 'var(--mist)' : id.startsWith('c:') ? 'var(--sys)' : `var(--${FAM[id] || 'mist'})`);
function live(b, id, it) {
  let n = it.n, i = it.i, s = ''; const a = st.audio || {}, run = id.startsWith('app:') && !!st.running?.includes(id.slice(4));
  b.classList.toggle('run', run || (id === 'system' && !!st.system_running)); if (run || (id === 'system' && st.system_running)) busyDone(id);
  let cut = false, lit = false;
  if (id === 'mic' && a.mic_muted) { n = 'Mic off'; i = 'micoff'; cut = true; }
  if (id === 'mic' && st.audio && a.mic_muted == null) { n = 'No mic'; i = 'micoff'; }
  if (id === 'mute' && a.muted) { n = 'Muted'; i = 'mute'; cut = true; }
  if (b.classList.contains('tg')) lit = !cut && n !== 'No mic';
  if (id === 'system') { n = st.system_running ? 'System is on' : 'Start system'; s = (busyK.system || 0) > Date.now() ? 'Starting…' : st.system_running ? 'Running' : 'Not running'; }
  if (id === 'timer' && st.timer != null) { n = fmt(st.timer); lit = true; }
  if (id === 'play' && st.media?.playing) { n = 'Pause'; i = 'pause'; }
  b.classList.toggle('cut', cut); b.classList.toggle('lit', lit);
  const sig = [n, i, s, it.e, it.img, editing].join('|'); if (b.sig === sig) return; b.sig = sig;
  const x = b.querySelector('.x'); face(b, i, n, it.e, it.img); if (s) b.querySelector('.n').append(el('small', '', s)); if (x) b.append(x);
}
/* two lists: what is on the deck, and what is in the action toolbar. Saved as one list with a mark between them */
const MARK = 'page:~actions', isPage = id => id.startsWith('page:'), pageName = id => id.slice(5);
let bar = [];
function splitDeck(d) {
  const i = d.indexOf(MARK);
  if (i >= 0) { deck = d.slice(0, i); bar = d.slice(i + 1); return; }
  const own = id => isPage(id) || id === 'system' || id.startsWith('app:') || id.startsWith('c:'), rest = [...new Set(d.filter(id => !own(id)))];
  deck = d.filter(own).filter((id, n, l) => !isPage(id) || (n + 1 < l.length && !isPage(l[n + 1])));
  if (deck.filter(isPage).length < 2) deck = deck.filter(id => !isPage(id));
  const first = ['copy', 'paste', 'undo', 'snip', 'desktop'].filter(id => rest.includes(id));
  bar = [...first, ...FAMS.flatMap(([, , l]) => l.split(' ')).filter(id => rest.includes(id) && !first.includes(id))];
}
function groups() {
  const g = []; deck.forEach((id, x) => { if (isPage(id)) g.push({ name: pageName(id), x, keys: [], end: x + 1 }); else { if (!g.length) g.push({ name: 'Main', x: -1, keys: [], end: 0 }); const l = g.at(-1), it = item(id); l.end = x + 1; if (it) l.keys.push({ id, x, it }); } });
  return g.length ? g : [{ name: 'Main', x: -1, keys: [], end: 0 }];
}
function keyFor(list, k) {
  const b = el('button', 'key');
  if (colors[k.id]) b.classList.add('c' + colors[k.id]); else b.style.setProperty('--f', tint(k.id));
  if (k.id === 'system' && list === 'd') b.classList.add('w2');
  b.dataset.id = k.id; b.dataset.l = list; b.dataset.x = k.x;
  if (editing) { const x = el('span', 'x'), i = el('i'); i.append(svg('close')); x.append(i); x.setAttribute('aria-label', 'Remove ' + k.it.n); b.append(x); }
  live(b, k.id, k.it);
  bind(b, e => {
    if (!editing) return item(k.id)?.run();
    if (e.target.closest('.x')) { const l = list === 'b' ? bar : deck; l.splice(k.x, 1); buzz(15); toast(k.it.n + ' removed'); saveDeck(); } else editKey(list, k.x);
  }, !editing && (k.it.hold || (list === 'b' ? () => editKey(list, k.x) : null)));
  return b;
}
/* keys that stay glide to their new place */
function glide(box, draw) {
  const was = new Map($$(box + ' .key[data-id]').map(b => [b.dataset.id, b.getBoundingClientRect()])); draw();
  if (!editing || !was.size || document.body.classList.contains('calm')) return;
  $$(box + ' .key[data-id]').forEach(b => { const o = was.get(b.dataset.id); if (!o) return; const r = b.getBoundingClientRect(), dx = o.left - r.left, dy = o.top - r.top; if (dx || dy) b.animate([{ transform: `translate(${dx}px,${dy}px)` }, { transform: 'none' }], { duration: 180, easing: 'cubic-bezier(.2,.8,.2,1)' }); });
}
let tabsAt = [];
const drawKeys = () => { glide('#keys', drawDeck); glide('#acts', drawActs); };
function drawDeck() {
  const gs = groups(), keys = $('#keys'), sc = keys.scrollLeft, top = keys.scrollTop; let cols = 0, n = 0; tabsAt = [];
  keys.replaceChildren(); keys.classList.toggle('editing', editing);
  gs.forEach(grp => {
    const list = editing || grp.keys.length < 14 ? [...grp.keys, { add: grp.end }] : grp.keys; tabsAt.push(cols);
    if (portrait.matches && gs.length > 1) keys.append(el('div', 'ptitle', grp.name));
    /* 5 by 3 places on each screen, like a Stream Deck (4 across when upright); the system key takes two */
    const per = portrait.matches ? 12 : 15;
    const pages = [[]]; let used = 0;
    list.forEach(k => { const w = k.id === 'system' ? 2 : 1; if (used + w > per) { pages.push([]); used = 0; } pages.at(-1).push(k); used += w; });
    const cells = pages.length > 1 ? per : used;
    pages.forEach(p => {
      const g = el('div', 'kp'); cols++; g.style.setProperty('--r', cells <= per - 5 ? 2 : 3); g.classList.toggle('r3', cells > per - 5);
      p.forEach(k => {
        let b;
        if (k.add != null) { b = el('button', 'key add'); face(b, 'plus', 'Add app'); b.onclick = () => pick('d', null, k.add); } else b = keyFor('d', k);
        b.style.setProperty('--i', n++ % per); g.append(b);
      });
      /* the rest of the grid shows as dark empty keys, like a real Stream Deck */
      const usedC = p.reduce((t, k) => t + (k.id === 'system' ? 2 : 1), 0), cols4 = portrait.matches ? 4 : 5;
      const slots = portrait.matches ? Math.ceil(usedC / 4) * 4 : (cells <= per - 5 ? 2 : 3) * cols4;
      for (let e = usedC; e < slots; e++) g.append(el('i', 'ek'));
      keys.append(g);
    });
  });
  const tabs = $('#tabs'); tabs.replaceChildren();
  if (gs.length > 1 || editing) gs.forEach((grp, gi) => {
    const t = el('button', '', grp.name); tabs.append(t);
    t.onclick = () => { buzz(8); if (editing && t.classList.contains('on')) editPage(gi); else if (portrait.matches) $$('#keys .ptitle')[gi]?.scrollIntoView({ behavior: 'smooth' }); else keys.scrollTo({ left: tabsAt[gi] * (colW()), behavior: 'smooth' }); };
  });
  if (editing) { const t = el('button', 'plus'); t.append(svg('plus')); t.setAttribute('aria-label', 'Add page'); t.onclick = () => askPage(); tabs.append(t); }
  $('#dots').replaceChildren(...(cols > 1 ? [...Array(cols)].map(() => el('i')) : []));
  keys.scrollLeft = sc; keys.scrollTop = top; markDot(); markBusy();
}
function drawActs() {
  prof = profile(); smartUI();
  const box = $('#acts'), sc = box.scrollLeft, same = box.p === prof; box.p = prof; box.replaceChildren();
  if (prof) PROFILES[prof].forEach(it => { const b = el('button', 'key'); b.style.setProperty('--f', 'var(--web)'); face(b, it.i, it.n); bind(b, it.run); box.append(b); });
  else {
    let last = null;
    bar.forEach((id, x) => {
      const it = item(id); if (!it) return; const f = FAM[id] || 'own';
      if (last && last !== f) box.append(el('i', 'gp')); last = f; const b = keyFor('b', { id, x, it }); b.dataset.f = f; box.append(b);
    });
    if (editing || !bar.length) { const b = face(el('button', 'key add'), 'plus', 'Add action'); b.onclick = () => pick('b', null, bar.length); box.append(b); }
  }
  box.scrollLeft = same ? sc : 0;
  const have = FAMS.filter(([f]) => bar.some(id => FAM[id] === f)), sig = have.map(f => f[0]).join(), F = $('#fams');
  if (F.sig !== sig) {
    F.sig = sig; F.replaceChildren(...have.map(([f, name]) => { const b = el('button'); b.style.setProperty('--f', `var(--${f})`); b.append(el('i'), el('span', '', name)); b.setAttribute('aria-label', name + ' actions'); b.onclick = () => jumpTo(f); return b; }));
  }
  markBusy();
}
/* jump to where a group is thickest, not to a single favorite at the start */
function jumpTo(f) {
  buzz(6); const box = $('#acts'), k = [...box.querySelectorAll('.key[data-f]')]; let best = null, len = 0;
  for (let i = 0; i < k.length; i++) if (k[i].dataset.f === f) { let j = i; while (k[j + 1]?.dataset.f === f) j++; if (j - i + 1 > len) { len = j - i + 1; best = k[i]; } i = j; }
  if (best) box.scrollTo({ left: best.offsetLeft - 14, behavior: 'smooth' });
}
function dock(v) { $('#p-deck').classList.toggle('open', v); $('#dockB').setAttribute('aria-expanded', v); put('deckDock', v ? '1' : '0'); }
$('#dockB').onclick = () => { if (dkMoved) return; buzz(12); dock(!$('#p-deck').classList.contains('open')); };
let dkMoved = false;
{ /* swipe up on the bar opens it, swipe down closes it */
  let y = null; const d = $('#dk');
  d.addEventListener('pointerdown', e => { y = e.clientY; dkMoved = false; });
  addEventListener('pointerup', e => { if (y === null) return; const dy = e.clientY - y; y = null; if (Math.abs(dy) > 22) { dkMoved = true; dock(dy < 0); buzz(12); setTimeout(() => dkMoved = false, 60); } });
  addEventListener('pointercancel', () => y = null);
  /* a small tick at both ends of the line */
  const a = $('#acts'); let end = 0; a.addEventListener('scroll', () => { const e = a.scrollLeft <= 1 ? -1 : a.scrollLeft >= a.scrollWidth - a.clientWidth - 1 ? 1 : 0; if (e && e !== end) buzz(4); end = e; }, { passive: true });
  /* mouse: drag or wheel */
  let x = null, l = 0, moved = false;
  a.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse') { x = e.clientX; l = a.scrollLeft; moved = false; } });
  addEventListener('pointermove', e => { if (x === null) return; if (Math.abs(e.clientX - x) > 6) moved = true; if (moved) { a.style.scrollSnapType = 'none'; a.scrollLeft = l - (e.clientX - x); } });
  addEventListener('pointerup', () => { x = null; a.style.scrollSnapType = ''; });
  a.addEventListener('click', e => { if (moved) { e.stopPropagation(); e.preventDefault(); moved = false; } }, true);
  a.addEventListener('wheel', e => { if (!e.deltaX) { e.preventDefault(); a.scrollLeft += e.deltaY; } }, { passive: false });
}
const colW = () => ($('#keys .kp')?.offsetWidth || $('#keys').clientWidth) + 10;
function curCol() { return Math.round($('#keys').scrollLeft / colW()); }
let colWas = 0;
function markDot() {
  const c = curCol(); if (c !== colWas) { colWas = c; buzz(6); } [...$('#dots').children].forEach((d, i) => d.classList.toggle('on', i === c));
  let g = 0; tabsAt.forEach((s, i) => { if (s <= c) g = i; }); $$('#tabs button:not(.plus)').forEach((t, i) => t.classList.toggle('on', i === g));
}
$('#keys').onscroll = markDot;
portrait.addEventListener('change', () => drawKeys());
/* the first page gets a real entry as soon as pages are used */
function namePages() { if (!deck.length || !isPage(deck[0])) deck.unshift('page:Main'); }
async function askPage(gi) {
  const g = gi != null ? groups()[gi] : null, f = el('input'); f.type = 'text'; f.maxLength = 20; f.placeholder = 'Page name, like Work or Games'; f.value = g?.name || '';
  if (!await sheet(g ? 'Rename page' : 'New page', '', f, [['Cancel', false], ['Save', true, 'go']])) return;
  const n = f.value.trim().slice(0, 20); if (!n || 'page:' + n === MARK) return toast('Give the page a name', 1);
  namePages(); if (g) deck[groups()[gi].x] = 'page:' + n; else deck.push('page:' + n);
  await saveDeck(); if (g) return;
  if (portrait.matches) $$('#keys .ptitle').at(-1)?.scrollIntoView(); else { $('#keys').scrollLeft = tabsAt.at(-1) * colW(); markDot(); }
}
async function editPage(gi) {
  const gs = groups(), g = gs[gi];
  const a = await sheet(g.name, g.keys.length + ' keys', null, [...(gs.length > 1 ? [['Delete', 'rm', 'red'], ['Move left', 'l'], ['Move right', 'r']] : []), ['Rename', 'n'], ['Done', null, 'go']]);
  if (a === 'n') return askPage(gi);
  if (a !== 'rm' && a !== 'l' && a !== 'r') return;
  if (a === 'rm' && !await ask('Delete ' + g.name + '?', 'The page and its ' + g.keys.length + ' keys leave the deck. Your own keys stay available under Add app.', 'Delete')) return;
  namePages(); const parts = []; deck.forEach(id => { if (isPage(id)) parts.push([id]); else parts.at(-1).push(id); });
  if (a === 'rm') parts.splice(gi, 1); else { const j = gi + (a === 'l' ? -1 : 1); if (j < 0 || j >= parts.length) return; [parts[gi], parts[j]] = [parts[j], parts[gi]]; }
  deck = parts.flat(); saveDeck();
}
async function saveDeck() { drawKeys(); try { const r = await send('deck_set', { deck: [...deck, MARK, ...bar], colors }); if (!r.ok) toast(r.error, 1); } catch (e) { toast('Not saved: PC not reachable', 1); } }
async function editKey(list, x) {
  const L = list === 'b' ? bar : deck, id = L[x], mine = id.startsWith('c:'), isApp = id.startsWith('app:'), sw = el('div', 'swatches');
  for (let c = 0; c <= 7; c++) { const b = el('button', 'sw c' + c + ((colors[id] || 0) === c ? ' on' : '')); b.setAttribute('aria-label', c ? 'Color ' + c : 'Own color'); b.onclick = () => sheetDone('col' + c); sw.append(b); }
  const a = await sheet(item(id).n, '', sw, [['Remove', 'rm', 'red'], ...(isApp ? [['Delete app', 'del', 'red']] : []), ...(mine ? [['Edit', 'ed']] : []), ['Change', 'ch'], [list === 'b' ? 'Put on deck' : 'Put in toolbar', 'mv'], ['Move left', 'l'], ['Move right', 'r'], ['Done', null, 'go']]);
  if (a === 'rm') { L.splice(x, 1); saveDeck(); }
  else if (a === 'del') {
    const n = id.slice(4), i = apps.findIndex(p => p.name === n);
    if (i < 0 || !await ask('Delete ' + n + '?', 'It leaves Phone Deck and your key lists. The program itself stays on the PC.', 'Delete')) return;
    if ((await act('app_remove', { index: i }))?.ok) { apps.splice(i, 1); deck = deck.filter(k => k !== id); bar = bar.filter(k => k !== id); delete colors[id]; saveDeck(); }
  }
  else if (a === 'mv') { L.splice(x, 1); (list === 'b' ? deck : bar).push(id); await saveDeck(); toast(list === 'b' ? 'Moved to the deck' : 'Moved to the toolbar'); }
  else if (a === 'ch') pick(list, x);
  else if (a === 'ed') { await build(custom.find(c => c.id === id)); if (item(id)) drawKeys(); }
  else if (a?.startsWith?.('col')) { const c = +a.slice(3); if (c) colors[id] = c; else delete colors[id]; await saveDeck(); editKey(list, x); }
  else if (a === 'l' || a === 'r') {
    const vis = L.map((d, i) => i).filter(i => item(L[i])), y = vis[vis.indexOf(x) + (a === 'l' ? -1 : 1)];
    if (y == null) return editKey(list, x);
    [L[x], L[y]] = [L[y], L[x]]; await saveDeck(); editKey(list, y);
  }
}
async function pick(list, x, at) {
  const f = el('div', 'build'), q = el('input'), g = el('div', 'agrid'); q.type = 'text'; q.placeholder = list === 'd' ? 'Search your apps and programs' : 'Search actions'; q.autocapitalize = 'off'; f.append(q, g);
  let names = null;
  const L = list === 'b' ? bar : deck, own = [...apps.map(a => 'app:' + a.name), ...custom.map(c => c.id), ...(window.extraKeys ? extraKeys() : [])], cat = Object.keys(CAT);
  const show = () => {
    const s = q.value.trim().toLowerCase(), hit = n => n.toLowerCase().includes(s), g2 = [];
    const put1 = (icon, n, v, e, im, f1) => { const b = face(el('button', 'key'), icon, n, e, im); if (f1) b.style.setProperty('--f', f1); b.onclick = () => sheetDone(v); g2.push(b); };
    const sec = (title, l) => { l = l.filter(id => item(id) && hit(item(id).n) && !L.includes(id)); if (l.length) { g2.push(el('h4', '', title)); l.forEach(id => { const it = item(id); put1(it.i, it.n, id, it.e, it.img, tint(id)); }); } };
    if (!s) { put1('plus', 'Make your own', 'new'); if (list === 'd') put1('web', 'Website or file', 'man'); }
    if (list === 'd') sec('Your apps and keys', own);
    if (list === 'd' && groups().length > 1) sec('Folders: open a page', groups().map(g => 'go:' + g.name));
    sec('Actions', list === 'd' ? (s ? cat : cat.filter(id => id === 'system')) : cat);
    if (list === 'b') sec('Your apps and keys', own);
    if (list === 'd') {
      const p = (names || []).filter(n => hit(n) && !apps.some(a => a.name === n)).slice(0, s ? 80 : 40);
      if (p.length) { g2.push(el('h4', '', 'Programs on this PC')); p.forEach(n => put1('apps', n, '+' + n, n[0].toUpperCase())); }
      else if (!names) g2.push(el('h4', '', 'Looking for programs on the PC…'));
    }
    if (!g2.length) g2.push(el('h4', '', 'Nothing found'));
    g.replaceChildren(...g2);
  };
  q.oninput = show; show();
  if (list === 'd') api('/api/installed').then(r => { names = r.names; show(); }).catch(() => { names = []; show(); });
  let id = await sheet(list === 'd' ? 'Add to the deck' : 'Add an action', '', f, [['Cancel', null]]);
  if (id === 'new') id = await build();
  if (id === 'man') { const n = await manualApp(); id = n ? 'app:' + n : null; }
  if (id?.[0] === '+') { const n = id.slice(1), r = await act('app_add_installed', { name: n }); if (!r?.ok) return; await reloadApps(); id = 'app:' + n; }
  if (!id) return;
  if (x == null) L.splice(at ?? L.length, 0, id); else L[x] = id;
  await saveDeck(); toast(item(id)?.n + ' added');
}
function goPage(name) {
  const gi = groups().findIndex(g => g.name === name); if (gi < 0) return toast('That page is gone', 1);
  buzz(8);
  if (portrait.matches) $$('#keys .ptitle')[gi]?.scrollIntoView({ behavior: 'smooth' });
  else $('#keys').scrollTo({ left: tabsAt[gi] * colW(), behavior: 'smooth' });
}
async function reloadApps() { try { apps = (await api('/api/apps')).apps; loadIcons(); } catch (e) {} }

{ /* hold and drag to move a key, on the deck and in the toolbar */
  let d = null, timer = null, flip = 0;
  const stop = () => { clearTimeout(timer); d?.ghost?.remove(); $$('#p-deck .drop').forEach(k => k.classList.remove('drop')); if (d?.el) d.el.style.opacity = ''; d = null; };
  ['#keys', '#acts'].forEach(sel => {
    const box = $(sel);
    box.addEventListener('touchstart', e => {
      const b = e.target.closest('.key[data-x]'); stop(); if (!editing || !b || e.touches.length > 1) return; const t = e.touches[0];
      d = { el: b, x: t.clientX, y: t.clientY, live: false };
      timer = setTimeout(() => {
        if (!d) return; d.live = true; buzz(25); const r = b.getBoundingClientRect(), g = b.cloneNode(true); d.dx = d.x - r.left; d.dy = d.y - r.top;
        g.classList.add('ghost'); g.style.width = r.width + 'px'; g.style.height = r.height + 'px'; g.style.left = r.left + 'px'; g.style.top = r.top + 'px'; document.body.append(g); d.ghost = g; b.style.opacity = .3;
      }, 260);
    }, { passive: true });
    box.addEventListener('touchmove', e => {
      if (!d) return; const t = e.touches[0];
      if (!d.live) { if (Math.hypot(t.clientX - d.x, t.clientY - d.y) > 10) stop(); return; }
      if (e.cancelable) e.preventDefault();
      d.ghost.style.left = t.clientX - d.dx + 'px'; d.ghost.style.top = t.clientY - d.dy + 'px';
      const over = document.elementFromPoint(t.clientX, t.clientY)?.closest(sel + ' .key[data-x]'), was = d.over;
      $$('#p-deck .drop').forEach(k => k.classList.remove('drop')); d.over = over && over !== d.el ? over : null; d.over?.classList.add('drop'); if (d.over && d.over !== was) buzz(8);
      const r = box.getBoundingClientRect(), side = portrait.matches && sel === '#keys' ? 0 : t.clientX < r.left + 30 ? -1 : t.clientX > r.right - 30 ? 1 : 0;
      if (side && Date.now() - flip > (sel === '#keys' ? 900 : 260)) { flip = Date.now(); box.scrollBy({ left: side * (sel === '#keys' ? colW() : 170), behavior: 'smooth' }); }
    }, { passive: false });
    const end = e => {
      if (d?.live) {
        if (e.cancelable) e.preventDefault();
        if (e.type === 'touchend' && d.over) { const L = d.el.dataset.l === 'b' ? bar : deck, from = +d.el.dataset.x, to = +d.over.dataset.x, [k] = L.splice(from, 1); L.splice(to, 0, k); stop(); saveDeck(); return; }
      }
      stop();
    };
    box.addEventListener('touchend', end, { passive: false }); box.addEventListener('touchcancel', end, { passive: false });
    box.addEventListener('contextmenu', e => e.preventDefault());
  });
}

/* make-your-own key: a list of steps that run in order */
const KINDS = { keys: ['Press keys', 'ctrl+shift+t'], text: ['Type text', 'Text to type'], url: ['Open website', 'youtube.com'], app: ['Open app', ''], volume: ['Set volume', '0 to 100'], sound: ['Sound or mic', ''], media: ['Music', ''], wait: ['Wait (seconds)', '1'] };
const CHOICE = { sound: [['mute', 'Mute sound'], ['unmute', 'Unmute sound'], ['mic off', 'Mic off'], ['mic on', 'Mic on']], media: [['play', 'Play or pause'], ['next', 'Next song'], ['prev', 'Previous song']] };
async function build(c) {
  const d = { id: c?.id, name: c?.name || '', icon: c?.icon || '', steps: c ? c.steps.map(x => ({ ...x })) : [{ t: 'keys', v: '' }] };
  for (;;) {
    const f = el('div', 'build'), top = el('div', 'bar'), list = el('div', 'steps');
    const inp = (v, ph, fn) => { const i = el('input'); i.type = 'text'; i.value = v; i.placeholder = ph; i.autocapitalize = 'off'; i.oninput = () => fn(i.value); return i; };
    const em = inp(d.icon, 'Emoji', v => d.icon = v); em.style.flex = '0 0 76px'; top.append(inp(d.name, 'Key name', v => d.name = v), em);
    const draw = () => list.replaceChildren(...d.steps.map((st, i) => {
      const r = el('div', 'bar'), sel = el('select');
      Object.entries(KINDS).forEach(([k, [n]]) => { const o = el('option', '', n); o.value = k; o.selected = k === st.t; sel.append(o); });
      sel.onchange = () => { st.t = sel.value; st.v = CHOICE[st.t] ? CHOICE[st.t][0][0] : st.t === 'app' ? apps[0]?.name || '' : st.t === 'wait' ? '1' : ''; draw(); };
      let v;
      if (st.t === 'app') { v = el('select'); v.style.flex = '1'; apps.forEach(a => { const o = el('option', '', a.name); o.selected = a.name === st.v; v.append(o); }); v.onchange = () => st.v = v.value; }
      else if (CHOICE[st.t]) { v = el('select'); v.style.flex = '1'; CHOICE[st.t].forEach(([k, n]) => { const o = el('option', '', n); o.value = k; o.selected = k === st.v; v.append(o); }); v.onchange = () => st.v = v.value; }
      else v = inp(st.v, KINDS[st.t][1], x => st.v = x);
      const x = el('button', 'btn red'); x.append(svg('close')); x.setAttribute('aria-label', 'Remove step'); x.onclick = () => { d.steps.splice(i, 1); draw(); };
      r.append(sel, v, x); return r;
    }));
    draw();
    const add = el('button', 'btn', 'Add step'); add.onclick = () => { if (d.steps.length < 20) { d.steps.push({ t: 'keys', v: '' }); draw(); add.scrollIntoView(); } };
    f.append(top, list, add, el('p', 'hint', 'Keys are joined with +, like ctrl+shift+t. Names: ' + vkeys.filter(k => k.length > 1).join(', ')));
    const a = await sheet(c ? 'Edit key' : 'Make your own key', '', f, [...(c ? [['Delete key', 'del', 'red']] : []), ['Cancel', null], ['Save', 'ok', 'go']]);
    if (a === 'del') {
      if (!await ask('Delete ' + c.name + '?', 'It is removed from your deck for good.', 'Delete')) return null;
      const r = await act('custom_remove', { id: c.id }); if (!r?.ok) return null;
      custom = custom.filter(x => x.id !== c.id); deck = deck.filter(x => x !== c.id); bar = bar.filter(x => x !== c.id); delete colors[c.id]; saveDeck(); return null;
    }
    if (a !== 'ok') return null;
    const r = await act('custom_save', d);
    if (r?.ok) { d.id = r.id; const i = custom.findIndex(x => x.id === r.id); if (i < 0) custom.push(d); else custom[i] = d; return r.id; }
  }
}
$('#editBtn').onclick = () => {
  buzz(15); editing = !editing; if (editing) toast('Tap a key to change it. Hold, then drag, to move it');
  $('#editBtn').classList.toggle('on', editing); $('#editBtn').replaceChildren(svg(editing ? 'ok' : 'edit')); $('#editBtn').setAttribute('aria-label', editing ? 'Done' : 'Edit keys'); drawKeys();
};
['lock', 'screenoff', 'sleep', 'restart', 'shutdown', 'cancel'].forEach(id => { const it = CAT[id], b = face(el('button', 'key' + (it.danger ? ' danger' : '')), it.i, it.n); bind(b, it.run); $('#power').append(b); });
bind($('#kMute'), () => { CAT.mute.run(); }); bind($('#kMic'), () => { buzz(30); CAT.mic.run(); });
$$('[data-keys]').forEach(b => b.onclick = () => act('keys', { combo: b.dataset.keys }));

/* ---------- media ---------- */
[['prev', 'Previous'], ['back10', 'Back 10 seconds'], ['play', 'Play or pause'], ['fwd10', 'Forward 10 seconds'], ['next', 'Next']].forEach(([id, label]) => {
  const b = el('button', id === 'play' ? 'big' : ''), ten = id.endsWith('10'); b.id = 'c-' + id; b.setAttribute('aria-label', label); b.append(svg(id)); if (ten) b.append(el('small', '', '10'));
  b.onclick = () => ten ? jump(id === 'fwd10' ? 10 : -10) : act('media', { cmd: id }); $('#ctl').append(b);
});
const fmt = s => { s = Math.max(0, s | 0); const h = s / 3600 | 0, m = (s % 3600) / 60 | 0, x = String(s % 60).padStart(2, '0'); return h ? h + ':' + String(m).padStart(2, '0') + ':' + x : m + ':' + x; };
const seek = $('#seek'); let sDrag = false, pos = 0, posAt = 0;
const paint = r => r.style.setProperty('--p', (r.value - r.min) / ((r.max - r.min) || 1) * 100 + '%');
const now = () => { const m = st.media; return m ? Math.min(m.duration || 1e9, pos + (m.playing ? (Date.now() - posAt) / 1000 : 0)) : 0; };
function jump(d) {
  const m = st.media; if (!m?.duration) return toast('This player cannot skip', 1);
  const v = Math.max(0, Math.min(m.duration - 1, now() + d)); pos = v; posAt = Date.now(); act('media', { cmd: 'seek', value: v });
}
seek.oninput = () => { sDrag = true; paint(seek); $('#tP').textContent = fmt(seek.value); };
seek.onchange = async () => { pos = +seek.value; posAt = Date.now(); await act('media', { cmd: 'seek', value: pos }); setTimeout(() => sDrag = false, 700); };
function tick() {
  if (document.hidden) return;
  const d = new Date(), c = d.getHours() + ':' + String(d.getMinutes()).padStart(2, '0');
  if ($('#clock').textContent !== c) { txt($('#clock'), c); txt($('#clock2'), c); txt($('#day'), d.toLocaleDateString('en', { weekday: 'long', day: 'numeric', month: 'long' })); }
  cls(document.body, 'night', looks.night && (d.getHours() >= 22 || d.getHours() < 7));
  if (!sDrag && st.media && page === 'deck') { const v = Math.floor(now()); if (+seek.value !== v) { seek.value = v; paint(seek); } txt($('#tP'), fmt(v)); }
}
setInterval(tick, 1000);
const playerName = id => { const n = id.replace(/^.*!/, '').replace(/\.exe$/i, '').split(/[._]/)[0]; return n || id; };
async function choosePlayer() {
  let p; try { p = (await api('/api/players')).players; } catch (e) { return toast('PC not reachable', 1); }
  if (p.length < 2) return toast(p.length ? 'Only one player is open' : 'No player is open');
  const l = el('div', 'plist'); p.forEach(x => { const b = el('button', 'btn' + (x.on ? ' on' : ''), playerName(x.id) + (x.title ? ': ' + x.title : '')); b.onclick = () => sheetDone(x.id); l.append(b); });
  const a = await sheet('Choose what to control', '', l, [['Cancel', null]]); if (a) act('player', { id: a }, 'Now controlling ' + playerName(a));
}
$('#mT').onclick = () => { buzz(8); choosePlayer(); };
/* the main color of a picture: lively, never too bright or too dark */
function mainColor(url, icon) {
  return new Promise(res => {
    const m = new Image(); m.onerror = () => res(null);
    m.onload = () => {
      const c = document.createElement('canvas'), n = c.width = c.height = 24, x = c.getContext('2d'); x.drawImage(m, 0, 0, n, n);
      const d = x.getImageData(0, 0, n, n).data, bins = {};
      for (let i = 0; i < d.length; i += 4) {
        if (d[i + 3] < 120) continue; const r = d[i] / 255, g = d[i + 1] / 255, b = d[i + 2] / 255, hi = Math.max(r, g, b), lo = Math.min(r, g, b), l = (hi + lo) / 2, k = hi - lo, s = k ? k / (1 - Math.abs(2 * l - 1) + .001) : 0;
        if (k < .12 || l < .12 || l > .92) continue; let h = hi === r ? ((g - b) / k + 6) % 6 : hi === g ? (b - r) / k + 2 : (r - g) / k + 4; h *= 60;
        const o = bins[h / 24 | 0] ||= { w: 0, x: 0, y: 0, s: 0 }, w = k; o.w += w; o.x += Math.cos(h * Math.PI / 180) * w; o.y += Math.sin(h * Math.PI / 180) * w; o.s += s * w;
      }
      const o = Object.values(bins).sort((a, b) => b.w - a.w)[0]; if (!o || o.w < 4) return res(icon ? '#c9cfdd' : null);
      const h = (Math.atan2(o.y, o.x) * 180 / Math.PI + 360) % 360, s = Math.max(38, Math.min(icon ? 90 : 62, o.s / o.w * 100)); res(`hsl(${h | 0} ${s | 0}% ${icon ? 70 : 52}%)`);
    }; m.src = url;
  });
}
let artKey = '', artUrl = '', songCol = null;
const ambience = () => document.documentElement.style.setProperty('--amb', looks.song && st.media && songCol || MOODS[mood][1]);
/* the old cover fades out under the new one */
function swap(box, url) { const [a, b] = $$(box + ' > i'), from = a.classList.contains('on') ? a : b, to = from === a ? b : a; from.classList.remove('on'); to.style.backgroundImage = url ? `url("${url}")` : ''; to.classList.toggle('on', !!url); }
async function loadArt(k) {
  artKey = k; let url = '', col = null;
  if (k) {
    await new Promise(r => setTimeout(r, 600)); if (artKey !== k) return;
    try { const r = await raw('/api/art'); if (r.ok) { url = URL.createObjectURL(await r.blob()); col = await mainColor(url); } } catch (e) {}
  }
  if (artKey !== k) { if (url) URL.revokeObjectURL(url); return; }
  const old = artUrl; if (old) setTimeout(() => URL.revokeObjectURL(old), 1500); artUrl = url; songCol = col;
  swap('.cover', url); swap('.now .art', url); ambience();
}

/* ---------- volume ---------- */
/* a fader on any element: o.input while sliding, o.done when let go; o.flat lies down in portrait */
function fader(n, label, o = {}) {
  const min = o.min || 0; let v = 0, p = null;
  n.replaceChildren(el('div', 'lv'), el('div', 'tk'), el('div', 'hd'), el('b', '', '–')); n.setAttribute('role', 'slider'); n.setAttribute('aria-label', label); n.setAttribute('aria-valuemin', min); n.setAttribute('aria-valuemax', 100); n.tabIndex = 0;
  n.set = x => { v = Math.max(min, Math.min(100, Math.round(x))); if (n.getAttribute('aria-valuenow') === String(v)) return; n.style.setProperty('--v', v / 100); n.lastChild.textContent = v; n.setAttribute('aria-valuenow', v); };
  const move = x => { const w = v; n.set(x); if (v === w) return; if (v === min || v === 100) buzz(15); else if ((v / 10 | 0) !== (w / 10 | 0)) buzz(4); o.input?.(v); };
  const at = e => { const r = n.getBoundingClientRect(); move((o.flat && portrait.matches ? (e.clientX - r.left - 10) / (r.width - 20) : 1 - (e.clientY - r.top - 10) / (r.height - 20)) * 100); };
  n.onpointerdown = e => { if (p !== null) return; p = e.pointerId; n.drag = true; n.setPointerCapture(p); buzz(8); at(e); };
  n.onpointermove = e => { if (e.pointerId === p) at(e); };
  n.onpointerup = n.onpointercancel = e => { if (e.pointerId !== p) return; p = null; n.drag = false; o.done?.(v); };
  n.onkeydown = e => { const d = { ArrowUp: 5, ArrowRight: 5, ArrowDown: -5, ArrowLeft: -5 }[e.key]; if (d) { e.preventDefault(); move(v + d); o.done?.(v); } };
  return n;
}
const vs = fader($('#vol'), 'Volume', { flat: 1, input: v => pushVol(v) }); let vBusy = false, vNext = null, mVol = null;
const showVol = v => { if (!vs.drag) vs.set(v); if (mVol && !mVol.drag) mVol.set(v); };
async function pushVol(v) { vNext = v; if (vBusy) return; vBusy = true; while (vNext !== null) { const x = vNext; vNext = null; try { await send('volume', { value: x }); } catch (e) { break; } } vBusy = false; }

/* ---------- status ---------- */
let lost = 0, waved = false, seq = 0, webV = 0, timerDone = null;
$('#upd').onclick = () => location.reload();
$('#tmr').onclick = $('#tmrBtn').onclick = () => askTimer();
async function refresh() {
  if (!KEY) return; const me = ++seq;
  try {
    const s = await api('/api/status?a=' + alertSeen); if (me !== seq) return;
    s.media = s.media && s.media.title !== undefined ? s.media : null; st = s;
    cls($('#dot'), 'on', 1); txt($('#host'), s.host); txt($('#conn'), 'Connected to ' + s.host); lost = 0;
    const back = document.body.classList.contains('off'); cls(document.body, 'off', 0);
    if (back || !waved) { waved = true; $('#p-deck').classList.add('boot'); setTimeout(() => $('#p-deck').classList.remove('boot'), 1100); if (back) toast('Connected again' + (Date.now() - lostAt > 60000 ? ' after ' + Math.round((Date.now() - lostAt) / 60000) + ' min' : '')); }
    const x = s.stats, a = s.audio, m = s.media;
    const vit = (id, v, t) => { prop($('#' + id), '--v', v / 100); txt($('#' + id + ' b'), t); };
    vit('vCpu', x.cpu, Math.round(x.cpu) + '%'); vit('vRam', x.ram, Math.round(x.ram) + '%'); if ($('#vBat').style.display !== (x.battery != null ? '' : 'none')) $('#vBat').style.display = x.battery != null ? '' : 'none'; if (x.battery != null) vit('vBat', x.battery, x.battery + '%'); $('#vBat').classList.toggle('chg', !!x.plugged);
    const low = x.battery != null && !x.plugged && x.battery <= 20; $('#vBat').classList.toggle('low', low);
    if (a.volume != null && !vBusy) showVol(a.volume); cls(vs, 'muted', a.muted); cls(document.body, 'micoff', a.mic_muted);
    live($('#kMute'), 'mute', CAT.mute); live($('#kMic'), 'mic', CAT.mic);
    const N = $('#now'), was = N.classList.contains('mus'); N.classList.toggle('mus', !!m); N.classList.toggle('playing', !!m?.playing); if (was !== !!m) ambience();
    if (m) { const t = m.title || 'Unknown'; if ($('#mTt').textContent !== t) { $('#mTt').textContent = t; if (was) $('#mTt').animate([{ transform: 'translateX(8px)', opacity: 0 }, { transform: 'none', opacity: 1 }], 300); } txt($('#mA'), m.artist || m.app); }
    { const pb = $('#c-play'), ic = m?.playing ? 'pause' : 'play'; if (pb.dataset.ic !== ic) { pb.dataset.ic = ic; pb.replaceChildren(svg(ic)); } }
    if (m) { if (!sDrag) { pos = m.position; posAt = Date.now(); seek.max = Math.max(1, Math.round(m.duration)); } txt($('#tD'), fmt(m.duration)); }
    else if ($('#tD').textContent !== '0:00' || +seek.value) { seek.value = 0; paint(seek); txt($('#tP'), '0:00'); txt($('#tD'), '0:00'); }
    if (seek.disabled !== !m?.duration) seek.disabled = !m?.duration; tick();
    if (webV && s.web && s.web !== webV) $('#upd').style.display = ''; webV = webV || s.web;
    txt($('#tmr'), s.timer != null ? fmt(s.timer) : '');
    if (timerDone != null && s.timer_done > timerDone) { buzz([400, 200, 400, 200, 400]); sheet('Time is up', '', null, [['OK', 1, 'go']]); }
    timerDone = s.timer_done ?? null;
    gotAlerts(s);
    const k = m ? m.title + '|' + m.artist : ''; if (k !== artKey) loadArt(k);
    if (profile() !== prof) drawActs();
    $$('#p-deck .key[data-id]').forEach(b => { const it = item(b.dataset.id); if (it) live(b, b.dataset.id, it); });
  } catch (e) { if (me === seq && e.message !== 'key' && ++lost > 1) { $('#dot').classList.remove('on'); if (!document.body.classList.contains('off')) { document.body.classList.add('off'); lostAt = Date.now(); if (alertsOn.net) { buzz([300, 150, 300, 150, 300]); remember({ kind: 'net', title: 'Lost the connection to the PC', body: 'The phone or the PC left the Wi-Fi.', at: Date.now() / 1000 }); } else buzz(40); } $('#host').textContent = 'Not connected'; $('#conn').textContent = 'Not connected'; $('#lost').textContent = 'Looking for your PC… Same Wi-Fi or hotspot?'; window.DeckApp?.lost(); } }
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) { refresh(); if (document.fullscreenElement) navigator.wakeLock?.request('screen').catch(() => {}); } });
addEventListener('resize', markDot);

/* ---------- apps ---------- */
async function boot() {
  if (!KEY) return $('#login').classList.add('on');
  try { const r = await api('/api/apps'); apps = r.apps; custom = r.custom || []; colors = r.colors || {}; vkeys = r.keys || []; splitDeck(r.deck || DEF);
    if (!r.keys) sheet('Restart the PC server', 'The PC is running an older version. Close the Phone Deck window on the PC and run start-deck.bat (start-deck.sh on Linux) again, then reload this page.', null, [['Reload', 1, 'go']]).then(() => location.reload());
    loadIcons(); drawKeys(); if (get('deckDock') === '1') dock(true); refresh(); }
  catch (e) { if (e.message !== 'key') setTimeout(boot, 3000); }
}
async function loadIcons() {
  await Promise.all(apps.map(async a => {
    if (a.name in icons) return; icons[a.name] = '';
    try { const r = await raw('/api/icon?name=' + encodeURIComponent(a.name)); if (r.ok) { icons[a.name] = URL.createObjectURL(await r.blob()); iconCol[a.name] = await mainColor(icons[a.name], 1); } } catch (e) { delete icons[a.name]; }
  }));
  drawKeys();
}
async function manualApp() {
  const f = el('div', 'two');
  const [n, c, i] = ['Name', 'Website or .exe path', 'Emoji (optional)'].map(p => { const x = el('input'); x.type = 'text'; x.placeholder = p; f.append(x); return x; });
  if (await sheet('Add a website or file', '', f, [['Cancel', false], ['Add', true, 'go']])) { const r = await act('app_add', { name: n.value, cmd: c.value, icon: i.value }); if (r?.ok) { await reloadApps(); return n.value.trim(); } }
}
$('#urlGo').onclick = () => act('open_url', { url: $('#url').value }, 'Opened on the PC');

/* ---------- mixer ---------- */
let mDrag = false; const chs = new Map();
function channel(id, name, o) {
  const c = el('div', 'ch'), s = fader(el('div', 'slot'), name + ' level', o), b = el('button', 'key tg'); c.append(el('span', '', name), s, b); c.fd = s; c.b = b; chs.set(id, c); return c;
}
const throttle = f => { let t = 0; return v => { if (Date.now() - t > 70) { t = Date.now(); f(v); } }; };
function btnState(b, muted, what) { b.classList.toggle('cut', muted); b.classList.toggle('lit', !muted); b.replaceChildren(el('span', 'i')); b.firstChild.append(svg(muted ? 'mute' : 'vol')); b.setAttribute('aria-label', (muted ? 'Unmute ' : 'Mute ') + what); }
async function loadMix() {
  const g = $('#mix'); let d;
  try { d = await api('/api/mixer'); } catch (e) { chs.clear(); mVol = null; return g.replaceChildren(el('div', 'empty', 'PC not reachable')); }
  if (mDrag || page !== 'mix') return;
  const dv = $('#devs'); dv.replaceChildren(); if (d.devices?.out.length > 1) dv.append(deviceChip('vol', 'Sound output', d.devices.out)); if (d.devices?.in.length > 1) dv.append(deviceChip('mic', 'Microphone', d.devices.in));
  const want = [], a = st.audio || {};
  let m = chs.get('*') || channel('*', 'Master', { input: v => { vs.set(v); pushVol(v); } }); mVol = m.fd; want.push(m);
  if (a.volume != null && !m.fd.drag && !vBusy) m.fd.set(a.volume); m.fd.classList.toggle('muted', !!a.muted); btnState(m.b, !!a.muted, 'everything'); m.b.onclick = async () => { await act('mute'); await refresh(); loadMix(); };
  d.apps.forEach(x => {
    const base = x.name.replace(/\.exe$/i, ''), nice = base[0].toUpperCase() + base.slice(1);
    const c = chs.get(x.name) || channel(x.name, nice, { input: throttle(v => send('app_volume', { name: x.name, value: v }).catch(() => {})), done: v => act('app_volume', { name: x.name, value: v }) });
    if (!c.fd.drag) c.fd.set(x.volume); c.fd.classList.toggle('muted', x.muted); btnState(c.b, x.muted, nice);
    c.b.onclick = async () => { await act('app_mute', { name: x.name, mute: !x.muted }); loadMix(); }; want.push(c);
  });
  if (d.brightness != null) {
    const c = chs.get('*sun') || channel('*sun', 'Brightness', { min: 5, done: v => act('brightness', { value: v }) }); if (!c.b.firstChild) { c.b.append(el('span', 'i')); c.b.firstChild.append(svg('sun')); c.b.setAttribute('aria-label', 'Full brightness'); c.b.onclick = async () => { await act('brightness', { value: 100 }); loadMix(); }; }
    if (!c.fd.drag) c.fd.set(d.brightness); want.push(c);
  }
  for (const [id, c] of chs) if (!want.includes(c)) chs.delete(id);
  if (want.length !== g.children.length || want.some((c, i) => g.children[i] !== c)) g.replaceChildren(...want);
}
setInterval(() => { if (page === 'mix' && !document.hidden && !mDrag && ![...chs.values()].some(c => c.fd.drag)) loadMix(); }, 3000);

/* ---------- tasks ---------- */
const rate = b => b >= 1048576 ? (b / 1048576).toFixed(1) + ' MB/s' : b >= 1024 ? Math.round(b / 1024) + ' KB/s' : Math.round(b) + ' B/s';
const pct = v => Math.round(v) + '%';
function spark(vals, max, fmtV) {
  const NS = 'http://www.w3.org/2000/svg', W = 300, H = 56, N = 60, s = document.createElementNS(NS, 'svg'), mk = (t, a) => { const n = document.createElementNS(NS, t); for (const k in a) n.setAttribute(k, a[k]); s.append(n); return n; };
  s.setAttribute('viewBox', `0 0 ${W} ${H}`); s.setAttribute('preserveAspectRatio', 'none'); s.setAttribute('class', 'spark');
  const X = i => W - (vals.length - 1 - i) * W / (N - 1), Y = v => H - 2 - v / max * (H - 6), pts = vals.map((v, i) => X(i).toFixed(1) + ' ' + Y(v).toFixed(1));
  mk('path', { d: `M0 ${H - 1}H${W}`, class: 'base' });
  if (pts.length > 1) { mk('path', { d: `M${X(0)} ${H}L${pts.join('L')}L${W} ${H}Z`, class: 'fill' }); mk('path', { d: 'M' + pts.join('L'), class: 'line' }); }
  const hair = mk('path', { d: '', class: 'hair' });
  return { s, at: (clientX) => { const r = s.getBoundingClientRect(), i = Math.max(0, Math.min(vals.length - 1, Math.round(vals.length - 1 - (r.right - clientX) / r.width * (N - 1)))); hair.setAttribute('d', `M${X(i)} 0V${H}`); return `${fmtV(vals[i])}, ${vals.length - 1 - i} s ago`; }, off: () => hair.setAttribute('d', '') };
}
let monHold = false;
async function loadMon() {
  const g = $('#mon'); let d; try { d = await api('/api/monitor'); } catch (e) { return g.replaceChildren(el('div', 'empty', 'PC not reachable')); }
  if (monHold || page !== 'tasks') return;
  if (!d.hist.length) return g.replaceChildren(el('div', 'empty', 'Measuring…'));
  const last = d.hist.at(-1), box = (title, value, sub) => { const p = el('div', 'tile'), h = el('div', 'th'); h.append(el('span', '', title), el('b', '', value)); p.append(h); if (sub) p.append(el('small', '', sub)); return p; };
  const chart = (title, i, max, f, sub) => {
    const v = d.hist.map(r => r[i]), p = box(title, f(last[i]), sub), b = p.querySelector('b'), c = spark(v, max || Math.max(10240, ...v) * 1.1, f); p.append(c.s);
    c.s.onpointerdown = c.s.onpointermove = e => { if (e.type === 'pointermove' && e.pointerType === 'touch' && !monHold) return; monHold = true; b.textContent = c.at(e.clientX); };
    c.s.onpointerup = c.s.onpointerleave = c.s.onpointercancel = () => { monHold = false; b.textContent = f(last[i]); c.off(); }; return p;
  };
  const cores = box('Processor cores', d.cores.length + ''), bars = el('div', 'cores');
  d.cores.forEach((v, i) => { const c = el('div', 'core'), f = el('i'), t = el('span', '', Math.round(v)); f.style.height = Math.max(2, v) + '%'; c.title = `Core ${i + 1}: ${pct(v)}`; const w = el('div', 'cw'); w.append(f); c.append(w, t); bars.append(c); }); cores.append(bars);
  const disk = box('Disks', 'On for ' + (d.uptime_h >= 48 ? Math.round(d.uptime_h / 24) + ' days' : d.uptime_h + ' h'));
  d.disks.forEach(x => { const r = el('div', 'disk'), tr = el('div', 'track'), f = el('i'); f.style.width = (1 - x.free / Math.max(1, x.total)) * 100 + '%'; tr.append(f); r.append(el('span', '', x.name), tr, el('span', '', x.free + ' GB free')); disk.append(r); });
  g.replaceChildren(chart('Processor', 0, 100, pct), chart('Memory', 1, 100, pct, `${d.ram_used} of ${d.ram_total} GB`), chart('Download', 2, 0, rate), chart('Upload', 3, 0, rate), cores, disk);
}
setInterval(() => { if (page === 'tasks' && !document.hidden && !monHold) loadMon(); }, 1000);
let tt = 'windows';
$$('[data-tt]').forEach(b => b.onclick = () => { tt = b.dataset.tt; $$('[data-tt]').forEach(x => x.classList.toggle('on', x === b)); loadTasks(); });
$('#tRef').onclick = () => { buzz(8); loadTasks(); };
async function loadTasks() {
  loadMon(); const want = tt;
  const g = $('#tasks'); let d;
  try { d = await api('/api/tasks'); } catch (e) { return g.replaceChildren(el('div', 'empty', 'PC not reachable')); }
  if (tt !== want) return;
  g.replaceChildren(); const w = tt === 'windows', list = d[tt];
  if (!list.length) { const e = el('div', 'empty', 'No windows open'), b = el('button', 'btn', 'Open an app'); b.onclick = () => go('deck'); e.append(b); g.append(e); }
  list.forEach((t, ti) => {
    const r = el('div', 'row'), m = el('div', 'm'); r.style.animationDelay = Math.min(ti, 8) * 22 + 'ms';
    m.append(el('b', '', w ? t.title : t.name), el('small', '', w ? t.name + ', ' + t.mem_mb + ' MB' : t.mem_mb + ' MB, ' + t.count + (t.count > 1 ? ' processes' : ' process'))); r.append(m);
    const btn = (l, c, f) => { const b = el('button', 'btn ' + c, l); b.onclick = () => f(b); r.append(b); };
    if (w) { btn('Show', '', () => act('focus', { hwnd: t.hwnd })); btn('Close', '', () => { act('close', { hwnd: t.hwnd }); setTimeout(loadTasks, 900); }); }
    /* a second tap on the same place ends it */
    btn('End', 'red', async b => {
      if (!b.classList.contains('sure')) { buzz(15); b.classList.add('sure'); b.textContent = 'Sure?'; b.title = 'Unsaved work is lost'; setTimeout(() => { b.classList.remove('sure'); b.textContent = 'End'; }, 2600); return; }
      const x = await act('end_task', w ? { pid: t.pid } : { name: t.name }); if (x?.ok) { toast('Ended ' + t.name); r.classList.add('gone'); } setTimeout(loadTasks, 800);
    });
    g.append(r);
  });
}

/* ---------- mouse ---------- */
let acc = { x: 0, y: 0, s: 0, z: 0 }, busy = false;
/* one finger moves, tap clicks, tap then drag holds the button; two fingers scroll or pinch; three fingers switch windows */
function touchArea(node, m) {
  const on = (t, f) => node.addEventListener(t, f, { passive: false });
  let last = null, moved = 0, t0 = 0, n = 0, gap = 0, mid = null, kind = '', lastTap = 0, drag = false, armed = false, sx = 0, sy = 0, fired = false;
  const two = e => { const [a, b] = e.targetTouches; return { d: Math.hypot(a.clientX - b.clientX, a.clientY - b.clientY), x: (a.clientX + b.clientX) / 2, y: (a.clientY + b.clientY) / 2 }; };
  let chain = Promise.resolve(); const btn = v => { chain = chain.then(() => send('button', { button: 'left', down: v })).catch(() => {}); };
  on('touchstart', e => {
    e.preventDefault(); const t = e.targetTouches[0], k = e.targetTouches.length;
    if (k === 1) { moved = 0; t0 = Date.now(); n = 0; kind = ''; fired = false; drag = false; armed = m === 'move' && Date.now() - lastTap < 280; sx = t.clientX; sy = t.clientY; }
    n = Math.max(n, k); last = { x: t.clientX, y: t.clientY }; if (k === 2) { mid = two(e); gap = mid.d; } if (k === 3) { sx = t.clientX; sy = t.clientY; }
  });
  on('touchmove', e => {
    e.preventDefault(); const t = e.targetTouches[0]; if (!last) { last = { x: t.clientX, y: t.clientY }; return; }
    const dx = t.clientX - last.x, dy = t.clientY - last.y; last = { x: t.clientX, y: t.clientY }; moved += Math.abs(dx) + Math.abs(dy);
    if (m === 'scroll') acc.s += dy * 6;
    else if (n >= 3) {
      const X = t.clientX - sx, Y = t.clientY - sy;
      if (!fired && Math.max(Math.abs(X), Math.abs(Y)) > 55) { fired = true; act('keys', { combo: Math.abs(X) > Math.abs(Y) ? (X > 0 ? 'alt+tab' : 'alt+shift+tab') : Y < 0 ? 'win+tab' : 'win+d' }); }
    } else if (n === 2) {
      if (e.targetTouches.length < 2) return; const p = two(e);
      if (!kind) { if (Math.abs(p.d - gap) > 34) { kind = 'zoom'; mid = p; } else if (Math.hypot(p.x - mid.x, p.y - mid.y) > 10) { kind = 'scroll'; mid = p; } }
      else if (kind === 'zoom') { acc.z += (p.d - mid.d) * 3; mid = p; } else { acc.s += (p.y - mid.y) * 6; mid = p; }
    } else {
      if (armed && !drag && moved > 6) { drag = true; buzz(15); btn(true); }
      const g = (Math.hypot(dx, dy) > 12 ? 3.6 : 2) * $('#spd').value / 100; acc.x += dx * g; acc.y += dy * g;
    }
    flush();
  });
  const end = e => {
    e.preventDefault(); last = null; if (e.targetTouches.length) return;
    if (drag) { drag = false; btn(false); }
    else if (e.type === 'touchend' && moved < 8 && Date.now() - t0 < 250 && m === 'move' && n < 3) { buzz(10); const button = n > 1 ? 'right' : 'left'; chain = chain.then(() => send('click', { button })).catch(() => {}); lastTap = n === 1 ? Date.now() : 0; }
    n = 0;
  };
  on('touchend', end); on('touchcancel', end);
  document.addEventListener('visibilitychange', () => { if (document.hidden && drag) { drag = false; btn(false); } });
}
$('#pad').addEventListener('touchstart', () => $('#pad').classList.add('used'), { passive: true, once: true }); touchArea($('#pad'), 'move'); touchArea($('#strip'), 'scroll');
async function flush() {
  if (busy) return; busy = true;
  try {
    while (Math.abs(acc.x) >= 1 || Math.abs(acc.y) >= 1 || Math.abs(acc.s) >= 40 || Math.abs(acc.z) >= 60) {
      const x = Math.trunc(acc.x), y = Math.trunc(acc.y), s = Math.trunc(acc.s / 40) * 40, z = Math.trunc(acc.z / 60) * 60; acc.x -= x; acc.y -= y; acc.s -= s; acc.z -= z;
      if (x || y) await send('mouse', { dx: x, dy: y }); if (s) await send('scroll', { dy: s }); if (z) await send('zoom', { dy: z }); if (iOk) await new Promise(requestAnimationFrame);
    }
  } catch (e) { acc = { x: 0, y: 0, s: 0, z: 0 }; }
  busy = false;
}
$$('[data-hold]').forEach(b => {
  let d = false, chain = Promise.resolve();
  const set = v => { if (v === d) return; d = v; b.classList.toggle('on', v); chain = chain.then(() => send('button', { button: b.dataset.hold, down: v })).catch(() => {}); };
  b.onpointerdown = e => { b.setPointerCapture(e.pointerId); buzz(10); set(true); };
  b.onpointerup = b.onpointercancel = b.onlostpointercapture = () => set(false);
  b.oncontextmenu = e => e.preventDefault();
  document.addEventListener('visibilitychange', () => { if (document.hidden) set(false); });
});
$('#typeGo').onclick = async () => { if (liveType.on) return; const t = $('#type').value; if (t && (await act('type', { text: t }))?.ok) $('#type').value = ''; };

/* ---------- clipboard ---------- */
$('#clipSend').onclick = () => act('clip_set', { text: $('#clip').value }, 'Copied on the PC');
$('#clipGet').onclick = async () => {
  const r = await act('clip_get'); if (!r?.ok) return; $('#clip').value = r.text;
  try { await navigator.clipboard.writeText(r.text); toast('Copied to the phone'); } catch (e) { toast('Loaded. Long-press the text to copy it'); }
};

/* ---------- timer ---------- */
async function askTimer() {
  const g = el('div', 'agrid'); [5, 10, 15, 25, 45, 60].forEach(m => { const b = el('button', 'key', m + ' min'); b.onclick = () => sheetDone(m); g.append(b); });
  const m = await sheet('Timer', st.timer != null ? fmt(st.timer) + ' left' : 'Your phone buzzes and the PC makes a sound when it ends.', g, [...(st.timer != null ? [['Stop timer', 'stop', 'red']] : []), ['Cancel', null]]);
  if (m === 'stop') act('timer', { minutes: 0 }, 'Timer stopped'); else if (m) act('timer', { minutes: m }, m + ' minutes started');
}

/* ---------- sound output and input ---------- */
async function nextOutput() {
  let d; try { d = (await api('/api/mixer')).devices.out; } catch (e) { return toast('PC not reachable', 1); }
  if (d.length < 2) return toast('Only one sound output is connected');
  const n = d[(d.findIndex(x => x.on) + 1) % d.length]; act('audio_device', { id: n.id }, n.name);
}
function deviceChip(icon, title, list) {
  const c = el('label', 'chip'), s = el('select'); s.setAttribute('aria-label', title); c.append(svg(icon), s);
  list.forEach(d => { const o = el('option', '', d.name); o.value = d.id; o.selected = d.on; s.append(o); });
  s.onfocus = () => mDrag = true; s.onblur = () => mDrag = false;
  s.onchange = async () => { await act('audio_device', { id: s.value }, 'Switched'); s.blur(); mDrag = false; };
  return c;
}

/* ---------- screen: the phone is a touchscreen for the PC ---------- */
const view = { x: 0, y: 0, z: 1 }, img = $('#scr'); let scrOn = false, scrUrl = '', panning = false;
/* left/top are fractions of the whole screen; the server wants fractions of the free range */
function place(l, t) { const f = 1 - 1 / view.z, c = v => f ? Math.max(0, Math.min(1, v / f)) : 0; view.x = c(l); view.y = c(t); layVideo(); }
function zoomTo(z) {
  const f = 1 - 1 / view.z, cx = view.x * f + .5 / view.z, cy = view.y * f + .5 / view.z;
  view.z = z; place(cx - .5 / z, cy - .5 / z); if (z === 1) setPan(false); face($('#zBtn'), 'zoom', z + 'x'); $('#panBtn').disabled = z === 1;
}
function setPan(v) { panning = v; $('#panBtn').classList.toggle('on', v); }
$('#zBtn').onclick = () => { buzz(8); zoomTo(view.z % 3 + 1); if (view.z === 2) toast('Use Move to slide the zoomed picture'); };
face($('#zBtn'), 'zoom', '1x'); face($('#panBtn'), 'hand', 'Move'); $('#panBtn').disabled = true;
$('#panBtn').onclick = () => { buzz(8); setPan(!panning); };
face($('#immBtn'), 'full', 'Full'); $('#immBtn').onclick = () => { buzz(8); imm(!$('#app').classList.contains('imm')); };
function imm(v) {
  $('#app').classList.toggle('imm', v); $('#immBtn').classList.toggle('on', v); if (v && !document.fullscreenElement) horizontal(); wakeSide();
  /* the phone's video player can lose the picture when its size changes, and stays black until the PC sends a whole picture
     (rare on a still screen): restart the stream once the new size has settled */
  clearTimeout(imm.t); imm.t = setTimeout(() => { if (isLive) vidRestart(); }, 450);
}
/* in full view the buttons fade; a touch beside the picture brings them back */
let sideT; function wakeSide() { const s = $('#scrSide'); s.classList.remove('faded'); clearTimeout(sideT); sideT = setTimeout(() => s.classList.add('faded'), 3000); }
$('#scrSide').addEventListener('pointerdown', wakeSide);
const SID = Math.random().toString(36).slice(2, 10); let lastSeq = 0, scale = 1, slow = 0, shown = 0, fresh = true;
async function screenLoop() {
  if (scrOn) return; scrOn = true;
  while (page === 'screen') {
    if (document.hidden) { await new Promise(r => setTimeout(r, 300)); continue; }
    if (!light && window.MediaSource && vFail < 2 && await fastLink()) { if (await liveVideo()) vFail = 0; else vFail++; }
    else { fresh = true; lastSeq = 0; await Promise.all([screenWorker(), screenWorker()]); }
    await new Promise(r => setTimeout(r, 200));
  }
  scrOn = false;
}
/* ---------- live video (H.264); falls back to single pictures when it cannot play ---------- */
const vid = $('#vid'), box = $('#scrBox'); let vFail = 0, isLive = false, cur = [0, 0, 0], lagMs = 0;
let vidRestart = () => {};
/* video only on a quick link; on a slow one it would choke the whole deck */
async function fastLink() {
  const t = [];
  for (let i = 0; i < 5 && page === 'screen'; i++) { const a = performance.now(); try { await (await fetch('/manifest.webmanifest?t=' + a, { cache: 'no-store' })).text(); t.push(performance.now() - a); } catch (e) { return false; } }
  if (t.sort((a, b) => a - b)[t.length >> 1] < 70) return true;
  vFail = 9; toast('Slow connection: using the light screen'); return false;
}
let light = get('deckLight') === '1';
function setLight(v) { light = v; face($('#vidBtn'), 'pc', v ? 'Light' : 'Smooth'); $('#vidBtn').classList.toggle('on', !v); }
setLight(light);
$('#vidBtn').onclick = () => { buzz(8); setLight(!light); put('deckLight', light ? '1' : '0'); vFail = 0; toast(light ? 'Light: fewer pictures, less data' : 'Smooth: video up to 60 fps'); };
function liveVideo() {
  return new Promise(done => {
    const ms = new MediaSource(), url = URL.createObjectURL(ms), q = [], ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws/video`), born = Date.now();
    let sb = null, got = 0, worked = false, over = false, inApp = 0, last = Date.now(), jumped = 0, broke = false;
    ws.binaryType = 'arraybuffer'; vid.src = url;
    const end = () => {
      if (over) return; over = true; clearInterval(tick); ws.onmessage = ws.onclose = null; ws.close(); isLive = false; box.classList.remove('live');
      vid.onerror = null; vid.removeAttribute('src'); vid.load(); URL.revokeObjectURL(url); done(worked && !broke);
    };
    const no = () => { vFail = 9; broke = true; end(); };
    vidRestart = () => { if (!over) { worked = true; end(); } };   /* start again: a new stream begins with a whole picture */
    const pump = () => {
      if (over || !sb || sb.updating || !q.length) return;
      const a = q.splice(0); inApp = a.filter(x => !x.init).length;
      const buf = new Uint8Array(a.reduce((n, x) => n + x.d.byteLength, 0)); let o = 0; a.forEach(x => { buf.set(new Uint8Array(x.d), o); o += x.d.byteLength; });
      try { sb.appendBuffer(buf); } catch (e) { end(); }
    };
    const appended = () => {
      if (over) return; if (inApp && ws.readyState === 1) ws.send('a' + inApp); inApp = 0;
      const b = sb.buffered, n = b.length;
      if (n) {
        const z = b.end(n - 1), lag = z - vid.currentTime; lagMs = Math.round(lag * 1000);
        if ((vid.currentTime < b.start(n - 1) || lag > .45) && Date.now() - jumped > 400) { jumped = Date.now(); vid.currentTime = Math.max(b.start(n - 1), z - .03); }
        const rate = lag > .25 ? 1.5 : lag > .15 ? 1.1 : lag > .115 ? 1.05 : 1; if (vid.playbackRate !== rate) vid.playbackRate = rate;
        if (vid.paused) vid.play().catch(() => {});
        if (!q.length && vid.currentTime - b.start(0) > 20) { try { sb.remove(0, vid.currentTime - 8); return; } catch (e) {} }
      }
      pump();
    };
    const first = () => { if (got++) return; worked = isLive = true; box.classList.add('live'); $('#scrMsg').textContent = ''; layVideo(); };
    ws.onopen = () => ws.send(JSON.stringify({ k: KEY }));
    ws.onclose = end; vid.onerror = end;
    ws.onmessage = async e => {
      last = Date.now();
      if (typeof e.data === 'string') { const m = JSON.parse(e.data); if (m.err === 'switch') { worked = true; return end(); } if (m.err) { if (m.err === 'slow') toast('Slow connection: using the light screen'); no(); } return; }
      const u = new Uint8Array(e.data), init = u[4] === 0x66 && u[5] === 0x74;
      q.push({ d: e.data, init }); /* before any await, so the order stays */
      if (init && !sb) {
        const i = u.findIndex((x, k) => x === 0x61 && u[k + 1] === 0x76 && u[k + 2] === 0x63 && u[k + 3] === 0x43);
        const type = 'video/mp4; codecs="avc1.' + [5, 6, 7].map(k => (u[i + k] || 0).toString(16).padStart(2, '0')).join('') + '"';
        if (i < 0 || !MediaSource.isTypeSupported(type)) return no();
        if (ms.readyState !== 'open') await new Promise(r => ms.addEventListener('sourceopen', r, { once: true }));
        if (over) return;
        try { sb = ms.addSourceBuffer(type); sb.mode = 'sequence'; } catch (x) { return no(); }
        sb.onupdateend = appended;
      }
      pump();
    };
    const seen = () => { if (over) return; shown++; first(); vid.requestVideoFrameCallback(seen); };
    if (vid.requestVideoFrameCallback) vid.requestVideoFrameCallback(seen); else vid.onplaying = first;
    const tick = setInterval(() => {
      if (page !== 'screen' || document.hidden || light) { worked = true; end(); }
      else if (Date.now() - last > 7000 || (!got && Date.now() - born > 9000)) end();
    }, 250);
  });
}
/* the video always holds the whole screen; zoom and move happen on the phone, so they are instant */
function layVideo() {
  if (!isLive) return;
  const w = box.clientWidth, h = box.clientHeight, vw = vid.videoWidth || 16, vh = vid.videoHeight || 9, k = Math.min(w / vw, h / vh), s = $('#vidWrap').style;
  s.width = vw * k + 'px'; s.height = vh * k + 'px'; s.left = (w - vw * k) / 2 + 'px'; s.top = (h - vh * k) / 2 + 'px';
  const f = view.z - 1; vid.style.transform = `translate(${-view.x * f * 100}%,${-view.y * f * 100}%) scale(${view.z})`;
  pointerAt(cur);
}
new ResizeObserver(layVideo).observe(box); vid.addEventListener('resize', layVideo);
const CUR = {
  1: ['M4 2v16l4.500-4 2.800 6.500 2.700-1.200-2.800-6.300H17z', 4, 2],
  2: ['M8 3h3l1 1 1-1h3v2h-2.500l-.5.500v13l.5.500H16v2h-3l-1-1-1 1H8v-2h2.500l.5-.5v-13l-.5-.5H8z', 12, 12],
  3: ['M9 3.500a1.500 1.500 0 0 1 3 0V10l5 1.200c1.500.4 2 1.200 1.800 2.800l-.8 5c-.2 1.500-1 2.500-2.500 2.500H11c-1 0-1.800-.4-2.400-1.200L4.500 14.500c-.8-1.300.7-2.600 2-1.600L9 15z', 10.5, 2],
};
function pointerAt(c) {
  const n = $('#cur');
  if (c[2] && c[2] !== +n.dataset.k) { n.dataset.k = c[2]; n.innerHTML = `<svg viewBox="0 0 24 24"><path d="${CUR[c[2]][0]}" fill="#fff" stroke="#000" stroke-width="1.300" stroke-linejoin="round"/></svg>`; }
  cur = c; n.style.display = c[2] ? 'block' : 'none'; if (!c[2] || !isLive) return;
  const w = $('#vidWrap'), f = 1 - 1 / view.z, s = 22 / 24, t = CUR[c[2]];
  n.style.transform = `translate(${(c[0] - view.x * f) * view.z * w.clientWidth - t[1] * s}px,${(c[1] - view.y * f) * view.z * w.clientHeight - t[2] * s}px)`;
}
async function screenWorker() {
  const mode = light;
  while (page === 'screen' && light === mode) {
    let wait = 0;
    if (document.hidden) { wait = 400; fresh = true; }
    else try {
      const w = Math.round(Math.min(1600, box.clientWidth * Math.min(2, devicePixelRatio || 1)) * scale), f = fresh ? '&f=1' : ''; fresh = false;
      const r = await raw(`/api/screen?s=${SID}&x=${view.x.toFixed(4)}&y=${view.y.toFixed(4)}&z=${view.z}&w=${w}&q=${scale < .7 ? 48 : 62}${f}`);
      if (r.status === 200) {
        const t = performance.now(), n = +r.headers.get('X-Seq'), blob = await r.blob(), dt = performance.now() - t;
        slow = slow * .85 + dt * .15;
        if (slow > 70 && scale > .5) { scale = Math.max(.5, scale * .88); slow = 45; } else if (slow < 20 && scale < 1) { scale = Math.min(1, scale * 1.04); }
        const u = URL.createObjectURL(blob), pre = new Image(); pre.src = u; await pre.decode().catch(() => {});
        if (n > lastSeq || n < lastSeq - 50) { lastSeq = n; img.src = u; const old = scrUrl; scrUrl = u; shown++; if (old) setTimeout(() => URL.revokeObjectURL(old), 1000); } else URL.revokeObjectURL(u);
        if ($('#scrMsg').textContent) $('#scrMsg').textContent = '';
      } else if (r.status !== 204) { $('#scrMsg').textContent = (await r.json()).error; fresh = true; wait = 1500; }
    } catch (e) { $('#scrMsg').textContent = 'PC not reachable'; fresh = true; wait = 1500; }
    if (wait) await new Promise(r => setTimeout(r, wait));
  }
}
setInterval(() => { $('#fps').textContent = page === 'screen' && shown ? shown + ' fps' : ''; shown = 0; }, 1000);
/* the picture itself, without the black bars around it */
function picRect() {
  if (isLive) return $('#vidWrap').getBoundingClientRect();
  const r = img.getBoundingClientRect(), k = Math.min(r.width / (img.naturalWidth || 16), r.height / (img.naturalHeight || 9)), w = (img.naturalWidth || 16) * k, h = (img.naturalHeight || 9) * k;
  return { left: r.left + (r.width - w) / 2, top: r.top + (r.height - h) / 2, width: w, height: h };
}
/* fingers: every change is sent as the full list of fingers; moves are merged, downs and ups never are */
const fingers = new Map(), tq = []; let tBusy = false, beat = null;
const ids = c => c.map(f => f[0]).join();
function fingersChanged() {
  const c = [...fingers].map(([id, p]) => [id, +p.x.toFixed(5), +p.y.toFixed(5)]), l = tq.at(-1);
  if (tq.length > 1 && ids(l) === ids(c) && ids(tq.at(-2)) === ids(c)) tq[tq.length - 1] = c; else tq.push(c);
  if (fingers.size && !beat) beat = setInterval(() => { if (!tBusy) fingersChanged(); }, 300);
  if (!fingers.size) { clearInterval(beat); beat = null; }
  pumpTouch();
}
async function pumpTouch() {
  if (tBusy) return; tBusy = true;
  while (tq.length) { const c = tq.shift(); try { const r = await send('touch', { c }); if (!r.ok) { toast(r.error, 1); tq.length = 0; } } catch (e) { tq.length = 0; } }
  tBusy = false;
}
{
  let pan = null;
  const at = (e, clamp) => {
    const r = picRect(); let u = (e.clientX - r.left) / r.width, v = (e.clientY - r.top) / r.height;
    if (!clamp && (u < 0 || v < 0 || u > 1 || v > 1)) return null;
    u = Math.max(0, Math.min(1, u)); v = Math.max(0, Math.min(1, v)); const f = 1 - 1 / view.z;
    return { x: view.x * f + u / view.z, y: view.y * f + v / view.z };
  };
  box.onpointerdown = e => {
    if (!scrUrl && !isLive) return; e.preventDefault(); try { box.setPointerCapture(e.pointerId); } catch (x) {}
    if (panning) { const f = 1 - 1 / view.z; if (!pan) pan = { id: e.pointerId, x: e.clientX, y: e.clientY, l: view.x * f, t: view.y * f }; return; }
    const p = at(e); if (p && fingers.size < 5) { fingers.set(e.pointerId, p); fingersChanged(); const b = box.getBoundingClientRect(), o = el('i', 'ripple'); o.style.left = e.clientX - b.left + 'px'; o.style.top = e.clientY - b.top + 'px'; box.append(o); setTimeout(() => o.remove(), 450); }
  };
  box.onpointermove = e => {
    if (pan) { if (pan.id === e.pointerId) { const r = picRect(); place(pan.l - (e.clientX - pan.x) / r.width / view.z, pan.t - (e.clientY - pan.y) / r.height / view.z); } return; }
    if (fingers.has(e.pointerId)) { fingers.set(e.pointerId, at(e, true)); fingersChanged(); }
  };
  box.onpointerup = box.onpointercancel = e => { if (pan?.id === e.pointerId) pan = null; if (fingers.delete(e.pointerId)) fingersChanged(); };
  box.oncontextmenu = e => e.preventDefault();
  document.addEventListener('visibilitychange', () => { if (document.hidden && fingers.size) { fingers.clear(); fingersChanged(); } });
}

/* ---------- live typing: every letter goes to the PC as you type ---------- */
let liveBack = 0, liveTxt = '', liveBusy = false; const ZW = '​';
async function pushLive() {
  if (liveBusy) return; liveBusy = true;
  try { while (liveBack || liveTxt) { const b = { back: liveBack, text: liveTxt }; liveBack = 0; liveTxt = ''; await send('livetype', b); } } catch (e) { liveBack = 0; liveTxt = ''; toast('PC not reachable', 1); }
  liveBusy = false;
}
function queueLive(back, text) {
  const a = [...liveTxt], k = Math.min(back, a.length); liveTxt = a.slice(0, a.length - k).join(''); liveBack += back - k; liveTxt += text; pushLive();
}
/* a hidden mark at the start lets a delete in an empty box reach the PC too */
function liveBox(node) {
  const b = { on: false, sent: '' };
  b.reset = () => { b.sent = ''; node.value = b.on ? ZW : ''; if (b.on) node.setSelectionRange(1, 1); };
  node.addEventListener('input', () => {
    if (!b.on) return; const v = node.value, old = [...b.sent];
    if (!v.startsWith(ZW)) { const rest = v.replaceAll(ZW, ''); queueLive(rest ? old.length : 1 + old.length, rest); b.sent = rest; node.value = ZW + rest; return; }
    const a = [...v.slice(1)]; let i = 0; while (i < old.length && i < a.length && old[i] === a[i]) i++;
    queueLive(old.length - i, a.slice(i).join('')); b.sent = a.join('');
    if (b.sent.endsWith('\n') || b.sent.length > 300) b.reset();
  });
  node.addEventListener('blur', () => { if (b.on) b.reset(); });
  return b;
}
const liveType = liveBox($('#type')), liveScr = liveBox($('#scrKb'));
$('#liveBtn').onclick = () => { liveType.on = !liveType.on; $('#liveBtn').classList.toggle('on', liveType.on); $('#typeGo').disabled = liveType.on; liveType.reset(); if (liveType.on) { $('#type').focus(); toast('Typing goes straight to the PC'); } };
liveScr.on = true;
face($('#kbBtn'), 'kb', 'Keys');
$('#kbBtn').onpointerdown = e => e.preventDefault();
$('#kbBtn').onclick = () => { const k = $('#scrKb'); if (document.activeElement === k) k.blur(); else { liveScr.reset(); k.focus(); } };
$('#scrKb').onfocus = () => $('#kbBtn').classList.add('on');
$('#scrKb').addEventListener('blur', () => $('#kbBtn').classList.remove('on'));

/* ---------- files ---------- */
$('#fileBtn').onclick = () => $('#file').click();
$('#file').onchange = async () => {
  const files = [...$('#file').files]; let done = 0; $('#fileBtn').disabled = true;
  for (const f of files) {
    const r = await new Promise(res => {
      const x = new XMLHttpRequest(); x.open('POST', '/api/upload?name=' + encodeURIComponent(f.name)); x.setRequestHeader('X-Key', KEY);
      x.upload.onprogress = e => { $('#fileMsg').textContent = `Sending ${f.name}: ${Math.round(e.loaded / Math.max(1, e.total) * 100)}%`; };
      x.onload = () => { try { res(JSON.parse(x.responseText)); } catch (e) { res({ error: 'failed' }); } }; x.onerror = () => res({ error: 'connection lost' }); x.send(f);
    });
    if (r.ok) done++; else { $('#fileMsg').textContent = `${f.name}: ${r.error}`; toast(r.error, 1); break; }
  }
  if (done === files.length && done) { $('#fileMsg').textContent = `${done} sent to Downloads\\Phone Deck`; buzz(30); }
  $('#file').value = ''; $('#fileBtn').disabled = false;
};
$('#fileOpen').onclick = () => act('open_uploads', {}, 'Folder opened on the PC');

async function download(action, body, msg) {
  const r = await act(action, body); if (!r?.ok) return;
  if (window.DeckApp) { DeckApp.download(r.url); return toast(msg); }
  const a = el('a'); a.href = r.url; a.download = ''; document.body.append(a); a.click(); a.remove(); toast(msg);
}
face($('#shotBtn'), 'save', 'Shot'); $('#shotBtn').onclick = () => download('get_screenshot', {}, 'Screenshot saved to the phone');
const sizeText = b => b > 1048576 ? (b / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB';
$('#outBtn').onclick = async () => {
  let f; try { f = (await api('/api/outbox')).files; } catch (e) { return toast('PC not reachable', 1); }
  const l = el('div', 'plist'); f.forEach(x => { const b = el('button', 'btn', x.name + ', ' + sizeText(x.size)); b.onclick = () => sheetDone(x.name); l.append(b); });
  const a = await sheet('Get a file from the PC', f.length ? '' : 'Put files in Downloads\\Phone Deck\\To phone on the PC, then open this again.', l, [['Open that folder on the PC', 1], ['Cancel', null]]);
  if (a === 1) act('open_uploads', { out: 1 }, 'Folder opened on the PC'); else if (a) download('get_file', { name: a }, 'Downloading ' + a);
};

/* ---------- pointer speed ---------- */
$('#spd').value = +get('deckSpd') || 100; paint($('#spd')); $('#spd').oninput = () => { paint($('#spd')); put('deckSpd', $('#spd').value); };

/* ---------- look ---------- */
const MOODS = [['Indigo', '#5b6fd8'], ['Petrol', '#1d8a94'], ['Plum', '#9a4c86'], ['Moss', '#5f8a4a'], ['Clay', '#b0654a'], ['Graphite', '#6b7288']];
let mood = Math.max(0, Math.min(5, +get('deckMood') || 0));
const looks = { song: get('deckSong') !== '0', night: get('deckNight') === '1', calm: get('deckCalm') === '1', fps: get('deckFps') === '1' };
MOODS.forEach(([n, c], i) => { const b = el('button', 'sw' + (i === mood ? ' on' : '')); b.style.background = c; b.setAttribute('aria-label', n); b.onclick = () => { buzz(8); mood = i; put('deckMood', i); $$('#acc .sw').forEach((s, k) => s.classList.toggle('on', k === i)); ambience(); toast(n); }; $('#acc').append(b); });
const setLooks = () => { document.body.classList.toggle('calm', looks.calm); document.body.classList.toggle('showfps', looks.fps); ambience(); tick(); };
[['song', 'Color follows the song', 'deckSong'], ['night', 'Dim at night, 22:00 to 7:00', 'deckNight'], ['calm', 'Calm motion', 'deckCalm'], ['fps', 'Show screen fps', 'deckFps']].forEach(([k, n, s]) => {
  const b = el('button', 'tgl' + (looks[k] ? ' on' : ''), n); b.append(el('i')); b.setAttribute('role', 'switch'); b.setAttribute('aria-checked', looks[k]);
  b.onclick = () => { buzz(8); looks[k] = !looks[k]; put(s, looks[k] ? '1' : '0'); b.classList.toggle('on', looks[k]); b.setAttribute('aria-checked', looks[k]); setLooks(); }; $('#looks').append(b);
});
setLooks();

/* ---------- alerts from the PC: its notifications, low battery, Wi-Fi and internet ---------- */
const AL = [['notes', 'PC notifications', 'deckANotes', 'notify'], ['battery', 'Low battery', 'deckABat', 'battery'], ['net', 'Wi-Fi and internet', 'deckANet', 'net']];
const alertsOn = Object.fromEntries(AL.map(([k, , s]) => [k, get(s) !== '0']));
const AL_ON = Object.fromEntries(AL.map(([k, , , kind]) => [kind, k])), AL_IC = { notify: 'bell', battery: 'bat', net: 'wifi' };
let alertSeen = -1, alertQ = [], alertT = 0, alHist = [], lostAt = 0;
const ago = t => { const m = Math.round((Date.now() / 1000 - t) / 60); return m < 1 ? 'now' : m < 60 ? m + ' min' : new Date(t * 1000).toTimeString().slice(0, 5); };
function remember(x) { alHist.unshift(x); alHist = alHist.slice(0, 40); drawAlerts(); }
function gotAlerts(s) {
  if (s.alert_seq == null) return;
  const first = alertSeen < 0, fresh = (s.alerts || []).filter(x => x.id > alertSeen);
  $('#alHint').textContent = s.notes ? 'Shown here while the deck is open' : 'Battery and Wi-Fi here. PC notifications work on Linux (GNOME)';
  if (s.alert_seq < alertSeen) { alertSeen = 0; return; }  /* the PC restarted: the next ask brings all its new ones */
  alertSeen = s.alert_seq;
  if (first) { if (alertSeen >= 0) refreshSoon(); return; }  /* the first answer only gives the number */
  fresh.forEach(remember);
  const show = fresh.filter(x => alertsOn[AL_ON[x.kind]]);
  alertQ.push(...show.slice(-3));  /* back after a while: the last three, the rest stay in the list */
  if (!$('#note').classList.contains('on')) nextAlert();
}
function refreshSoon() {  /* the list of what came before the phone opened, without banners */
  api('/api/status?a=0').then(s => (s.alerts || []).filter(x => x.id <= alertSeen).forEach(remember)).catch(() => {});
}
function nextAlert() {
  const n = $('#note'), x = alertQ.shift(); clearTimeout(alertT);
  if (!x) { n.classList.remove('on'); return; }
  n.dataset.k = x.kind; n.replaceChildren(svg(AL_IC[x.kind] || 'bell'), el('b', '', x.title), el('small', '', x.app && x.app !== x.title ? x.app : ago(x.at)));
  if (x.body) n.append(el('p', '', x.body));
  buzz(x.kind === 'notify' ? [60, 90, 60] : [300, 150, 300]); n.classList.add('on');
  alertT = setTimeout(nextAlert, x.kind === 'notify' ? 6000 : 12000);
}
$('#note').onclick = () => { buzz(8); nextAlert(); };
function drawAlerts() {
  $('#alList').replaceChildren(...alHist.map(x => { const r = el('div', 'al ' + x.kind); r.append(svg(AL_IC[x.kind] || 'bell'), el('b', '', x.title), el('small', '', ago(x.at))); r.append(el('p', '', [x.app && x.app !== x.title ? x.app : '', x.body].filter(Boolean).join(': '))); return r; }));
}
$('#alClear').onclick = () => { buzz(8); alHist = []; drawAlerts(); };
AL.forEach(([k, n, s]) => {
  const b = el('button', 'tgl' + (alertsOn[k] ? ' on' : ''), n); b.append(el('i')); b.setAttribute('role', 'switch'); b.setAttribute('aria-checked', alertsOn[k]);
  b.onclick = () => { buzz(8); alertsOn[k] = !alertsOn[k]; put(s, alertsOn[k] ? '1' : '0'); b.classList.toggle('on', alertsOn[k]); b.setAttribute('aria-checked', alertsOn[k]); }; $('#alOn').append(b);
});
setInterval(() => { if (page === 'more' && alHist.length) drawAlerts(); }, 30000);

go('deck'); boot(); startInput();
(async function loop() { if (!document.hidden) await refresh(); setTimeout(loop, page === 'screen' ? 4000 : 1500); })();

/* ---------- inside the Android app ---------- */
window.deckBack = () => {
  if ($('#sheet').classList.contains('on')) { sheetDone(null); return true; }
  if (page !== 'deck') { go('deck'); return true; }
  return false;
};
if (window.DeckApp) {
  document.body.classList.add('inapp');
  const vb = el('button', 'btn'), say = () => vb.textContent = 'Volume buttons: ' + (DeckApp.volumeKeys(-1) ? 'PC' : 'phone');
  vb.onclick = () => { buzz(8); DeckApp.volumeKeys(DeckApp.volumeKeys(-1) ? 0 : 1); say(); }; say(); $('#forget').before(vb);
  setTimeout(() => fetch('/api/report', { method: 'POST', headers: { 'X-Key': KEY, 'Content-Type': 'application/json' }, body: JSON.stringify({ text: (DeckApp.info ? DeckApp.info() : 'old app, no info') + '\npage ' + innerWidth + 'x' + innerHeight + ' dpr ' + devicePixelRatio + ' screen ' + screen.width + 'x' + screen.height + ' cut ' + (DeckApp.cutout ? DeckApp.cutout() : '-') }) }).catch(() => {}), 1500);
  if (DeckApp.info) { const si = el('button', 'btn', 'Screen report'); si.onclick = () => { si.style.whiteSpace = 'pre-wrap'; si.style.textAlign = 'left'; si.style.fontSize = '12px'; si.textContent = DeckApp.info() + '\npage ' + innerWidth + 'x' + innerHeight + ' dpr ' + devicePixelRatio + ' cut ' + DeckApp.cutout(); }; $('#forget').before(si); }
  $('#fs2').textContent = 'Turn lock';
}

/* ---------- in Chrome on Android: hand this PC (address and key) to the Phone Deck app; the app asks first ---------- */
if (!window.DeckApp && /Android/i.test(navigator.userAgent) && KEY) {
  const ob = el('button', 'btn go', 'Open in app');
  ob.onclick = () => { buzz(8); location.href = 'phonedeck://connect?a=' + encodeURIComponent(location.host) + '&k=' + encodeURIComponent(KEY);
    setTimeout(() => { if (!document.hidden) toast('Install the Phone Deck app first, then tap this again'); }, 1500); };
  $('#forget').before(ob);
}

/* ---------- inside the app: bend the left buttons around the camera ---------- */
if (window.DeckApp?.cutout) {
  let holes = [];
  const app = $('#app'), nav = $('#nav');
  window.navCurve = () => {
    const W = innerWidth, side = innerWidth > innerHeight;
    app.style.removeProperty('--grow'); app.style.paddingRight = app.style.paddingTop = '';
    const btns = [...nav.querySelectorAll('button')];
    btns.forEach(b => b.style.removeProperty('--dx'));
    let grow = 0, dxs = btns.map(() => 0);
    for (const [l, t, r, b] of holes) {
      if (!side) { if (t < 60) app.style.paddingTop = b + 'px'; continue; }   // upright phone: keep the top clear
      if (l > W * 0.6) { app.style.paddingRight = (W - l + 4) + 'px'; continue; }
      if (r > W * 0.3) continue;
      continue;   // camera on the left: the buttons simply sit under it (the user chose space over the curve)
      // Android reserves a wider strip than the lens itself: stay 8px inside it (the highlight starts 7px from the edge)
      const cy = (t + b) / 2, need = Math.max(0, r - 8 - 7);
      btns.forEach((x, i) => {
        const q = x.getBoundingClientRect(), R = q.height * 1.25 + (b - t) / 2;
        const k = Math.min(1, Math.abs(q.top + q.height / 2 - cy) / R);
        dxs[i] = Math.max(dxs[i], need * (1 + Math.cos(Math.PI * k)) / 2);
      });
    }
    btns.forEach((x, i) => { x.style.setProperty('--dx', dxs[i].toFixed(1) + 'px'); grow = Math.max(grow, dxs[i]); });
    app.style.setProperty('--grow', grow.toFixed(1) + 'px');
    const n = +getComputedStyle($('#pill')).getPropertyValue('--n') || 0;
    $('#pill').style.setProperty('--px', (dxs[n] || 0).toFixed(1) + 'px');
  };
  window.onCutout = h => { holes = h || []; navCurve(); };
  addEventListener('resize', () => navCurve());
  try { onCutout(JSON.parse(DeckApp.cutout())); } catch (e) { }
}
