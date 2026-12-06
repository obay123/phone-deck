/* Phone Deck senses, part 2: point to click, magnifier, bias light, fell-asleep pause, posture nudge, heart rate,
   whistle commands, blow to scroll, pick-up mute, air drawing, flip-to-focus, hotspot walk-away.
   Loaded after senses.js (uses ears, earsOn, earsOff, listen, pickSel, needApp, sense) and smart.js (faceCam, recognize, item, SHAPES). */
IC.point = 'M12 2v4M12 18v4M2 12h4M18 12h4M12 8a4 4 0 1 0 0 8a4 4 0 0 0 0-8';
IC.mag = 'M10 3a7 7 0 1 0 0 14a7 7 0 0 0 0-14M15 15l6 6M7 10h6M10 7v6';
IC.glow = 'M4 6h16v10H4zM2 19h20M8 3l1 2M16 3l-1 2';

const sn2Tools0 = drawTools;
drawTools = () => { sn2Tools0(); drawSenses2(); };
const SN2KEYS = {
  'sn:point': { n: 'Point to click', i: 'point', run: () => pointStart() },
  'sn:mag': { n: 'Magnifier', i: 'mag', run: () => magStart() },
  'sn:glow': { n: 'Bias light', i: 'glow', run: () => glowStart() },
  'sn:air': { n: 'Air draw', i: 'wave', run: () => airStart() },
};
Object.assign(XKEYS, SN2KEYS);
const sn2Build0 = buildKeys;
buildKeys = () => { sn2Build0(); Object.assign(XKEYS, SN2KEYS); };

/* a full-screen layer with a Close button; returns { d, close } */
function layer(id, onClose) {
  $('#' + id)?.remove();
  const d = el('div', 'sn2-layer'); d.id = id;
  const x = el('button', 'btn sn2-x', 'Close');
  const close = () => { d.remove(); onClose?.(); };
  x.onclick = close; d.append(x); document.body.append(d);
  return { d, close };
}
const s2t = (t, c = '') => el('div', 'sn2-txt ' + c, t);

