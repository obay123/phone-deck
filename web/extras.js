/* Phone Deck extras: live keys, routines, window layouts, sound mixes, clipboard history, phones,
   plugins, PC sound, phone mic and camera, second screen, game pad, air mouse, fingerprint, alerts, updates.
   Loaded after deck.js and uses its helpers ($, el, svg, face, api, act, send, sheet, ask, toast, buzz…). */
const X = { routines: [], layouts: [], mixes: [], plugins: [], devices: [], screens: [], media: {}, screen: 0, version: '', update: {}, pad: false, log: [] };
const WSP = location.protocol === 'https:' ? 'wss' : 'ws', APP = window.DeckApp;
const ago = t => { const s = Date.now() / 1000 - t; return s < 60 ? 'just now' : s < 3600 ? Math.round(s / 60) + ' min ago' : s < 86400 ? Math.round(s / 3600) + ' h ago' : Math.round(s / 86400) + ' days ago'; };
function xbtn(label, fn, cls) { const b = el('button', 'btn ' + (cls || ''), label); b.onclick = async e => { e.stopPropagation(); buzz(8); await fn(b); }; return b; }
function xrow(title, sub, ...btns) { const r = el('div', 'row'), m = el('div', 'm'); m.append(el('b', '', title)); if (sub) m.append(el('small', '', sub)); r.append(m, ...btns.filter(Boolean)); return r; }
function tgl(label, on, fn) { const b = el('button', 'tgl' + (on ? ' on' : ''), label); b.append(el('i')); b.setAttribute('role', 'switch'); b.setAttribute('aria-checked', on); b.onclick = async () => { buzz(8); on = !on; b.classList.toggle('on', on); b.setAttribute('aria-checked', on); if (await fn(on) === false) { on = !on; b.classList.toggle('on', on); } }; return b; }
async function askText(title, text, value, ph) { const i = el('input'); i.type = 'text'; i.value = value || ''; i.placeholder = ph || ''; i.autocapitalize = 'off'; setTimeout(() => i.focus(), 50); return (await sheet(title, text, i, [['Cancel', null], ['OK', 1, 'go']])) ? i.value.trim() : null; }

/* ---------- keys on the deck: live values, layouts, mixes, routines, plugin keys ---------- */
const XKEYS = {};
const LIVE = {
  'lv:net': { n: 'Internet', i: 'web', run: () => go('tasks') },
  'lv:erp': { n: 'ERP', i: 'rocket', run: () => CAT.system.run() },
  'lv:temp': { n: 'Temperature', i: 'chart', run: () => go('tasks') },
  'lv:clip': { n: 'Clipboard', i: 'paste', run: () => clipSheet() },
  'lv:cpu': { n: 'Processor', i: 'chart', run: () => go('tasks') },
};
function buildKeys() {
  for (const k in XKEYS) delete XKEYS[k];
  Object.assign(XKEYS, LIVE);
  X.layouts.forEach(l => XKEYS['lay:' + l.name] = { n: l.name, i: 'view', run: async () => { toast('Placing windows…'); const r = await act('layout_run', { name: l.name }); if (r?.ok) toast(r.missing?.length ? 'Not opened: ' + r.missing.join(', ') : 'Windows placed'); return r; } });
  X.mixes.forEach(m => XKEYS['mix:' + m.name] = { n: m.name, i: 'mix', run: () => act('mix_apply', { name: m.name }, m.name + ' sound') });
  X.routines.forEach(r => XKEYS['rt:' + r.id] = { n: r.name, i: 'bolt', run: () => act('routine_run', { id: r.id }, r.name) });
  X.plugins.forEach(p => p.keys.forEach(k => XKEYS[`pl:${p.id}/${k.id}`] = { n: k.name, i: 'bolt', e: k.icon, run: async () => { const r = await act('plugin_run', { p: p.id, k: k.id }); if (r?.ok && r.msg) toast(r.msg); return r; } }));
}
window.extraKeys = () => Object.keys(XKEYS);
const baseItem = item;
item = id => XKEYS[id] || baseItem(id);
window.xTint = id => /^(lv|lay|mix|rt|pl):/.test(id) && !colors[id] ? ({ lv: 'var(--snd)', lay: 'var(--win)', mix: 'var(--snd)', rt: 'var(--sys)', pl: 'var(--web)' })[id.split(':')[0]] : null;
function liveText(id) {
  const v = st.lv || {};
  if (id === 'lv:net') return '↓ ' + rate(v.down || 0) + '  ↑ ' + rate(v.up || 0);
  if (id === 'lv:erp') return v.erp ? 'Running' : 'Not running';
  if (id === 'lv:temp') return v.temp != null ? v.temp + ' °C' : 'Not available';
  if (id === 'lv:clip') return v.clip || 'Nothing copied';
  if (id === 'lv:cpu') return st.stats ? Math.round(st.stats.cpu) + '%' : '';
  if (id.startsWith('pl:') && v.plug) return v.plug[id.slice(3)] ?? null;
  return null;
}
const baseLive = live;
live = (b, id, it) => {
  baseLive(b, id, it); const s = liveText(id); if (s == null) return;
  if (id === 'lv:erp') b.classList.toggle('run', !!st.lv?.erp);
  const n = b.querySelector('.n'); if (!n) return; let sm = n.querySelector('small.lvx'); if (!sm) { sm = el('small', 'lvx'); n.append(sm); } if (sm.textContent !== s) sm.textContent = s;
};

