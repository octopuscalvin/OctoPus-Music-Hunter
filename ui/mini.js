/* OctoPus Mini Player — a remote for the main window's player.
   Audio keeps playing in the (hidden) main window; this window only shows state and sends commands. */
'use strict';

const ICONS = {
  pin: '<path d="M12 17v5"/><path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1z"/>',
  list: '<path d="M21 15V6"/><path d="M18.5 18a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z"/><path d="M12 12H3"/><path d="M16 6H3"/><path d="M12 18H3"/>',
  expand: '<polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" x2="14" y1="3" y2="10"/><line x1="3" x2="10" y1="21" y2="14"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  play: '<polygon points="6 3 20 12 6 21 6 3"/>',
  pause: '<rect x="14" y="4" width="4" height="16" rx="1"/><rect x="6" y="4" width="4" height="16" rx="1"/>',
  prev: '<polygon points="19 20 9 12 19 4 19 20"/><line x1="5" x2="5" y1="19" y2="5"/>',
  next: '<polygon points="5 4 15 12 5 20 5 4"/><line x1="19" x2="19" y1="5" y2="19"/>',
};
const svg = (n, fill = false) => `<svg viewBox="0 0 24 24" fill="${fill ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[n]}</svg>`;
document.querySelectorAll('svg[data-icon]').forEach(s => { s.outerHTML = svg(s.dataset.icon, ['play', 'pause', 'prev', 'next'].includes(s.dataset.icon)); });

