/* Phone Deck smart features: walk-away lock, flip to mute, snap to PC, paper to text, gesture keys, desk knock, busy light, room light, charger modes, desk dial, walk-away hand-off, behind-you alert.
   Loaded after extras.js and uses its helpers (X, XKEYS, card, xbtn, xrow, tgl, canMedia, act, sheet, toast, buzz…). */
IC.draw = 'M3 17c2-5 4-8 6-8s2 6 5 6 4-6 7-8';
IC.ocr = 'M6 3h9l4 4v14H6zM9 10h7M9 13.5h7M9 17h4';
IC.busy = 'M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.5 1 2.5h6c0-1 .2-1.7 1-2.5A6 6 0 0 0 12 3z';
IC.plug = 'M9 2v5M15 2v5M6 7h12v4a6 6 0 0 1-12 0zM12 17v5';
IC.dial = 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5';
IC.take = 'M12 3v11M8 10l4 4 4-4M7 21h10a2 2 0 0 0 2-2v-3H5v3a2 2 0 0 0 2 2z';
IC.cam = 'M3 8h4l2-3h6l2 3h4v11H3zM12 16.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z';

/* a trace of what the smart features do, written to the PC log (deck.log) */
const slog = m => { try { send('smart_log', { m }); } catch (e) {} };
addEventListener('error', e => slog('error: ' + e.message + ' @' + (e.filename || '').split('/').pop() + ':' + e.lineno));
addEventListener('unhandledrejection', e => slog('promise error: ' + (e.reason?.message || e.reason)));
slog('loaded; app ' + (APP?.version ? APP.version() : 'none') + ', flip sensor ' + (APP?.flip ? 'native' : 'web') + ', camera ' + (canMedia() ? 'yes' : 'no') + ', flip setting ' + get('deckFlip'));

/* ---------- deck keys ---------- */
const SMKEYS = {
  'sm:snap': { n: 'Snap to PC', i: 'cam', run: () => snapStart() },
  'sm:draw': { n: 'Draw', i: 'draw', run: () => drawPad() },
  'sm:busy': { n: 'Busy light', i: 'busy', run: () => busyLight() },
  'sm:dial': { n: 'Desk dial', i: 'dial', run: () => deskDial() },
  'sm:take': { n: 'Take the music', i: 'take', run: () => takeMusic() },
  'sm:ocr': { n: 'Paper to text', i: 'ocr', run: () => snapStart('text') },
};
const smBuild0 = buildKeys;
buildKeys = () => { smBuild0(); Object.assign(XKEYS, SMKEYS); };
Object.assign(XKEYS, SMKEYS);

/* ---------- Tools card ---------- */
const smTools0 = drawTools;
drawTools = () => { smTools0(); drawSmart(); };
const SHAPES = [['right', 'Line right', '→'], ['left', 'Line left', '←'], ['up', 'Line up', '↑'], ['down', 'Line down', '↓'], ['v', 'V', 'V'],
  ['caret', 'Upside-down V', 'Λ'], ['z', 'Z', 'Z'], ['l', 'L', 'L'], ['check', 'Check mark', '✓'], ['circle', 'Circle', '○']];