/* ---------- loading ---------- */
let xBusy = false, xSig = "";
async function loadX() {
  if (!KEY || xBusy) return; xBusy = true;
  try {
    const r = await api('/api/extras'), sig = JSON.stringify({ ...r, devices: r.devices.map(d => [d.id, d.name, d.online]) });
    if (sig === xSig && $('#xPhones')) return; xSig = sig;
    Object.assign(X, r); buildKeys(); fillChoices(); drawTools(); drawMixes(); drawKeys();
  } catch (e) {} finally { xBusy = false; }
}
const baseGo = go;
go = p => { baseGo(p); if (p === 'more' || p === 'mix') loadX(); if (p !== 'pad') airOff(); };
setTimeout(loadX, 900); setInterval(() => { if (!document.hidden && page === 'more') loadX(); }, 8000);

/* steps that keys and routines can use */
Object.assign(KINDS, { output: ['Sound output', 'Headphones'], appvol: ['App volume', 'Discord.exe=30'], mix: ['Sound mix', 'Gaming'], layout: ['Window layout', 'Work'], bright: ['Screen brightness', '0 to 100'], notify: ['Alert on the phone', 'Text'], key: ['Run my key', ''], plugin: ['Plugin key', ''], hold: ['Hold a key', 'w:500'] });
async function fillChoices() {
  const set = (k, l) => { if (l.length) CHOICE[k] = l; else delete CHOICE[k]; };
  set('mix', X.mixes.map(m => [m.name, m.name])); set('layout', X.layouts.map(l => [l.name, l.name]));
  set('key', custom.map(c => [c.id, c.name])); set('plugin', X.plugins.flatMap(p => p.keys.map(k => [p.id + '/' + k.id, p.title + ': ' + k.name])));
  try { const m = await api('/api/mixer'); set('output', (m.devices?.out || []).map(d => [d.name, d.name])); } catch (e) {}
}

/* ---------- Tools page ---------- */
const tools = $('#p-more .tools');
function card(id, title) { let c = $('#' + id); if (!c) { c = el('div', 'card xcard'); c.id = id; tools.append(c); } c.replaceChildren(el('h2', '', title)); return c; }
function drawTools() {
  drawPhones(); drawRoutines(); drawLayouts(); drawClips(); drawMedia(); drawScreens(); drawPlugins(); drawUpdate(); drawApp();
}

/* phones that may control this PC */
function drawPhones() {
  const c = card('xPhones', 'Phones'), l = el('div', 'xl');
  const own = X.devices.filter(d => !d.owner), web = X.devices.filter(d => d.owner);
  own.forEach(d => l.append(xrow((d.online ? '● ' : '') + d.name, d.online ? 'Connected now' + (d.ip ? ' · ' + d.ip : '') : d.seen ? 'Last seen ' + ago(d.seen) : 'Paired ' + ago(d.added),
    xbtn('Rename', async () => { const n = await askText('Rename phone', '', d.name); if (n) { await act('device_rename', { id: d.id, name: n }); loadX(); } }),
    xbtn('Remove', async () => { if (await ask('Remove ' + d.name + '?', 'It can no longer control this PC until it pairs again.', 'Remove')) { await act('device_remove', { id: d.id }, d.name + ' removed'); loadX(); } }, 'red'))));
  web.forEach(d => l.append(xrow('● Browser with the QR code', d.ip)));
  if (!own.length && !web.length) l.append(el('p', 'hint', 'No phone yet.'));
  c.append(l, el('p', 'hint', 'Phones with the app pair once with a Yes on the PC. Browsers use the QR code.'),
    xbtn('New QR code', async () => {
      if (!await ask('Make a new QR code?', 'Browsers that used the old QR code are logged out. Phones paired with the app stay connected.', 'New code')) return;
      const r = await act('new_main_key', {}); if (r?.ok && !APP) { KEY = r.key; put('deckKey', KEY); toast('New QR code made. Find it in the tray icon on the PC'); }
    }));
}

