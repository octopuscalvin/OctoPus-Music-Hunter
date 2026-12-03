/* OctoPus Music Hunter — front end (talks to Python through window.pywebview.api) */
'use strict';

// ---------------------------------------------------------------- Lucide icons (ISC)
const ICONS = {
  folder: '<path d="m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2"/>',
  rotate: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
  radar: '<path d="M19.07 4.93A10 10 0 0 0 6.99 3.34"/><path d="M4 6h.01"/><path d="M2.29 9.62A10 10 0 1 0 21.31 8.35"/><path d="M16.24 7.76A6 6 0 1 0 8.23 16.67"/><path d="M12 18h.01"/><path d="M17.99 11.66A6 6 0 0 1 15.77 16.67"/><circle cx="12" cy="12" r="2"/><path d="m13.41 10.59 5.66-5.66"/>',
  scan: '<path d="M3 7V5a2 2 0 0 1 2-2h2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><circle cx="12" cy="12" r="3"/><path d="m16 16-1.9-1.9"/>',
  search: '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
  save: '<path d="M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/><path d="M17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7"/><path d="M7 3v4a1 1 0 0 0 1 1h7"/>',
  external: '<path d="M15 3h6v6"/><path d="M10 14 21 3"/><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/>',
  key: '<path d="M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z"/><circle cx="16.5" cy="7.5" r=".5" fill="currentColor"/>',
  undo: '<path d="M9 14 4 9l5-5"/><path d="M4 9h10.5a5.5 5.5 0 0 1 5.5 5.5a5.5 5.5 0 0 1-5.5 5.5H11"/>',
  image: '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/>',
  history: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/>',
  x: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
  pencil: '<path d="M21.174 6.812a1 1 0 0 0-3.986-3.987L3.842 16.174a2 2 0 0 0-.5.83l-1.321 4.352a.5.5 0 0 0 .623.622l4.353-1.32a2 2 0 0 0 .83-.497z"/><path d="m15 5 4 4"/>',
  file: '<path d="M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z"/><path d="M14 2v4a2 2 0 0 0 2 2h4"/>',
  replace: '<path d="M14 4a2 2 0 0 1 2-2"/><path d="M16 10a2 2 0 0 1-2-2"/><path d="M20 2a2 2 0 0 1 2 2"/><path d="M22 8a2 2 0 0 1-2 2"/><path d="m3 7 3 3 3-3"/><path d="M6 10V5a3 3 0 0 1 3-3h1"/><rect x="2" y="14" width="8" height="8" rx="2"/>',
  hash: '<line x1="4" x2="20" y1="9" y2="9"/><line x1="4" x2="20" y1="15" y2="15"/><line x1="10" x2="8" y1="3" y2="21"/><line x1="16" x2="14" y1="3" y2="21"/>',
  play: '<polygon points="6 3 20 12 6 21 6 3"/>',
  pause: '<rect x="14" y="4" width="4" height="16" rx="1"/><rect x="6" y="4" width="4" height="16" rx="1"/>',
  skipBack: '<polygon points="19 20 9 12 19 4 19 20"/><line x1="5" x2="5" y1="19" y2="5"/>',
  skipFwd: '<polygon points="5 4 15 12 5 20 5 4"/><line x1="19" x2="19" y1="5" y2="19"/>',
  shuffle: '<path d="m18 14 4 4-4 4"/><path d="m18 2 4 4-4 4"/><path d="M2 18h1.973a4 4 0 0 0 3.3-1.7l5.454-8.6a4 4 0 0 1 3.3-1.7H22"/><path d="M2 6h1.972a4 4 0 0 1 3.6 2.2"/><path d="M22 18h-6.041a4 4 0 0 1-3.3-1.8l-.359-.45"/>',
  repeat: '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/>',
  repeat1: '<path d="m17 2 4 4-4 4"/><path d="M3 11v-1a4 4 0 0 1 4-4h14"/><path d="m7 22-4-4 4-4"/><path d="M21 13v1a4 4 0 0 1-4 4H3"/><path d="M11 10h1v4"/>',
  volume: '<path d="M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z"/><path d="M16 9a5 5 0 0 1 0 6"/><path d="M19.364 18.364a9 9 0 0 0 0-12.728"/>',
  volumeX: '<path d="M11 4.702a.705.705 0 0 0-1.203-.498L6.413 7.587A1.4 1.4 0 0 1 5.416 8H3a1 1 0 0 0-1 1v6a1 1 0 0 0 1 1h2.416a1.4 1.4 0 0 1 .997.413l3.383 3.384A.705.705 0 0 0 11 19.298z"/><line x1="22" x2="16" y1="9" y2="15"/><line x1="16" x2="22" y1="9" y2="15"/>',
  listMusic: '<path d="M21 15V6"/><path d="M18.5 18a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z"/><path d="M12 12H3"/><path d="M16 6H3"/><path d="M12 18H3"/>',
  listPlus: '<path d="M11 12H3"/><path d="M16 6H3"/><path d="M16 18H3"/><path d="M18 9v6"/><path d="M21 12h-6"/>',
  music: '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
  trash: '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><line x1="10" x2="10" y1="11" y2="17"/><line x1="14" x2="14" y1="11" y2="17"/>',
  up: '<path d="m5 12 7-7 7 7"/><path d="M12 19V5"/>',
  down: '<path d="M12 5v14"/><path d="m19 12-7 7-7-7"/>',
  download: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/>',
  upload: '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" x2="12" y1="3" y2="15"/>',
  mini: '<polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" x2="21" y1="10" y2="3"/><line x1="3" x2="10" y1="21" y2="14"/>',
};
function icon(name, size = 15) {
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ''}</svg>`;
}
function hydrateIcons(root = document) {
  root.querySelectorAll('svg[data-icon]').forEach(s => {
    const w = s.getAttribute('width') || 15;
    s.outerHTML = icon(s.dataset.icon, w);
  });
}

// ---------------------------------------------------------------- helpers
const $ = s => document.querySelector(s);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const fmtBytes = b => b > 1e9 ? (b / 1e9).toFixed(2) + ' GB' : b > 1e6 ? (b / 1e6).toFixed(1) + ' MB' : Math.round(b / 1e3) + ' KB';
const fmtLen = s => { s = Math.round(s || 0); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return h ? `${h}:${String(m).padStart(2, '0')}:${String(x).padStart(2, '0')}` : `${m}:${String(x).padStart(2, '0')}`; };
const api = () => window.pywebview.api;
const store = {
  get(k, d) { try { const v = localStorage.getItem('obh.' + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem('obh.' + k, JSON.stringify(v)); } catch { /* storage unavailable */ } },
};
const LEAD_NUM = /^\s*(?:(?:disc|cd|disk)\s*\d+\s*[-_. ]+)?(?:\d{1,2}\s*[-_.]\s*)?\d{1,3}(?:\s*[-_.)]\s*|\s+)/i;
const titleFromFile = name => { const stem = name.replace(/\.[^.]+$/, ''); return stem.replace(LEAD_NUM, '').trim() || stem; };

const FIELD_LABEL = {
  title: 'Title', artist: 'Artist', album: 'Album', albumartist: 'Album artist', tracknumber: 'Track',
  discnumber: 'Disc', date: 'Date', genre: 'Genre', composer: 'Composer', catalog: 'Catalog', label: 'Label', comment: 'Comment',
};
const HEAD_LABEL = { tracknumber: 'Trk', discnumber: 'Disc' };
const NARROW = new Set(['tracknumber', 'discnumber']);
const TABLE_FIELDS = ['tracknumber', 'discnumber', 'title', 'artist', 'album', 'albumartist', 'date', 'genre', 'composer', 'catalog', 'label', 'comment'];

const S = {
  album: null,
  setFilter: 'all',
  hunt: null,             // result of api.hunt
  candId: null,
  candidate: null,
  proposal: null,         // {rows, ...}
  rowsByPath: new Map(),  // path -> proposal row
  fieldOn: new Set(),
  rowOn: new Map(),       // path -> bool
  cellOn: new Map(),      // path -> {field: bool}  per-cell override of row × column
  lastCell: null,         // {path, f, on} anchor for Shift-click ranges
  manual: new Map(),      // path -> {field: value}
  undo: [],               // snapshots of S.manual
  editMode: store.get('editMode', false),
  sel: new Set(),         // "path\u0001field" keys (Manual Update mode)
  anchor: null,           // {path, f}
  vis: [],                // visible row paths, in table order
  wikiCover: null,
  coverView: 'cur',
  side: 'match',
  log: [],
  stages: {},
  hunting: false,
  loading: false,
};
const key = (p, f) => p + '\u0001' + f;
const unkey = k => { const i = k.indexOf('\u0001'); return { path: k.slice(0, i), f: k.slice(i + 1) }; };
const trackBy = p => S.album && S.album.tracks.find(t => t.path === p);

const SOURCES = [
  ['remy', 'RemyWiki'], ['silentblue', 'SilentBlue'], ['bemaniwiki', 'BEMANIWiki'], ['discogs', 'Discogs'], ['web', 'Web search'],
  ['spotify', 'Spotify'], ['apple', 'Apple Music'],
];

// ---------------------------------------------------------------- toast
function toast(title, sub = '', kind = '') {
  const el = document.createElement('div');
  el.className = 'toast ' + kind;
  el.innerHTML = `<i class="ic"></i><div><b>${esc(title)}</b>${sub ? `<span>${esc(sub)}</span>` : ''}</div>`;
  $('#toasts').appendChild(el);
  const kill = () => { el.classList.add('out'); setTimeout(() => el.remove(), 260); };
  const t = setTimeout(kill, kind === 'err' ? 7000 : 3800);
  el.addEventListener('click', () => { clearTimeout(t); kill(); });
}

// ---------------------------------------------------------------- loading overlay
function showLoader(title, sub = '') {
  $('#loaderTitle').textContent = title;
  $('#loaderSub').textContent = sub;
  $('#loaderBar').style.width = '0%';
  $('#loader').classList.add('on');
}
function updateLoader(done, total, file) {
  $('#loaderSub').textContent = total ? `${done.toLocaleString()} / ${total.toLocaleString()}${file ? ' · ' + file : ''}` : (file || 'Looking for audio files…');
  $('#loaderBar').style.width = (total ? Math.round(done / total * 100) : 0) + '%';
}
function hideLoader() { $('#loader').classList.remove('on'); }

// ---------------------------------------------------------------- segmented control
function seg(el, onChange) {
  const place = () => {
    const thumb = el.querySelector('.thumb');
    const on = el.querySelector('button.on');
    if (!on || !thumb) return;
    thumb.style.left = on.offsetLeft + 'px';
    thumb.style.width = on.offsetWidth + 'px';
  };
  el.addEventListener('click', e => {
    const b = e.target.closest('button');
    if (!b) return;
    el.querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b));
    place();
    onChange && onChange(b.dataset.v);
  });
  el._place = place;
  requestAnimationFrame(place);
  return place;
}

// ---------------------------------------------------------------- specular
document.addEventListener('pointermove', e => {
  const t = e.target.closest && e.target.closest('.tile');
  if (!t) return;
  const r = t.getBoundingClientRect();
  t.style.setProperty('--mx', (e.clientX - r.left) + 'px');
  t.style.setProperty('--my', (e.clientY - r.top) + 'px');
}, { passive: true });

// ---------------------------------------------------------------- loading
async function loadFolder(path) {
  path = (path || '').trim().replace(/^"|"$/g, '');
  if (!path || S.loading) return;
  // only your own typed edits count here; automatic suggestions are rebuilt for every folder
  if (S.manual.size && !confirm('You have unsaved manual edits. Load another folder and discard them?')) return;
  S.loading = true;
  $('#pathInput').value = path;
  $('#footLeft').textContent = 'Reading tags…';
  showLoader('Reading tags', path);
  const r = await api().load_album(path);
  S.loading = false;
  hideLoader();
  if (!r.ok) {
    toast('Could not open folder', r.error, 'err');
    $('#footLeft').textContent = 'Ready';
    if (!S.album) showEmpty(); else render();
    return;
  }
  resetHunt();
  S.album = r.album;
  S.setFilter = 'all';
  $('#qAlbum').value = r.album.summary.query_album || '';
  $('#qArtist').value = r.album.summary.query_artist || '';
  $('#btnReload').disabled = false;
  applyLocalProposal();
  render();
  $('#tableWrap').scrollTop = 0;
  $('#footLeft').textContent = `${r.album.stats.tracks} tracks · ${fmtBytes(r.album.stats.bytes)} · ${r.album.folder}`;
  const lp = S.proposal;
  if (lp) {
    const c = changeCounts();
    const bits = [c.title && `${c.title} titles`, c.tracknumber && `${c.tracknumber} track numbers`, c.album && `${c.album} album names`].filter(Boolean);
    if (bits.length) toast('Filled from file names', `${bits.join(', ')} — review the pink cells, then Save`, 'pink');
  }
}

function applyLocalProposal() {
  const lp = S.album.local_proposal;
  if (!lp || !lp.matched) return;
  S.proposal = lp;
  S.candId = null; S.candidate = null;
  S.rowsByPath = new Map(lp.rows.map(x => [x.path, x]));
  S.rowOn = new Map(lp.rows.map(x => [x.path, true]));
  const counts = changeCounts();
  S.fieldOn = new Set(lp.default_fields.filter(f => counts[f]));
}

function resetHunt() {
  Object.assign(S, { hunt: null, candId: null, candidate: null, proposal: null, wikiCover: null, coverView: 'cur', log: [], stages: {}, anchor: null, lastCell: null, undo: [] });
  S.rowsByPath = new Map(); S.rowOn = new Map(); S.cellOn = new Map(); S.manual = new Map(); S.fieldOn = new Set(); S.sel = new Set();
}

function showEmpty() {
  ['tCover', 'tAlbum', 'tHunt', 'tTracks', 'tSide'].forEach(id => $('#' + id).hidden = true);
  $('#empty').hidden = false;
  $('#homeQ').hidden = false;
  renderQueues();
  api().get_state().then(st => {
    const rec = st.recent || [];
    $('#recent').innerHTML = rec.length ? `<div class="k">Recent</div>` + rec.map(p =>
      `<button data-path="${esc(p)}" title="${esc(p)}">${icon('history', 14)}<span>${esc(p)}</span></button>`).join('') : '';
  });
}

// ---------------------------------------------------------------- render
function render() {
  if (!S.album) return showEmpty();
  $('#empty').hidden = true;
  $('#homeQ').hidden = true;
  ['tCover', 'tAlbum', 'tHunt', 'tTracks', 'tSide'].forEach(id => $('#' + id).hidden = false);
  renderCover();
  renderAlbum();
  renderSources();
  renderSetSeg();
  renderChips();
  renderTable();
  renderSide();
  updateSave();
}

function renderCover() {
  const cur = S.album.cover;
  const wiki = S.wikiCover;
  $('#coverSeg').hidden = !wiki;
  $('#coverOpts').hidden = !wiki;
  const card = (c, label) => c && c.data_url
    ? `<img src="${c.data_url}" alt="${esc(label)}">`
    : `<div class="empty">${icon('image', 22)}<span>${esc(label)}</span></div>`;
  const showWiki = wiki && S.coverView === 'wiki';
  $('#coverStage').innerHTML = `
    <div class="cover-card ${showWiki ? 'back' : 'front'}">${card(cur, 'No cover found')}</div>
    ${wiki ? `<div class="cover-card ${showWiki ? 'front' : 'right'}">${card(wiki, 'Wiki cover')}</div>` : ''}`;
  const c = showWiki ? wiki : cur;
  $('#coverMeta').innerHTML = c
    ? `<span><b>${c.width || '?'}×${c.height || '?'}</b> ${esc(c.format || '')}</span><span title="${esc(c.name || c.url || '')}">${showWiki ? esc(S.candidate?.source || 'wiki') : esc(c.source === 'embedded' ? 'embedded' : (c.name || ''))}</span>`
    : `<span>No image in folder or tags</span>`;
  if (wiki) $('#coverSeg')._place && requestAnimationFrame($('#coverSeg')._place);
}

// Is the suggested change for (path, field) going to be applied?
// A per-cell click overrides the row checkbox × column chip default.
function isOn(path, field) {
  const o = S.cellOn.get(path);
  if (o && field in o) return o[field];
  return S.fieldOn.has(field) && !!S.rowOn.get(path);
}
function setCell(path, field, on) {
  const o = S.cellOn.get(path) || {};
  o[field] = on;
  S.cellOn.set(path, o);
}
function clearCellOverrides({ path = null, field = null } = {}) {
  for (const [p, o] of [...S.cellOn]) {
    if (path && p !== path) continue;
    if (field) delete o[field]; else for (const k of Object.keys(o)) delete o[k];
    if (!Object.keys(o).length) S.cellOn.delete(p);
  }
}
function rowState(path) {
  const row = S.rowsByPath.get(path);
  const fs = row ? Object.keys(row.changes) : [];
  const n = fs.filter(f => isOn(path, f)).length;
  return n === 0 ? 'off' : fs.every(f => isOn(path, f) || !S.fieldOn.has(f)) ? 'on' : 'some';
}

function albumNewValue(field) {
  if (!S.proposal) return '';
  for (const row of S.proposal.rows) {
    if (row.changes[field] && row.changes[field].src !== 'file' && isOn(row.path, field)) return row.changes[field].new;
  }
  return '';
}

function renderAlbum() {
  const a = S.album, s = a.summary, st = a.stats;
  const newAlbum = albumNewValue('album');
  const newArtist = albumNewValue('albumartist');
  $('#albumTitle').textContent = newAlbum || s.album || s.folder_album || a.name;
  $('#albumArtist').innerHTML = esc(newArtist || s.albumartist || s.artist || s.folder_artist || 'Unknown artist') +
    (newArtist && newArtist !== s.albumartist ? ` <span class="muted">· was ${esc(s.albumartist || '—')}</span>` : '');
  const sets = Object.keys(st.sets);
  const meta = [
    ['date', 'Date', s.date], ['catalog', 'Catalog', s.catalog], ['label', 'Label', s.label], ['genre', 'Genre', s.genre],
    [null, 'Tracks', `${st.tracks}${sets.length > 1 ? ` in ${sets.length} folders` : ''}`],
    [null, 'Discs', st.discs.length ? st.discs.length : '1'],
    [null, 'Format', Object.entries(st.formats).map(([k, v]) => `${k} ${v}`).join(' · ')],
    [null, 'Size · Length', `${fmtBytes(st.bytes)} · ${fmtLen(st.length)}`],
  ];
  $('#metaGrid').innerHTML = meta.map(([f, k, v]) => {
    const nv = f ? albumNewValue(f) : '';
    return `<div class="meta ${nv ? 'changed' : ''}"><div class="k">${k}</div><div class="v ${v ? '' : 'dim'}" title="${esc(v)}">${esc(v || '—')}</div>${nv ? `<div class="nv" title="${esc(nv)}">${esc(nv)}</div>` : ''}</div>`;
  }).join('');
}

function renderSources() {
  $('#sources').innerHTML = SOURCES.map(([k, name]) => {
    const st = S.stages[k] || { state: 'idle', detail: k === 'spotify' || k === 'apple' ? 'Press its button to compare' : S.hunt ? '' : 'Waiting' };
    const dot = st.state === 'busy' ? '<span class="dot"><i></i><i></i><i></i></span>' : '<span class="dot"></span>';
    return `<div class="src ${st.state}">${dot}<span class="name">${name}</span><span class="detail" title="${esc(st.detail)}">${esc(st.detail || '')}</span></div>`;
  }).join('');
}

// Short labels for sub-folder tabs: strip the words every name shares at the start.
function setLabels(sets) {
  const names = sets.filter(k => k !== '.');
  const words = names.map(n => n.split(/\s+/));
  let common = 0;
  if (names.length > 1) {
    while (words.every(w => w.length > common + 1 && w[common] === words[0][common])) common++;
  }
  const out = {};
  for (const k of sets) out[k] = k === '.' ? 'Main' : (common ? k.split(/\s+/).slice(common).join(' ') : k);
  return out;
}

function renderSetSeg() {
  const sets = Object.keys(S.album.stats.sets);
  const el = $('#setSeg');
  if (sets.length < 2) { el.hidden = true; return; }
  el.hidden = false;
  const labels = setLabels(sets);
  el.innerHTML = '<span class="thumb"></span>' + [['all', 'All', 'All folders'], ...sets.map(k => [k, labels[k], k])]
    .map(([v, l, full]) => `<button data-v="${esc(v)}" class="${S.setFilter === v ? 'on' : ''}" title="${esc(full)}">${esc(l)}</button>`).join('');
  if (!el._bound) { seg(el, v => { S.setFilter = v; S.sel.clear(); renderTable(); }); el._bound = true; }
  requestAnimationFrame(el._place);
}

function changeCounts() {
  const counts = {};
  if (!S.proposal) return counts;
  for (const row of S.proposal.rows) for (const f of Object.keys(row.changes)) counts[f] = (counts[f] || 0) + 1;
  return counts;
}

function renderChips() {
  const counts = changeCounts();
  const fields = Object.keys(FIELD_LABEL).filter(f => counts[f]);
  $('#fieldChips').innerHTML = fields.map(f =>
    `<button class="chip ${S.fieldOn.has(f) ? 'on' : ''}" data-f="${f}" title="${S.fieldOn.has(f) ? 'Applying' : 'Ignoring'} suggested ${FIELD_LABEL[f]}">${FIELD_LABEL[f]}<span class="n">${counts[f]}</span></button>`).join('');
}

function effective(track, field) {
  const man = S.manual.get(track.path);
  if (man && field in man) return { value: man[field], state: 'manual', was: track.fields[field] || '' };
  const row = S.rowsByPath.get(track.path);
  const ch = row && row.changes[field];
  if (ch && isOn(track.path, field)) return { value: ch.new, state: 'changed', was: ch.old, src: ch.src };
  return { value: track.fields[field] || '', state: ch ? 'offered' : '', wiki: ch ? ch.new : '', src: ch && ch.src };
}

function cellHtml(t, f, row) {
  const e = effective(t, f);
  const cls = ['cell', e.state === 'changed' ? 'changed' : e.state === 'manual' ? 'manual' : e.state === 'offered' ? 'offered' : '',
    NARROW.has(f) ? 'narrow' : '', S.sel.has(key(t.path, f)) ? 'sel' : ''].join(' ');
  const from = e.src === 'file' ? 'File name' : 'Wiki';
  const tip = e.state === 'changed' ? `${e.value}\nwas: ${e.was || 'empty'}\n${from} suggestion · click to keep the old value`
    : e.state === 'offered' ? `${e.value || 'empty'}\n${from}: ${e.wiki}\nClick to use it`
    : e.state === 'manual' ? `${e.value}\nwas: ${e.was || 'empty'}\nYour edit`
    : e.value;
  return `<td class="${cls}" data-f="${f}" title="${esc(tip)}">
    <span class="cur ${e.value ? '' : 'empty'}">${esc(e.value || '—')}</span>${(e.state === 'changed' || e.state === 'manual') && !NARROW.has(f) ? `<span class="was">${esc(e.was || 'empty')}</span>` : ''}${e.state === 'offered' && !NARROW.has(f) ? `<span class="wiki">${esc(e.wiki)}</span>` : ''}</td>`;
}

function renderTable() {
  const a = S.album;
  const sets = Object.keys(a.stats.sets);
  const labels = setLabels(sets);
  const tracks = a.tracks.filter(t => S.setFilter === 'all' || t.set === S.setFilter);
  S.vis = tracks.map(t => t.path);
  const hasProp = !!S.proposal;
  let html = `<table class="tracks ${S.editMode ? 'editmode' : ''}"><thead><tr>
    <th class="pl"><button class="ibtn" data-act="addall" title="Add all ${tracks.length} tracks to the playlist">${icon('listPlus', 13)}</button></th>
    <th class="chk">${hasProp ? '<input type="checkbox" class="cb" id="cbAll" title="Apply suggestions to all rows">' : ''}</th>
    <th>#</th>${TABLE_FIELDS.map(f => `<th class="${NARROW.has(f) ? 'narrow' : ''}" data-f="${f}" title="${S.editMode ? 'Click to select the whole column' : ''}">${HEAD_LABEL[f] || FIELD_LABEL[f]}</th>`).join('')}<th>Format</th><th>Length</th><th>File</th></tr></thead><tbody>`;
  let lastSet = null;
  for (const t of tracks) {
    if (sets.length > 1 && t.set !== lastSet) {
      lastSet = t.set;
      const n = a.stats.sets[t.set];
      html += `<tr class="setrow"><td colspan="${TABLE_FIELDS.length + 6}" title="${esc(t.set)}">${esc(t.set === '.' ? 'Main copy' : labels[t.set])} · ${n} files</td></tr>`;
    }
    const row = S.rowsByPath.get(t.path);
    const rs = row ? rowState(t.path) : 'off';
    const pos = `${t.disc ? t.disc + '-' : ''}${t.track ? String(t.track).padStart(2, '0') : '–'}`;
    const conf = row && S.candId ? `<span class="conf" title="${row.matched ? 'Matched to “' + esc(row.wiki_title) + '” · ' + Math.round(row.confidence * 100) + '%' : 'Not matched to a wiki track'}"><i style="width:${Math.round((row.confidence || 0) * 100)}%"></i></span>` : '';
    html += `<tr data-path="${esc(t.path)}" class="${row && rs === 'off' && Object.keys(row.changes).length ? 'off' : ''} ${t.path === curPath() ? 'playing' : ''}">
      <td class="pl">${plCell(t)}</td>
      <td class="chk">${row && Object.keys(row.changes).length ? `<input type="checkbox" class="cb rowcb" data-state="${rs}" ${rs === 'on' ? 'checked' : ''} aria-label="Apply to this track">` : ''}</td>
      <td class="pos">${pos}${conf}</td>`;
    for (const f of TABLE_FIELDS) html += cellHtml(t, f, row);
    const info = t.info || {};
    const q = ['mp3', 'm4a', 'ogg', 'opus'].includes(t.ext) ? `${info.bitrate || '?'}k` : `${info.bits ? info.bits + '/' : ''}${info.sample_rate ? (info.sample_rate / 1000).toFixed(1) : '?'}`;
    html += `<td class="fmt">${esc(t.ext.toUpperCase())} ${esc(q)}${t.writable ? '' : ' · read-only'}</td><td class="fmt">${fmtLen(info.length)}</td>
      <td class="file" title="${esc(t.rel)}\nClick to show in Explorer">${esc(t.rel)}</td></tr>`;
  }
  html += '</tbody></table>';
  const wrap = $('#tableWrap');
  const top = wrap.scrollTop, left = wrap.scrollLeft;
  wrap.innerHTML = html;
  wrap.scrollTop = top; wrap.scrollLeft = left;
  wrap.querySelectorAll('.rowcb[data-state="some"]').forEach(cb => { cb.indeterminate = true; });
  const offered = a.tracks.filter(t => { const r = S.rowsByPath.get(t.path); return r && Object.keys(r.changes).length; });
  const allCb = $('#cbAll');
  if (allCb) {
    const states = offered.map(t => rowState(t.path));
    const n = states.filter(s => s === 'on').length;
    allCb.checked = n === offered.length && n > 0;
    allCb.indeterminate = !allCb.checked && states.some(s => s !== 'off');
  }
  $('#trackCount').textContent = S.proposal && S.candId
    ? `${S.proposal.matched}/${S.proposal.total} matched`
    : S.proposal && S.proposal.local_only ? `${tracks.length} files · ${S.proposal.matched} with file-name fixes`
    : `${tracks.length} file${tracks.length === 1 ? '' : 's'}`;
  renderBatchBar();
}

