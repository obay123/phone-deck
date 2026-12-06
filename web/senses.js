/* Phone Deck senses: the phone reacts to your hand, eyes, voice and the room, with no buttons.
   Wave control, look-away pause, someone's talking, doorbell ears, panic shake, flick to send, photo of the screen, live subtitles.
   Loaded after smart.js (uses slog, faceCam, snapStart, snapSend) and before tools.js (which sorts the cards into the Senses section). */
IC.ear = 'M7 10a5 5 0 0 1 10 0c0 3-3 4-3 7a3 3 0 0 1-5 2M10 10a2 2 0 0 1 4 0';
IC.wave = 'M7 12V6a1.5 1.5 0 0 1 3 0v5M10 11V4.5a1.5 1.5 0 0 1 3 0V11M13 11V5.5a1.5 1.5 0 0 1 3 0V12M16 12V8.5a1.5 1.5 0 0 1 3 0V14a7 7 0 0 1-12 4l-3-4a1.5 1.5 0 0 1 2.3-2L7 13';
IC.shake = 'M8 3h8v18H8zM4 8l-2 4 2 4M20 8l2 4-2 4';
IC.subs = 'M3 5h18v14H3zM6 11h5M13 11h5M6 15h9';
IC.shot = 'M4 8V4h4M16 4h4v4M20 16v4h-4M8 20H4v-4M9 9h6v6H9z';
IC.flick = 'M5 19L19 5M10 5h9v9';

const sense = m => slog(m);   /* the same PC log as the smart features */

/* deck keys */
const SNKEYS = {
  'sn:shot': { n: 'Photo of screen', i: 'shot', run: () => snapStart('screen') },
  'sn:subs': { n: 'Live subtitles', i: 'subs', run: () => subtitles() },
  'sn:panic': { n: 'Panic', i: 'shake', run: () => panicNow() },
};
const snBuild0 = buildKeys;
buildKeys = () => { snBuild0(); Object.assign(XKEYS, SNKEYS); };
Object.assign(XKEYS, SNKEYS);

const snTools0 = drawTools;
drawTools = () => { snTools0(); drawSenses(); };
const pickSel = (list, key, def, onch) => { const s = el('select'); list.forEach(([v, n]) => { const o = el('option', '', n); o.value = v; o.selected = v === (get(key) || def); s.append(o); }); s.onchange = () => { put(key, s.value); onch?.(s.value); }; return s; };
const needApp = (v, what) => el('p', 'hint', 'Needs the Phone Deck app ' + v + ' or newer' + (what ? ': ' + what : '') + '. Tools > Settings > Updates.');