/* routines: "when this happens, do that" */
const WHEN = [['app_open', 'An app opens'], ['app_close', 'An app closes'], ['battery_below', 'Battery drops below %'], ['battery_above', 'Battery reaches %'], ['plugged', 'Charger plugged in'], ['unplugged', 'Charger unplugged'], ['time', 'Every day at'], ['phone', 'A phone connects'], ['start', 'Phone Deck starts on the PC']];
const whenText = w => { const n = (WHEN.find(x => x[0] === w.t) || [, ''])[1]; return w.v ? n.replace(' %', '') + ' ' + w.v + (w.t.startsWith('battery') ? '%' : '') : n; };
function drawRoutines() {
  const c = card('xRoutines', 'Routines'), l = el('div', 'xl');
  X.routines.forEach(r => {
    const row = xrow(r.name, 'When: ' + whenText(r.when), xbtn('Run', () => act('routine_run', { id: r.id }, r.name)), xbtn('Edit', () => editRoutine(r)));
    row.prepend(tgl('', r.on, on => act('routine_toggle', { id: r.id, on }).then(x => x?.ok))); l.append(row);
  });
  if (!X.routines.length) l.append(el('p', 'hint', 'Example: when VALORANT opens, switch to the headset, set the volume and open Discord.'));
  const last = X.log[0]; c.append(l);
  if (last) c.append(el('p', 'hint', `Last: ${last.name} ${last.ok ? 'ran' : 'failed: ' + last.error} ${ago(last.t)}`));
  c.append(xbtn('New routine', () => editRoutine(null), 'go'));
}
async function editRoutine(r0) {
  const d = r0 ? JSON.parse(JSON.stringify(r0)) : { name: '', on: true, when: { t: 'app_open', v: apps[0]?.name || '' }, steps: [{ t: 'output', v: '' }] };
  for (;;) {
    const f = el('div', 'build'), name = el('input'); name.type = 'text'; name.value = d.name; name.placeholder = 'Name, like Gaming'; name.oninput = () => d.name = name.value;
    const wrow = el('div', 'bar'), ws = el('select'); WHEN.forEach(([k, n]) => { const o = el('option', '', n); o.value = k; o.selected = k === d.when.t; ws.append(o); });
    const wv = () => {
      const t = d.when.t; let v = null;
      if (t === 'app_open' || t === 'app_close') { v = el('select'); apps.forEach(a => { const o = el('option', '', a.name); o.selected = a.name === d.when.v; v.append(o); }); if (!apps.some(a => a.name === d.when.v)) d.when.v = apps[0]?.name || ''; v.onchange = () => d.when.v = v.value; }
      else if (t.startsWith('battery')) { v = el('input'); v.type = 'number'; v.value = d.when.v || 20; d.when.v = v.value; v.oninput = () => d.when.v = v.value; }
      else if (t === 'time') { v = el('input'); v.type = 'time'; v.value = d.when.v || '07:30'; d.when.v = v.value; v.oninput = () => d.when.v = v.value; }
      else d.when.v = '';
      wrow.replaceChildren(ws, ...(v ? [v] : []));
    };
    ws.onchange = () => { d.when.t = ws.value; d.when.v = ''; wv(); }; wv();
    const list = el('div', 'steps');
    const draw = () => list.replaceChildren(...d.steps.map((s, i) => {
      const r = el('div', 'bar'), sel = el('select');
      Object.entries(KINDS).forEach(([k, [n]]) => { const o = el('option', '', n); o.value = k; o.selected = k === s.t; sel.append(o); });
      sel.onchange = () => { s.t = sel.value; s.v = CHOICE[s.t] ? CHOICE[s.t][0][0] : s.t === 'app' ? apps[0]?.name || '' : s.t === 'wait' ? '1' : ''; draw(); };
      let v;
      if (s.t === 'app') { v = el('select'); apps.forEach(a => { const o = el('option', '', a.name); o.selected = a.name === s.v; v.append(o); }); if (!s.v) s.v = apps[0]?.name || ''; v.onchange = () => s.v = v.value; }
      else if (CHOICE[s.t]) { v = el('select'); CHOICE[s.t].forEach(([k, n]) => { const o = el('option', '', n); o.value = k; o.selected = k === s.v; v.append(o); }); if (!CHOICE[s.t].some(c => c[0] === s.v)) s.v = CHOICE[s.t][0][0]; v.onchange = () => s.v = v.value; }
      else { v = el('input'); v.type = 'text'; v.value = s.v; v.placeholder = KINDS[s.t][1]; v.autocapitalize = 'off'; v.oninput = () => s.v = v.value; }
      v.style.flex = '1';
      const x = el('button', 'btn red'); x.append(svg('close')); x.setAttribute('aria-label', 'Remove step'); x.onclick = () => { d.steps.splice(i, 1); draw(); };
      r.append(sel, v, x); return r;
    }));
    draw();
    const add = el('button', 'btn', 'Add step'); add.onclick = () => { if (d.steps.length < 20) { d.steps.push({ t: 'keys', v: '' }); draw(); } };
    f.append(name, el('h4', '', 'When'), wrow, el('h4', '', 'Then, in order'), list, add);
    const a = await sheet(r0 ? 'Edit routine' : 'New routine', '', f, [...(r0 ? [['Delete', 'del', 'red']] : []), ['Cancel', null], ['Save', 'ok', 'go']]);
    if (a === 'del') { if (await ask('Delete ' + r0.name + '?', '', 'Delete')) { await act('routine_remove', { id: r0.id }, 'Deleted'); loadX(); } return; }
    if (a !== 'ok') return;
    const r = await act('routine_save', d, 'Saved'); if (r?.ok) { loadX(); return; }
  }
}