function renderSide() {
  const body = $('#sideBody');
  body.classList.remove('qhost');
  const h = S.hunt;
  if (S.side === 'match') {
    if (!h) { body.innerHTML = `<p class="muted">Press <b>Hunt the wikis</b>. Album pages found on RemyWiki, SilentBlue, BEMANIWiki and Discogs show up here, ranked by how well their tracklist fits your files.</p>`; return; }
    if (!h.candidates.length) { body.innerHTML = `<p class="muted">No album pages found. Edit the Album / Artist words and hunt again, try <b>Deep</b>, or check the Links tab.</p>`; return; }
    body.innerHTML = `<div class="cands">${h.candidates.map(c => {
      const pct = Math.round(c.score * 100);
      const C = 2 * Math.PI * 14;
      const sub = [c.source, c.edition, c.catalog, c.date, `${c.tracks.length} tracks`].filter(Boolean).join(' · ');
      return `<button class="cand ${c.id === S.candId ? 'on' : ''}" data-id="${esc(c.id)}">
        <span class="ring"><svg viewBox="0 0 34 34"><circle class="bg" cx="17" cy="17" r="14"/><circle class="fg" cx="17" cy="17" r="14" stroke-dasharray="${C}" stroke-dashoffset="${C * (1 - c.score)}"/></svg><span>${pct}</span></span>
        <span style="min-width:0"><div class="t" title="${esc(c.title)}">${esc(c.title)}${c.artist ? ` <span class="muted" style="font-weight:400">— ${esc(c.artist)}</span>` : ''}</div><div class="s" title="${esc(sub)}">${esc(sub)}</div></span></button>`;
    }).join('')}</div>${S.proposal && S.proposal.unmatched_wiki && S.proposal.unmatched_wiki.length ? `<div class="unmatched">Not on disk: ${S.proposal.unmatched_wiki.map(esc).join(' · ')}</div>` : ''}`;
  } else if (S.side === 'links') {
    const links = [];
    if (S.candidate) links.push({ source: S.candidate.source, title: S.candidate.title + (S.candidate.edition ? ` (${S.candidate.edition})` : ''), url: S.candidate.url });
    (h ? h.refs : []).forEach(r => links.push(r));
    body.innerHTML = links.length ? `<div class="links">${links.map(l =>
      `<button class="link" data-url="${esc(l.url)}" title="${esc(l.url)}"><span class="src-n">${esc(l.source)}</span><span class="lt">${esc(l.title)}</span>${icon('external', 13)}</button>`).join('')}</div>`
      : `<p class="muted">Links to wiki pages and search results appear after a hunt.</p>`;
  } else if (S.side === 'notes') {
    const parts = [];
    if (S.candidate && S.candidate.notes) parts.push(`<h3>${esc(S.candidate.source)}</h3><pre>${esc(S.candidate.notes)}</pre>`);
    (S.album.side_files || []).forEach(f => parts.push(`<h3>${esc(f.name)}</h3><pre>${esc(f.text)}</pre>`));
    body.innerHTML = `<div class="notes">${parts.join('') || '<p class="muted">No text files in this folder.</p>'}</div>`;
  } else if (S.side === 'queue') {
    body.classList.add('qhost');
    renderQueue(body);
  } else {
    body.innerHTML = `<div class="log">${S.log.map(l => `<div class="${l.state}">${esc(l.msg)}</div>`).join('') || '<span>Nothing yet.</span>'}</div>`;
    body.scrollTop = body.scrollHeight;
  }
}