const shapeName = k => (SHAPES.find(s => s[0] === k) || [, k])[1];
/* four boxes: walk-away lock, flip to mute, snap to PC, gesture keys */
function drawSmart() {
  const s = X.smart || {}, aw = s.away || {};

  /* walk-away lock */
  const a = card('xAway', 'Walk-away lock'), sel = el('select');
  [[30, '30 s'], [60, '1 min'], [120, '2 min'], [300, '5 min'], [600, '10 min']].forEach(([v, n]) => { const o = el('option', '', n); o.value = v; o.selected = v === (aw.after || 60); sel.append(o); });
  sel.onchange = () => { if (aw.on) act('away_set', { on: true, after: +sel.value }, 'Saved'); };
  a.append(tgl('Lock the PC when I walk away with this phone', !!aw.on, async on => { const r = await act('away_set', { on, after: +sel.value }, on ? 'Walk-away lock on' : 'Walk-away lock off'); if (r?.ok) X.smart.away = r.away; return !!r?.ok; }),
    xrow('Lock after', { d: 'Phone gone and the PC unused this long' }, sel),
    el('p', 'hint desc', 'Keep Phone Deck open or in the background. Swiping it away counts as gone.'));

  /* walk-away hand-off */
  const h = card('xHand', 'Walk-away hand-off');
  h.append(tgl('Pause the music when I leave with this phone, play it again when I am back', !!aw.music, async music => { const r = await act('away_set', { music, after: +sel.value }, music ? 'Hand-off on' : 'Hand-off off'); if (r?.ok) X.smart.away = r.away; return !!r?.ok; }),
    el('p', 'hint desc', 'Uses the same wait as the walk-away lock. The music plays again once you touch the PC.'),
    xrow('Take the music with me', { d: 'Pauses the PC and opens the song in YouTube Music on this phone' }, xbtn('Take it', () => takeMusic(), 'go')));

  /* behind-you alert */
  const bh = card('xBehind', 'Behind-you alert');
  if (!APP?.faces) bh.append(el('p', 'hint', 'Needs the Phone Deck app 2.7 or newer. Tools > Settings > Updates.'));
  else {
    const bs = el('select'); [['hide', 'Hide my windows'], ['lock', 'Lock the PC'], ['warn', 'Only warn me on the phone']].forEach(([v, n]) => { const o = el('option', '', n); o.value = v; o.selected = v === (get('deckBehind') || 'hide'); bs.append(o); });
    bs.onchange = () => put('deckBehind', bs.value);
    const st2 = el('p', 'hint', guard ? guardMsg : ''); st2.id = 'guardMsg';
    bh.append(tgl('Watch behind me with the front camera', !!guard, on => { guardWatch(on); return true; }),
      xrow('When someone looks', { d: 'A second face for 2 seconds' }, bs), st2,
      el('p', 'hint desc', 'Prop the phone up facing you. Faces are found on the phone; no picture leaves it. An eye shows while it watches.'));
  }

  /* flip to mute */
  const f = card('xFlip', 'Flip to mute');
  f.append(tgl('Face down: mute the mic and pause music', get('deckFlip') === '1', on => { put('deckFlip', on ? '1' : '0'); flipWatch(on); if (on) toast('Put the phone face down on the desk to try it'); }),
    el('p', APP?.flip ? 'hint desc' : 'hint', APP?.flip ? 'Face up again brings both back.' : 'Works best in the Phone Deck app (Tools > Settings > Updates).'));

  /* snap to PC */
  const sn = card('xSnap', 'Snap to PC');
  sn.append(xrow('Take a photo', { d: 'It lands in the PC clipboard: Ctrl+V in Paint, Discord, a folder…' }, xbtn('Snap', () => snapStart(), 'go')),
    xrow('Paper to text', { d: 'Photograph a page, a receipt, a board: its text lands in the PC clipboard. English and Arabic, read on the PC' }, xbtn('Read text', () => snapStart('text'))),
    tgl('Paste it right away where the PC cursor is', get('deckSnapPaste') === '1', on => put('deckSnapPaste', on ? '1' : '0')));

  /* gesture keys */
  const gc = card('xGest', 'Gesture keys'), g = s.gestures || {}, l = el('div', 'xl');
  SHAPES.forEach(([k, n, glyph]) => {
    const id = g[k], row = xrow(n, id ? '→ ' + (item(id)?.n || id) : 'Not set', xbtn(id ? 'Change' : 'Set', () => pickGesture(k)),
      id && xbtn('Clear', () => saveGestures({ ...g, [k]: '' }), 'red'));
    row.prepend(el('span', 'gglyph', glyph)); l.append(row);
  });
  gc.append(el('p', 'hint desc', 'Draw a shape to run a key. Add the Draw key to the deck to open the pad.'), l, xbtn('Try drawing', () => drawPad(), 'go'));

  drawKnock();

  /* busy light */
  const bl = card('xBusy', 'Busy light');
  bl.append(el('p', 'hint desc', 'Prop the phone up facing the door. It glows red while you are on a call or on camera (Discord, Teams, any app), green when you are free.'),
    xbtn('Start the busy light', () => busyLight(), 'go'), el('p', 'hint desc', 'Tap the light to set busy or free by hand. Add the Busy light key to the deck to start it fast.'));

  drawRoom();
  drawCharge();

  const dc = card('xDial', 'Desk dial');
  dc.append(el('p', 'hint desc', 'Lay the phone flat and turn it like a knob: volume, scrolling, or moving through a video. Tap the screen to mute or pause.'),
    xbtn('Start the dial', () => deskDial(), 'go'), el('p', 'hint desc', 'It only listens while the dial is open. Add the Desk dial key to the deck to start it fast.'));
}

/* ---------- charger modes: plugged in on the desk = one thing, unplugged in the pocket = another ---------- */
const CH_IN = [['deck', 'Deck, screen stays on'], ['busy', 'Busy light']], CH_OUT = [['pocket', 'Pocket remote, screen may sleep'], ['none', 'Nothing']];
function drawCharge() {
  const cc = card('xCharge', 'Charger modes');
  const pick = (list, key, def) => { const s = el('select'); list.forEach(([v, n]) => { const o = el('option', '', n); o.value = v; o.selected = v === (get(key) || def); s.append(o); }); s.onchange = () => put(key, s.value); return s; };
  cc.append(tgl('Change mode when I plug or unplug the phone', get('deckCharge') === '1', on => { put('deckCharge', on ? '1' : '0'); chargeWatch(on); if (on) toast('Plug the phone in or unplug it to try'); }),
    xrow('Plugged in', { d: 'On the desk charger' }, pick(CH_IN, 'deckChargeIn', 'deck')),
    xrow('Unplugged', { d: 'Picked up, in the pocket' }, pick(CH_OUT, 'deckChargeOut', 'pocket')),
    el('p', 'hint desc', 'The pocket remote has big buttons for music and volume you can use without looking.'), xbtn('Open the pocket remote', () => pocket()));
}
let chargeOn = false, plugged = null;
async function chargeWatch(on) {
  if (on === chargeOn) return; chargeOn = on;
  slog('charge: watch ' + on + (APP?.power ? ' (native)' : ' (web)'));
  if (APP?.power) { APP.power(on); if (on) plugged = APP.charging(); return; }
  try {
    const b = await navigator.getBattery(); plugged = b.charging;
    b.onchargingchange = on ? () => onCharge(b.charging ? 1 : 0) : null;
  } catch (e) { slog('charge: no battery info'); }
}
window.onCharge = p => {
  p = !!+p; if (!chargeOn || p === plugged) return; plugged = p;
  slog('charge: ' + (p ? 'plugged in' : 'unplugged'));
  if (p) {
    $('#pocket')?.remove(); APP?.awake?.(true);
    if ((get('deckChargeIn') || 'deck') === 'busy') busyLight(); else { $('#busyL')?.remove(); go('deck'); toast('On the charger: deck mode'); }
  } else {
    $('#busyL')?.remove();
    if ((get('deckChargeOut') || 'pocket') === 'pocket') { APP?.awake?.(false); pocket(); }
  }
};
/* big buttons for music and volume: easy to hit without looking */
async function pocket() {
  $('#pocket')?.remove();
  const d = el('div'), t = el('div', 'pk-title'), g = el('div', 'pk-grid');
  d.id = 'pocket';
  const B = (icon, label, fn, cls = '') => { const b = el('button', 'pk ' + cls); b.append(svg(icon), el('span', '', label)); b.onclick = () => { buzz(15); fn(); }; return b; };
  g.append(B('prev', 'Previous', () => act('media', { cmd: 'prev' })), B('play', 'Play / pause', () => act('media', { cmd: 'play' }), 'big'), B('next', 'Next', () => act('media', { cmd: 'next' })),
    B('down', 'Volume −', () => act('volstep', { value: -6 })), B('mic', 'Mic', () => act('mic')), B('up', 'Volume +', () => act('volstep', { value: 6 })));
  const x = el('button', 'btn', 'Close'); x.onclick = () => { clearInterval(tm); d.remove(); };
  d.append(t, g, x); document.body.append(d);
  const song = () => { const n = $('#mTt')?.textContent, a = $('#mA')?.textContent; t.textContent = n ? n + (a ? ' · ' + a : '') : 'Nothing playing'; };
  song(); const tm = setInterval(song, 2000);
}
if (get('deckCharge') === '1') chargeWatch(true);