/* window layouts */
function drawLayouts() {
  const c = card('xLayouts', 'Window layouts'), l = el('div', 'xl');
  X.layouts.forEach(lay => l.append(xrow(lay.name, lay.items.map(i => i.app).join(', '),
    xbtn('Open', () => XKEYS['lay:' + lay.name].run()),
    xbtn('Delete', async () => { if (await ask('Delete ' + lay.name + '?', '', 'Delete')) { await act('layout_remove', { name: lay.name }); loadX(); } }, 'red'))));
  if (!X.layouts.length) l.append(el('p', 'hint', 'Place Cursor, Brave and Warp where you like them on the PC, then save. One key opens and places them all.'));
  c.append(l, xbtn('Save the windows as they are now', async () => {
    const n = await askText('Save window layout', 'Saves where the windows of your deck apps are now.', '', 'Work'); if (!n) return;
    const r = await act('layout_save', { name: n }); if (r?.ok) { toast('Saved: ' + r.apps.join(', ')); loadX(); }
  }, 'go'));
}

/* clipboard history */
async function clipList() { try { return (await api('/api/clips')).clips; } catch (e) { return []; } }
function clipRows(list, after) {
  const l = el('div', 'xl');
  list.forEach(c => l.append(xrow(c.text.replace(/\s+/g, ' ').slice(0, 120) + (c.long ? '…' : ''), ago(c.t),
    xbtn('Paste', async () => { await act('clip_paste', { id: c.id }, 'Pasted on the PC'); after?.(); }),
    xbtn('To phone', async () => { try { await navigator.clipboard.writeText(c.text); toast('Copied on the phone'); } catch (e) { $('#clip').value = c.text; go('more'); toast('In the clipboard box'); } }))));
  if (!list.length) l.append(el('p', 'hint', 'Copy something on the PC. The last 20 copies show here.'));
  return l;
}
async function drawClips() {
  const c = card('xClips', 'Clipboard history'); c.append(clipRows((await clipList()).slice(0, 6)),
    xbtn('Show all', () => clipSheet()), xbtn('Clear', async () => { await act('clip_clear', {}); drawClips(); }, 'red'));
}
async function clipSheet() { const list = await clipList(); sheet('Clipboard history', 'Tap Paste to paste it where the cursor is on the PC.', clipRows(list, () => sheetDone(null)), [['Close', null]]); }