// ---------------------------------------------------------------- events from Python
window.__hunterEvent = ev => {
  if (ev.type === 'stage') {
    S.stages[ev.stage] = { state: ev.state, detail: ev.detail };
    renderSources();
  } else if (ev.type === 'log') {
    S.log.push(ev);
    if (S.side === 'log') renderSide();
    $('#footLeft').textContent = ev.msg;
  } else if (ev.type === 'scan' || ev.type === 'lib' || ev.type === 'copy') {
    updateLoader(ev.done, ev.total, ev.file);
  } else if (ev.type === 'save') {
    updateLoader(Math.min(ev.done + (ev.file ? 1 : 0), ev.total), ev.total, ev.file);
    if (ev.file) $('#footLeft').textContent = `Writing ${ev.done + 1}/${ev.total} · ${ev.file}`;
  }
};

// ---------------------------------------------------------------- hunt
async function runHunt(deep = false) {
  if (!S.album || S.hunting) return;
  S.hunting = true;
  S.stages = {}; S.log = [];
  $('#btnHunt').disabled = $('#btnDeep').disabled = true;
  $('#tHunt').classList.add('lit');
  renderSources();
  const r = await api().hunt({ deep, album: $('#qAlbum').value.trim(), artist: $('#qArtist').value.trim() });
  S.hunting = false;
  $('#btnHunt').disabled = $('#btnDeep').disabled = false;
  $('#tHunt').classList.remove('lit');
  if (!r.ok) { toast('Hunt failed', r.error, 'err'); return; }
  S.hunt = r;
  setSide('match');
  if (r.best_id) {
    await selectCandidate(r.best_id);
    const c = r.candidates[0];
    toast(`Found on ${c.source}`, `${c.title} · ${Math.round(c.score * 100)}% match · review, then Save`, 'pink');
  } else {
    renderSide();
    toast('Nothing conclusive', 'Check the Links tab or try Deep search', 'err');
  }
}