function drawSenses2() {
  /* point to click */
  const p = card('xPoint', 'Point to click');
  p.append(xrow('Aim the phone at the PC screen: the mouse goes where you point', { d: 'Uses the back camera. Tap Click to click. About 3 moves a second' }, xbtn('Start', () => pointStart(), 'go')),
    el('p', 'hint desc', 'Hold the phone 30–80 cm from the screen so the camera sees a good part of it (text, icons, windows). A plain colour or a black screen cannot be found.'));

  /* magnifier */
  const m = card('xMag', 'Magnifier');
  m.append(xrow('A live zoomed view around the mouse', { d: 'Tap the picture to click exactly there' }, xbtn('Open', () => magStart(), 'go')));

  /* bias light */
  const b = card('xBias', 'Bias light');
  b.append(xrow('The phone glows with the colours at the edge of the PC screen', { d: 'Lean the phone behind the monitor, screen to the wall' }, xbtn('Start', () => glowStart(), 'go')),
    xrow('Which edge', {}, pickSel([['top', 'Top'], ['bottom', 'Bottom'], ['left', 'Left'], ['right', 'Right']], 'deckGlowSide', 'top')),
    xrow('Which screen', { d: 'Counted from the left' }, pickSel([['0', 'Screen 1'], ['1', 'Screen 2'], ['2', 'Screen 3']], 'deckGlowMon', '1')));

  /* fell-asleep pause */
  const s = card('xSleep', 'Fell-asleep pause');
  if (!APP?.faces) s.append(needApp('3.0'));
  else {
    const st = el('p', 'hint', sleepMsg); st.id = 'sleepMsg';
    s.append(tgl('Pause when I fall asleep watching', !!sleepW, on => { sleepWatch(on); return true; }),
      xrow('Asleep for', { d: 'Eyes closed (or face gone) and no mouse or keyboard' }, pickSel([['60', '1 min'], ['180', '3 min'], ['600', '10 min']], 'deckSleepWait', '180')),
      tgl('Also turn the screens off', get('deckSleepScr') === '1', on => put('deckSleepScr', on ? '1' : '0')), st,
      el('p', 'hint desc', 'Prop the phone up facing you. Before pausing, the phone buzzes and counts down 15 s: open your eyes or touch the PC to cancel. ' + (APP.faceBox ? '' : 'With app 3.0 it also sees closed eyes; now it only knows when your face is gone.')));
  }

  /* posture nudge */
  const po = card('xPosture', 'Posture nudge');
  if (!APP?.faceBox) po.append(needApp('3.0', 'it needs to know where your face is'));
  else {
    const st = el('p', 'hint', postMsg || (get('deckPostBase') ? 'Ready' : 'Sit well, then tap Remember')); st.id = 'postMsg';
    po.append(tgl('Tell me when I lean too close or slouch', !!postW, on => { postWatch(on); return true; }),
      xrow('Sitting well now', { d: 'Prop the phone up facing you first' }, xbtn('Remember', () => postRemember())),
      xrow('Tell me after', {}, pickSel([['60', '1 min'], ['300', '5 min'], ['600', '10 min']], 'deckPostWait', '300')), st);
  }

  /* heart rate */
  const h = card('xPulse', 'Heart rate');
  h.append(xrow('Fingertip on the back camera and flash', { d: '20 s. Hold still and press lightly' }, xbtn('Measure', () => pulseStart(), 'go')),
    el('p', 'hint desc', 'For fun and breaks, not for medical use. Measured on the phone; nothing is sent.'));

  /* whistle commands */
  const w = card('xWhistle', 'Whistle commands');
  w.append(tgl('Control the PC by whistling', ears.users.has('whistle'), async on => on ? earsOn('whistle') : (earsOff('whistle'), true)),
    el('p', 'hint', 'Whistle going up: louder · Going down: quieter · Up then down: next song'),
    el('p', 'hint desc', 'A plain steady whistle does nothing, so music and doorbells are ignored. Checked on the phone, never recorded.'));

  /* blow to scroll */
  const bl = card('xBlow', 'Blow to scroll');
  bl.append(tgl('Blow on the phone to scroll', ears.users.has('blow'), async on => on ? earsOn('blow') : (earsOff('blow'), true)),
    xrow('Blowing does', {}, pickSel([['scroll', 'Scroll down while I blow'], ['next', 'Next page / slide per puff']], 'deckBlowDo', 'scroll')),
    el('p', 'hint desc', 'Blow at the bottom of the phone (the microphone) from 5–15 cm. Talking does not count.'));

  /* pick-up mute */
  const pk = card('xPick', 'Pick-up mute');
  pk.append(tgl('Mute the PC when I pick the phone up from the desk', get('deckPick') === '1', on => { put('deckPick', on ? '1' : '0'); pickWatch(on); if (on) toast('Lay the phone flat on the desk'); }),
    tgl('Also pause the music', get('deckPickPause') === '1', on => put('deckPickPause', on ? '1' : '0')),
    el('p', 'hint desc', 'Works when the phone has lain flat for 3 s. Lay it down again and the sound comes back. Standing it on a stand does not count.'));

  /* air drawing */
  const a = card('xAir', 'Air drawing');
  a.append(xrow('Draw a shape in the air with the whole phone', { d: 'The same shapes and keys as Gesture keys (Smart features)' }, xbtn('Draw', () => airStart(), 'go')),
    el('p', 'hint desc', 'Hold the big button, move the phone like a pen (point its top at the wall), let go. Add the Air draw key to the deck to start it fast.'));

  /* flip-to-focus */
  const f = card('xFocus', 'Flip-to-focus');
  f.append(tgl('Stand the phone on its side to focus', get('deckFocus') === '1', on => { put('deckFocus', on ? '1' : '0'); focusWatch(on); if (on) toast('Stand the phone on its long side to start'); }),
    xrow('Focus for', {}, pickSel([['25', '25 min'], ['50', '50 min'], ['90', '90 min']], 'deckFocusMins', '25')),
    xrow('Without standing it', {}, xbtn('Start now', () => focusStart(), 'go')),
    el('p', 'hint desc', 'Windows pop-up notifications stay quiet and the phone shows the time left. Lay the phone flat to stop early.'));

  /* hotspot walk-away */
  const g = card('xSigWalk', 'Faster walk-away (hotspot)');
  const gs = el('p', 'hint', 'Signal: …'); gs.id = 'sigMsg';
  const thr = pickSel([['50', 'Next room (50 %)'], ['35', 'Further (35 %)'], ['20', 'Far (20 %)']], 'deckSigThr', '35');
  g.append(tgl('Lock as soon as the phone\'s hotspot gets weak', !!X.sigwalk?.on, async on => { const r = await act('sigwalk', { on, thr: +(get('deckSigThr') || 35) }, on ? 'On' : 'Off'); if (r?.ok) X.sigwalk = r; sigShow(r); return !!r?.ok; }),
    xrow('Lock when the signal is below', {}, thr), gs,
    el('p', 'hint desc', 'Only when the PC uses this phone\'s hotspot: walk away with the phone and the signal drops, so the PC locks within 10 s (not while someone types). Come back and the screen wakes for your PIN. The normal Walk-away lock works on any network.'));
  thr.addEventListener('change', () => X.sigwalk?.on && act('sigwalk', { on: true, thr: +thr.value }));
  send('sigwalk', {}).then(r => { X.sigwalk = r; sigShow(r); }).catch(() => {});
}
function sigShow(r) { const m = $('#sigMsg'); if (m && r) m.textContent = r.pct == null ? 'This PC has no Wi-Fi' : 'Signal now: ' + r.pct + ' %' + (r.ssid ? ' (' + r.ssid + ')' : ''); }