/* PC sound, phone mic and camera */
let snd = null, mic = null, cam = null;
function startSound() {
  if (snd) return;
  const ctx = new (window.AudioContext || window.webkitAudioContext)({ sampleRate: 48000, latencyHint: 'interactive' });
  const ws = new WebSocket(`${WSP}://${location.host}/ws/sound`); ws.binaryType = 'arraybuffer'; let at = 0;
  ws.onopen = () => ws.send(JSON.stringify({ k: KEY }));
  ws.onmessage = e => {
    if (typeof e.data === 'string') { const m = JSON.parse(e.data); if (m.err) { toast(m.err, 1); stopSound(); } else if (m.dev) toast(m.quiet ? 'PC sound now plays on the phone only' : 'PC sound on the phone (the laptop keeps playing: ' + m.dev + ')'); return; }
    const a = new Int16Array(e.data), n = a.length / 2; if (!n) return;
    const buf = ctx.createBuffer(2, n, 48000), L = buf.getChannelData(0), R = buf.getChannelData(1);
    for (let i = 0; i < n; i++) { L[i] = a[2 * i] / 32768; R[i] = a[2 * i + 1] / 32768; }
    const now = ctx.currentTime; if (at < now + 0.02 || at > now + 0.25) at = now + 0.07; /* about 70 ms in hand, close to the screen */
    const s = ctx.createBufferSource(); s.buffer = buf; s.connect(ctx.destination); s.start(at); at += buf.duration;
  };
  ws.onclose = () => { if (snd?.ws === ws) stopSound(); };
  snd = { ctx, ws }; ctx.resume(); soundUI();
}
function stopSound() { if (!snd) return; const s = snd; snd = null; s.ws.onclose = null; s.ws.close(); s.ctx.close(); soundUI(); }
function soundUI() { $$('.xsnd').forEach(b => { b.classList.toggle('on', !!snd); }); }
const canMedia = () => !!(window.isSecureContext && navigator.mediaDevices?.getUserMedia);
async function startMic() {
  if (mic) return;
  let stream; try { stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, channelCount: 1 } }); } catch (e) { toast('No microphone permission', 1); return false; }
  const ctx = new AudioContext({ sampleRate: 48000 }), src = ctx.createMediaStreamSource(stream), proc = ctx.createScriptProcessor(1024, 1, 1);
  const ws = new WebSocket(`${WSP}://${location.host}/ws/mic`); ws.binaryType = 'arraybuffer';
  ws.onopen = () => ws.send(JSON.stringify({ k: KEY }));
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.err) { toast(m.err, 1); stopMic(); } else if (m.ok) toast('Phone mic works on the PC. In apps choose "CABLE Output" as the microphone'); };
  ws.onclose = () => { if (mic?.ws === ws) stopMic(); };
  proc.onaudioprocess = e => { if (ws.readyState !== 1 || ws.bufferedAmount > 48000) return; const f = e.inputBuffer.getChannelData(0), a = new Int16Array(f.length); for (let i = 0; i < f.length; i++) a[i] = Math.max(-1, Math.min(1, f[i])) * 32767; ws.send(a.buffer); };
  src.connect(proc); proc.connect(ctx.destination); mic = { ws, ctx, stream }; drawMedia();
}
function stopMic() { if (!mic) return; const m = mic; mic = null; m.ws.onclose = null; m.ws.close(); m.ctx.close(); m.stream.getTracks().forEach(t => t.stop()); drawMedia(); }
async function startCam(facing) {
  if (cam) stopCam();
  let stream; try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: facing, width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false }); } catch (e) { toast('No camera permission', 1); return false; }
  const v = el('video'); v.playsInline = true; v.muted = true; v.srcObject = stream; await v.play().catch(() => {});
  const c = document.createElement('canvas'), g = c.getContext('2d'), ws = new WebSocket(`${WSP}://${location.host}/ws/cam`);
  ws.onopen = () => ws.send(JSON.stringify({ k: KEY }));
  ws.onmessage = e => { const m = JSON.parse(e.data); if (m.err) { toast(m.err, 1); stopCam(); } else if (m.cam) toast('Webcam on the PC: ' + m.cam); };
  ws.onclose = () => { if (cam?.ws === ws) stopCam(); };
  cam = { ws, stream, v, facing };
  const tick = () => {
    if (!cam || cam.ws !== ws) return;
    if (ws.readyState === 1 && ws.bufferedAmount < 300000 && v.videoWidth) {
      const w = Math.min(1280, v.videoWidth), h = Math.round(w * v.videoHeight / v.videoWidth); if (c.width !== w) { c.width = w; c.height = h; }
      g.drawImage(v, 0, 0, w, h); c.toBlob(b => { if (b && ws.readyState === 1) ws.send(b); }, 'image/jpeg', 0.72);
    }
    setTimeout(tick, 40);
  };
  tick(); drawMedia();
}
function stopCam() { if (!cam) return; const c = cam; cam = null; c.ws.onclose = null; c.ws.close(); c.stream.getTracks().forEach(t => t.stop()); drawMedia(); }
function drawMedia() {
  const c = card('xMedia', 'PC sound, phone mic and camera'), m = X.media || {};
  const s = tgl('PC sound on this phone', !!snd, on => { on ? startSound() : stopSound(); }); s.classList.add('xsnd');
  c.append(s);
  if (!canMedia()) { c.append(el('p', 'hint', 'Mic and camera work inside the Phone Deck app (it connects encrypted). In a browser they are blocked.')); return; }
  c.append(tgl('Phone mic as PC microphone', !!mic, on => on ? startMic() : stopMic()));
  if (!m.cable) c.append(el('p', 'hint', 'Needs VB-Audio Cable on the PC. Then apps use "CABLE Output" as the microphone.'));
  c.append(tgl('Phone camera as PC webcam', !!cam, on => on ? startCam(cam?.facing || 'user') : stopCam()));
  if (cam) { const p = cam.v; p.className = 'xprev'; c.append(p, xbtn('Switch camera', () => startCam(cam.facing === 'user' ? 'environment' : 'user'))); }
  if (!m.camlib) c.append(el('p', 'hint', 'Needs OBS Studio on the PC (only installed, not open). In apps choose "OBS Virtual Camera".'));
}