function drawSenses() {
  /* wave control */
  const w = card('xWave', 'Wave control');
  if (!APP?.prox) w.append(needApp('2.9', 'browsers cannot read the sensor next to the earpiece'));
  else w.append(tgl('Wave over the phone to control the music', get('deckWave') === '1', on => { put('deckWave', on ? '1' : '0'); waveWatch(on); if (on) toast('Wave a hand over the top of the phone'); }),
    el('p', 'hint', 'Wave once: play / pause · Twice: next song · Three times: previous'),
    waveLamp(),
    el('p', 'hint desc', 'Pass your hand 2–5 cm over the top edge of the phone, next to the earpiece (the sensor that turns the screen off in calls). The light above turns on while it sees your hand: use it to find the spot. Slow or fast waves both work. Leaving the phone in a pocket does nothing.'));

  /* look-away pause */
  const l = card('xLook', 'Look-away pause');
  if (!APP?.faces) l.append(needApp('2.7'));
  else {
    const st = el('p', 'hint', lookMsg); st.id = 'lookMsg';
    l.append(tgl('Pause when I look away, play when I look back', !!look, on => { lookWatch(on); return true; }),
      xrow('Look away for', { d: 'How long before it pauses' }, pickSel([['1.4', '1.5 s'], ['2.8', '3 s'], ['5', '5 s']], 'deckLookWait', '2.8')), st,
      el('p', 'hint desc', 'Prop the phone up facing you. Faces are found on the phone; no picture leaves it. Works with videos and music that the PC media keys control (YouTube, Netflix in the browser, Spotify…).'));
  }

  /* someone's talking */
  const t = card('xTalk', "Someone's talking");
  const tst = el('p', 'hint', ears.users.has('talk') ? talkMsg : ''); tst.id = 'talkMsg';
  t.append(tgl('Turn the PC down while someone talks near me', ears.users.has('talk'), async on => on ? earsOn('talk') : (earsOff('talk'), true)),
    xrow('Turn down to', { d: 'Of the volume you had' }, pickSel([['0.15', '15 %'], ['0.3', '30 %'], ['0.5', '50 %']], 'deckTalkLevel', '0.3')),
    tgl('Not while I am on a call myself', get('deckTalkCall') !== '0', on => put('deckTalkCall', on ? '1' : '0')), tst,
    el('p', 'hint desc', 'For a headset: the phone listens to the room, not to the PC. The volume comes back 3 s after they stop. The sound is checked on the phone and never recorded or sent. Your own voice counts too, so it skips while an app uses the PC mic (unless you turn that off).'));

  /* doorbell ears */
  const d = card('xDoor', 'Doorbell ears');
  const dst = el('p', 'hint', ears.users.has('door') ? doorMsg : ''); dst.id = 'doorMsg';
  d.append(tgl('Tell me about the doorbell, knocks on the door and ringing', ears.users.has('door'), async on => on ? earsOn('door') : (earsOff('door'), true)),
    xrow('Hearing', { d: 'Lower it if it fires by itself' }, pickSel([['high', 'Sharp'], ['normal', 'Normal'], ['low', 'Loud sounds only']], 'deckDoorSens', 'normal')),
    tgl('Pause the PC when it hears one', get('deckDoorPause') !== '0', on => put('deckDoorPause', on ? '1' : '0')), dst,
    xbtn('Test: show the alert', () => doorAlert('bell', true)),
    el('p', 'hint desc', 'With headphones on you miss the door. The phone hears it, flashes Door! on its screen and shows a notification on the PC. Checked on the phone, never recorded.'));

  /* panic shake */
  const p = card('xPanic', 'Panic shake');
  p.append(tgl('Shake the phone hard to hide everything', get('deckPanic') === '1', on => { put('deckPanic', on ? '1' : '0'); panicWatch(on); if (on) toast('Shake the phone hard 4 or 5 times'); }),
    el('p', 'hint', 'Hides every window, mutes the sound and pauses the music at once. A big Undo button brings it all back.'),
    xrow('Without shaking', { d: 'Also a deck key: Panic' }, xbtn('Panic now', () => panicNow(), 'red')));

  /* flick to send */
  const f = card('xFlick', 'Flick to send');
  f.append(tgl('Flick the phone to send and take', get('deckFlick') === '1', on => { put('deckFlick', on ? '1' : '0'); flickWatch(on); if (on) toast('Hold the phone up, then flick its top quickly toward the PC and back'); }),
    xrow('Flick toward the PC sends', { d: 'Tip the top of the phone away from you and back, fast' }, pickSel([['text', 'Copied text'], ['photo', 'Newest photo']], 'deckFlickWhat', 'text')),
    el('p', 'hint', 'Flick toward you: the PC clipboard comes to the phone.'),
    !APP?.clip && el('p', 'hint', 'Copied text and photos work best in the Phone Deck app 2.9 (Tools > Settings > Updates).'));

  /* photo of the screen */
  const s = card('xShot', 'Photo of the screen');
  s.append(xrow('Photograph part of the PC screen', { d: 'You get a sharp screenshot of exactly that part in the PC clipboard, not a blurry photo. Found on the PC, in under a second' }, xbtn('Grab', () => snapStart('screen'), 'go')),
    el('p', 'hint desc', 'Paste right away: the same switch as Snap to PC. Add the Photo of screen key to the deck to start it fast.'));

  /* live subtitles */
  const u = card('xSubs', 'Live subtitles');
  u.append(xrow('What the PC plays, as text on the phone', { d: 'Videos, calls, games: Windows Live Captions hears it on this PC; nothing goes online' }, xbtn('Start', () => subtitles(), 'go')),
    el('p', 'hint desc', 'The first time, Windows shows a Live Captions window on the PC: click Yes, continue there. Captions are in the language Live Captions is set to (English by default; change it in its settings). Add the Live subtitles key to the deck to start it fast.'));
}