/* ---------- point to click: the back camera, found on the PC screen ---------- */
async function pointStart() {
  let s; try { s = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 720 } }, audio: false }); }
  catch (e) { return toast('The camera is not allowed: ' + e.name, 1); }
  let on = true;
  const { d } = layer('pointD', () => { on = false; s.getTracks().forEach(t => t.stop()); sense('point: off'); });
  const v = el('video'); v.playsInline = v.muted = true; v.srcObject = s; v.play().catch(() => {});
  const cross = el('div', 'sn2-cross'), st = s2t('Aim at the PC screen'), bar = el('div', 'sn2-bar');
  bar.append(xbtn('Right-click', () => { buzz(15); act('point', { click: 1, button: 'right' }); }), xbtn('Click', () => { buzz(25); send('point', { click: 1 }); }, 'go'));
  d.classList.add('dark'); d.append(v, cross, st, bar);
  const c = document.createElement('canvas'), g = c.getContext('2d');
  sense('point: on');
  while (on) {
    if (!v.videoWidth || document.hidden) { await new Promise(r => setTimeout(r, 200)); continue; }
    c.width = 480; c.height = Math.round(v.videoHeight * 480 / v.videoWidth); g.drawImage(v, 0, 0, c.width, c.height);
    const t0 = performance.now();
    const r = await send('point', { img: c.toDataURL('image/jpeg', 0.6) }).catch(() => null);
    if (!on) break;
    st.textContent = !r ? 'No answer from the PC' : r.ok ? 'Pointing' : r.why === 'plain' ? 'Only a plain colour: aim at text or icons' : 'Lost: show more of the screen';
    cross.classList.toggle('ok', !!r?.ok);
    const wait = 250 - (performance.now() - t0); if (wait > 0) await new Promise(q => setTimeout(q, wait));
  }
}

/* ---------- magnifier ---------- */
async function magStart() {
  let on = true, zoom = +(get('deckMagZoom') || 3);
  const { d } = layer('magD', () => on = false);
  const img = el('img', 'sn2-mag'), bar = el('div', 'sn2-bar'), zl = el('span', 'sn2-z', zoom + '×');
  const z = k => { zoom = Math.max(1.5, Math.min(8, zoom * k)); zoom = Math.round(zoom * 2) / 2; zl.textContent = zoom + '×'; put('deckMagZoom', zoom); };
  bar.append(xbtn('−', () => z(1 / 1.5)), zl, xbtn('+', () => z(1.5)));
  d.classList.add('dark'); d.append(img, bar);
  img.onclick = e => { const b = img.getBoundingClientRect(); buzz(20); send('magnify', { fx: (e.clientX - b.left) / b.width, fy: (e.clientY - b.top) / b.height }); };
  while (on) {
    if (document.hidden) { await new Promise(r => setTimeout(r, 300)); continue; }
    const dpr = Math.min(2, devicePixelRatio || 1), w = Math.round(innerWidth * dpr), h = Math.round((innerHeight - 70) * dpr);
    const r = await send('magnify', { zoom, w: Math.min(w, 1400), h: Math.min(h, 1400) }).catch(() => null);
    if (!on) break;
    if (r?.img) img.src = r.img; else await new Promise(q => setTimeout(q, 500));
  }
}

/* ---------- bias light ---------- */
async function glowStart() {
  let on = true;
  const { d } = layer('glowD', () => { on = false; document.exitFullscreen?.().catch(() => {}); });
  d.classList.add('glow'); const tip = s2t('Lean the phone behind the monitor. Tap to show Close'); d.append(tip);
  d.onclick = e => { if (e.target === d) d.classList.toggle('show'); };
  setTimeout(() => tip.remove(), 4000);
  document.documentElement.requestFullscreen?.().catch(() => {});
  while (on) {
    if (document.hidden) { await new Promise(r => setTimeout(r, 300)); continue; }
    const r = await send('edges', { side: get('deckGlowSide') || 'top', mon: +(get('deckGlowMon') ?? 1), n: 5 }).catch(() => null);
    if (!on) break;
    if (r?.colors) {
      const vert = /left|right/.test(get('deckGlowSide') || 'top');
      d.style.background = 'linear-gradient(' + (vert ? '180deg' : (innerWidth > innerHeight ? '90deg' : '180deg')) + ',' + r.colors.join(',') + ')';
    }
    await new Promise(q => setTimeout(q, 90));
  }
}