/* ---------- room light sync: the phone's light sensor sets the laptop brightness (and dark mode) ---------- */
let roomOn = null;
function drawRoom() {
  const c = X.smart?.room || {}, rc = card('xRoom', 'Room light'), live = el('p', 'hint', roomNow || 'Reading the room…');
  live.id = 'roomLive';
  const save = async ch => { const r = await act('room_set', { ...c, ...ch }, 'Saved'); if (r?.ok) { X.smart.room = r.room; roomWatch(r.room.on); } return !!r?.ok; };
  const off = el('input'); off.type = 'range'; off.min = -30; off.max = 30; off.step = 5; off.value = c.offset || 0;
  off.onchange = () => save({ offset: +off.value });
  if (!APP?.light) { rc.append(el('p', 'hint', 'Needs the Phone Deck app 2.7 or newer: browsers cannot read the light sensor. Tools > Settings > Updates.')); return; }
  rc.append(tgl('Match the laptop brightness to the room', !!c.on, on => save({ on })),
    tgl('Dark mode when the room is dark', !!c.dark, dark => save({ dark })),
    xrow('Darker  ←  →  Brighter', { d: 'Moves the whole curve' }, off), live,
    el('p', 'hint desc', 'Keep the phone face up on the desk. If you change the brightness yourself, it waits 20 minutes.'));
  if (roomOn === null) roomWatch(!!c.on);
}
let roomNow = '';
function roomWatch(on) { if (roomOn === on || !APP?.light) return; roomOn = on; slog('room: watch ' + on); APP.light(on); }
window.onLux = async lux => {
  if (lux < 0) return toast('This phone has no light sensor', 1);
  const r = await act('room', { lux: Math.round(lux) });
  if (!r?.ok) return;
  roomNow = 'Room: ' + Math.round(lux) + ' lux' + (r.paused ? ' · paused ' + Math.ceil(r.paused / 60) + ' min (you changed it)' : r.brightness != null ? ' → brightness ' + r.brightness + ' %' : '') + (r.darkmode != null ? (r.darkmode ? ' · dark mode' : ' · light mode') : '');
  const l = $('#roomLive'); if (l) l.textContent = roomNow;
};