async function selectCandidate(id) {
  $('#footLeft').textContent = 'Reading song pages…';
  const r = await api().select_candidate(id);
  if (!r.ok) { toast('Could not read that page', r.error, 'err'); return; }
  S.candId = id;
  S.candidate = r.candidate;
  S.proposal = r.proposal;
  S.rowsByPath = new Map(r.proposal.rows.map(x => [x.path, x]));
  S.rowOn = new Map(r.proposal.rows.map(x => [x.path, x.matched]));
  S.cellOn = new Map(); S.lastCell = null;
  const counts = changeCounts();
  S.fieldOn = new Set(r.proposal.default_fields.filter(f => counts[f]));
  // file-name fixes stay on even for tracks the wiki didn't match
  for (const row of r.proposal.rows) {
    if (row.matched) continue;
    for (const [f, ch] of Object.entries(row.changes)) if (ch.src === 'file' && S.fieldOn.has(f)) setCell(row.path, f, true);
  }
  S.wikiCover = null;
  S.coverView = 'cur';
  render();
  $('#footLeft').textContent = `${r.proposal.matched}/${r.proposal.total} tracks matched to ${r.candidate.source} · ${r.candidate.title}`;
  if (r.candidate.cover_url) {
    const c = await api().candidate_cover(id);
    if (c.ok && S.candId === id) {
      S.wikiCover = c;
      const cur = S.album.cover;
      const bigger = !cur || (c.width || 0) > (cur.width || 0) * 1.15;
      $('#optEmbed').checked = bigger;
      $('#optCoverFile').checked = bigger;
      S.coverView = bigger ? 'wiki' : 'cur';
      $('#coverSeg').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === S.coverView));
      renderCover();
      updateSave();
    }
  }
}

// ---------------------------------------------------------------- save
function collectChanges() {
  const out = [];
  for (const t of S.album.tracks) {
    if (!t.writable) continue;
    const fields = {};
    for (const f of Object.keys(FIELD_LABEL)) {
      const e = effective(t, f);
      if ((e.state === 'changed' || e.state === 'manual') && (e.value || '') !== (t.fields[f] || '')) fields[f] = e.value;
    }
    if (Object.keys(fields).length) out.push({ path: t.path, fields });
  }
  return out;
}
const pendingCount = () => S.album ? collectChanges().reduce((a, c) => a + Object.keys(c.fields).length, 0) : 0;

function coverPlan() {
  if (!S.wikiCover) return null;
  const embed = $('#optEmbed').checked, file = $('#optCoverFile').checked;
  if (!embed && !file) return null;
  return { cid: S.candId, embed, file, filename: 'cover.jpg' };
}

let confirmTimer = null;
function updateSave() {
  const ch = collectChanges();
  const n = ch.reduce((a, c) => a + Object.keys(c.fields).length, 0);
  const cov = coverPlan();
  const btn = $('#btnSave');
  btn.classList.remove('confirming');
  clearTimeout(confirmTimer);
  btn.disabled = !n && !cov;
  btn.querySelector('span').textContent = n ? `Save ${n} change${n === 1 ? '' : 's'} · ${ch.length} file${ch.length === 1 ? '' : 's'}` : cov ? 'Save cover' : 'Save';
  $('#btnDiscard').disabled = !n && !S.manual.size;
  if (S.album) renderAlbum();
}

async function onSave() {
  const btn = $('#btnSave');
  if (btn.disabled) return;
  if (!btn.classList.contains('confirming')) {
    btn.classList.add('confirming');
    btn.querySelector('span').textContent = 'Click again to write tags';
    confirmTimer = setTimeout(updateSave, 4000);
    return;
  }
  clearTimeout(confirmTimer);
  btn.disabled = true;
  btn.querySelector('span').textContent = 'Writing…';
  const changes = collectChanges();
  const cov = coverPlan();
  const embedPaths = cov && cov.embed ? S.album.tracks.filter(t => t.writable && (!S.rowsByPath.get(t.path) || S.rowOn.get(t.path) || rowState(t.path) !== 'off')).map(t => t.path) : [];
  showLoader('Writing tags', `${changes.length} files`);
  const r = await api().save({ changes, cover: cov, embed_paths: embedPaths });
  hideLoader();
  if (!r.ok) { toast('Save failed', r.error, 'err'); updateSave(); return; }
  const keepHunt = S.hunt, keepCand = S.candId;
  resetHunt();
  S.hunt = keepHunt;
  S.album = r.album;
  if (keepCand) {
    // rebuild proposal against fresh tags: anything left is what wasn't applied
    const again = await api().select_candidate(keepCand);
    if (again.ok) {
      S.candId = keepCand; S.candidate = again.candidate;
      S.proposal = again.proposal;
      S.rowsByPath = new Map(again.proposal.rows.map(x => [x.path, x]));
      S.rowOn = new Map(again.proposal.rows.map(x => [x.path, false]));
      const counts = changeCounts();
      S.fieldOn = new Set(again.proposal.default_fields.filter(f => counts[f]));
    }
  } else {
    applyLocalProposal();
    if (S.proposal) S.rowOn = new Map(S.proposal.rows.map(x => [x.path, false]));
  }
  render();
  if (r.failed.length) toast(`Saved ${r.written}, ${r.failed.length} failed`, r.failed[0].error, 'err');
  else toast(`Saved ${r.written} file${r.written === 1 ? '' : 's'}`, 'Tags written. Remaining suggestions are unticked.', 'pink');
  $('#footLeft').textContent = `Saved · ${S.album.folder}`;
}

function discard() {
  S.manual = new Map(); S.undo = [];
  S.cellOn = new Map(); S.lastCell = null;
  if (S.proposal) S.rowOn = new Map(S.proposal.rows.map(x => [x.path, false]));
  render();
  toast('Pending changes cleared');
}

// ---------------------------------------------------------------- manual edits (shared)
function snapshot() {
  S.undo.push(new Map([...S.manual].map(([p, o]) => [p, { ...o }])));
  if (S.undo.length > 100) S.undo.shift();
}
function undo() {
  if (!S.undo.length) { toast('Nothing to undo'); return; }
  S.manual = S.undo.pop();
  renderTable(); updateSave();
}
// list of {path, f, value}; skips read-only files
function setValues(list, { record = true } = {}) {
  if (!list.length) return 0;
  if (record) snapshot();
  let n = 0;
  for (const { path, f, value } of list) {
    const t = trackBy(path);
    if (!t || !t.writable) continue;
    const m = S.manual.get(path) || {};
    const v = String(value ?? '');
    const row = S.rowsByPath.get(path);
    const ch = row && row.changes[f];
    // typing back the original tag value removes the edit (unless a suggestion would otherwise apply)
    if (v === (t.fields[f] || '') && !(ch && isOn(path, f))) delete m[f]; else m[f] = v;
    Object.keys(m).length ? S.manual.set(path, m) : S.manual.delete(path);
    n++;
  }
  renderTable(); updateSave();
  return n;
}

function beginEdit(td, initial = null) {
  if (!td || td.querySelector('input')) return;
  const path = td.closest('tr').dataset.path;
  const t = trackBy(path);
  if (!t || !t.writable) { toast('This file type is read-only'); return; }
  const f = td.dataset.f;
  const cur = effective(t, f).value;
  const targets = S.editMode && S.sel.size > 1 && S.sel.has(key(path, f)) ? [...S.sel].map(unkey) : [{ path, f }];
  td.innerHTML = `<input class="edit" spellcheck="false">`;
  const inp = td.querySelector('input');
  inp.value = initial !== null ? initial : cur;
  if (targets.length > 1) inp.placeholder = `Set ${targets.length} cells`;
  inp.focus();
  if (initial === null) inp.select(); else inp.setSelectionRange(inp.value.length, inp.value.length);
  let done = false;
  const commit = (save, move = 0) => {
    if (done) return; done = true;
    if (save && (inp.value !== cur || targets.length > 1)) setValues(targets.map(x => ({ ...x, value: inp.value })));
    else renderTable();
    if (move && S.editMode) moveAnchor(move, 0, false);
    focusTable();
  };
  inp.addEventListener('keydown', e => {
    e.stopPropagation();
    if (e.key === 'Enter') { e.preventDefault(); commit(true, e.shiftKey ? -1 : 1); }
    else if (e.key === 'Escape') commit(false);
    else if (e.key === 'Tab') {
      e.preventDefault(); commit(true);
      const i = TABLE_FIELDS.indexOf(f) + (e.shiftKey ? -1 : 1);
      if (i >= 0 && i < TABLE_FIELDS.length) {
        if (S.editMode) { selectOnly(path, TABLE_FIELDS[i]); }
        const next = cellEl(path, TABLE_FIELDS[i]);
        next && beginEdit(next);
      }
    }
  });
  inp.addEventListener('blur', () => commit(true));
}

// ---------------------------------------------------------------- Manual Update mode: spreadsheet selection
const cellEl = (path, f) => document.querySelector(`#tableWrap tr[data-path="${CSS.escape(path)}"] td.cell[data-f="${f}"]`);
const focusTable = () => $('#tableWrap').focus({ preventScroll: true });