/* ---------- wave control: near / far from the earpiece sensor ---------- */
let waveOn = false, touchAt = -1e9;
addEventListener('pointerdown', () => touchAt = performance.now(), true);
function waveWatch(on) {
  if (!APP?.prox || on === waveOn) return; waveOn = on; sense('wave: watch ' + on);
  APP.prox(on);
}
const wv = { nearAt: 0, waves: 0, timer: null, first: true, near: false };
function waveLamp() {
  const l = el('div', 'wave-lamp'); l.id = 'waveLamp';
  l.append(el('span', 'dot'), el('span', '', wv.near ? 'Hand seen' : 'No hand'));
  l.classList.toggle('on', wv.near); return l;
}
window.onProx = n => {
  n = +n; const now = performance.now();
  if (n < 0) { toast('This phone has no sensor by the earpiece', 1); return; }
  wv.near = !!n; $('#waveLamp')?.replaceWith(waveLamp());
  if (n) buzz(8);                                                        /* a tiny tick: the phone saw the hand */
  if (wv.first) { wv.first = false; if (n) { wv.nearAt = -1; return; } }   /* covered already when it started (a pocket): ignore it */
  if (n) { wv.nearAt = now - touchAt < 500 ? -1 : now; clearTimeout(wv.timer); return; }   /* a hand going to the screen is not a wave */
  if (wv.nearAt < 0) { wv.nearAt = 0; return; }
  const held = now - wv.nearAt; wv.nearAt = 0;
  if (held > 2500) { wv.waves = 0; return; }                            /* covered for long (a pocket, a hand resting on it) */
  wv.waves = Math.min(wv.waves + 1, 3);
  wv.timer = setTimeout(() => {                                          /* waited long enough: no more waves coming */
    const k = wv.waves; wv.waves = 0; sense('wave: ' + k);
    if (k === 1) { buzz(30); toast('👋 Play / pause'); act('media', { cmd: 'play' }); }
    else if (k === 2) { buzz([15, 40, 15]); toast('👋👋 Next song'); act('media', { cmd: 'next' }); }
    else { buzz([15, 40, 15, 40, 15]); toast('👋👋👋 Previous song'); act('media', { cmd: 'prev' }); }
  }, 900);
};
if (get('deckWave') === '1') waveWatch(true);

/* ---------- look-away pause ---------- */
let look = null, lookMsg = '';
async function lookWatch(on) {
  if (!on) { if (look) { faceCam.unsub('look'); if (look.away) send('lookaway', { away: false }); look = null; sense('look-away: off'); } return; }
  if (look || !APP?.faces) return;
  look = { gone: 0, away: false };
  const ok = await faceCam.sub('look', n => {
    if (!look) return;
    const wait = Math.round(+(get('deckLookWait') || 2.8) / 0.7);
    look.gone = n === 0 ? look.gone + 1 : 0;
    if (n > 0 && look.away) { look.away = false; buzz(10); send('lookaway', { away: false }); sense('look-away: back'); }
    if (look.gone === wait && !look.away) { look.away = true; send('lookaway', { away: true }).then(r => { if (r?.paused) toast('You looked away: paused'); }); sense('look-away: away'); }
    lookMsg = n < 0 ? 'Could not read the camera' : n === 0 ? (look.away ? 'Paused: look at the screen to play' : 'No face…') : 'Watching: you are looking';
    const m = $('#lookMsg'); if (m) m.textContent = lookMsg;
  });
  if (!ok) { look = null; return; }
  sense('look-away: on');
}