/* ---------- desk knock: knock on the desk next to the phone to run a key ---------- */
/* levels from real phones: a knuckle on the desk 20 cm away moves a lying phone by about 0.2 to 1 m/s² */
const KSENS = [['high', 'Gentle knocks', 0.22], ['normal', 'Normal', 0.45], ['low', 'Hard knocks only', 0.9]];
const knockThr = () => (KSENS.find(s => s[0] === get('deckKnockSens')) || KSENS[1])[2];
let knockTesting = null;
function drawKnock() {
  const kc = card('xKnock', 'Desk knock'), k = X.smart?.knocks || {}, l = el('div', 'xl'), sel = el('select');
  KSENS.forEach(([v, n]) => { const o = el('option', '', n); o.value = v; o.selected = v === (get('deckKnockSens') || 'normal'); sel.append(o); });
  sel.onchange = () => { put('deckKnockSens', sel.value); if (get('deckKnock') === '1') knockWatch(true); };
  ['2', '3', '4'].forEach(n => {
    const id = k[n];
    l.append(xrow(n + ' knocks', id ? '→ ' + (item(id)?.n || id) : 'Not set', xbtn(id ? 'Change' : 'Set', () => pickKnock(n)), id && xbtn('Clear', () => saveKnocks({ ...k, [n]: '' }), 'red')));
  });
  kc.append(tgl('Knock on the desk to run a key', get('deckKnock') === '1', on => { put('deckKnock', on ? '1' : '0'); knockWatch(on); if (on) toast('Leave the phone on the desk and knock twice next to it'); }),
    el('p', 'hint desc', 'The phone lies on the desk and feels the knocks. Taps on its screen do not count.' + (APP?.knock ? '' : ' Works best in the Phone Deck app 2.8 (Tools > Settings > Updates).')),
    xrow('Sensitivity', { d: 'Lower it if it fires by itself, raise it if it misses knocks' }, sel), l, xbtn('Test the knocks', () => knockTest()));
}
async function saveKnocks(k) {
  const clean = {}; for (const n in k) if (k[n]) clean[n] = k[n];
  const r = await act('knocks_set', { knocks: clean }, 'Saved'); if (r?.ok) { X.smart = { ...(X.smart || {}), knocks: r.knocks }; drawSmart(); }
}
const keyChoices = () => [...new Set([...apps.map(a => 'app:' + a.name), ...custom.map(c => c.id), ...Object.keys(XKEYS).filter(i => i !== 'sm:draw'), ...Object.keys(CAT)])].filter(i => item(i)?.n);
async function pickKnock(n) {
  const s = el('select'); keyChoices().forEach(i => { const o = el('option', '', item(i).n); o.value = i; o.selected = i === X.smart?.knocks?.[n]; s.append(o); });
  if (await sheet(n + ' knocks run…', '', s, [['Cancel', null], ['Save', 1, 'go']])) saveKnocks({ ...(X.smart?.knocks || {}), [n]: s.value });
}
/* a window that shows every knock it feels, and runs nothing */
async function knockTest() {
  const box = el('div', 'ktest'), bar = el('i'), log = el('p', 'hint', 'Lay the phone flat on the desk and let go. Knock twice with a knuckle about a hand away from it. The bar shows every bump and turns green when one is strong enough.');
  const track = el('div', 'kbar'); track.append(bar); box.append(track, log);
  knockTesting = { bar, log }; knockWatch(true, true);
  await sheet('Test the knocks', 'Nothing runs while this is open.', box, [['Done', 1, 'go']]);
  knockTesting = null; knockWatch(get('deckKnock') === '1');
}
window.onKnockHit = s => {   /* a knock that counted */
  if (!knockTesting) return;
  knockTesting.log.textContent = 'Knock! (strength ' + (s / knockThr()).toFixed(1) + ')';
};
window.onKnock = (n, s) => {
  if (knockTesting) { buzz(20); knockTesting.log.textContent = n + ' knocks heard. That works!'; slog('knock test: ' + n + ' knocks heard'); return; }
  const id = X.smart?.knocks?.[n], it = id && item(id);
  slog('knock: ' + n + ' -> ' + (id || 'nothing'));
  if (!it) return toast(n + ' knocks: give them a key in Tools > Desk');
  buzz(20); toast(n + ' knocks → ' + it.n); it.run?.(); send('knock', { n, key: it.n });
};
/* every bump the sensor feels (app 2.8+ and the browser): decide here what is a knock, and count them */
const kn = { count: 0, last: 0, quiet: 0, max: 0, timer: null, peak: 0, peakAt: 0, armed: true };
window.onKnockRaw = (s, before, sinceTouch) => {
  const now = performance.now(), thr = knockThr();
  if (knockTesting) {
    knockTesting.bar.style.width = Math.min(100, s / (thr * 2) * 100) + '%';
    knockTesting.bar.classList.toggle('over', s > thr);
    kn.peak = Math.max(kn.peak, s);
    if (now - kn.peakAt > 2500) { if (kn.peak > 0.1) slog('knock test: strongest bump ' + kn.peak.toFixed(2) + ', needs ' + thr + ', moving ' + (+before).toFixed(2)); kn.peak = 0; kn.peakAt = now; }
  }
  if (sinceTouch < 500) { kn.count = 0; return; }                                         // a tap on the screen
  if (s > 15) { kn.count = 0; kn.quiet = now + 800; return; }                              // the phone itself was hit or picked up
  const going = kn.count && now - kn.last < 700;                                           // in the middle of knocking
  // moving = shaking before the FIRST knock; the ringing of one knock must not cancel the next one
  if (!going && before > Math.max(0.35, thr * 0.8)) { kn.count = 0; kn.quiet = now + 600; return; }
  if (s < thr * 0.5 || now - kn.last > 250) kn.armed = true;                               // the last knock has died down
  if (s < thr || now < kn.quiet || !kn.armed || now - kn.last < 150) return;              // one knock = one count, not its echo
  if (!going) { kn.count = 0; kn.max = 0; }
  kn.count++; kn.last = now; kn.armed = false; kn.max = Math.max(kn.max, s); onKnockHit(s);
  clearTimeout(kn.timer); kn.timer = setTimeout(() => {
    const n = kn.count; kn.count = 0; kn.armed = true;
    if (n >= 2 && n <= 4) onKnock(n, kn.max); else if (n && !knockTesting) slog('knock: ' + n + ' knock' + (n > 1 ? 's' : '') + ' felt, not counted');
  }, 700);
};
/* the browser's own sensor, when the app is not there (slower, so it misses soft knocks) */
let kw = null;
function knockWeb(on) {
  if (kw) { removeEventListener('devicemotion', kw.m); removeEventListener('pointerdown', kw.t, true); kw = null; }
  if (!on) return;
  let low = null, busy = 0, touch = -1e9;
  kw = { t: () => touch = performance.now(), m: e => {
    const a = e.accelerationIncludingGravity; if (!a || a.x == null) return;
    const v = [a.x, a.y, a.z];
    if (!low) { low = v; return; }
    const d = v.map((x, i) => x - low[i]); low = low.map((x, i) => x + (v[i] - x) * 0.15);
    const hit = Math.hypot(...d), before = busy; busy = busy * 0.9 + hit * 0.1;
    if (hit > 0.05) onKnockRaw(hit, before, performance.now() - touch);
  } };
  addEventListener('devicemotion', kw.m); addEventListener('pointerdown', kw.t, true);
}
function knockWatch(on, test = false) {
  slog('knock: watch ' + on + (test ? ' test' : '') + (APP?.knock ? ' (app ' + (APP.version?.() || '?') + ')' : ' (web)') + ' needs ' + knockThr());
  kn.count = 0;
  if (APP?.knock) return APP.knock(on, knockThr(), test);
  knockWeb(on);
}
if (get('deckKnock') === '1') knockWatch(true);
async function saveGestures(g) {
  const clean = {}; for (const k in g) if (g[k]) clean[k] = g[k];
  const r = await act('gestures_set', { gestures: clean }, 'Saved'); if (r?.ok) { X.smart = { ...(X.smart || {}), gestures: r.gestures }; drawSmart(); }
}
async function pickGesture(k) {
  const ids = keyChoices();
  const s = el('select'); ids.forEach(i => { const o = el('option', '', item(i).n); o.value = i; o.selected = i === X.smart?.gestures?.[k]; s.append(o); });
  if (await sheet('Draw ' + shapeName(k) + ' to run…', '', s, [['Cancel', null], ['Save', 1, 'go']])) saveGestures({ ...(X.smart?.gestures || {}), [k]: s.value });
}