/* second screen */
function drawScreens() {
  const c = card('xScreens', 'Screens');
  if (X.screens.length < 2) { c.append(el('p', 'hint', 'One screen. To use the phone as a second screen, add a virtual screen with "Virtual Driver Control" on the PC, then pick it here.')); return; }
  const seg = el('div', 'seg');
  X.screens.forEach(s => { const b = el('button', s.i === X.screen ? 'on' : '', (s.main ? 'Main' : 'Screen ' + (s.i + 1)) + ` ${s.rect[2]}×${s.rect[3]}`); b.onclick = async () => { buzz(8); const r = await act('screen_pick', { i: s.i }, 'Remote shows ' + b.textContent); if (r?.ok) { X.screen = s.i; drawScreens(); } }; seg.append(b); });
  c.append(el('p', 'hint', 'Which screen Remote shows and touches. Pick the virtual one to use this phone as a second screen.'), seg);
}

/* plugins */
function drawPlugins() {
  const c = card('xPlugins', 'Plugins'), l = el('div', 'xl');
  X.plugins.forEach(p => l.append(xrow(p.title, p.error ? 'Error: ' + p.error : p.keys.length ? p.keys.length + ' keys. Add them in edit mode on the deck' : p.setup || 'No keys yet')));
  if (!X.plugins.length) l.append(el('p', 'hint', 'Put plugin files in the plugins folder on the PC.'));
  c.append(l, xbtn('Reload plugins', async () => { const r = await act('plugins_reload', {}, 'Plugins reloaded'); if (r?.ok) loadX(); }));
}

/* updates */
function drawUpdate() {
  const c = card('xUpdate', 'Updates'), u = X.update || {};
  c.append(el('p', 'hint', 'Phone Deck ' + X.version + (APP?.version ? ' · app ' + APP.version() : '')));
  if (u.state === 'new') c.append(el('p', '', 'New version ' + u.latest + ' is ready.'), xbtn('Install ' + u.latest, async () => { if (await ask('Install ' + u.latest + '?', 'The PC server restarts by itself in a few seconds. Your keys and settings stay.', 'Install')) act('update_install', {}, 'Installing… the deck reconnects by itself'); }, 'go'));
  else if (u.state === 'current') c.append(el('p', 'hint', 'You have the newest version.'));
  else if (u.state === 'none') c.append(el('p', 'hint', 'No release on GitHub yet.'));
  else if (u.error) c.append(el('p', 'hint', u.error));
  c.append(xbtn('Check for updates', async () => { const r = await act('update_check', {}); if (r?.ok) { X.update = r.update; drawUpdate(); } }));
  if (APP?.checkApp) c.append(xbtn('Update the phone app', () => APP.checkApp()));
  else if (APP?.download) c.append(el('p', 'hint', 'Your phone app is old: air mouse, fingerprint and other new parts need the new one.'), xbtn('Get the new phone app', async () => {
    try { const r = await api('/api/apk'); if (!r.url) throw 0; APP.download(r.url); toast('Saved: open Files > Downloads > Phone Deck > ' + 'PhoneDeck-v' + r.v + '.apk to install', 0); } catch (e) { toast('Could not get the app from the PC', 1); }
  }, 'go'));
}