function paintSel() {
  document.querySelectorAll('#tableWrap td.cell.sel, #tableWrap td.cell.anchor').forEach(td => td.classList.remove('sel', 'anchor'));
  for (const k of S.sel) { const { path, f } = unkey(k); const td = cellEl(path, f); td && td.classList.add('sel'); }
  if (S.anchor) { const td = cellEl(S.anchor.path, S.anchor.f); td && td.classList.add('anchor'); }
  renderBatchBar();
}
function selectOnly(path, f) { S.sel = new Set([key(path, f)]); S.anchor = { path, f }; paintSel(); }
function selectRect(a, b, add = false) {
  const r1 = S.vis.indexOf(a.path), r2 = S.vis.indexOf(b.path);
  const c1 = TABLE_FIELDS.indexOf(a.f), c2 = TABLE_FIELDS.indexOf(b.f);
  if (r1 < 0 || r2 < 0) return;
  if (!add) S.sel = new Set();
  for (let r = Math.min(r1, r2); r <= Math.max(r1, r2); r++)
    for (let c = Math.min(c1, c2); c <= Math.max(c1, c2); c++) S.sel.add(key(S.vis[r], TABLE_FIELDS[c]));
  paintSel();
}
function moveAnchor(dr, dc, extend) {
  if (!S.anchor) return;
  const r = Math.max(0, Math.min(S.vis.length - 1, S.vis.indexOf(S.anchor.path) + dr));
  const c = Math.max(0, Math.min(TABLE_FIELDS.length - 1, TABLE_FIELDS.indexOf(S.anchor.f) + dc));
  const to = { path: S.vis[r], f: TABLE_FIELDS[c] };
  if (extend) {
    S._ext = S._ext || { ...S.anchor };
    S.anchor = to;
    selectRect(S._ext, to);
  } else {
    S._ext = null;
    selectOnly(to.path, to.f);
  }
  const td = cellEl(to.path, to.f);
  td && td.scrollIntoView({ block: 'nearest', inline: 'nearest' });
}
// selection as ordered grid: rows (visible order) × cols (table order)
function selGrid() {
  const rows = S.vis.filter(p => TABLE_FIELDS.some(f => S.sel.has(key(p, f))));
  const cols = TABLE_FIELDS.filter(f => rows.some(p => S.sel.has(key(p, f))));
  return { rows, cols };
}
function selCells() {
  const { rows, cols } = selGrid();
  const out = [];
  for (const p of rows) for (const f of cols) if (S.sel.has(key(p, f))) out.push({ path: p, f });
  return out;
}

function copySel(e) {
  const { rows, cols } = selGrid();
  const text = rows.map(p => cols.map(f => S.sel.has(key(p, f)) ? effective(trackBy(p), f).value.replace(/[\t\n]/g, ' ') : '').join('\t')).join('\r\n');
  e.clipboardData.setData('text/plain', text);
  e.preventDefault();
  toast(`Copied ${S.sel.size} cell${S.sel.size === 1 ? '' : 's'}`);
}
function pasteSel(text) {
  const lines = text.replace(/\r\n?/g, '\n').replace(/\n$/, '').split('\n').map(l => l.split('\t'));
  if (!lines.length) return;
  const cells = selCells();
  let list = [];
  if (lines.length === 1 && lines[0].length === 1) {
    list = cells.map(c => ({ ...c, value: lines[0][0] }));                  // one value -> every selected cell
  } else if (lines.every(l => l.length === 1) && cells.length > 1 && selGrid().cols.length === 1) {
    list = cells.slice(0, lines.length).map((c, i) => ({ ...c, value: lines[i][0] })); // a column -> selected cells in order
  } else {
    const { rows, cols } = selGrid();                                          // grid -> from the top-left cell down/right
    const r0 = S.vis.indexOf(rows[0]), c0 = TABLE_FIELDS.indexOf(cols[0]);
    lines.forEach((l, i) => l.forEach((v, j) => {
      const p = S.vis[r0 + i], f = TABLE_FIELDS[c0 + j];
      if (p && f) list.push({ path: p, f, value: v });
    }));
  }
  const n = setValues(list);
  toast(`Pasted into ${n} cell${n === 1 ? '' : 's'}`);
}

function renderBatchBar() {
  const bar = $('#batchBar');
  const on = S.editMode && S.sel.size > 0;
  bar.hidden = !on;
  $('#tTracks').classList.toggle('editing', S.editMode);
  if (!on) return;
  const { rows, cols } = selGrid();
  $('#batchInfo').textContent = `${S.sel.size} cell${S.sel.size === 1 ? '' : 's'} · ${rows.length} track${rows.length === 1 ? '' : 's'}${cols.length === 1 ? ' · ' + FIELD_LABEL[cols[0]] : ''}`;
  $('#bNumber').disabled = !(cols.length === 1 && cols[0] === 'tracknumber');
  $('#bUndo').disabled = !S.undo.length;
}

function batchSet() {
  const v = $('#bValue').value;
  const n = setValues(selCells().map(c => ({ ...c, value: v })));
  toast(`Set ${n} cell${n === 1 ? '' : 's'}`);
}
function batchReplace() {
  const find = $('#bFind').value, rep = $('#bRepl').value;
  if (!find) { toast('Type something to find'); $('#bFind').focus(); return; }
  const list = [];
  for (const c of selCells()) {
    const cur = effective(trackBy(c.path), c.f).value;
    if (cur.includes(find)) list.push({ ...c, value: cur.split(find).join(rep) });
  }
  const n = setValues(list);
  toast(n ? `Replaced in ${n} cell${n === 1 ? '' : 's'}` : 'No matches in the selection');
}
function batchTitleFromFile() {
  const rows = selGrid().rows;
  const n = setValues(rows.map(p => { const t = trackBy(p); return { path: p, f: 'title', value: titleFromFile(t.filename) }; }));
  toast(`Title from file name · ${n} track${n === 1 ? '' : 's'}`);
}
function batchNumber() {
  const cells = selCells();
  const n = setValues(cells.map((c, i) => ({ ...c, value: String(i + 1) })));
  toast(`Numbered ${n} tracks 1–${n}`);
}
function batchClear() {
  const n = setValues(selCells().map(c => ({ ...c, value: '' })));
  toast(`Cleared ${n} cell${n === 1 ? '' : 's'}`);
}

function setEditMode(on) {
  S.editMode = on;
  store.set('editMode', on);
  $('#optEdit').checked = on;
  if (!on) { S.sel.clear(); S.anchor = null; }
  $('#footRight').textContent = on
    ? 'Click / drag to select · Shift / Ctrl-click to extend · type or Enter to edit · Ctrl+A C V Z · Del clears'
    : 'Click a pink cell to accept or skip · Shift-click for a range · Double-click to edit · Ctrl+S to save';
  if (!S.album) return;
  renderTable();
  if (on) focusTable();
}

// ---------------------------------------------------------------- player
// The playlist only stores file paths (+ display text), so tracks from any folder can sit together.
const P = {
  items: [], index: -1, shuffle: false, repeat: 'off', name: '',
  base: '', token: '', playable: new Set(), seeking: false, errors: 0, saved: [],
};
const audio = () => $('#audio');
const curPath = () => (P.items[P.index] || {}).path || '';
const extOf = p => (p.split('.').pop() || '').toLowerCase();
const canPlay = p => P.playable.has(extOf(p));
const audioUrl = p => `${P.base}/audio?t=${encodeURIComponent(P.token)}&p=${encodeURIComponent(p)}`;
const artUrl = p => `${P.base}/art?t=${encodeURIComponent(P.token)}&p=${encodeURIComponent(p)}`;

function plCell(t) {
  const playing = t.path === curPath();
  const queued = P.items.some(x => x.path === t.path);
  if (!canPlay(t.path)) return `<span class="ibtn dis" title="${esc(t.ext.toUpperCase())} can't be played here">${icon('play', 13)}</span>`;
  const main = playing
    ? `<button class="ibtn play" data-act="play" title="Play / pause">${audio().paused ? icon('play', 13) : '<span class="wave"><i></i><i></i><i></i></span>'}</button>`
    : `<button class="ibtn play" data-act="play" title="Play now (goes next in the playlist)">${icon('play', 13)}</button>`;
  return main + `<button class="ibtn add ${queued ? 'queued' : ''}" data-act="add" title="${queued ? 'In the playlist' : 'Add to playlist'}">${icon(queued ? 'listMusic' : 'listPlus', 13)}</button>`;
}
function refreshPlCells(paths) {
  for (const p of paths) {
    if (!p) continue;
    const tr = document.querySelector(`#tableWrap tr[data-path="${CSS.escape(p)}"]`);
    const t = trackBy(p);
    if (!tr || !t) continue;
    tr.classList.toggle('playing', p === curPath());
    tr.querySelector('td.pl').innerHTML = plCell(t);
  }
}

function itemFromTrack(t) {
  return {
    path: t.path,
    title: effective(t, 'title').value || titleFromFile(t.filename),
    artist: effective(t, 'artist').value || effective(t, 'albumartist').value,
    album: effective(t, 'album').value || S.album.summary.album || S.album.name,
    length: (t.info && t.info.length) || 0,
  };
}

// ---------------------------------------------------------------- mini player bridge
// The mini window is only a remote; this page keeps the audio. State flows: here → Python → mini.
const MINI = { open: false, ver: 0, sentVer: -1, lastTick: 0 };
function pushMini(full = false) {
  if (!MINI.open) return;
  const a = audio();
  const it = P.items[P.index];
  const st = { index: P.index, paused: a.paused, cur: a.currentTime || 0, dur: a.duration || (it && it.length) || 0, vol: a.volume };
  if (full || MINI.sentVer !== MINI.ver) {
    st.items = P.items.map(x => ({ title: x.title || x.path.split(/[\\/]/).pop(), artist: x.artist || '', album: x.album || '' }));
    st.name = P.name; st.ver = MINI.ver; MINI.sentVer = MINI.ver;
  }
  if (full || st.items || MINI.lastIndex !== P.index) { st.art = it ? artUrl(it.path) : ''; MINI.lastIndex = P.index; }
  api().mini_push(st);
}
window.__miniPush = full => pushMini(!!full);
window.__miniClosed = () => { MINI.open = false; };
window.__miniCmd = (c, arg) => {
  const a = audio();
  if (c === 'toggle') togglePlay();
  else if (c === 'next') step(1);
  else if (c === 'prev') step(-1);
  else if (c === 'play' && P.items[arg]) { arg === P.index ? togglePlay() : playIndex(arg); }
  else if (c === 'seek' && a.duration) a.currentTime = a.duration * arg;
  else if (c === 'vol') { a.volume = arg; a.muted = false; $('#plVol').value = Math.round(arg * 100); $('#plVol').style.setProperty('--p', Math.round(arg * 100) + '%'); store.set('volume', arg); }
  setTimeout(() => pushMini(), 60);
};
async function openMini() {
  MINI.open = true;
  MINI.sentVer = -1;
  const r = await api().open_mini();
  if (!r.ok) { MINI.open = false; toast('Could not open the mini player', r.error || '', 'err'); }
}