/* ---------- gesture recognizer: resample, center, scale, compare (direction matters, so → and ← differ) ---------- */
function resample(p, n = 32) {
  const L = [0]; for (let i = 1; i < p.length; i++) L.push(L[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]));
  const tot = L[L.length - 1] || 1, out = []; let j = 0;
  for (let k = 0; k < n; k++) {
    const t = tot * k / (n - 1); while (j < p.length - 2 && L[j + 1] < t) j++;
    const f = Math.min(1, (t - L[j]) / ((L[j + 1] - L[j]) || 1)); out.push([p[j][0] + (p[j + 1][0] - p[j][0]) * f, p[j][1] + (p[j + 1][1] - p[j][1]) * f]);
  }
  return out;
}
function normPts(p) {
  const r = resample(p), cx = r.reduce((a, q) => a + q[0], 0) / r.length, cy = r.reduce((a, q) => a + q[1], 0) / r.length;
  const xs = r.map(q => q[0]), ys = r.map(q => q[1]), sz = Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) || 1;
  return r.map(q => [(q[0] - cx) / sz, (q[1] - cy) / sz]);
}
const circ = (dir, a0) => Array.from({ length: 41 }, (_, i) => { const a = a0 + dir * i / 40 * 2 * Math.PI; return [Math.cos(a), Math.sin(a)]; });
const TPL = [['right', [[0, 0], [1, 0]]], ['left', [[1, 0], [0, 0]]], ['up', [[0, 1], [0, 0]]], ['down', [[0, 0], [0, 1]]],
  ['v', [[0, 0], [.5, 1], [1, 0]]], ['caret', [[0, 1], [.5, 0], [1, 1]]], ['z', [[0, 0], [1, 0], [0, 1], [1, 1]]], ['l', [[0, 0], [0, 1], [.7, 1]]],
  ['check', [[0, .55], [.35, 1], [1, 0]]],
  ...[1, -1].flatMap(d => Array.from({ length: 8 }, (_, i) => ['circle', circ(d, i * Math.PI / 4)]))].map(([k, p]) => [k, normPts(p)]);
function recognize(p) {
  if (p.length < 2) return null;
  const xs = p.map(q => q[0]), ys = p.map(q => q[1]);
  if (Math.max(Math.max(...xs) - Math.min(...xs), Math.max(...ys) - Math.min(...ys)) < 40) return null;  /* a tap, not a shape */
  const u = normPts(p); let best = null, bd = 1e9;
  TPL.forEach(([k, t]) => { let d = 0; for (let i = 0; i < u.length; i++) d += Math.hypot(u[i][0] - t[i][0], u[i][1] - t[i][1]); d /= u.length; if (d < bd) { bd = d; best = k; } });
  return bd < 0.3 ? best : null;
}
window.gestureTest = recognize;  /* for checking from the console */

/* ---------- drawing pad ---------- */
function drawPad() {
  $('#gdraw')?.remove();
  const d = el('div'), cv = document.createElement('canvas'), tip = el('p', 'gtip', 'Draw a shape'), close = el('button', 'btn', 'Close'), dpr = devicePixelRatio || 1;
  d.id = 'gdraw'; d.append(cv, tip, close); document.body.append(d);
  cv.width = innerWidth * dpr; cv.height = innerHeight * dpr;
  const g = cv.getContext('2d'); let pts = [];
  const set = t => tip.textContent = t;
  cv.onpointerdown = e => {
    cv.setPointerCapture(e.pointerId); pts = [[e.clientX, e.clientY]];
    g.clearRect(0, 0, cv.width, cv.height); g.lineWidth = 7 * dpr; g.lineCap = g.lineJoin = 'round'; g.strokeStyle = '#7aa2ff';
    g.beginPath(); g.moveTo(e.clientX * dpr, e.clientY * dpr);
  };
  cv.onpointermove = e => {
    if (!pts.length) return;
    (e.getCoalescedEvents?.() || [e]).forEach(q => { pts.push([q.clientX, q.clientY]); g.lineTo(q.clientX * dpr, q.clientY * dpr); });
    g.stroke();
  };
  cv.onpointerup = e => {
    if (!pts.length) return; pts.push([e.clientX, e.clientY]);
    const k = recognize(pts); pts = [];
    if (!k) { buzz([30, 40, 30]); return set('Not sure what that was. Try again'); }
    const id = X.smart?.gestures?.[k], it = id && item(id);
    if (!it) { buzz(20); return set('That was ' + shapeName(k) + '. Give it a key in Tools > Smart features'); }
    buzz(25); set(shapeName(k) + ' → ' + it.n); setTimeout(() => d.remove(), 300); it.run?.();
  };
  close.onclick = () => d.remove();
}