/* ---------- ears: the phone mic, checked on the phone (someone's talking, doorbell ears) ---------- */
const ears = { users: new Set(), s: null, ctx: null, an: null, t: null, floor: -90, tfloor: -60 };
let talkMsg = '', doorMsg = '';
async function earsOn(who) {
  ears.users.add(who);
  if (ears.s) return true;
  try { ears.s = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false }, video: false }); }
  catch (e) { toast('The microphone is not allowed: ' + e.name, 1); ears.users.clear(); return false; }
  const ctx = ears.ctx = new (window.AudioContext || window.webkitAudioContext)();
  const an = ears.an = ctx.createAnalyser(); an.fftSize = 2048; an.smoothingTimeConstant = 0;
  ctx.createMediaStreamSource(ears.s).connect(an);
  const fr = new Float32Array(an.frequencyBinCount), td = new Float32Array(an.fftSize), hz = ctx.sampleRate / an.fftSize;
  const bin = f => Math.round(f / hz);
  ears.frames = []; ears.hist = []; ears.room = -90; ears.tone = { bin: -1, n: 0 }; ears.tones = []; ears.knocks = []; ears.lastPeak = -120; ears.peaks = [];
  ears.t = setInterval(() => listen(an, fr, td, bin), 40);
  sense('ears: on (' + Math.round(ctx.sampleRate) + ' Hz)');
  return true;
}
function earsOff(who) {
  ears.users.delete(who);
  if (who === 'talk' && talk.on) { talk.on = false; send('duck', { on: false }); }
  if (ears.users.size || !ears.s) return;
  clearInterval(ears.t); ears.s.getTracks().forEach(t => t.stop()); ears.ctx.close().catch(() => {}); ears.s = null; sense('ears: off');
}
const dB = p => 10 * Math.log10(p + 1e-12);
/* the pitch of a sound, by autocorrelation on a 4x smaller copy; 0 = no clear pitch */
function voicePitch(td, sr) {
  const k = Math.max(1, Math.round(sr / 12000)), n = td.length / k | 0, x = new Float32Array(n);
  for (let i = 0; i < n; i++) { let s = 0; for (let j = 0; j < k; j++) s += td[i * k + j]; x[i] = s / k; }
  const r = sr / k, lo = Math.floor(r / 400), hi = Math.ceil(r / 80);
  let best = 0, bl = 0;
  for (let L = lo; L <= hi; L++) {
    let c = 0, e1 = 0, e2 = 0;
    for (let i = 0; i + L < n; i++) { c += x[i] * x[i + L]; e1 += x[i] * x[i]; e2 += x[i + L] * x[i + L]; }
    const v = c / Math.sqrt(e1 * e2 + 1e-12);
    if (v > best) { best = v; bl = L; }
  }
  return best > 0.6 ? r / bl : 0;
}
const talk = { on: false, lastVoice: 0, sentAt: 0, callAt: 0, onCall: false };
function listen(an, fr, td, bin) {
  an.getFloatFrequencyData(fr); an.getFloatTimeDomainData(td);
  const now = performance.now();
  /* loudness of the speech band, and how much it stands out from the room's own hum */
  let p = 0, lp = 0, n = 0; const lo = bin(300), hi = bin(3400);
  for (let i = lo; i <= hi; i++) { const v = Math.pow(10, fr[i] / 10); p += v; lp += Math.log(v + 1e-12); n++; }
  const lvl = dB(p / n), flat = Math.exp(lp / n) / (p / n + 1e-12);          // flatness: noise ≈ 1, a voice or a tone ≈ small
  ears.floor = lvl < ears.floor ? lvl : ears.floor + 0.02;                     // the room's quiet level (falls fast, rises slowly)
  let pk = 0; for (let i = 0; i < td.length; i++) pk = Math.max(pk, Math.abs(td[i]));
  const peak = 20 * Math.log10(pk + 1e-9);
  ears.tfloor = peak < ears.tfloor ? peak : ears.tfloor + 0.03;

  /* the room's usual level: the quietest fifth of the last 8 s (a dip or a burst does not move it) */
  ears.hist.push(lvl); if (ears.hist.length > 200) ears.hist.shift();
  if (ears.hist.length % 10 === 0 || ears.hist.length < 20) ears.room = [...ears.hist].sort((x, y) => x - y)[ears.hist.length / 5 | 0];

  if (ears.users.has('talk')) {
    /* a voice has a pitch (80–400 Hz) that moves, and comes in syllables with short gaps.
       A fan, a fridge or mains hum is steady; plain noise has no pitch. */
    const f0 = lvl - ears.room > 10 && flat < 0.45 ? voicePitch(td, an.context.sampleRate) : 0;
    ears.frames.push(f0); if (ears.frames.length > 38) ears.frames.shift();   // the last 1.5 s
    const v = ears.frames.filter(Boolean), share = v.length / ears.frames.length;
    let starts = 0; for (let i = 1; i < ears.frames.length; i++) if (ears.frames[i] && !ears.frames[i - 1]) starts++;
    const moves = v.length > 3 && Math.max(...v) / Math.min(...v) > 1.12;
    const voice = share > 0.25 && share < 0.92 && starts >= 2 && moves;
    if (voice) talk.lastVoice = now;
    talk.why = 'pitch ' + Math.round(share * 100) + '% · gaps ' + starts + ' · ' + (moves ? 'moving' : 'steady');
    const talking = now - talk.lastVoice < 1500;
    if (talking && get('deckTalkCall') !== '0' && now - talk.callAt > 5000) {   // is the PC mic in use (my own call)? asked at most every 5 s
      talk.callAt = now; send('busy', {}).then(r => { talk.onCall = !!(r?.mic?.length); }).catch(() => {});
    }
    const want = talking && !(get('deckTalkCall') !== '0' && talk.onCall);
    if (want && (!talk.on || now - talk.sentAt > 1000)) { talk.sentAt = now; send('duck', { on: true, level: +(get('deckTalkLevel') || 0.3) }); if (!talk.on) sense('talk: voice heard, turning down'); }
    if (!want && talk.on && now - talk.lastVoice > 2500) { send('duck', { on: false }); sense('talk: quiet again'); }
    if (want !== talk.on || now % 1000 < 40) {
      talkMsg = want ? 'Someone is talking: PC turned down' : talking && talk.onCall ? 'Voice heard, but you are on a call' : 'Listening… (' + talk.why + ')';
      const m = $('#talkMsg'); if (m) m.textContent = talkMsg;
    }
    talk.on = want;
  }

  if (ears.users.has('door')) {
    const sens = { high: 0.75, normal: 1, low: 1.35 }[get('deckDoorSens') || 'normal'];
    /* how busy the room was in the last second: a bell or a knock comes out of a quiet room, music and talk do not */
    ears.loud = (ears.loud || []); ears.loud.push(lvl - ears.room > 10); if (ears.loud.length > 25) ears.loud.shift();
    const busy = ears.loud.filter(Boolean).length / ears.loud.length;

    /* a doorbell or a ringtone: clear tones of 0.25–3 s, at least two of them within 4 s (ding-dong, ring… ring…).
       One beep (a notification) is not enough. */
    let best = -1, bv = -200; const a = bin(400), b = bin(3200), band = [];
    for (let i = a; i <= b; i++) { band.push(fr[i]); if (fr[i] > bv) { bv = fr[i]; best = i; } }
    band.sort((x, y) => x - y);
    const prom = bv - band[band.length >> 1];
    const tonal = prom > 28 * sens && lvl - ears.room > 15 * sens;
    const T = ears.tone;
    if (tonal && T.n && Math.abs(best - T.bin) <= 2) T.n++;
    else {
      if (T.n >= 6 && T.n <= 75) {                                  /* a tone just ended: keep it */
        ears.tones = ears.tones.filter(t => now - t.at < 5000);
        if (ears.tones.length || T.quiet) ears.tones.push({ at: now });   /* the first tone must start in a quiet room */
      }
      ears.tone = { bin: tonal ? best : -1, n: tonal ? 1 : 0, quiet: busy < 0.3 };
    }
    /* then the room must go quiet again: music keeps going, a bell stops */
    const TN = ears.tones;
    if (TN.length && !ears.tone.n && now - TN[TN.length - 1].at > (TN.length > 1 ? 1000 : 3000) && busy < 0.3) {   /* one ring: wait for the next */
      if (TN.length >= 2 && TN.length <= 8) { ears.heard = 'bell'; doorAlert('bell'); }
      else if (TN.length > 8) ears.heard = 'not a bell (music?)';
      ears.tones = [];
    }

    /* knocks on the door: 3 to 6 short bangs, evenly spaced 0.12–0.7 s apart, out of a quiet room.
       Typing, a clap, a dropped thing or one bang are not. */
    const need = { high: 2, normal: 3, low: 3 }[get('deckDoorSens') || 'normal'];
    const P = ears.cand;
    if (P) {                                                         /* a knock dies away within 0.1 s */
      if (peak < P.peak - 8) {
        const K = ears.knocks;
        /* the first knock must come out of a quiet room with no taps just before (typing is a stream of taps) */
        if (!K.length) ears.kQuiet = P.quiet && P.at - (ears.lastTap || -1e9) > 1500;
        else if (P.at - K[K.length - 1] < 110) ears.kQuiet = false;   /* two taps almost at once: typing, not knocking */
        K.push(P.at);
        /* enough even knocks: tell 0.25 s later if no extra tap comes (typing keeps going) */
        const gaps = K.slice(1).map((t, i) => t - K[i]);
        ears.kPend = K.length >= need && K.length <= 6 && ears.kQuiet && gaps.every(g => g >= 120 && g <= 700) && Math.max(...gaps) / Math.min(...gaps) < 2.2 ? now : 0;
        ears.lastTap = P.at; ears.cand = null;
      }
      else if (++P.k > 2) ears.cand = null;                          /* still loud after 0.1 s: a word or a long sound, not a knock */
    }
    else if (peak - ears.tfloor > 26 * sens && peak - ears.lastPeak > 14 * sens) ears.cand = { at: now, peak, quiet: busy < 0.3, k: 0 };
    ears.lastPeak = peak;
    const K = ears.knocks;
    if (ears.kPend && !ears.cand && now - ears.kPend >= 250 && !ears.kDone) { ears.kPend = 0; ears.kDone = true; ears.heard = 'knock'; doorAlert('knock'); }
    if (K.length && now - K[K.length - 1] > 750) {                    /* the taps stopped: start over */
      const gaps = K.slice(1).map((t, i) => t - K[i]), even = gaps.length && Math.max(...gaps) / Math.min(...gaps) < 2.2;
      if (!ears.kDone && K.length > 1) ears.heard = 'not a knock (' + K.length + ' taps' + (even ? '' : ', uneven') + (ears.kQuiet ? '' : ', room busy') + ')';
      ears.knocks = []; ears.kDone = false;
    }
    if (now % 1000 < 40) { doorMsg = 'Listening…' + (ears.heard ? ' Last: ' + ears.heard : ''); const m = $('#doorMsg'); if (m) m.textContent = doorMsg; }
  }
}
let doorAt = 0;
async function doorAlert(kind, test = false) {
  const now = performance.now(); if (!test && now - doorAt < 8000) return; doorAt = now;
  sense('door: ' + kind + (test ? ' (test)' : ''));
  $('#doorD')?.remove();
  const d = el('div'), big = el('div', 'dr-big', 'Door!'), sub = el('div', 'dr-sub', kind === 'knock' ? 'Someone knocked' : 'Doorbell or a phone ringing');
  d.id = 'doorD'; d.append(big, sub, el('div', 'dr-tap', 'Tap to close')); d.onclick = () => d.remove(); document.body.append(d);
  buzz([200, 100, 200, 100, 200]); setTimeout(() => d.remove(), 8000);
  if (!test) send('door', { kind, pause: get('deckDoorPause') !== '0' }).catch(() => {});
  else act('door', { kind, pause: false });
}