let saveQTimer = null;
function queueChanged() {
  MINI.ver++;
  pushMini();
  $('#player').hidden = !P.items.length;
  $('#plQn').textContent = P.items.length;
  clearTimeout(saveQTimer);
  saveQTimer = setTimeout(() => api().save_queue(P.items, P.index), 700);
  renderQueues();
  if (S.album) refreshPlCells(S.vis);
}

// Play button in the table: plays now and places the song right after the current one.
function playNow(t) { playItem(itemFromTrack(t), t.ext); }
// any {path, title, artist, album, length}: plays now, placed right after the current song
function playItem(it, ext = extOf(it.path)) {
  if (!canPlay(it.path)) { toast(`${String(ext).toUpperCase()} can't be played`, 'Supported: MP3, FLAC, M4A/AAC, OGG/Opus, WAV, AIFF'); return; }
  if (it.path === curPath()) { togglePlay(); return; }
  const at = P.items.findIndex(x => x.path === it.path);
  if (at >= 0) { P.items.splice(at, 1); if (at < P.index) P.index--; }
  const pos = P.index >= 0 ? P.index + 1 : P.items.length;
  P.items.splice(pos, 0, it);
  P.index = pos;
  startCurrent();
}
function addToQueue(tracks) { addItems(tracks.map(itemFromTrack)); }
function addItems(items) {
  let n = 0;
  for (const it of items) {
    if (!canPlay(it.path) || P.items.some(x => x.path === it.path)) continue;
    P.items.push(it); n++;
  }
  if (P.index < 0 && P.items.length) P.index = 0;
  queueChanged();
  if (P.index >= 0 && !audio().src) showNowPlaying();
  toast(n ? `Added ${n} track${n === 1 ? '' : 's'} to the playlist` : 'Already in the playlist', n ? `${P.items.length} in the playlist` : '');
}

function showNowPlaying() {
  const it = P.items[P.index];
  if (!it) return;
  $('#plTitle').textContent = it.title || it.path.split(/[\\/]/).pop();
  $('#plSub').textContent = [it.artist, it.album].filter(Boolean).join(' · ');
  $('#plArt').style.backgroundImage = `url("${artUrl(it.path)}")`;
  $('#plDur').textContent = fmtLen(it.length);
  if ('mediaSession' in navigator) {
    navigator.mediaSession.metadata = new MediaMetadata({ title: it.title, artist: it.artist, album: it.album, artwork: [{ src: artUrl(it.path), sizes: '320x320', type: 'image/jpeg' }] });
  }
}
function startCurrent() {
  const it = P.items[P.index];
  if (!it) return;
  const prev = audio().dataset.path;
  audio().src = audioUrl(it.path);
  audio().dataset.path = it.path;
  showNowPlaying();
  audio().play().catch(() => {});
  queueChanged();
  refreshPlCells([prev, it.path]);
}
function togglePlay() {
  if (!P.items.length) return;
  if (P.index < 0) P.index = 0;
  const a = audio();
  if (!a.src || a.dataset.path !== curPath()) { startCurrent(); return; }
  a.paused ? a.play().catch(() => {}) : a.pause();
}
function step(dir, auto = false) {
  if (!P.items.length) return;
  const a = audio();
  if (auto && P.repeat === 'one') { a.currentTime = 0; a.play(); return; }
  if (dir < 0 && a.currentTime > 3) { a.currentTime = 0; return; }
  let i;
  if (P.shuffle && P.items.length > 1) {
    do { i = Math.floor(Math.random() * P.items.length); } while (i === P.index);
  } else {
    i = P.index + dir;
    if (i >= P.items.length) { if (P.repeat === 'all') i = 0; else { a.pause(); a.currentTime = 0; return; } }
    if (i < 0) i = P.repeat === 'all' ? P.items.length - 1 : 0;
  }
  P.index = i;
  startCurrent();
}
function playIndex(i) { P.index = i; startCurrent(); }
function removeAt(i) {
  const wasCur = i === P.index;
  const [gone] = P.items.splice(i, 1);
  if (i < P.index) P.index--;
  if (wasCur) {
    if (P.items.length) { P.index = Math.min(P.index, P.items.length - 1); startCurrent(); }
    else { audio().pause(); audio().removeAttribute('src'); audio().dataset.path = ''; P.index = -1; }
  }
  queueChanged();
  refreshPlCells([gone && gone.path]);
}
function moveItem(from, to) {
  if (from === to || to < 0 || to >= P.items.length) return;
  const cur = curPath();
  const [x] = P.items.splice(from, 1);
  P.items.splice(to, 0, x);
  P.index = P.items.findIndex(y => y.path === cur);
  queueChanged();
}
function clearQueue() {
  const old = P.items.map(x => x.path);
  P.items = []; P.index = -1; P.name = '';
  audio().pause(); audio().removeAttribute('src'); audio().dataset.path = '';
  queueChanged();
  refreshPlCells(old);
}
function setQueue(items, name = '') {
  const old = P.items.map(x => x.path);
  audio().pause(); audio().removeAttribute('src'); audio().dataset.path = '';
  P.items = items.map(i => ({ path: i.path, title: i.title, artist: i.artist, album: i.album, length: i.length || 0, missing: i.exists === false }));
  P.index = P.items.length ? 0 : -1;
  P.name = name;
  queueChanged();
  showNowPlaying();
  refreshPlCells(old);
}

async function refreshSaved() {
  const r = await api().list_playlists();
  P.saved = r.ok ? r.playlists : [];
  renderQueues();
}

function renderQueue(body) {
  const oldIn = body.querySelector('.qname-in');
  const typing = oldIn && document.activeElement === oldIn ? { v: oldIn.value, a: oldIn.selectionStart, b: oldIn.selectionEnd } : null;
  const keepScroll = body.scrollTop;
  const total = P.items.reduce((a, x) => a + (x.length || 0), 0);
  body.innerHTML = `
    <div class="qbar">
      <span class="name" title="${esc(P.name || 'Playlist')}">${esc(P.name || 'Playlist')} <span class="muted" style="font-weight:400">· ${P.items.length} · ${fmtLen(total)}</span></span>
      <button class="btn sm ghost" data-q="import" title="Open an .m3u8 / .m3u / .json playlist">${icon('upload', 13)}Import</button>
      <button class="btn sm ghost" data-q="export" title="Save as .m3u8 (works in foobar2000, VLC, MusicBee…)" ${P.items.length ? '' : 'disabled'}>${icon('download', 13)}M3U8</button>
      <button class="btn sm ghost" data-q="clear" ${P.items.length ? '' : 'disabled'}>${icon('trash', 13)}Clear</button>
    </div>
    <div class="qsave"><input class="qname-in" placeholder="Playlist name" value="${esc(P.name)}" spellcheck="false"><button class="btn sm" data-q="save" ${P.items.length ? '' : 'disabled'}>${icon('save', 13)}Save</button></div>
    <div class="qlist">${P.items.map((x, i) => `
      <div class="qi ${i === P.index ? 'cur' : ''} ${x.missing ? 'missing' : ''}" data-i="${i}" draggable="true" title="${esc(x.path)}">
        <span class="n">${i === P.index && !audio().paused ? '<span class="wave"><i></i><i></i><i></i></span>' : i + 1}</span>
        <span class="tt"><b>${esc(x.title || x.path.split(/[\\/]/).pop())}</b><span>${esc([x.artist, x.album].filter(Boolean).join(' · '))}${x.missing ? ' · file missing' : ''}</span></span>
        <span class="act"><button class="ibtn" data-qi="up" title="Move up">${icon('up', 12)}</button><button class="ibtn" data-qi="down" title="Move down">${icon('down', 12)}</button><button class="ibtn" data-qi="rm" title="Remove">${icon('x', 12)}</button></span>
      </div>`).join('') || '<p class="muted">Empty. Press ▶ on a track to play it, or + to add it here. Tracks from different albums can share one playlist.</p>'}</div>
    <div class="saved"><h3>Saved playlists</h3>${P.saved.map(p => `
      <div class="sp"><b data-sp="load" data-name="${esc(p.name)}" title="Replace the playlist with “${esc(p.name)}”">${esc(p.name)}</b><span>${p.count}</span>
      <span><button class="ibtn" data-sp="append" data-name="${esc(p.name)}" title="Append to the current playlist">${icon('listPlus', 12)}</button><button class="ibtn" data-sp="delete" data-name="${esc(p.name)}" title="Delete">${icon('trash', 12)}</button></span></div>`).join('') || '<p class="muted">None yet. Name the playlist above and press Save.</p>'}</div>`;
  body.scrollTop = keepScroll;
  if (typing) { const n = body.querySelector('.qname-in'); n.value = typing.v; n.focus(); n.setSelectionRange(typing.a, typing.b); }
}

// The playlist can show in three places: the Queue tab (album loaded), the home
// page next to "Drop an album folder" (no album yet), and a floating window (Library).
const QF = { open: false };
function renderQueues() {
  if (S.side === 'queue' && S.album) renderSide();
  if (!$('#empty').hidden && $('#lib').hidden) renderQueue($('#homeQBody'));
  if (QF.open) renderQueue($('#qFloatBody'));
}
function placeQFloat() {
  const pl = $('#player');
  const bottom = pl.hidden ? 40 : Math.max(40, innerHeight - pl.getBoundingClientRect().top + 10);
  $('#qFloat').style.bottom = bottom + 'px';
}
function setQFloat(on) {
  QF.open = on;
  $('#qFloat').hidden = !on;
  $('#plQueue').classList.toggle('on', on);
  $('#plQueue').setAttribute('aria-expanded', on);
  if (on) { placeQFloat(); renderQueue($('#qFloatBody')); }
}
function onQueueButton() {
  if (!$('#lib').hidden) return setQFloat(!QF.open);
  if (S.album) return setSide('queue');
  const h = $('#homeQ');
  h.classList.remove('flash'); void h.offsetWidth; h.classList.add('flash');
}
function wireQueueHost(el) {
  el.addEventListener('click', e => { if (e.target.closest('.qhost')) onQueueClick(e); });
  let dragFrom = -1;
  el.addEventListener('dragstart', e => { const r = e.target.closest('.qi'); if (r) { dragFrom = +r.dataset.i; e.dataTransfer.effectAllowed = 'move'; } });
  el.addEventListener('dragover', e => { const r = e.target.closest('.qi'); if (r && dragFrom >= 0) { e.preventDefault(); e.stopPropagation(); document.querySelectorAll('.qi.drag-over').forEach(x => x.classList.remove('drag-over')); r.classList.add('drag-over'); } });
  el.addEventListener('drop', e => { const r = e.target.closest('.qi'); if (r && dragFrom >= 0) { e.preventDefault(); e.stopPropagation(); moveItem(dragFrom, +r.dataset.i); } dragFrom = -1; });
  el.addEventListener('dragend', () => { dragFrom = -1; document.querySelectorAll('.qi.drag-over').forEach(x => x.classList.remove('drag-over')); });
}