/* ---------- snap to PC ---------- */
async function snapStart(mode = 'photo') {
  slog('snap: start ' + mode);
  const txt = mode === 'text', scr = mode === 'screen';
  if (!canMedia()) { slog('snap: no in-page camera, using the picker'); return snapPick(mode); }
  let stream;
  try { stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1920 }, height: { ideal: 1080 } }, audio: false }); }
  catch (e) { slog('snap: camera refused: ' + e.name + ' ' + e.message); return snapPick(mode); }
  const v = el('video'); v.playsInline = true; v.muted = true; v.srcObject = stream; v.className = 'xprev snapv'; v.play().catch(() => {});
  const a = await sheet(txt ? 'Paper to text' : scr ? 'Photo of the screen' : 'Snap to PC',
    txt ? 'Fill the screen with the text, hold still, then Read.' : scr ? 'Point at the part of the PC screen you want, straight on, then Grab. A sharp screenshot of that part goes to the PC clipboard.' : 'Point at anything, then Snap. The photo goes to the PC clipboard.',
    v, [['Cancel', null], ['Gallery', 'g'], [txt ? 'Read' : scr ? 'Grab' : 'Snap', 's', 'go']]);
  let blob = null;
  slog('snap: sheet answer ' + a + ', video ' + v.videoWidth + 'x' + v.videoHeight);
  if (a === 's' && v.videoWidth) {
    const k = Math.min(1, 2048 / Math.max(v.videoWidth, v.videoHeight)), c = document.createElement('canvas');
    c.width = Math.round(v.videoWidth * k); c.height = Math.round(v.videoHeight * k); c.getContext('2d').drawImage(v, 0, 0, c.width, c.height);
    blob = await new Promise(r => c.toBlob(r, 'image/jpeg', 0.9));
  }
  stream.getTracks().forEach(t => t.stop());
  if (a === 'g') return snapPick(mode);
  if (blob) snapSend(blob, mode);
}
function snapPick(mode) { slog('snap: picker'); const i = el('input'); i.type = 'file'; i.accept = 'image/*'; i.setAttribute('capture', 'environment'); i.onchange = () => i.files[0] && snapSend(i.files[0], mode); i.click(); }
async function shrink(file) {
  const b = await createImageBitmap(file), k = Math.min(1, 2048 / Math.max(b.width, b.height)), c = document.createElement('canvas');
  c.width = Math.round(b.width * k); c.height = Math.round(b.height * k); c.getContext('2d').drawImage(b, 0, 0, c.width, c.height);
  return new Promise(r => c.toBlob(r, 'image/jpeg', 0.9));
}
async function snapSend(file, mode = 'photo') {
  slog('snap: sending ' + file.size + ' bytes ' + file.type + ' for ' + mode);
  toast(mode === 'text' ? 'Reading the text on the PC…' : mode === 'screen' ? 'Finding that part on the PC screen…' : 'Sending the photo…');
  let blob = file; if (file.size > 1.5e6 || file.type !== 'image/jpeg') blob = await shrink(file).catch(() => file);
  const d = new Date(), z = n => String(n).padStart(2, '0');
  const name = `Snap ${d.getFullYear()}-${z(d.getMonth() + 1)}-${z(d.getDate())} ${z(d.getHours())}-${z(d.getMinutes())}-${z(d.getSeconds())}.jpg`;
  const up = await fetch('/api/upload?name=' + encodeURIComponent(name), { method: 'POST', headers: { 'X-Key': KEY }, body: blob }).then(r => r.json()).catch(() => null);
  slog('snap: upload ' + JSON.stringify(up));
  if (!up?.ok) return toast(up?.error || 'Could not send the photo', 1);
  const paste = get('deckSnapPaste') === '1';
  if (mode === 'text') return ocrDone(await act('ocr', { name: up.name, paste }), paste);
  if (mode === 'screen') { const r = await act('screenshot_of', { name: up.name, paste }); if (r?.ok) { buzz([20, 40, 20]); toast((paste ? 'Screenshot pasted' : 'Screenshot in the PC clipboard: press Ctrl+V') + ' (' + r.size.join('×') + ')'); } return; }
  const r = await act('snap', { name: up.name, paste });
  if (r?.ok) { buzz([20, 40, 20]); toast(paste ? 'Photo pasted on the PC' : 'Photo in the PC clipboard: press Ctrl+V'); }
}

/* what Paper to text read: shown on the phone too, so you can check it */
async function ocrDone(r, paste) {
  if (!r?.ok) return;
  buzz([20, 40, 20]);
  const t = el('textarea'); t.value = r.text; t.rows = 6; t.readOnly = true; t.dir = 'auto'; t.className = 'ocrtext';
  const n = r.text.split(/\s+/).filter(Boolean).length;
  await sheet(paste ? 'Text pasted on the PC' : 'Text in the PC clipboard', n + ' words. ' + (paste ? '' : 'Press Ctrl+V on the PC.'), t, [['Done', 1, 'go']]);
}