const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmt = s => { s = Math.max(0, Math.round(s || 0)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };
const api = () => window.pywebview.api;
const cmd = (c, a = null) => api().mini_cmd(c, a);

const M = { items: [], index: -1, paused: true, cur: 0, dur: 0, vol: .8, onTop: true, view: 'now', seeking: false, ver: -1, name: '' };

// ---------------------------------------------------------------- state from the main window
window.__miniState = s => {
  if (s.items) { M.items = s.items; M.ver = s.ver; M.name = s.name || ''; renderList(); }
  const changed = s.index !== M.index;
  Object.assign(M, { index: s.index, paused: s.paused, cur: s.cur, dur: s.dur, vol: s.vol ?? M.vol, onTop: s.onTop ?? M.onTop });
  if (changed || s.items) renderNow(s.art);
  renderPlay();
  renderTime();
  if (changed && M.view === 'list') markCurrent();
};

function renderNow(art) {
  const it = M.items[M.index];
  $('#title').textContent = it ? it.title : 'Nothing playing';
  $('#artist').textContent = it ? (it.artist || '—') : 'Press ▶ on a song in the full window';
  $('#album').textContent = it ? (it.album || '') : '';
  if (art !== undefined) $('#art').style.backgroundImage = art ? `url("${art}")` : '';
  const nx = M.items[M.index + 1];
  $('#next').textContent = nx ? `Next · ${nx.title}` : '';
  requestAnimationFrame(marquee);
  markCurrent();
}
function marquee() {
  const box = $('.title'), span = $('#title').parentElement === box ? $('#title') : null;
  if (!span) return;
  box.classList.remove('scroll');
  const over = span.scrollWidth - box.clientWidth;
  if (over > 4) {
    box.style.setProperty('--shift', `-${span.scrollWidth - 28}px`);
    box.style.setProperty('--dur', `${Math.max(6, span.scrollWidth / 28)}s`);
    box.classList.add('scroll');
  }
}
function renderPlay() {
  const b = $('#bPlay');
  b.innerHTML = svg(M.paused ? 'play' : 'pause', true);
  b.classList.toggle('playing', !M.paused);
  b.setAttribute('aria-label', M.paused ? 'Play' : 'Pause');
  $('#octo').classList.toggle('singing', !M.paused);
  $('#octo').classList.toggle('sleep', M.paused);
  $('#bPin').classList.toggle('on', M.onTop);
}
function renderTime() {
  if (M.seeking) return;
  const v = M.dur ? Math.round(M.cur / M.dur * 1000) : 0;
  $('#seek').value = v;
  $('#seek').style.setProperty('--p', v / 10 + '%');
  $('#cur').textContent = fmt(M.cur);
  $('#dur').textContent = fmt(M.dur);
}
function renderList() {
  $('#lname').textContent = M.name || 'Playlist';
  $('#lcount').textContent = `${M.items.length} songs`;
  $('#items').innerHTML = M.items.map((x, i) =>
    `<li data-i="${i}" title="${esc(x.title)}${x.artist ? ' — ' + esc(x.artist) : ''}"><span class="n">${i + 1}</span><span><b>${esc(x.title)}</b><i>${esc([x.artist, x.album].filter(Boolean).join(' · '))}</i></span></li>`).join('')
    || '<li style="cursor:default"><span></span><span><i>Empty. Add songs with + in the full window.</i></span></li>';
  markCurrent();
}
function markCurrent() {
  document.querySelectorAll('#items li.cur').forEach(li => li.classList.remove('cur'));
  const li = document.querySelector(`#items li[data-i="${M.index}"]`);
  if (li) { li.classList.add('cur'); if (M.view === 'list') li.scrollIntoView({ block: 'nearest' }); }
}
function setView(v) {
  M.view = v;
  $('#viewNow').hidden = v !== 'now';
  $('#viewList').hidden = v !== 'list';
  $('#bList').classList.toggle('on', v === 'list');
  if (v === 'list') markCurrent(); else requestAnimationFrame(marquee);
}

// ---------------------------------------------------------------- interactions
$('#bPlay').onclick = () => cmd('toggle');
$('#bPrev').onclick = () => cmd('prev');
$('#bNext').onclick = () => cmd('next');
$('#octoBody').onclick = () => { blink(); cmd('toggle'); };
$('#bList').onclick = e => { e.stopPropagation(); setView(M.view === 'list' ? 'now' : 'list'); };
$('#bExpand').onclick = () => api().close_mini(true);
$('#bClose').onclick = () => api().quit_app();
$('#bPin').onclick = async () => { const r = await api().mini_on_top(!M.onTop); M.onTop = r.on_top; renderPlay(); };
$('#bubble').addEventListener('click', e => {
  if (e.target.closest('input')) return;
  const li = e.target.closest('#items li[data-i]');
  if (li) { cmd('play', +li.dataset.i); return; }
  if (e.target.closest('.lhead') || M.view === 'now') setView(M.view === 'now' ? 'list' : 'now');
});
const seek = $('#seek');
seek.addEventListener('click', e => e.stopPropagation());
seek.addEventListener('input', () => { M.seeking = true; seek.style.setProperty('--p', seek.value / 10 + '%'); $('#cur').textContent = fmt(M.dur * seek.value / 1000); });
seek.addEventListener('change', () => { cmd('seek', seek.value / 1000); M.seeking = false; });

let volTimer = 0;
$('#device').addEventListener('wheel', e => {
  e.preventDefault();
  M.vol = Math.min(1, Math.max(0, Math.round((M.vol + (e.deltaY < 0 ? .05 : -.05)) * 100) / 100));
  cmd('vol', M.vol);
  const v = $('#vol');
  v.textContent = `♪ ${Math.round(M.vol * 100)}%`;
  v.classList.add('on');
  clearTimeout(volTimer);
  volTimer = setTimeout(() => v.classList.remove('on'), 1100);
}, { passive: false });

document.addEventListener('keydown', e => {
  if (e.key === ' ') { e.preventDefault(); cmd('toggle'); }
  else if (e.key === 'ArrowRight') cmd('next');
  else if (e.key === 'ArrowLeft') cmd('prev');
  else if (e.key === 'Escape') setView('now');
});
document.addEventListener('pointermove', e => {
  const r = $('#device').getBoundingClientRect();
  $('#device').style.setProperty('--mx', e.clientX - r.left + 'px');
  $('#device').style.setProperty('--my', e.clientY - r.top + 'px');
}, { passive: true });

// blink like OctoMelody: every few seconds, sometimes twice
function blink() {
  const o = $('#octo');
  o.classList.add('blink');
  setTimeout(() => o.classList.remove('blink'), 140);
}
(function loop() {
  if (!M.paused) {
    blink();
    if (Math.random() < .25) setTimeout(blink, 280);
  }
  setTimeout(loop, 2200 + Math.random() * 4000);
})();

function boot() {
  renderPlay();
  api().mini_ready();
}
if (window.pywebview && window.pywebview.api) boot();
else window.addEventListener('pywebviewready', boot);