async function onQueueClick(e) {
  const q = e.target.closest('[data-q]');
  if (q) {
    const a = q.dataset.q;
    if (a === 'clear') clearQueue();
    else if (a === 'save') {
      const inp = e.target.closest('.qhost') && e.target.closest('.qhost').querySelector('.qname-in');
      const name = ((inp && inp.value) || '').trim() || 'Playlist';
      const r = await api().save_playlist(name, P.items.map(({ missing, ...x }) => x));
      if (r.ok) { P.name = r.name; toast(`Saved “${r.name}”`, `${P.items.length} tracks`, 'pink'); refreshSaved(); }
    } else if (a === 'export') {
      const r = await api().export_m3u(P.name || 'Playlist', P.items);
      if (r.ok) toast('Exported', r.path);
    } else if (a === 'import') {
      const r = await api().import_m3u();
      if (r.ok) { setQueue(r.items, r.name); toast(`Loaded “${r.name}”`, `${r.items.length} tracks`); }
      else if (r.error) toast('Could not import', r.error, 'err');
    }
    return;
  }
  const sp = e.target.closest('[data-sp]');
  if (sp) {
    const name = sp.dataset.name, a = sp.dataset.sp;
    if (a === 'delete') {
      if (!confirm(`Delete the saved playlist “${name}”? The music files are not touched.`)) return;
      await api().delete_playlist(name); refreshSaved(); return;
    }
    const r = await api().load_playlist(name);
    if (!r.ok) { toast('Could not load', r.error, 'err'); return; }
    if (a === 'append') {
      const have = new Set(P.items.map(x => x.path));
      r.items.filter(x => !have.has(x.path)).forEach(x => P.items.push({ ...x, missing: x.exists === false }));
      if (P.index < 0 && P.items.length) P.index = 0;
      queueChanged();
    } else setQueue(r.items, r.name);
    const miss = r.items.filter(x => x.exists === false).length;
    toast(`${a === 'append' ? 'Appended' : 'Loaded'} “${r.name}”`, `${r.items.length} tracks${miss ? ` · ${miss} files not found` : ''}`);
    return;
  }
  const qi = e.target.closest('[data-qi]');
  const row = e.target.closest('.qi');
  if (!row) return;
  const i = +row.dataset.i;
  if (qi) {
    if (qi.dataset.qi === 'rm') removeAt(i);
    else moveItem(i, i + (qi.dataset.qi === 'up' ? -1 : 1));
    return;
  }
  if (P.items[i].missing) { toast('File not found', P.items[i].path, 'err'); return; }
  i === P.index ? togglePlay() : playIndex(i);
}

function wirePlayer() {
  const a = audio();
  a.volume = store.get('volume', 0.8);
  $('#plVol').value = Math.round(a.volume * 100);
  $('#plVol').style.setProperty('--p', $('#plVol').value + '%');
  P.shuffle = store.get('shuffle', false);
  P.repeat = store.get('repeat', 'off');
  const paintModes = () => {
    $('#plShuffle').classList.toggle('on', P.shuffle);
    $('#plRepeat').classList.toggle('on', P.repeat !== 'off');
    $('#plRepeat').innerHTML = icon(P.repeat === 'one' ? 'repeat1' : 'repeat', 16);
    $('#plRepeat').title = `Repeat: ${P.repeat}`;
  };
  paintModes();
  $('#plPlay').onclick = togglePlay;
  $('#plPrev').onclick = () => step(-1);
  $('#plNext').onclick = () => step(1);
  $('#plShuffle').onclick = () => { P.shuffle = !P.shuffle; store.set('shuffle', P.shuffle); paintModes(); };
  $('#plRepeat').onclick = () => { P.repeat = { off: 'all', all: 'one', one: 'off' }[P.repeat]; store.set('repeat', P.repeat); paintModes(); };
  $('#plQueue').onclick = onQueueButton;
  $('#plMute').onclick = () => { a.muted = !a.muted; $('#plMute').innerHTML = icon(a.muted ? 'volumeX' : 'volume', 16); };
  $('#plVol').addEventListener('input', e => { a.volume = e.target.value / 100; a.muted = false; e.target.style.setProperty('--p', e.target.value + '%'); store.set('volume', a.volume); $('#plMute').innerHTML = icon('volume', 16); });
  const seek = $('#plSeek');
  seek.addEventListener('input', () => { P.seeking = true; seek.style.setProperty('--p', seek.value / 10 + '%'); $('#plCur').textContent = fmtLen((a.duration || 0) * seek.value / 1000); });
  seek.addEventListener('change', () => { if (a.duration) a.currentTime = a.duration * seek.value / 1000; P.seeking = false; });
  a.addEventListener('timeupdate', () => {
    if (P.seeking || !a.duration) return;
    const v = Math.round(a.currentTime / a.duration * 1000);
    seek.value = v; seek.style.setProperty('--p', v / 10 + '%');
    $('#plCur').textContent = fmtLen(a.currentTime);
    const now = Date.now();
    if (now - MINI.lastTick > 900) { MINI.lastTick = now; pushMini(); }
  });
  a.addEventListener('loadedmetadata', () => { $('#plDur').textContent = fmtLen(a.duration); P.errors = 0; pushMini(); });
  $('#plMini').onclick = openMini;
  const paintPlay = () => {
    $('#plPlay').innerHTML = icon(a.paused ? 'play' : 'pause', 16);
    refreshPlCells([curPath()]);
    renderQueues();
    if ('mediaSession' in navigator) navigator.mediaSession.playbackState = a.paused ? 'paused' : 'playing';
    pushMini();
  };
  a.addEventListener('play', paintPlay);
  a.addEventListener('pause', paintPlay);
  a.addEventListener('ended', () => step(1, true));
  a.addEventListener('error', () => {
    if (!a.getAttribute('src')) return;
    const it = P.items[P.index];
    toast('Could not play', it ? it.path.split(/[\\/]/).pop() : '', 'err');
    if (++P.errors < 3 && P.items.length > 1) setTimeout(() => step(1, false), 800);
  });
  if ('mediaSession' in navigator) {
    navigator.mediaSession.setActionHandler('play', togglePlay);
    navigator.mediaSession.setActionHandler('pause', togglePlay);
    navigator.mediaSession.setActionHandler('previoustrack', () => step(-1));
    navigator.mediaSession.setActionHandler('nexttrack', () => step(1));
  }
  [$('#sideBody'), $('#homeQBody'), $('#qFloatBody')].forEach(wireQueueHost);
  $('#qFloatClose').onclick = () => setQFloat(false);
  addEventListener('resize', () => QF.open && placeQFloat());
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && QF.open && !document.querySelector('.modal:not([hidden])')) setQFloat(false); });
}

// ---------------------------------------------------------------- Spotify / Apple Music compare
async function runService(service) {
  if (!S.album || S.hunting) return;
  S.hunting = true;
  const btn = service === 'apple' ? $('#btnApple') : $('#btnSpotify');
  btn.disabled = true;
  const r = await api().hunt_service(service, { album: $('#qAlbum').value.trim(), artist: $('#qArtist').value.trim() });
  S.hunting = false;
  btn.disabled = false;
  if (!r.ok) {
    if (r.needs_setup) { S.spotifySearchUrl = r.search_url; $('#spotifyPop').classList.add('on'); if (r.error) toast('Spotify', r.error, 'err'); }
    else toast(`${service === 'apple' ? 'Apple Music' : 'Spotify'} failed`, r.error, 'err');
    renderSources();
    return;
  }
  S.hunt = r;
  setSide('match');
  if (r.best_id) {
    await selectCandidate(r.best_id);
    const c = r.candidates.find(x => x.id === r.best_id);
    toast(`Compared with ${c.source}`, `${c.title} · ${Math.round(c.score * 100)}% match · differences are pink`, 'pink');
  } else {
    renderSide();
    toast(`Not found on ${service === 'apple' ? 'Apple Music' : 'Spotify'}`, 'Try different Album / Artist words', 'err');
  }
}

// ---------------------------------------------------------------- side tabs
function setSide(v) {
  S.side = v;
  $('#sideSeg').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === v));
  $('#sideSeg')._place && $('#sideSeg')._place();
  renderSide();
}