/* ---------- busy light: the whole phone screen is a red / green light for the room ---------- */
const BUSY = { free: ['Free', 'Come in'], call: ['On a call', 'Please wait'], camera: ['On camera', 'Please stay out of view'], busy: ['Busy', 'Please wait'] };
async function busyLight() {
  $('#busyL')?.remove();
  const d = el('div'), big = el('div', 'bl-big'), sub = el('div', 'bl-sub'), why = el('div', 'bl-why'), clock = el('div', 'bl-clock'), bar = el('div', 'bl-bar');
  d.id = 'busyL'; d.append(clock, big, sub, why, bar); document.body.append(d);
  let last = '', lock = null, timer = null, hide = null;
  try { lock = await navigator.wakeLock?.request('screen'); } catch (e) { }
  const show = r => {
    if (!r?.ok) return;
    const [t, s2] = BUSY[r.state] || BUSY.free;
    d.className = 'bl-' + r.state; big.textContent = t; sub.textContent = s2;
    const apps = [...r.mic, ...r.camera.filter(a => !r.mic.includes(a))];
    why.textContent = r.mode !== 'auto' ? 'Set by hand' + (r.until ? ' until ' + new Date(r.until * 1000).toTimeString().slice(0, 5) : '') : apps.length ? apps.join(', ') : '';
    if (last && r.state !== last) buzz(30);
    last = r.state;
  };
  const poll = async (body = {}) => show(await act('busy', body));
  const tick = () => { clock.textContent = new Date().toTimeString().slice(0, 5); };
  const close = () => { clearInterval(timer); lock?.release?.().catch(() => {}); d.remove(); slog('busy light: closed'); };
  [['Auto', { mode: 'auto' }], ['Busy 30 min', { mode: 'busy', mins: 30 }], ['Busy 1 h', { mode: 'busy', mins: 60 }], ['Free', { mode: 'free', mins: 60 }]]
    .forEach(([n, b]) => { const x = el('button', 'btn', n); x.onclick = e => { e.stopPropagation(); buzz(10); poll(b); }; bar.append(x); });
  const x = el('button', 'btn red', 'Close'); x.onclick = e => { e.stopPropagation(); close(); }; bar.append(x);
  d.onclick = () => { d.classList.toggle('bl-menu'); clearTimeout(hide); hide = setTimeout(() => d.classList.remove('bl-menu'), 6000); };
  tick(); poll(); timer = setInterval(() => { tick(); poll(); }, 2000);
  slog('busy light: on');
}

/* ---------- desk dial: turn the flat phone like a knob ---------- */
const DIALS = [
  ['vol', 'Volume', 3, n => act('volstep', { value: n * 2 }), () => act('mute')],          // 3° = 2 %
  ['scroll', 'Scroll', 12, n => send('scroll', { dy: -n * 120 }), () => act('keys', { combo: 'home' })],
  ['video', 'Video', 15, n => act('keys', { combo: n > 0 ? 'right' : 'left' }), () => act('keys', { combo: 'space' })],
];
let dialMode = get('deckDial') || 'vol', dialAcc = 0, dialSpin = 0, dialBusy = false;
function deskDial() {
  $('#dialD')?.remove();
  const d = el('div'), ring = el('div', 'dl-ring'), mark = el('i'), lab = el('div', 'dl-lab'), chips = el('div', 'seg dl-modes'), x = el('button', 'btn', 'Close'), hint = el('p', 'hint', 'Turn the phone on the desk. Tap the dial to ' + 'mute / go to top / pause');
  d.id = 'dialD'; ring.append(mark, lab); d.append(chips, ring, hint, x); document.body.append(d);
  const mode = () => DIALS.find(m => m[0] === dialMode) || DIALS[0];
  const paint = () => { [...chips.children].forEach(b => b.classList.toggle('on', b.dataset.m === dialMode)); lab.textContent = mode()[1]; hint.textContent = 'Turn the phone on the desk. Tap the dial: ' + ['mute', 'top of the page', 'pause'][DIALS.indexOf(mode())]; };
  DIALS.forEach(([k, n]) => { const b = el('button', '', n); b.dataset.m = k; b.onclick = () => { buzz(8); dialMode = k; put('deckDial', k); dialAcc = 0; paint(); }; chips.append(b); });
  ring.onclick = () => { buzz(20); mode()[4](); };
  window.onDial = deg => {
    dialSpin += deg; mark.parentNode.style.setProperty('--r', (-dialSpin) + 'deg');
    const [, , step, fn] = mode(); dialAcc += deg;       // deg > 0: turned clockwise (seen from above) = up / more
    const n = Math.trunc(dialAcc / step); if (!n || dialBusy) return;
    dialAcc -= n * step; buzz(4); dialBusy = true; Promise.resolve(fn(n)).finally(() => dialBusy = false);
  };
  let alpha = null; const web = e => { if (e.alpha == null) return; if (alpha != null) { let dd = e.alpha - alpha; if (dd > 180) dd -= 360; if (dd < -180) dd += 360; onDial(-dd); } alpha = e.alpha; };
  const stop = () => { if (APP?.dial) APP.dial(false); else removeEventListener('deviceorientation', web); window.onDial = null; d.remove(); slog('dial: closed'); };
  x.onclick = stop;
  if (APP?.dial) APP.dial(true); else addEventListener('deviceorientation', web);
  paint(); slog('dial: open ' + dialMode + (APP?.dial ? ' (native)' : ' (web)'));
}

/* ---------- take the music: pause the PC, go on with the same song on the phone ---------- */
async function takeMusic() {
  const r = await act('take', {});
  if (!r?.ok) return;
  const at = Math.floor(r.position || 0), mm = Math.floor(at / 60) + ':' + String(at % 60).padStart(2, '0');
  const url = 'https://music.youtube.com/search?q=' + encodeURIComponent([r.title, r.artist].filter(Boolean).join(' '));
  slog('take: ' + r.title + ' at ' + mm);
  buzz([20, 40, 20]); toast('PC paused. It was at ' + mm);
  if (APP) location.href = url; else window.open(url, '_blank');
}