/* ---------- eyes: open or closed, from the face position (app 3.0) ---------- */
/* an open eye has a dark iris next to white: high contrast. A closed lid is plain skin. */
function eyeContrast(c, b) {
  const g = c.getContext('2d'), W = c.width, d = b.d * W, out = [];
  for (const sx of [-0.5, 0.5]) {
    const cx = (b.x + sx * b.d) * W, cy = b.y * W, r = Math.max(3, d * 0.22);
    const x0 = Math.max(0, Math.round(cx - r)), y0 = Math.max(0, Math.round(cy - r * 0.7)), w = Math.round(r * 2), h = Math.round(r * 1.4);
    if (w < 4 || h < 3 || x0 + w > W || y0 + h > c.height) return null;
    const px = g.getImageData(x0, y0, w, h).data; const L = [];
    for (let i = 0; i < px.length; i += 4) L.push(0.3 * px[i] + 0.59 * px[i + 1] + 0.11 * px[i + 2]);
    L.sort((a, b) => a - b);
    out.push((L[(L.length * 0.9) | 0] - L[(L.length * 0.1) | 0]) / (L[L.length >> 1] + 10));
  }
  return (out[0] + out[1]) / 2;
}

/* ---------- fell-asleep pause ---------- */
let sleepW = null, sleepMsg = '';
async function sleepWatch(on) {
  if (!on) { if (sleepW) { faceCam.unsub('sleep'); clearInterval(sleepW.t); $('#sleepD')?.remove(); sleepW = null; sense('asleep: off'); } return; }
  if (sleepW || !APP?.faces) return;
  sleepW = { closedAt: 0, base: [], idle: 0, playing: false, warn: null };
  sleepW.t = setInterval(async () => { const r = await send('sleep_check', {}).catch(() => null); if (r && sleepW) { sleepW.idle = r.idle; sleepW.playing = r.playing; } }, 5000);
  const ok = await faceCam.sub('sleep', (n, boxes, c) => {
    const S = sleepW; if (!S) return;
    let closed = n === 0, why = n === 0 ? 'no face' : 'eyes open';
    if (boxes?.length && c) {
      const b = boxes.reduce((a, q) => q.d > a.d ? q : a), k = eyeContrast(c, b);
      if (k != null) {
        if (S.idle < 5 || S.base.length < 10) { S.base.push(k); if (S.base.length > 60) S.base.shift(); }   /* learn your open eyes while you use the PC */
        const base = [...S.base].sort((x, y) => x - y)[S.base.length >> 1];
        if (S.base.length >= 10 && k < base * 0.55) { closed = true; why = 'eyes closed'; }
      }
    }
    const now = performance.now(), wait = +(get('deckSleepWait') || 180) * 1000;
    S.closedAt = closed ? (S.closedAt || now) : 0;
    if (!closed && S.warn) sleepCancel('Eyes open: not paused');
    const asleep = S.closedAt && now - S.closedAt >= wait && S.idle * 1000 >= wait - 6000 && S.playing;
    if (asleep && !S.warn) sleepWarn();
    sleepMsg = 'Watching: ' + why + (S.closedAt ? ' for ' + Math.round((now - S.closedAt) / 1000) + ' s' : '') + (S.playing ? '' : ' · nothing playing');
    const m = $('#sleepMsg'); if (m) m.textContent = sleepMsg;
  });
  if (!ok) { clearInterval(sleepW?.t); sleepW = null; return; }
  sense('asleep: on');
}
function sleepWarn() {
  const S = sleepW; let left = 15; sense('asleep: counting down');
  const { d } = layer('sleepD', () => sleepCancel());
  const big = s2t('15', 'big'); d.append(s2t('Fell asleep?'), big, s2t('Pausing soon. Tap Close or open your eyes to keep watching'));
  buzz([300, 200, 300]);
  S.warn = setInterval(async () => {
    left--; big.textContent = left; if (left % 5 === 0) buzz(150);
    const r = await send('sleep_check', {}).catch(() => null); if (r && r.idle < 3) return sleepCancel('You touched the PC: not paused');
    if (left <= 0) {
      clearInterval(S.warn); S.warn = null; d.remove(); S.closedAt = 0;
      const p = await send('sleep_go', { screens: get('deckSleepScr') === '1' }).catch(() => null);
      sense('asleep: paused ' + !!p?.paused);
    }
  }, 1000);
}
function sleepCancel(msg) { if (!sleepW?.warn) return; clearInterval(sleepW.warn); sleepW.warn = null; sleepW.closedAt = 0; $('#sleepD')?.remove(); if (msg) toast(msg); }

