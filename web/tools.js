/* Tools page: a short menu of sections, and only one section shows at a time.
   Sideways phone: the menu is on the left. Upright phone: a row on top.
   The boxes keep their own code; this only sorts them into sections. Loaded last. */
IC.phone = 'M8 2.5h8a1.5 1.5 0 0 1 1.5 1.5v16a1.5 1.5 0 0 1-1.5 1.5H8A1.5 1.5 0 0 1 6.5 20V4A1.5 1.5 0 0 1 8 2.5zM11 18h2';
(() => {
  const page = $('#p-more'), box = $('#p-more .tools');
  if (!page || !box) return;
  const GROUPS = [
    ['share', 'Share', 'copy', ['tClip', 'xClips', 'tFiles', 'tUrl']],
    ['media', 'Media', 'vol', ['xMedia', 'xMic', 'xCam']],
    ['desk', 'Desk', 'sun', ['xKnock', 'xDial', 'xBusy', 'xRoom', 'xCharge']],
    ['smart', 'Smart', 'bolt', ['xAway', 'xHand', 'xBehind', 'xFlip', 'xSnap', 'xGest']],
    ['senses', 'Senses', 'ear', ['xWave', 'xLook', 'xTalk', 'xDoor', 'xPanic', 'xFlick', 'xShot', 'xSubs']],
  ['senses2', 'More senses', 'point', ['xPoint', 'xMag', 'xBias', 'xSleep', 'xPosture', 'xPulse', 'xWhistle', 'xBlow', 'xPick', 'xAir', 'xFocus', 'xSigWalk']],
    ['auto', 'Automate', 'timer', ['xRoutines', 'xLayouts']],
    ['pc', 'PC', 'pc', ['tPower', 'tTimer', 'xScreens']],
    ['phones', 'Phones', 'phone', ['xPhones', 'xApp', 'tConn']],
    ['set', 'Settings', 'tools', ['tLook', 'xUpdate', 'xPlugins']],
  ];
  const ORDER = GROUPS.flatMap(g => g[3]);
  const groupOf = id => (GROUPS.find(g => g[3].includes(id)) || GROUPS[GROUPS.length - 1])[0];  /* a box nobody sorted goes to Settings */
  let cur = get('deckToolsTab');
  if (!GROUPS.some(g => g[0] === cur)) cur = 'share';

  const nav = el('nav'); nav.id = 'toolNav'; nav.setAttribute('aria-label', 'Tools sections');
  GROUPS.forEach(([k, n, i]) => { const b = el('button'); b.dataset.g = k; b.append(svg(i), el('span', '', n)); b.onclick = () => { buzz(8); show(k); }; nav.append(b); });
  page.prepend(nav);

  /* the boxes in menu order, so each section reads top to bottom; only moves them when the order is off */
  function sort() {
    const kids = [...box.children], rank = c => { const i = ORDER.indexOf(c.id); return i < 0 ? ORDER.length + kids.indexOf(c) : i; };
    const want = [...kids].sort((a, b) => rank(a) - rank(b));
    if (want.some((c, i) => c !== kids[i])) want.forEach(c => box.append(c));
    apply();
  }
  function apply() {
    [...box.children].forEach(c => c.classList.toggle('toff', groupOf(c.id) !== cur));
    qmarks();
  }
  /* explanations stay hidden; a ? in the box title shows them (added again after a box redraws itself) */
  function qmarks() {
    [...box.children].forEach(c => {
      const h = c.querySelector('h2'); if (!h || h.querySelector('.qb') || !c.querySelector('.desc')) return;
      const q = el('button', 'qb' + (c.classList.contains('why') ? ' on' : ''), '?'); q.setAttribute('aria-label', 'What is this?');
      q.onclick = e => { e.stopPropagation(); buzz(6); q.classList.toggle('on', c.classList.toggle('why')); };
      h.append(q);
    });
    $$('#toolNav button').forEach(b => { const on = b.dataset.g === cur; b.classList.toggle('on', on); b.setAttribute('aria-current', on ? 'page' : 'false'); });
  }
  function show(k) { cur = k; put('deckToolsTab', k); apply(); page.scrollTop = 0; }
  window.toolsShow = show;
  new MutationObserver(sort).observe(box, { childList: true });
  let qt = 0; new MutationObserver(() => { cancelAnimationFrame(qt); qt = requestAnimationFrame(qmarks); }).observe(box, { childList: true, subtree: true });
  sort();
})();