/* ---------- behind-you alert: the front camera counts faces; a second one = someone behind you ---------- */
let guard = null, guardMsg = '';
/* one front camera, shared: every 0.7 s it counts the faces and tells each feature that listens (behind-you alert, look-away pause) */
const faceCam = { subs: new Map(), s: null, t: null, starting: null };
faceCam.sub = async (id, fn) => {
  faceCam.subs.set(id, fn);
  if (faceCam.s || faceCam.starting) return faceCam.starting || true;
  faceCam.starting = (async () => {
    let s2; try { s2 = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'user', width: { ideal: 640 }, height: { ideal: 480 } }, audio: false }); }
    catch (e) { toast('The camera is not allowed: ' + e.name, 1); faceCam.subs.clear(); return false; }
    finally { faceCam.starting = null; }
    if (!faceCam.subs.size) { s2.getTracks().forEach(t => t.stop()); return false; }
    const v = el('video'); v.playsInline = v.muted = true; v.srcObject = s2; v.play().catch(() => {});
    const c = document.createElement('canvas'), g = c.getContext('2d');
    faceCam.s = s2; faceCam.t = setInterval(() => {
      if (!v.videoWidth || document.hidden) return;
      const k = 480 / v.videoWidth; c.width = 480; c.height = Math.round(v.videoHeight * k); g.drawImage(v, 0, 0, c.width, c.height);
      /* app 3.0 also says where each face is (posture nudge, fell-asleep pause): [{x, y, d = eye distance}] in 0..1 of the picture width */
      const url = c.toDataURL('image/jpeg', 0.7); let n, boxes = null;
      if (APP.faceBox) {
        const r = APP.faceBox(url);
        if (r === 'x') n = -1;
        else { boxes = r ? r.split(';').map(q => { const [x, y, d, cf] = q.split(',').map(Number); return { x: x / c.width, y: y / c.width, d: d / c.width, cf }; }) : []; n = boxes.length; }
      } else n = APP.faces(url);
      faceCam.subs.forEach(f => { try { f(n, boxes, c); } catch (e) { slog('faces: ' + e.message); } });
    }, 700);
    return true;
  })();
  return faceCam.starting;
};
faceCam.unsub = id => {
  faceCam.subs.delete(id);
  if (faceCam.subs.size || !faceCam.s) return;
  clearInterval(faceCam.t); faceCam.s.getTracks().forEach(t => t.stop()); faceCam.s = null;
};
window.faceCam = faceCam;
async function guardWatch(on) {
  if (!on) { if (guard) { faceCam.unsub('guard'); $('#guardDot')?.remove(); guard = null; slog('behind: off'); } return; }
  if (guard || !APP?.faces) return;
  const dot = el('div', '', '👁'); dot.id = 'guardDot'; dot.title = 'Behind-you alert is watching';
  dot.onclick = () => { go('more'); window.toolsShow?.('smart'); };
  let seen = 0;
  guard = {};
  const ok = await faceCam.sub('guard', n => {
    seen = n >= 2 ? seen + 1 : 0;
    guardMsg = n < 0 ? 'Could not read the camera' : n === 0 ? 'Watching: no face' : n === 1 ? 'Watching: 1 face (you)' : 'Watching: ' + n + ' faces!';
    const m = $('#guardMsg'); if (m) m.textContent = guardMsg;
    dot.classList.toggle('alert', n >= 2);
    if (seen === 3) {   /* about 2 seconds */
      const what = get('deckBehind') || 'hide';
      buzz([60, 60, 60]); toast('Someone is behind you' + (what === 'hide' ? ': windows hidden' : what === 'lock' ? ': PC locked' : ''), 1);
      slog('behind: ' + n + ' faces, ' + what);
      if (what !== 'warn') act('behind', { do: what, faces: n });
    }
  });
  if (!ok) { guard = null; return; }
  document.body.append(dot);
  slog('behind: on');
}

/* ---------- flip to mute ---------- */
let flipped = false, flipT = null, flipWant = null;
async function flipTo(down) {
  if (down === flipped) return; flipped = down; buzz(down ? [30, 60, 30] : 20);
  const r = await act('flip', { down });
  if (!r?.ok) return;
  if (down) toast(r.muted || r.paused ? 'Face down: ' + [r.muted && 'mic muted', r.paused && 'music paused'].filter(Boolean).join(', ') : 'Face down (mic already off, nothing playing)');
  else toast('Face up: mic and music back');
}
window.onFlip = d => { slog('flip: sensor says ' + d); flipTo(!!+d); };  /* from the phone app's sensor */
function orient(e) {
  if (e.beta == null) return;
  const b = Math.abs(e.beta), want = b > 155 ? true : b < 120 ? false : null;
  if (want === null || want === flipped) { clearTimeout(flipT); flipT = null; flipWant = null; return; }
  if (flipT && flipWant === want) return;
  clearTimeout(flipT); flipWant = want; flipT = setTimeout(() => { flipT = null; flipTo(want); }, want ? 800 : 300);
}
function flipWatch(on) {
  slog('flip: watch ' + on + (APP?.flip ? ' (native)' : ' (web)'));
  if (APP?.flip) return APP.flip(on);
  removeEventListener('deviceorientation', orient); if (on) addEventListener('deviceorientation', orient);
}
if (get('deckFlip') === '1') flipWatch(true);