/* ---------- posture nudge ---------- */
let postW = null, postMsg = '';
async function postWatch(on) {
  if (!on) { if (postW) { faceCam.unsub('post'); postW = null; sense('posture: off'); } return; }
  if (postW || !APP?.faceBox) return;
  if (!get('deckPostBase')) toast('Sit well, then tap Remember');
  postW = { bad: [], at: 0 };
  const ok = await faceCam.sub('post', (n, boxes) => {
    const P = postW; if (!P) return;
    P.last = boxes?.length ? boxes.reduce((a, q) => q.d > a.d ? q : a) : null;
    const base = JSON.parse(get('deckPostBase') || 'null'); if (!base || !P.last) return;
    const b = P.last, close = b.d > base.d * 1.22, slouch = b.y - base.y > base.d * 0.6;
    P.bad.push(close ? 'close' : slouch ? 'slouch' : ''); const keep = Math.round(+(get('deckPostWait') || 300) / 0.7); while (P.bad.length > keep) P.bad.shift();
    const share = k => P.bad.filter(x => x === k).length / keep;
    const now = performance.now();
    postMsg = close ? 'Too close to the screen' : slouch ? 'Slouching' : 'Sitting well';
    const m = $('#postMsg'); if (m) m.textContent = postMsg;
    for (const k of ['close', 'slouch']) if (share(k) > 0.7 && now - P.at > 600000) {
      P.at = now; P.bad = []; buzz([100, 80, 100]);
      const t = k === 'close' ? 'You are leaning close to the screen' : 'You have been slouching for a while';
      toast(t); send('nudge', { title: 'Posture', text: t + '. Sit back and stretch.' }).catch(() => {}); sense('posture: ' + k);
    }
  });
  if (!ok) { postW = null; return; }
  sense('posture: on');
}
async function postRemember() {
  if (!postW) await postWatch(true);
  toast('Hold still…'); await new Promise(r => setTimeout(r, 1600));
  const b = postW?.last; if (!b) return toast('No face seen. Prop the phone up facing you', 1);
  put('deckPostBase', JSON.stringify({ d: b.d, y: b.y })); buzz(25); toast('Remembered'); postMsg = 'Remembered: sitting well'; const m = $('#postMsg'); if (m) m.textContent = postMsg;
}