/* ---------- panic shake ---------- */
let panicOn = false, shk = { peaks: [], sign: 0 };
function shakeMotion(e) {
  const a = e.acceleration?.x != null ? e.acceleration : null, g = e.accelerationIncludingGravity;
  let v, m;
  if (a) { v = [a.x, a.y, a.z]; m = Math.hypot(...v); }
  else if (g?.x != null) { v = [g.x, g.y, g.z]; m = Math.abs(Math.hypot(...v) - 9.8); }
  else return;
  const now = performance.now();
  if (m < 17) return;
  /* a peak in the other direction from the last one = one more shake */
  const ax = v.map(Math.abs).indexOf(Math.max(...v.map(Math.abs))), s = Math.sign(v[ax]) * (ax + 1);
  if (s === shk.sign) return;
  shk.sign = s; shk.peaks = shk.peaks.filter(t => now - t < 1300); shk.peaks.push(now);
  if (shk.peaks.length >= 5) { shk.peaks = []; panicNow('shake'); }
}
function panicWatch(on) {
  if (on === panicOn) return; panicOn = on; sense('panic: watch ' + on);
  if (on) addEventListener('devicemotion', shakeMotion); else removeEventListener('devicemotion', shakeMotion);
}
let panicAt = 0;
async function panicNow(how = 'button') {
  const now = performance.now(); if (now - panicAt < 3000) return; panicAt = now;
  sense('panic: ' + how); buzz([80, 40, 80]);
  const r = await send('panic', {}).catch(() => null);
  if (!r?.ok) return toast('PC not reachable', 1);
  $('#panicD')?.remove();
  const d = el('div'), b = el('button', 'btn go', 'Undo'), x = el('button', 'btn', 'Keep hidden');
  d.id = 'panicD'; d.append(el('div', 'pn-big', 'Hidden'), el('div', 'pn-sub', ['windows hidden', r.muted && 'sound muted', r.paused && 'music paused'].filter(Boolean).join(' · ')), b, x);
  b.onclick = async () => { buzz(20); d.remove(); await act('panic', { undo: true }, 'Back'); };
  x.onclick = () => d.remove();
  document.body.append(d);
}
if (get('deckPanic') === '1') panicWatch(true);