/* inside the Android app: other PCs, fingerprint, notifications */
function drawApp() {
  if (!APP) return;
  const c = card('xApp', 'Phone app');
  if (APP.pcs) {
    const pcs = JSON.parse(APP.pcs()), cur = pcs.find(p => p.current);
    c.append(el('p', 'hint', 'This deck: ' + (cur?.name || st.host || 'PC')));
    if (pcs.length > 1) c.append(xbtn('Switch PC', async () => {
      const l = el('div', 'xl'); pcs.forEach(p => { const b = xbtn(p.name + (p.current ? ' (now)' : ''), () => { sheetDone(null); APP.switchTo(p.id); }); l.append(b); });
      sheet('Switch PC', '', l, [['Cancel', null]]);
    }, 'go'));
    c.append(xbtn('Add another PC', () => APP.addPc()));
  }
  if (APP.auth) c.append(tgl('Fingerprint before Sleep, Restart and Shut down', bioOn(), on => { put('deckBio', on ? '1' : '0'); }));
  if (APP.notifAccess) c.append(tgl('Phone notifications on the PC', APP.notifOn(), on => { if (on && !APP.notifAccess()) { toast('Allow Phone Deck in the list, then come back'); } APP.setNotif(on); }));
  if (APP.lockOn) c.append(tgl('Fingerprint to open the deck', APP.lockOn(), on => APP.setLock(on)));
  if (APP.secure) c.append(tgl('Encrypted connection (https)', APP.secure(-1), on => APP.secure(on ? 1 : 0)),
    el('p', 'hint', location.protocol === 'https:' ? 'Encrypted: only the certificate of this PC is trusted.' : 'Not encrypted now. Pair again with app 2.0 to turn it on.'));
}

/* ---------- Sound page: mixes ---------- */
function drawMixes() {
  let box = $('#xMix'); if (!box) { box = el('div', 'chips xmix'); box.id = 'xMix'; $('#devs').after(box); }
  box.replaceChildren(...X.mixes.map(m => { const b = el('button', 'chip xchip', m.name); bind(b, () => act('mix_apply', { name: m.name }, m.name + ' sound'), async () => { if (await ask('Delete the ' + m.name + ' mix?', '', 'Delete')) { await act('mix_remove', { name: m.name }); loadX(); } }); return b; }),
    (() => { const b = el('button', 'chip xchip add', '+ Save mix'); b.onclick = async () => { const n = await askText('Save the sound as a mix', 'Saves the volume of the PC and of each app now, like Gaming, Study or Night.', '', 'Gaming'); if (n) { const r = await act('mix_save', { name: n }, 'Saved ' + n); if (r?.ok) loadX(); } }; return b; })());
}

/* ---------- fingerprint before power ---------- */
const bioOn = () => !!APP?.auth && get('deckBio') !== '0';
const BIO = {};
window.onAuth = (id, ok) => { BIO[id]?.(!!ok); delete BIO[id]; };
const bio = title => new Promise(res => { const id = Math.random().toString(36).slice(2); BIO[id] = res; APP.auth(id, title); });
['sleep', 'restart', 'shutdown'].forEach(id => { const r0 = CAT[id].run; CAT[id].run = async () => { if (bioOn() && !await bio(CAT[id].n + ' the PC')) return { ok: false, error: 'Not confirmed' }; return r0(); }; });
$$('#power .key').forEach((b, i) => { const id = ['lock', 'screenoff', 'sleep', 'restart', 'shutdown', 'cancel'][i]; if (id) bind(b, CAT[id].run); });

/* ---------- alerts from the PC ---------- */
let alertN = null;
setInterval(async () => {
  if (document.hidden || !KEY || st.alert == null) return;
  if (alertN == null) { alertN = st.alert; return; }
  if (st.alert <= alertN) return;
  try { const r = await api('/api/alerts?after=' + alertN); alertN = r.n; r.alerts.forEach(a => { buzz([60, 60, 60]); toast(a.title + ': ' + a.text); }); } catch (e) {}
}, 2000);