// ---------------------------------------------------------------- wiring
function wire() {
  hydrateIcons();
  $('#btnOpen').onclick = $('#btnOpenBig').onclick = async () => {
    const r = await api().pick_folder();
    if (r.ok) loadFolder(r.path);
  };
  $('#btnReload').onclick = () => S.album && loadFolder(S.album.folder);
  $('#pathInput').addEventListener('keydown', e => { if (e.key === 'Enter') loadFolder(e.target.value); });
  $('#recent').addEventListener('click', e => { const b = e.target.closest('button[data-path]'); if (b) loadFolder(b.dataset.path); });
  $('#btnReveal').onclick = () => S.album && api().reveal(S.album.folder);
  $('#btnHunt').onclick = () => runHunt(false);
  $('#btnDeep').onclick = () => runHunt(true);
  ['#qAlbum', '#qArtist'].forEach(s => $(s).addEventListener('keydown', e => { if (e.key === 'Enter') runHunt(false); }));
  $('#btnGoogle').onclick = () => api().open_url('https://www.google.com/search?q=' + encodeURIComponent(`${$('#qArtist').value} ${$('#qAlbum').value} CD`.trim()));
  $('#btnToken').onclick = () => $('#tokenPop').classList.toggle('on');
  $('#tokenCancel').onclick = () => $('#tokenPop').classList.remove('on');
  $('#tokenSave').onclick = async () => { await api().set_discogs_token($('#tokenInput').value); $('#tokenPop').classList.remove('on'); $('#tokenInput').value = ''; toast('Discogs token saved'); };
  $('#btnSave').onclick = onSave;
  $('#btnDiscard').onclick = discard;
  $('#optEdit').checked = S.editMode;
  $('#optEdit').addEventListener('change', e => setEditMode(e.target.checked));
  seg($('#sideSeg'), setSide);
  seg($('#coverSeg'), v => { S.coverView = v; renderCover(); });
  ['#optEmbed', '#optCoverFile'].forEach(s => $(s).addEventListener('change', updateSave));

  // batch bar
  $('#bSet').onclick = batchSet;
  $('#bValue').addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter') batchSet(); });
  $('#bReplace').onclick = batchReplace;
  ['#bFind', '#bRepl'].forEach(s => $(s).addEventListener('keydown', e => { e.stopPropagation(); if (e.key === 'Enter') batchReplace(); }));
  $('#bTitle').onclick = batchTitleFromFile;
  $('#bNumber').onclick = batchNumber;
  $('#bClear').onclick = batchClear;
  $('#bUndo').onclick = undo;
  $('#bQueue').onclick = () => addToQueue(selGrid().rows.map(trackBy).filter(Boolean));

  // Spotify / Apple Music
  $('#btnApple').onclick = () => runService('apple');
  $('#btnSpotify').onclick = () => S.hasSpotify ? runService('spotify') : $('#spotifyPop').classList.add('on');
  $('#btnSpotifyKeys').onclick = () => $('#spotifyPop').classList.toggle('on');
  $('#spotifyCancel').onclick = () => $('#spotifyPop').classList.remove('on');
  $('#spotifyDash').onclick = () => api().open_url('https://developer.spotify.com/dashboard');
  $('#spotifyWeb').onclick = () => api().open_url('https://open.spotify.com/search/' + encodeURIComponent(`${$('#qAlbum').value} ${$('#qArtist').value}`.trim()));
  $('#spotifySave').onclick = async () => {
    const r = await api().set_spotify($('#spotifyId').value, $('#spotifySecret').value);
    if (!r.ok) { toast('Spotify keys not accepted', r.error, 'err'); return; }
    S.hasSpotify = r.configured;
    $('#btnSpotify').classList.toggle('needs-setup', !S.hasSpotify);
    $('#spotifyPop').classList.remove('on');
    $('#spotifySecret').value = '';
    toast(S.hasSpotify ? 'Spotify connected' : 'Spotify keys removed', S.hasSpotify ? 'Press Spotify to compare this album' : '', 'pink');
  };

  $('#sideBody').addEventListener('click', e => {
    const c = e.target.closest('.cand'); if (c) { selectCandidate(c.dataset.id); return; }
    const l = e.target.closest('.link'); if (l) api().open_url(l.dataset.url);
  });
  $('#fieldChips').addEventListener('click', e => {
    const c = e.target.closest('.chip'); if (!c) return;
    const f = c.dataset.f;
    S.fieldOn.has(f) ? S.fieldOn.delete(f) : S.fieldOn.add(f);
    clearCellOverrides({ field: f });
    renderChips(); renderTable(); updateSave();
  });
  const wrap = $('#tableWrap');
  wrap.addEventListener('change', e => {
    if (e.target.id === 'cbAll') {
      const v = e.target.checked;
      for (const row of S.proposal.rows) if (Object.keys(row.changes).length) S.rowOn.set(row.path, v);
      clearCellOverrides();
    } else if (e.target.classList.contains('rowcb')) {
      const p = e.target.closest('tr').dataset.path;
      S.rowOn.set(p, e.target.checked);
      clearCellOverrides({ path: p });
    } else return;
    renderTable(); updateSave();
  });

  // --- Manual Update mode: mouse selection (click, drag, Shift, Ctrl)
  let dragging = false;
  wrap.addEventListener('mousedown', e => {
    if (!S.editMode || e.button !== 0) return;
    const th = e.target.closest('th[data-f]');
    if (th) {                                           // header click: whole column
      e.preventDefault();
      const f = th.dataset.f;
      if (!e.ctrlKey) S.sel = new Set();
      S.vis.forEach(p => S.sel.add(key(p, f)));
      S.anchor = { path: S.vis[0], f };
      paintSel(); focusTable();
      return;
    }
    const td = e.target.closest('td.cell');
    if (!td || td.querySelector('input')) return;
    e.preventDefault();
    focusTable();
    const at = { path: td.closest('tr').dataset.path, f: td.dataset.f };
    S._ext = null;
    if (e.shiftKey && S.anchor) { selectRect(S.anchor, at, e.ctrlKey); return; }
    if (e.ctrlKey || e.metaKey) {
      const k = key(at.path, at.f);
      S.sel.has(k) ? S.sel.delete(k) : S.sel.add(k);
      S.anchor = at; paintSel(); return;
    }
    selectOnly(at.path, at.f);
    dragging = true;
  });
  wrap.addEventListener('mouseover', e => {
    if (!dragging || !S.editMode) return;
    const td = e.target.closest('td.cell');
    if (td) selectRect(S.anchor, { path: td.closest('tr').dataset.path, f: td.dataset.f });
  });
  document.addEventListener('mouseup', () => { dragging = false; });

  // --- Review mode: single click toggles a suggestion; Shift-click applies down the column
  wrap.addEventListener('click', e => {
    if (S.editMode) return;
    const td = e.target.closest('td.cell');
    if (!td || td.querySelector('input') || e.detail > 1) return;
    const tr = td.closest('tr'), path = tr.dataset.path, f = td.dataset.f;
    const row = S.rowsByPath.get(path);
    if (!row || !row.changes[f]) return;
    if ((S.manual.get(path) || {})[f] !== undefined) return;
    if (e.shiftKey && S.lastCell && S.lastCell.f === f) {
      const a = S.vis.indexOf(S.lastCell.path), b = S.vis.indexOf(path);
      if (a >= 0 && b >= 0) {
        const [lo, hi] = a < b ? [a, b] : [b, a];
        for (const p of S.vis.slice(lo, hi + 1)) {
          const r = S.rowsByPath.get(p);
          if (r && r.changes[f]) setCell(p, f, S.lastCell.on);
        }
      }
      getSelection().removeAllRanges();
    } else {
      const on = !isOn(path, f);
      setCell(path, f, on);
      S.lastCell = { path, f, on };
    }
    renderTable(); updateSave();
  });
  wrap.addEventListener('dblclick', e => { const td = e.target.closest('td.cell'); if (td) beginEdit(td); });
  wrap.addEventListener('click', e => {
    const b = e.target.closest('[data-act]');
    if (!b) return;
    e.stopPropagation();
    if (b.dataset.act === 'addall') { addToQueue(S.vis.map(trackBy).filter(Boolean)); return; }
    const t = trackBy(b.closest('tr').dataset.path);
    if (!t) return;
    if (b.dataset.act === 'play') playNow(t);
    else if (b.dataset.act === 'add') addToQueue([t]);
  });
  wrap.addEventListener('click', e => { const td = e.target.closest('td.file'); if (td) api().reveal(td.closest('tr').dataset.path); });

  // --- Manual Update mode: keyboard + clipboard on the table
  wrap.addEventListener('keydown', e => {
    if (!S.editMode || e.target.tagName === 'INPUT') return;
    const ctrl = e.ctrlKey || e.metaKey;
    const k = e.key;
    if (ctrl && k.toLowerCase() === 'a') {
      e.preventDefault();
      const cols = selGrid().cols;
      const colFull = cols.length === 1 && S.vis.every(p => S.sel.has(key(p, cols[0])));
      S.sel = new Set();
      if (cols.length === 1 && !colFull) S.vis.forEach(p => S.sel.add(key(p, cols[0])));
      else S.vis.forEach(p => TABLE_FIELDS.forEach(f => S.sel.add(key(p, f))));
      if (!S.anchor) S.anchor = { path: S.vis[0], f: cols[0] || 'title' };
      paintSel();
      return;
    }
    if (ctrl && k.toLowerCase() === 'z') { e.preventDefault(); undo(); return; }
    if (!S.anchor) return;
    if (k === 'ArrowDown') { e.preventDefault(); moveAnchor(1, 0, e.shiftKey); }
    else if (k === 'ArrowUp') { e.preventDefault(); moveAnchor(-1, 0, e.shiftKey); }
    else if (k === 'ArrowRight') { e.preventDefault(); moveAnchor(0, 1, e.shiftKey); }
    else if (k === 'ArrowLeft') { e.preventDefault(); moveAnchor(0, -1, e.shiftKey); }
    else if (k === 'Enter' || k === 'F2') { e.preventDefault(); beginEdit(cellEl(S.anchor.path, S.anchor.f)); }
    else if (k === 'Delete' || k === 'Backspace') { e.preventDefault(); batchClear(); }
    else if (k === 'Escape') { S.sel.clear(); S.anchor = null; paintSel(); }
    else if (k.length === 1 && !ctrl && !e.altKey) { e.preventDefault(); beginEdit(cellEl(S.anchor.path, S.anchor.f), k); }
  });
  document.addEventListener('copy', e => {
    if (S.editMode && S.sel.size && document.activeElement === wrap) copySel(e);
  });
  document.addEventListener('paste', e => {
    if (!S.editMode || !S.sel.size || document.activeElement !== wrap) return;
    e.preventDefault();
    pasteSel(e.clipboardData.getData('text/plain'));
  });

  document.addEventListener('keydown', e => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 's') { e.preventDefault(); onSave(); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'o') { e.preventDefault(); $('#btnOpen').click(); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'e') { e.preventDefault(); S.album && setEditMode(!S.editMode); }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'm') { e.preventDefault(); openMini(); }
    if (e.key === 'F5') { e.preventDefault(); $('#btnReload').click(); }
    const typing = ['INPUT', 'TEXTAREA', 'SELECT'].includes(e.target.tagName) || (S.editMode && e.target === $('#tableWrap'));
    if (!typing && P.items.length) {
      if (e.key === ' ') { e.preventDefault(); togglePlay(); }
      else if (e.ctrlKey && e.key === 'ArrowRight') { e.preventDefault(); step(1); }
      else if (e.ctrlKey && e.key === 'ArrowLeft') { e.preventDefault(); step(-1); }
    }
  });
  let dragDepth = 0;
  document.addEventListener('dragenter', e => { e.preventDefault(); dragDepth++; document.body.classList.add('dragging'); });
  document.addEventListener('dragleave', () => { if (--dragDepth <= 0) { dragDepth = 0; document.body.classList.remove('dragging'); } });
  document.addEventListener('dragover', e => e.preventDefault());
  document.addEventListener('drop', e => { e.preventDefault(); dragDepth = 0; document.body.classList.remove('dragging'); });
  window.addEventListener('resize', () => document.querySelectorAll('.seg').forEach(s => s._place && s._place()));
}

window.__hunterDrop = path => loadFolder(path);

function boot() {
  wire();
  wirePlayer();
  setEditMode(S.editMode);
  api().get_state().then(st => {
    $('#eyebrow').textContent = `Music Hunter · v${st.version}`;
    P.base = st.audio_base; P.token = st.audio_token;
    P.playable = new Set(st.playable || []);
    S.hasSpotify = !!st.has_spotify;
    $('#btnSpotify').classList.toggle('needs-setup', !S.hasSpotify);
    const q = st.queue || {};
    if (q.items && q.items.length) {
      P.items = q.items; P.index = Math.min(Math.max(q.index ?? 0, 0), q.items.length - 1);
      queueChanged(); showNowPlaying();
    }
    refreshSaved();
  });
  showEmpty();
}
if (window.pywebview && window.pywebview.api) boot();
else window.addEventListener('pywebviewready', boot);