/* ---------- flick to send: tip the top of the phone away and back = send; toward you and back = take ---------- */
let flickOn = false; const fl = { h: [], at: 0 };
function pitchOf(g) {
  const ang = (screen.orientation?.angle ?? window.orientation ?? 0) % 360;
  const up = ang === 90 ? g.x : ang === 270 || ang === -90 ? -g.x : ang === 180 ? -g.y : g.y;    // gravity along the screen's up line
  return Math.atan2(g.z, up) * 180 / Math.PI;                                                       // grows as the top tips away from you
}
function flickMotion(e) {
  const g = e.accelerationIncludingGravity; if (g?.x == null) return;
  const now = performance.now(), p = pitchOf(g);
  fl.h.push([now, p]); while (fl.h.length && now - fl.h[0][0] > 1100) fl.h.shift();
  if (now - fl.at < 2000 || now - touchAt < 400 || fl.h.length < 8) return;
  /* still before, a big swing, and back near where it started */
  const start = fl.h.filter(([t]) => now - t > 750 && now - t < 1100);
  if (start.length < 3) return;
  const s0 = start.reduce((a, q) => a + q[1], 0) / start.length;
  if (Math.max(...start.map(q => Math.abs(q[1] - s0))) > 8) return;
  const mid = fl.h.filter(([t]) => now - t <= 750), ex = mid.reduce((b, q) => Math.abs(q[1] - s0) > Math.abs(b - s0) ? q[1] : b, s0);
  if (Math.abs(ex - s0) < 35 || Math.abs(p - s0) > 15) return;
  const exAt = mid.find(q => q[1] === ex)[0]; if (now - exAt < 60) return;   // it has to come back, not still be going
  fl.at = now; fl.h = [];
  if (ex > s0) flickSend(); else flickTake();
}
function flickWatch(on) {
  if (on === flickOn) return; flickOn = on; sense('flick: watch ' + on);
  if (on) addEventListener('devicemotion', flickMotion); else removeEventListener('devicemotion', flickMotion);
}
async function flickSend() {
  const what = get('deckFlickWhat') || 'text'; sense('flick: send ' + what); buzz(25);
  if (what === 'photo') {
    if (!APP?.lastPhoto) return toast('Sending photos needs the Phone Deck app 2.9', 1);
    const r = APP.lastPhoto();
    if (r === 'ask') return toast('Allow Phone Deck to see your photos, then flick again');
    if (!r) return toast('No photo found on the phone', 1);
    const [, url] = r.split('|'), blob = await (await fetch(url)).blob();
    return snapSend(blob, 'photo');
  }
  let text = '';
  try { text = APP?.clip ? APP.clip() : await navigator.clipboard.readText(); } catch (e) { }
  if (!text) return toast('Nothing copied on the phone', 1);
  act('clip_set', { text }, '↗ Sent to the PC clipboard (' + text.length + ' letters)');
}
async function flickTake() {
  sense('flick: take'); buzz([15, 30, 15]);
  const r = await act('clip_get'); if (!r?.ok) return;
  if (!r.text) return toast('The PC clipboard has no text', 1);
  try { if (APP?.setClip) APP.setClip(r.text); else await navigator.clipboard.writeText(r.text); toast('↙ PC clipboard on the phone (' + r.text.length + ' letters)'); }
  catch (e) { toast('Could not copy on the phone', 1); }
}
window.onPhotoPerm = ok => toast(+ok ? 'Photos allowed: flick again to send' : 'Without photos, flick sends copied text', !+ok);
if (get('deckFlick') === '1') flickWatch(true);