/* ---------- heart rate: the fingertip turns a little darker red with every beat ---------- */
function bpmOf(ts, vs) {
  /* resample to 30 per second, take out the slow drift, find the strongest beat between 45 and 200 per minute */
  if (ts.length < 60) return 0;
  const t0 = ts[0], T = ts[ts.length - 1] - t0, n = Math.floor(T / 1000 * 30), x = new Float64Array(n);
  for (let i = 0, j = 0; i < n; i++) { const t = t0 + i * 1000 / 30; while (j < ts.length - 2 && ts[j + 1] < t) j++; const f = (t - ts[j]) / ((ts[j + 1] - ts[j]) || 1); x[i] = vs[j] + (vs[j + 1] - vs[j]) * f; }
  const y = new Float64Array(n); for (let i = 0; i < n; i++) { let s = 0, c = 0; for (let k = Math.max(0, i - 15); k <= Math.min(n - 1, i + 15); k++) { s += x[k]; c++; } y[i] = x[i] - s / c; }
  let best = 0, bf = 0;
  for (let bpm = 45; bpm <= 200; bpm += 0.5) {
    const w = 2 * Math.PI * bpm / 60 / 30; let re = 0, im = 0; for (let i = 0; i < n; i++) { re += y[i] * Math.cos(w * i); im += y[i] * Math.sin(w * i); }
    const p = re * re + im * im; if (p > best) { best = p; bf = bpm; }
  }
  return Math.round(bf);
}
async function pulseStart() {
  let s; try { s = await navigator.mediaDevices.getUserMedia({ video: { facingMode: 'environment', width: { ideal: 320 }, height: { ideal: 240 } }, audio: false }); }
  catch (e) { return toast('The camera is not allowed: ' + e.name, 1); }
  const tr = s.getVideoTracks()[0]; let torch = false;
  try { await tr.applyConstraints({ advanced: [{ torch: true }] }); torch = true; } catch (e) { }
  let on = true;
  const { d } = layer('pulseD', () => { on = false; s.getTracks().forEach(t => t.stop()); });
  const v = el('video'); v.playsInline = v.muted = true; v.srcObject = s; v.play().catch(() => {}); v.className = 'sn2-pv';
  const big = s2t('…', 'big'), st = s2t(torch ? 'Cover the camera and flash with a fingertip' : 'Cover the back camera with a fingertip, near a bright lamp (the flash could not be turned on)');
  const cv = document.createElement('canvas'); cv.className = 'sn2-wave'; cv.width = 600; cv.height = 120;
  d.classList.add('dark'); d.append(v, big, s2t('beats a minute'), cv, st);
  const c = document.createElement('canvas'), g = c.getContext('2d'), wg = cv.getContext('2d'); c.width = c.height = 32;
  let ts = [], vs = [], start = 0, done = false;
  const tick = () => {
    if (!on) return;
    if (v.videoWidth) {
      g.drawImage(v, v.videoWidth / 2 - 40, v.videoHeight / 2 - 40, 80, 80, 0, 0, 32, 32);
      const p = g.getImageData(0, 0, 32, 32).data; let r = 0, gr = 0;
      for (let i = 0; i < p.length; i += 4) { r += p[i]; gr += p[i + 1]; }
      r /= 1024; gr /= 1024;
      const finger = r > 80 && r > gr * 1.8, now = performance.now();
      if (!finger) { ts = []; vs = []; start = 0; if (!done) { st.textContent = 'Cover the camera' + (torch ? ' and flash' : '') + ' with a fingertip'; big.textContent = '…'; } }
      else if (!done) {
        start = start || now; ts.push(now); vs.push(-r);
        const left = Math.max(0, 20 - (now - start) / 1000);
        st.textContent = left > 0 ? 'Hold still… ' + Math.ceil(left) + ' s' : '';
        if (now - start > 8000 && ts.length % 30 === 0) { const k = ts.findIndex(t => t > now - 10000); big.textContent = bpmOf(ts.slice(k), vs.slice(k)) || '…'; }
        /* the wave */
        const k = Math.max(0, vs.length - 150), seg = vs.slice(k), lo = Math.min(...seg), hi = Math.max(...seg);
        wg.clearRect(0, 0, 600, 120); wg.strokeStyle = '#ff5a6e'; wg.lineWidth = 3; wg.beginPath();
        seg.forEach((q, i) => { const x = i * 4, y = 110 - (q - lo) / ((hi - lo) || 1) * 100; i ? wg.lineTo(x, y) : wg.moveTo(x, y); }); wg.stroke();
        if (left <= 0) {
          done = true; const bpm = bpmOf(ts.slice(-600), vs.slice(-600)); big.textContent = bpm || '?';
          st.textContent = !bpm ? 'Could not read it. Press more lightly and hold still' : bpm > 100 ? 'A bit high for sitting: maybe time for a short break and some water' : 'Resting is usually 60–100';
          buzz(40); sense('pulse: ' + bpm); try { tr.applyConstraints({ advanced: [{ torch: false }] }); } catch (e) { }
        }
      }
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

/* ---------- whistle commands and blow to scroll: more listeners on the same phone mic ---------- */
const listen1 = listen;
const wh = { seg: null, quiet: [] }, bw = { n: 0, last: 0, lf: [], floor: -90, sent: 0 };
listen = (an, fr, td, bin) => {
  listen1(an, fr, td, bin);
  const now = performance.now();
  if (ears.users.has('whistle')) whistleFrame(fr, bin, now);
  if (ears.users.has('blow')) blowFrame(fr, bin, now);
};
function whistleFrame(fr, bin, now) {
  /* a whistle: one very clear pitch between 500 and 4000 Hz */
  let best = -1, bv = -200; const a = bin(500), b = bin(4000), band = [];
  for (let i = a; i <= b; i++) { band.push(fr[i]); if (fr[i] > bv) { bv = fr[i]; best = i; } }
  band.sort((x, y) => x - y);
  const on = bv - band[band.length >> 1] > 30 && bv > -75;
  wh.quiet.push(!on); if (wh.quiet.length > 25) wh.quiet.shift();
  const S = wh.seg;
  if (on) {
    /* finer pitch from the neighbours of the peak */
    const l = fr[best - 1], r = fr[best + 1], off = 0.5 * (l - r) / (l - 2 * bv + r || 1), f = (best + off) * 1000 / bin(1000);   /* Hz, near enough: only the rise and fall matter */
    if (!S) { if (wh.quiet.filter(Boolean).length > 15) wh.seg = { f: [f], gap: 0 }; }   /* starts out of quiet */
    else if (Math.abs(f / S.f[S.f.length - 1] - 1) < 0.12) { S.f.push(f); S.gap = 0; } else S.gap++;
  } else if (S && ++S.gap > 2) {
    wh.seg = null;
    const F = S.f; if (F.length < 6 || F.length > 75) return;
    const med = q => [...q].sort((x, y) => x - y)[q.length >> 1];
    const f0 = med(F.slice(0, 3)), f1 = med(F.slice(-3)), top = Math.max(...F);
    let what = '';
    if (top > 1.15 * Math.max(f0, f1)) what = 'next';
    else if (f1 > f0 * 1.2) what = 'up';
    else if (f1 < f0 / 1.2) what = 'down';
    sense('whistle: ' + (what || 'steady') + ' ' + Math.round(f0) + '→' + Math.round(f1) + ' Hz');
    if (what === 'up') { buzz(15); toast('🎵↑ Louder'); send('volstep', { value: 8 }); }
    if (what === 'down') { buzz(15); toast('🎵↓ Quieter'); send('volstep', { value: -8 }); }
    if (what === 'next') { buzz([15, 40, 15]); toast('🎵 Next song'); send('media', { cmd: 'next' }); }
  }
}
function blowFrame(fr, bin, now) {
  /* blowing on the mic: a loud rumble with no pitch, strongest at the low end */
  let p = 0, lp = 0, n = 0;
  for (let i = bin(60); i <= bin(500); i++) { const v = Math.pow(10, fr[i] / 10); p += v; lp += Math.log(v + 1e-12); n++; }
  const lvl = dB(p / n), flat = Math.exp(lp / n) / (p / n + 1e-12);
  bw.lf.push(lvl); if (bw.lf.length > 200) bw.lf.shift();
  if (bw.lf.length % 10 === 0 || bw.lf.length < 20) bw.floor = [...bw.lf].sort((x, y) => x - y)[bw.lf.length / 5 | 0];
  const blow = lvl - bw.floor > 28 && lvl > -60 && flat > 0.3;
  bw.n = blow ? bw.n + 1 : 0;
  if (bw.n < 3) return;
  if ((get('deckBlowDo') || 'scroll') === 'scroll') { if (now - bw.sent > 110) { bw.sent = now; send('scroll', { dy: -120 }); } }
  else if (bw.n === 3 && now - bw.last > 700) { bw.last = now; buzz(15); send('keys', { combo: 'pgdn' }); sense('blow: next'); }
}

/* ---------- motion: pick-up mute and flip-to-focus share one listener ---------- */
const mo = { rearm: true, flatAt: 0, armed: false, lifted: false, mags: [], leftAt: 0, sideAt: 0, layAt: 0, focus: null };
let moOn = false;
function moSync() {
  const want = get('deckPick') === '1' || get('deckFocus') === '1' || !!mo.focus;
  if (want === moOn) return; moOn = want;
  want ? addEventListener('devicemotion', moFrame) : removeEventListener('devicemotion', moFrame);
}
function pickWatch(on) { moSync(); sense('pick-up: ' + on); }
function focusWatch(on) { moSync(); sense('flip-to-focus: ' + on); }
function moFrame(e) {
  const g = e.accelerationIncludingGravity; if (g?.x == null) return;
  const now = performance.now(), m = Math.hypot(g.x, g.y, g.z);
  mo.mags.push([now, m]); while (mo.mags.length && now - mo.mags[0][0] > 1200) mo.mags.shift();
  const ms = mo.mags.map(q => q[1]), mean = ms.reduce((a, b) => a + b, 0) / ms.length, sd = Math.sqrt(ms.reduce((a, b) => a + (b - mean) ** 2, 0) / ms.length);
  const rc = mo.mags.filter(q => now - q[0] < 500).map(q => q[1]), rm = rc.reduce((a, b) => a + b, 0) / rc.length;
  const sdNow = Math.sqrt(rc.reduce((a, b) => a + (b - rm) ** 2, 0) / rc.length);   /* the last half second only */
  const still = sd < 0.06 && ms.length > 10, flat = Math.abs(g.z) > 9, side = Math.abs(g.x) > 8.6 && Math.abs(g.z) < 2.5;

  /* pick-up mute: it lay flat and still for 3 s, then left the desk into a hand (a hand is never still) */
  if (get('deckPick') === '1') {
    if (flat && still) { mo.flatAt = mo.flatAt || now; if (now - mo.flatAt > 3000) mo.armed = true; }
    else if (!flat) mo.flatAt = 0;
    if (mo.lifted && flat && still) { mo.lifted = false; send('pickup', { up: false }); sense('pick-up: put down'); }
    if (mo.armed && !flat && !mo.leftAt) mo.leftAt = now;
    if (mo.leftAt && now - mo.leftAt > 1200) {
      if (flat) mo.leftAt = 0;                                     /* only tipped a little */
      else if (sdNow > 0.05 && !side) { mo.armed = false; mo.leftAt = 0; mo.lifted = true; buzz(20); send('pickup', { up: true, pause: get('deckPickPause') === '1' }); sense('pick-up: lifted'); }
      else if (sdNow < 0.03) { mo.armed = false; mo.leftAt = 0; }        /* put on a stand or on its side: not picked up */
    }
  }

  /* flip-to-focus: stood on its long side and left still for 2 s */
  if (get('deckFocus') === '1' && !mo.focus) {
    if (!side) mo.rearm = true;                                    /* after a stop it must leave its side first */
    mo.sideAt = side && still && mo.rearm ? (mo.sideAt || now) : 0;
    if (mo.sideAt && now - mo.sideAt > 1500) { mo.sideAt = 0; focusStart(); }
  }
  if (mo.focus) {
    mo.layAt = flat && still ? (mo.layAt || now) : 0;
    if (mo.layAt && now - mo.layAt > 1500) { mo.layAt = 0; focusStop(); }
  }
}
async function focusStart() {
  if (mo.focus) return;
  const mins = +(get('deckFocusMins') || 25), r = await send('focus_mode', { on: true, mins }).catch(() => null);
  if (!r?.ok) return toast('The PC did not answer', 1);
  const end = Date.now() + mins * 60000;
  const { d } = layer('focusD', () => focusStop());
  const big = s2t(mins + ':00', 'big'); d.classList.add('dark'); d.append(s2t('Focus'), big, s2t('PC notifications are quiet. Lay the phone flat to stop'));
  buzz([30, 60, 30]); sense('focus: ' + mins + ' min');
  mo.focus = { end, t: setInterval(() => {
    const left = Math.max(0, end - Date.now()); big.textContent = Math.floor(left / 60000) + ':' + String(Math.floor(left / 1000) % 60).padStart(2, '0');
    if (!left) focusStop(true);
  }, 1000) };
  moSync();
}
async function focusStop(done) {
  const F = mo.focus; if (!F) return; mo.focus = null; mo.rearm = false; mo.sideAt = 0; clearInterval(F.t); $('#focusD')?.remove(); moSync();
  send('focus_mode', { on: false, done: !!done }).catch(() => {});
  buzz(done ? [200, 100, 200, 100, 200] : 30); toast(done ? 'Focus done: take a short break' : 'Focus stopped');
}
moSync();

/* ---------- air drawing: the phone is the pen, the gyroscope draws ---------- */
function airStart() {
  const { d } = layer('airD', () => removeEventListener('devicemotion', mv));
  const cv = document.createElement('canvas'), dpr = devicePixelRatio || 1, tip = s2t('Hold the button and draw a shape in the air with the phone'), hold = el('button', 'sn2-hold', 'Hold to draw');
  cv.className = 'sn2-air'; cv.width = 300 * dpr; cv.height = 300 * dpr; d.classList.add('dark'); d.append(cv, tip, hold);
  const g = cv.getContext('2d'); let pts = null, x = 0, y = 0, lastT = 0;
  const mv = e => {
    if (!pts) return; const r = e.rotationRate; if (r?.alpha == null) return;
    const now = performance.now(), dt = lastT ? Math.min(0.05, (now - lastT) / 1000) : 0; lastT = now;
    /* the top of the phone is the pen tip: turning left/right moves sideways, tipping up/down moves up/down */
    const ang = screen.orientation?.angle || 0, B = r.beta, G = r.gamma;
    const [dx, dy] = ang === 90 ? [-B, G] : ang === 270 ? [B, -G] : [-G, -B];
    x += dx * dt * 10; y += dy * dt * 10; pts.push([x, y]);
    const xs = pts.map(q => q[0]), ys = pts.map(q => q[1]), mnx = Math.min(...xs), mny = Math.min(...ys), sz = Math.max(Math.max(...xs) - mnx, Math.max(...ys) - mny, 1);
    g.clearRect(0, 0, cv.width, cv.height); g.lineWidth = 6 * dpr; g.lineCap = g.lineJoin = 'round'; g.strokeStyle = '#7aa2ff'; g.beginPath();
    pts.forEach(([px, py], i) => { const X0 = (20 + (px - mnx) / sz * 260) * dpr, Y0 = (20 + (py - mny) / sz * 260) * dpr; i ? g.lineTo(X0, Y0) : g.moveTo(X0, Y0); }); g.stroke();
  };
  addEventListener('devicemotion', mv);
  hold.onpointerdown = e => { e.preventDefault(); hold.setPointerCapture(e.pointerId); pts = [[0, 0]]; x = y = 0; lastT = 0; buzz(10); hold.classList.add('on'); };
  hold.onpointerup = hold.onpointercancel = () => {
    if (!pts) return; hold.classList.remove('on'); const p = pts; pts = null;
    const k = recognize(p);
    if (!k) { buzz([30, 40, 30]); return tip.textContent = 'Not sure what that was. Draw bigger and smoother'; }
    const id = X.smart?.gestures?.[k], it = id && item(id);
    sense('air draw: ' + k);
    if (!it) { buzz(20); return tip.textContent = 'That was ' + shapeName(k) + '. Give it a key in Tools > Smart features > Gesture keys'; }
    buzz(25); tip.textContent = shapeName(k) + ' → ' + it.n; it.run?.();
  };
}