/* ---------- Remote: PC sound, game pad, air mouse ---------- */
{
  const side = $('#scrSide');
  if (side) { const b = el('button', 'key xsnd'); face(b, 'vol', 'Sound'); b.onclick = () => { buzz(8); snd ? stopSound() : startSound(); }; side.append(b); }
  const ps = $('#p-pad .padside');
  if (ps) {
    const h = el('div', 'hh'), air = el('button', 'btn', 'Air mouse'), gp = el('button', 'btn', 'Game pad');
    air.id = 'airBtn'; air.onclick = () => { buzz(8); airOn ? airOff() : airStart(); }; gp.onclick = () => { buzz(8); openPad(); };
    h.append(air, gp); ps.append(h);
  }
}
let airOn = false, airAcc = [0, 0], airT = 0;
function airMove(dx, dy) {
  airAcc[0] += dx; airAcc[1] += dy; const now = Date.now(); if (now - airT < 16) return; airT = now;
  const x = Math.round(airAcc[0]), y = Math.round(airAcc[1]); if (!x && !y) return; airAcc = [airAcc[0] - x, airAcc[1] - y]; send('mouse', { dx: x, dy: y });
}
let airSeen = 0;
window.onGyro = (dx, dy) => { airSeen = 1; const k = (+get('deckSpd') || 100) / 100; airMove(dx * k, dy * k); };
function motion(e) { const r = e.rotationRate; if (!r) return; airSeen = 1; const k = (+get('deckSpd') || 100) / 100 * 0.35; airMove(-(r.alpha || 0) * k, -(r.beta || 0) * k); }
function airStart() {
  airOn = true; $('#airBtn')?.classList.add('on');
  if (APP?.gyro) APP.gyro(true); else if (window.DeviceMotionEvent) addEventListener('devicemotion', motion);
  airSeen = 0;
  toast('Air mouse on: turn the phone left/right and tilt it up/down. Tap the pad to click');
  setTimeout(() => { if (airOn && !airSeen) toast(APP?.gyro ? 'No movement yet: turn the phone a little' : 'Air mouse needs the new phone app: Tools > Updates > Get the new phone app', 1); }, 4000);
}
function airOff() { if (!airOn) return; airOn = false; $('#airBtn')?.classList.remove('on'); if (APP?.gyro) APP.gyro(false); removeEventListener('devicemotion', motion); }

/* game pad: an Xbox controller when the PC has ViGEmBus, else keyboard keys */
const PADKEYS = { up: 'w', left: 'a', down: 's', right: 'd', a: 'space', b: 'e', x: 'r', y: 'q', lb: 'shift', rb: 'ctrl', start: 'esc', back: 'tab' };
window.padOpen = false;
function padSend(btn, down) {
  buzz(down ? 10 : 0);
  if (X.pad) send('pad', { btn, down }); else send('keyhold', { key: PADKEYS[btn], down });
}
function openPad() {
  let g = $('#gpad'); if (g) g.remove();
  g = el('div'); g.id = 'gpad'; window.padOpen = true; openInput?.();
  const mk = (btn, label, cls) => { const b = el('button', 'gp ' + (cls || ''), label); b.dataset.b = btn;
    b.onpointerdown = e => { e.preventDefault(); b.setPointerCapture(e.pointerId); b.classList.add('on'); padSend(btn, true); };
    b.onpointerup = b.onpointercancel = () => { if (!b.classList.contains('on')) return; b.classList.remove('on'); padSend(btn, false); };
    b.oncontextmenu = e => e.preventDefault(); return b; };
  const left = el('div', 'gpl'), right = el('div', 'gpr'), mid = el('div', 'gpm'), top = el('div', 'gpt');
  left.append(mk('up', '▲', 'u'), mk('left', '◀', 'l'), mk('right', '▶', 'r'), mk('down', '▼', 'd'));
  right.append(mk('y', 'Y', 'u gy'), mk('x', 'X', 'l gx'), mk('b', 'B', 'r gb'), mk('a', 'A', 'd ga'));
  top.append(mk('lb', 'LB', 'sh'), mk('rb', 'RB', 'sh'));
  const close = el('button', 'btn', 'Close'); close.onclick = () => { g.querySelectorAll('.gp.on').forEach(b => b.onpointerup()); g.remove(); window.padOpen = false; };
  mid.append(mk('back', X.pad ? 'Back' : 'Tab', 'sm'), mk('start', X.pad ? 'Start' : 'Esc', 'sm'), close,
    el('small', '', X.pad ? 'Xbox controller' : 'Keys: WASD, Space, E, R, Q, Shift, Ctrl'));
  g.append(top, left, mid, right); document.body.append(g);
  if (!document.fullscreenElement && !APP) document.documentElement.requestFullscreen?.().catch(() => {});
}