/* ---------- live subtitles: Windows Live Captions on the PC, shown big on the phone ---------- */
const SUBS_MSG = { wait: 'Starting Live Captions on the PC…', none: 'Starting Live Captions on the PC…', setup: 'On the PC, Live Captions asks first: click "Yes, continue" there. Then play something.', off: 'Stopped' };
async function subtitles() {
  $('#subsD')?.remove();
  const d = el('div'), txt = el('div', 'sb-text'), st = el('div', 'sb-state', SUBS_MSG.wait), bar = el('div', 'sb-bar');
  d.id = 'subsD'; d.style.setProperty('--sz', (get('deckSubsSize') || 26) + 'px'); d.append(st, txt, bar); document.body.append(d);
  let on = true, lock = null, last = -1;
  try { lock = await navigator.wakeLock?.request('screen'); } catch (e) { }
  const size = k => { const v = Math.max(16, Math.min(56, (+get('deckSubsSize') || 26) + k)); put('deckSubsSize', v); d.style.setProperty('--sz', v + 'px'); };
  [['A−', () => size(-4)], ['A+', () => size(4)]].forEach(([n, fn]) => { const b = el('button', 'btn', n); b.onclick = e => { e.stopPropagation(); buzz(6); fn(); }; bar.append(b); });
  const x = el('button', 'btn red', 'Close'); bar.append(x);
  const stop = () => { on = false; lock?.release?.().catch(() => {}); d.remove(); send('subs', { off: true }).catch(() => {}); sense('subs: closed'); };
  x.onclick = e => { e.stopPropagation(); stop(); };
  sense('subs: open');
  while (on) {
    const r = await send('subs', {}).catch(() => null);
    if (!on) break;
    if (!r?.ok) st.textContent = 'PC not reachable';
    else {
      st.textContent = r.state === 'ok' ? (r.text ? '' : 'Listening to the PC… play something') : SUBS_MSG[r.state] || SUBS_MSG.wait;
      if (r.n !== last) { last = r.n; txt.textContent = r.text || ''; txt.scrollTop = txt.scrollHeight; }
    }
    await new Promise(res => setTimeout(res, 350));
  }
}
