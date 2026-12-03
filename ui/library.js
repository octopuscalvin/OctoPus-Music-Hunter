/* OctoPus Music Hunter — Library mode: whole-collection search by composer (every alias),
   boss songs of every BEMANI series, or song series; deep check; export / copy.
   Shares helpers from app.js ($, esc, icon, api, toast, loader, player). */
'use strict';

const L = {
  mode: 'composer',     // composer | boss | series
  rows: [],             // results from Python (deep-check info is merged in)
  sel: new Set(),       // selected paths
  conf: new Set(['sure', 'arrangement', 'likely', 'check']),
  name: '',
  groupKey: '',
  bossItems: [],
  seriesNames: {},
  missing: [],
  roles: new Set(),
  seriesCatalog: [],
  seriesFilter: '',     // '' all · '__none' no series · or a series name (after Deep check)
  deep: false,
  copyDest: '',
  copyLayout: 'keep',
};
const ROLE_ORDER = ['EXTRA STAGE', 'ONE MORE EXTRA STAGE', 'EXTRA CHALLENGE', 'ENCORE STAGE', 'PREMIUM ENCORE STAGE',
  'ENCORE EXTRA STAGE', 'EXTRA EXCLUSIVE', 'EXTRA ROUND', 'FINAL ROUND', 'EXTRA RUSH', 'LAST MUSIC', 'LAST STAGE',
  'FINAL STAGE', 'HIDDEN FINAL STAGE', 'EVENT FINAL UNLOCK', 'FINAL BOSS', 'BOSS'];
const SERIES_ORDER = ['IIDX', 'DDR', 'popn', 'SDVX', 'GITADORA', 'jubeat', 'REFLEC', 'DANCERUSH', 'NOSTALGIA', 'DANCEAROUND', 'POLARIS', 'bm', 'other'];
const SERIES_LABEL = { IIDX: 'beatmania IIDX', DDR: 'DanceDanceRevolution', popn: "pop'n music", SDVX: 'SOUND VOLTEX',
  GITADORA: 'GITADORA / GF & DM', jubeat: 'jubeat', REFLEC: 'REFLEC BEAT', DANCERUSH: 'DANCERUSH STARDOM', NOSTALGIA: 'NOSTALGIA',
  DANCEAROUND: 'DANCE aROUND', POLARIS: 'Polaris Chord', bm: 'beatmania (5-key)', other: 'Other BEMANI' };
const CONF_LABEL = { sure: 'Sure', arrangement: 'Arrangement', likely: 'Likely', check: 'Check' };
const CONF_HINT = { sure: 'Composed it (song list) · exact title', arrangement: 'Arranged it, did not compose',
  likely: 'Alias in the credit, or a remix / variant of a song they composed', check: 'Weak matches: worth a look before you use them' };

// same idea as hunter/textutil.norm
const jnorm = s => String(s || '').normalize('NFKC').toLowerCase()
  .normalize('NFD').replace(/[̀-ͯ]/g, '')
  .replace(/[☆★♪♥]/g, ' ')
  .replace(/[\s\-‐‑‒–—―~〜～_.,:;!?¡¿'"`´‘’“”«»()[\]{}<>（）［］【】「」『』・･/\\|*+&＆#＃@$%^=]+/g, ' ').trim();

// ---------------------------------------------------------------- mode switch
function setMode(m) {
  store.set('mode', m);
  $('#modeSeg').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === m));
  $('#modeSeg')._place && $('#modeSeg')._place();
  $('#bento').hidden = m !== 'album';
  $('#lib').hidden = m !== 'library';
  $('#pathbar').style.visibility = m === 'album' ? '' : 'hidden';
  if (m === 'album') { setQFloat(false); renderQueues(); }
  if (m === 'library') { refreshLib(); requestAnimationFrame(() => document.querySelectorAll('#lib .seg').forEach(s => s._place && s._place())); }
}

async function refreshLib() {
  const st = await api().lib_state();
  $('#libCount').textContent = st.tracks ? `${st.tracks.toLocaleString()} songs · ${fmtBytes(st.bytes)}` : 'Not indexed yet';
  $('#libScanned').textContent = st.last_scan ? `Scanned ${st.last_scan}` : '';
  $('#libRoots').innerHTML = (st.configured_roots || []).map(p => `<div class="lib-root" title="${esc(p)}"><span>${esc(p)}</span><button class="ibtn" data-rmroot="${esc(p)}" title="Stop indexing this folder">${icon('x', 12)}</button></div>`).join('')
    || '<p class="muted small">No music folder yet. Add one, then Rescan.</p>';
  $('#bInfo').textContent = st.boss_count ? `${st.boss_count.toLocaleString()} boss entries · list built ${st.boss_built}` : 'The boss list is built from RemyWiki the first time you use it (about a minute).';
  L.indexed = st.tracks;
}

async function scanLib() {
  showLoader('Indexing your library', 'Listing files…');
  const r = await api().lib_scan();
  hideLoader();
  if (!r.ok) { toast('Indexing failed', r.error || '', 'err'); return; }
  toast('Library indexed', `${r.indexed.toLocaleString()} songs · ${r.read.toLocaleString()} read, ${r.removed} removed · ${r.seconds}s`, 'pink');
  refreshLib();
}

// ---------------------------------------------------------------- composer
async function findComposer() {
  const q = $('#cQuery').value.trim();
  if (!q) return;
  if (!L.indexed) { toast('Index your library first', 'Press Rescan', 'err'); return; }
  $('#cGo').disabled = true;
  $('#cProfiles').innerHTML = '<div class="skel"></div><div class="skel" style="width:70%"></div>';
  const r = await api().composer_find(q);
  $('#cGo').disabled = false;
  if (!r.ok) { $('#cProfiles').innerHTML = ''; toast('RemyWiki search failed', r.error, 'err'); return; }
  if (!r.profiles.length) { $('#cProfiles').innerHTML = `<p class="muted small">No RemyWiki artist page found for “${esc(q)}”.</p>`; return; }
  $('#cProfiles').innerHTML = r.profiles.slice(0, 4).map((p, i) => `<button class="profile ${i === 0 ? 'on' : ''}" data-page="${esc(p.page)}" title="${esc(p.aliases.join(' · '))}">
    <b>${esc(p.page)}</b><span>${p.aliases.length} names · ${p.songs} BEMANI songs · ${esc(p.aliases.slice(1, 6).join(', '))}</span></button>`).join('');
  matchComposer(r.profiles[0].page);
}

async function matchComposer(page) {
  document.querySelectorAll('.profile').forEach(b => b.classList.toggle('on', b.dataset.page === page));
  showLoader('Matching your library', page);
  const r = await api().composer_match(page);
  hideLoader();
  if (!r.ok) { toast('Could not match', r.error, 'err'); return; }
  $('#cAliases').innerHTML = r.aliases.map(a => {
    const amb = /^[A-Za-z]{1,4}$/.test(a.name.trim());
    return `<span class="alias ${amb ? 'amb' : ''} ${a.group ? 'grp' : ''}" title="${amb ? 'Short name: only counted as a whole credit, or with a known song title' : ''}${a.group ? ' Group / collaboration' : ''}${a.note ? '\n' + esc(a.note) : ''}">${esc(a.name)}</span>`;
  }).join('');
  setResults('composer', r.rows, r.page, 'alias');
}

// ---------------------------------------------------------------- boss songs (every series)
function versionKey(i) { return (i.date || '9999') + ' ' + i.version; }
async function loadBossItems() {
  const r = await api().boss_items();
  L.bossItems = r.items || [];
  const ser = SERIES_ORDER.filter(k => L.bossItems.some(i => i.series === k));
  const cur = $('#bSeries').value;
  $('#bSeries').innerHTML = '<option value="">All series</option>' + ser.map(k =>
    `<option value="${k}" ${k === cur ? 'selected' : ''}>${esc(SERIES_LABEL[k])} · ${L.bossItems.filter(i => i.series === k).length}</option>`).join('');
  $('#baSeries').innerHTML = SERIES_ORDER.map(k => `<option value="${k}">${esc(SERIES_LABEL[k])}</option>`).join('');
  fillVersions();
}
function fillVersions() {
  const s = $('#bSeries').value;
  const items = L.bossItems.filter(i => !s || i.series === s);
  const vers = [...new Map(items.map(i => [i.version, i])).values()].sort((a, b) => versionKey(a).localeCompare(versionKey(b)));
  const cur = $('#bVersion').value;
  $('#bVersion').innerHTML = '<option value="">All versions</option>' + vers.map(i =>
    `<option ${i.version === cur ? 'selected' : ''}>${esc(i.version)}</option>`).join('');
  $('#versionList').innerHTML = vers.map(i => `<option value="${esc(i.version)}">`).join('');
  const roles = ROLE_ORDER.filter(r => items.some(i => i.role === r));
  if (!L.rolesTouched) { L.roles = new Set(roles); }
  $('#bRoles').innerHTML = roles.map(r => `<button class="chip ${L.roles.has(r) ? 'on' : ''}" data-role="${esc(r)}">${esc(r)}<span class="n">${items.filter(i => i.role === r).length}</span></button>`).join('');
}
async function buildBoss() {
  showLoader('Building the boss list', 'Reading RemyWiki version pages…');
  const r = await api().boss_build();
  hideLoader();
  if (!r.ok) { toast('Could not build the list', r.error, 'err'); return false; }
  toast('Boss list updated', `${r.count.toLocaleString()} entries from RemyWiki`, 'pink');
  await loadBossItems(); refreshLib();
  return true;
}
async function showBoss() {
  if (!L.indexed) { toast('Index your library first', 'Press Rescan', 'err'); return; }
  if (!L.bossItems.length && !(await buildBoss())) return;
  showLoader('Finding boss songs in your library', '');
  const r = await api().boss_match();
  hideLoader();
  if (!r.ok) { toast('Could not match', r.error, 'err'); return; }
  const s = $('#bSeries').value, v = $('#bVersion').value;
  const keep = x => (!s || x.boss_series === s) && (!v || x.boss_version === v) && L.roles.has(x.boss_role);
  const rows = r.rows.filter(keep);
  L.missing = r.missing.filter(x => (!s || x.series === s) && (!v || x.version === v) && L.roles.has(x.role)).map(x => x.title);
  const label = v ? v : s ? SERIES_LABEL[s] : 'All BEMANI';
  setResults('boss', rows, `Boss songs – ${label}`, 'boss_version');
}

// ---------------------------------------------------------------- song series
async function loadSeries() {
  const r = await api().series_list();
  L.seriesCatalog = r.series || [];
  $('#sInfo').textContent = L.seriesCatalog.length ? `${L.seriesCatalog.length} series · built ${r.built}` : '';
  renderSeriesList();
}
// matches the series name or any member song ("day dream" finds Mutsuhiko Izumi's MODEL DD via DAY DREAM)
function renderSeriesList() {
  const q = jnorm($('#sQuery').value);
  const qc = q.replace(/\s/g, '');
  const hits = [];
  for (const s of L.seriesCatalog) {
    if (!q || jnorm(s.name).includes(q)) { hits.push({ s, via: '' }); continue; }
    const m = (s.members || []).find(t => jnorm(t).replace(/\s/g, '').includes(qc));
    if (m) hits.push({ s, via: m });
  }
  $('#sList').innerHTML = hits.slice(0, 200).map(({ s, via }) => `<button class="profile" data-series="${esc(s.name)}" title="${esc((s.members || []).join(' · '))}">
    <b>${esc(s.name)}</b><span>${s.count} songs · ${s.source === 'navbox' ? 'series box' : 'song pages'}${via ? ` · has “${esc(via)}”` : ''}</span></button>`).join('')
    || (L.seriesCatalog.length ? '<p class="muted small">No series matches that filter.</p>' : '<p class="muted small">Press Update series list to load it from RemyWiki (about a minute).</p>');
}
async function buildSeries() {
  showLoader('Building the series list', 'Reading RemyWiki…');
  const r = await api().series_build();
  hideLoader();
  if (!r.ok) { toast('Could not build the series list', r.error, 'err'); return; }
  toast('Series list updated', `${r.count} series`, 'pink');
  loadSeries();
}
async function showSeries(name) {
  if (!L.indexed) { toast('Index your library first', 'Press Rescan', 'err'); return; }
  document.querySelectorAll('#sList .profile').forEach(b => b.classList.toggle('on', b.dataset.series === name));
  const r = await api().series_match(name);
  if (!r.ok) { toast('Could not match', r.error, 'err'); return; }
  L.missing = r.missing;
  setResults('series', r.rows, name, 'series_group');
}

// ---------------------------------------------------------------- results sheet
function setResults(mode, rows, name, groupKey) {
  L.mode = mode; L.rows = rows; L.name = name; L.groupKey = groupKey;
  L.sel = new Set(rows.filter(r => r.confidence !== 'check').map(r => r.path));
  L.deep = false; L.seriesFilter = '';
  $('#libSeriesFilter').hidden = true;
  if (mode === 'composer') L.missing = [];
  renderResults();
}

// one file per song: same title, length within 2 s; lossless first, then bitrate
function dupeSet(rows) {
  const groups = new Map();
  for (const r of rows) {
    const k = jnorm(r.title);
    const list = groups.get(k) || [];
    let cl = list.find(c => Math.abs((c[0].length || 0) - (r.length || 0)) <= 2);
    if (!cl) { cl = []; list.push(cl); groups.set(k, list); }
    cl.push(r);
  }
  const dupes = new Set();
  for (const list of groups.values()) for (const cl of list) {
    const uniq = [...new Map(cl.map(r => [r.path, r])).values()];
    uniq.sort((a, b) => (b.lossless - a.lossless) || ((b.bitrate || 0) - (a.bitrate || 0)) || ((b.size || 0) - (a.size || 0)));
    uniq.slice(1).forEach(r => dupes.add(r.path));
  }
  return dupes;
}

function passesSeries(r) {
  if (!L.deep || !L.seriesFilter) return true;
  const s = r.series || [];
  return L.seriesFilter === '__none' ? !s.length : s.includes(L.seriesFilter);
}
function visibleRows() { return L.rows.filter(r => L.conf.has(r.confidence) && passesSeries(r)); }
function chosenRows() {
  const vis = visibleRows();
  const dupes = $('#libDedupe').checked ? dupeSet(vis.filter(r => L.sel.has(r.path))) : new Set();
  const seen = new Set();
  return vis.filter(r => L.sel.has(r.path) && !dupes.has(r.path) && !seen.has(r.path) && seen.add(r.path));
}

function groupOf(r) {
  if (L.mode === 'boss') return `${SERIES_LABEL[r.boss_series] || ''} · ${r.boss_version}`;
  if (L.mode === 'series') return r.series_group || CONF_LABEL[r.confidence];
  return CONF_LABEL[r.confidence];
}

function renderResults() {
  const rows = visibleRows();
  const counts = { sure: 0, arrangement: 0, likely: 0, check: 0 };
  L.rows.forEach(r => counts[r.confidence]++);
  $('#libTitle').textContent = L.name || 'Results';
  $('#libConf').innerHTML = Object.keys(counts).filter(k => counts[k]).map(k =>
    `<button class="chip ${L.conf.has(k) ? 'on' : ''}" data-conf="${k}" title="${CONF_HINT[k]}">${CONF_LABEL[k]}<span class="n">${counts[k]}</span></button>`).join('');
  const dupes = $('#libDedupe').checked ? dupeSet(rows.filter(r => L.sel.has(r.path))) : new Set();
  const chosen = chosenRows();
  const bytes = chosen.reduce((a, r) => a + (r.size || 0), 0);
  $('#libResCount').textContent = `${chosen.length.toLocaleString()} chosen · ${fmtBytes(bytes)}${dupes.size ? ` · ${dupes.size} duplicates skipped` : ''}`;
  ['#libQueue', '#libCopy', '#libExport'].forEach(s => $(s).disabled = !chosen.length);
  $('#libDeep').disabled = !L.rows.length;

  const deepCol = L.deep ? ['Series'] : [];
  const head = L.mode === 'boss' ? ['Title', 'Artist', 'Boss role', 'Match', ...deepCol, 'Album', 'Format', 'Length', 'Source']
    : L.mode === 'series' ? ['Title', 'Artist', 'Part', 'Match', ...deepCol, 'Album', 'Format', 'Length', 'Why']
    : ['Title', 'Artist', 'Matched alias', 'Role', 'Match', ...deepCol, 'Album', 'Format', 'Length', 'Why'];
  let html = `<table class="tracks lib-table"><thead><tr><th class="pl"></th><th class="chk"><input type="checkbox" class="cb" id="libAll" title="Select all shown"></th>${head.map(h => `<th>${h}</th>`).join('')}</tr></thead><tbody>`;
  let last = null;
  for (const r of rows) {
    const g = groupOf(r);
    if (g !== last) { last = g; html += `<tr class="grp-row"><td colspan="${head.length + 2}">${esc(g)}</td></tr>`; }
    const on = L.sel.has(r.path);
    const fmt = `${(r.ext || '').toUpperCase()}${r.lossless ? '' : r.bitrate ? ' ' + r.bitrate + 'k' : ''}`;
    const conf = `<span class="conf-tag ${r.confidence}">${CONF_LABEL[r.confidence]}</span>`;
    const play = canPlay(r.path) ? `<button class="ibtn play" data-lact="play" title="Play now">${icon('play', 13)}</button><button class="ibtn add" data-lact="add" title="Add to playlist">${icon('listPlus', 13)}</button>` : '';
    const deep = L.deep ? `<td class="why" title="${esc([(r.series || []).join('\n'), r.first_game && 'First game: ' + r.first_game, r.bpm && 'BPM ' + r.bpm].filter(Boolean).join('\n'))}">${esc((r.series || []).join(' · ') || (r.deep_found ? '—' : 'not on RemyWiki'))}</td>` : '';
    html += `<tr data-path="${esc(r.path)}" class="${on ? '' : 'unsel'} ${dupes.has(r.path) ? 'dupe' : ''}">
      <td class="pl">${play}</td><td class="chk"><input type="checkbox" class="cb lsel" ${on ? 'checked' : ''}></td>
      <td class="title" title="${esc(r.title)}">${esc(r.title)}</td><td title="${esc(r.artist)}">${esc(r.artist || '—')}</td>`;
    if (L.mode === 'boss') {
      html += `<td>${esc(r.boss_role)}${r.event ? ` <span class="muted">· ${esc(r.event)}</span>` : ''}</td><td>${conf}</td>${deep}<td title="${esc(r.album)}">${esc(r.album || '—')}</td>
        <td class="fmt">${esc(fmt)}</td><td class="fmt">${fmtLen(r.length)}</td><td class="why" title="${esc(r.sentence)}">${esc(r.sentence)}</td>`;
    } else if (L.mode === 'series') {
      html += `<td>${esc(r.series_group || '—')}</td><td>${conf}</td>${deep}<td title="${esc(r.album)}">${esc(r.album || '—')}</td>
        <td class="fmt">${esc(fmt)}</td><td class="fmt">${fmtLen(r.length)}</td><td class="why">${esc(r.reason)}</td>`;
    } else {
      html += `<td>${esc(r.alias || '—')}</td><td title="${esc(r.game)}">${esc(r.role || '—')}</td><td>${conf}</td>${deep}<td title="${esc(r.album)}">${esc(r.album || '—')}</td>
        <td class="fmt">${esc(fmt)}</td><td class="fmt">${fmtLen(r.length)}</td><td class="why" title="${esc(r.path)}">${esc(r.reason)}${r.game ? ' · ' + esc(r.game) : ''}</td>`;
    }
    html += '</tr>';
  }
  html += '</tbody></table>';
  if (!rows.length) html = `<div class="lib-empty muted">${L.rows.length ? 'Nothing at the chosen match levels / series.' : 'No songs found in your library.'}</div>`;
  if (L.mode !== 'composer' && L.missing.length) {
    html += `<div class="missing-box"><b>${L.missing.length} songs not found in your library:</b> ${L.missing.slice(0, 80).map(esc).join(' · ')}${L.missing.length > 80 ? ' …' : ''}</div>`;
  }
  const wrap = $('#libTable');
  const top = wrap.scrollTop;
  wrap.innerHTML = html;
  wrap.scrollTop = top;
  const all = $('#libAll');
  if (all) {
    const n = rows.filter(r => L.sel.has(r.path)).length;
    all.checked = n === rows.length && n > 0;
    all.indeterminate = n > 0 && n < rows.length;
  }
}

// ---------------------------------------------------------------- deep check
async function deepCheck() {
  const uniq = [...new Map(L.rows.map(r => [r.path, { path: r.path, title: r.title, page: r.page || '' }])).values()];
  showLoader('Deep check', `Reading ${uniq.length.toLocaleString()} songs' RemyWiki pages…`);
  const r = await api().deep_check(uniq);
  hideLoader();
  if (!r.ok) { toast('Deep check failed', r.error, 'err'); return; }
  const counts = {};
  let none = 0;
  for (const row of L.rows) {
    const i = r.info[row.path];
    if (!i) continue;
    row.series = i.series; row.series_list = i.series.join(' · ');
    row.first_game = i.first_game; row.bpm = i.bpm; row.deep_found = i.found;
  }
  for (const p of new Set(L.rows.map(x => x.path))) {
    const row = L.rows.find(x => x.path === p);
    if (row.series && row.series.length) row.series.forEach(s => counts[s] = (counts[s] || 0) + 1); else none++;
  }
  L.deep = true; L.seriesFilter = '';
  const names = Object.keys(counts).sort((a, b) => counts[b] - counts[a] || a.localeCompare(b));
  $('#libSeriesFilter').innerHTML = `<option value="">All series</option>` + names.map(n => `<option value="${esc(n)}">${esc(n)} · ${counts[n]}</option>`).join('')
    + `<option value="__none">No series · ${none}</option>`;
  $('#libSeriesFilter').hidden = false;
  renderResults();
  toast('Deep check done', `${names.length} series among ${uniq.length.toLocaleString()} files`, 'pink');
}

const libItem = r => ({ path: r.path, title: r.title, artist: r.artist, album: r.album, length: r.length || 0 });

async function exportLib() {
  const rows = chosenRows();
  const r = await api().lib_export(L.name || 'Songs', L.mode, rows);
  if (r.ok) toast('Excel saved', r.path, 'pink');
  else if (!r.cancelled) toast('Export failed', r.error, 'err');
}

// ---------------------------------------------------------------- copy to another drive
async function planCopy(reuseDest = false) {
  const rows = chosenRows();
  const r = await api().lib_copy_plan(rows, L.copyLayout, L.groupKey, $('#libDedupe').checked, reuseDest ? L.copyDest : '');
  if (!r.ok) { if (!r.cancelled) toast('Could not plan the copy', r.error, 'err'); return; }
  L.copyDest = r.dest;
  const free = r.free >= 0 ? fmtBytes(r.free) : 'unknown';
  $('#copySum').innerHTML = [
    ['Destination', esc(r.dest)], ['Songs', r.files.toLocaleString()],
    ['To copy', fmtBytes(r.bytes)], ['Free space', free],
    ['Already there', `${r.already_there} (skipped)`], ['Duplicates left out', r.skipped_dupes],
  ].map(([k, v]) => `<div><div class="k">${k}</div><div class="v ${k === 'Free space' && !r.fits ? 'bad' : ''}">${v}</div></div>`).join('');
  $('#copySample').textContent = r.sample.length ? `e.g. ${r.sample[0]}` : '';
  $('#copyGo').disabled = !r.fits || !r.files;
  $('#copyGo').textContent = r.fits ? `Copy ${r.files.toLocaleString()} songs` : 'Not enough free space';
  $('#copyModal').hidden = false;
  requestAnimationFrame(() => $('#copyLayout')._place && $('#copyLayout')._place());
}
async function runCopy() {
  $('#copyModal').hidden = true;
  showLoader('Copying songs', L.copyDest);
  $('#loaderCancel').hidden = false;
  const r = await api().lib_copy_run(L.name || 'Songs');
  $('#loaderCancel').hidden = true;
  hideLoader();
  if (!r.ok) { toast('Copy failed', r.error, 'err'); return; }
  const msg = `${r.copied} copied · ${r.skipped} already there${r.failed.length ? ` · ${r.failed.length} failed` : ''}`;
  toast(r.cancelled ? 'Copy cancelled' : 'Copy finished', msg + (r.playlist ? ` · playlist ${r.playlist.split(/[\\/]/).pop()}` : ''), r.failed.length ? 'err' : 'pink');
  if (r.playlist) api().reveal(r.playlist);
}

// ---------------------------------------------------------------- boss list editor
function renderBossList() {
  const s = $('#bSeries').value;
  const byV = {};
  for (const i of L.bossItems.filter(i => !s || i.series === s)) (byV[i.version] = byV[i.version] || { items: [], key: versionKey(i) }).items.push(i);
  $('#bossList').innerHTML = Object.entries(byV).sort((a, b) => a[1].key.localeCompare(b[1].key)).map(([v, g]) => `<div class="bl-ver">${esc(v)} · ${g.items.length}</div>` +
    g.items.map(i => `<div class="bl-item" title="${esc(i.sentence || '')}"><b>${esc(i.title)}${i.source === 'You' ? ' <span class="you">· added by you</span>' : ''}</b><span>${esc(i.role)}${i.event ? ' · ' + esc(i.event) : ''}</span>
      <button class="ibtn" data-rm='${esc(JSON.stringify({ title: i.title, version: i.version, role: i.role, source: i.source }))}' title="Remove from the list">${icon('x', 12)}</button></div>`).join('')).join('')
    || '<p class="muted small">Empty. Press Update list.</p>';
}

// ---------------------------------------------------------------- wiring
function wireLibrary() {
  seg($('#modeSeg'), setMode);
  seg($('#libSeg'), v => {
    $('#paneComposer').hidden = v !== 'composer';
    $('#paneBoss').hidden = v !== 'boss';
    $('#paneSeries').hidden = v !== 'series';
    if (v === 'boss' && !L.bossItems.length) loadBossItems();
    if (v === 'series' && !L.seriesCatalog.length) loadSeries();
  });
  seg($('#copyLayout'), v => { L.copyLayout = v; planCopy(true); });
  $('#libScan').onclick = scanLib;
  $('#libAddRoot').onclick = async () => { const r = await api().lib_add_root(); if (r.ok) { refreshLib(); toast('Folder added', 'Press Rescan to index it'); } };
  $('#libRoots').addEventListener('click', async e => { const b = e.target.closest('[data-rmroot]'); if (b) { await api().lib_remove_root(b.dataset.rmroot); refreshLib(); } });
  $('#cGo').onclick = findComposer;
  $('#cQuery').addEventListener('keydown', e => { if (e.key === 'Enter') findComposer(); });
  $('#cProfiles').addEventListener('click', e => { const b = e.target.closest('.profile'); if (b) matchComposer(b.dataset.page); });
  $('#bShow').onclick = showBoss;
  $('#bBuild').onclick = buildBoss;
  $('#bSeries').onchange = () => { L.rolesTouched = false; $('#bVersion').value = ''; fillVersions(); if (L.mode === 'boss' && L.rows.length) showBoss(); };
  $('#bVersion').onchange = () => { if (L.mode === 'boss' && L.rows.length) showBoss(); };
  $('#bRoles').addEventListener('click', e => {
    const c = e.target.closest('[data-role]'); if (!c) return;
    L.rolesTouched = true;
    const r = c.dataset.role; L.roles.has(r) ? L.roles.delete(r) : L.roles.add(r);
    c.classList.toggle('on', L.roles.has(r));
  });
  $('#bManage').onclick = async () => { await loadBossItems(); renderBossList(); $('#bossModal').hidden = false; };
  $('#bossDone').onclick = () => { $('#bossModal').hidden = true; loadBossItems(); refreshLib(); };
  $('#bossList').addEventListener('click', async e => {
    const b = e.target.closest('[data-rm]'); if (!b) return;
    await api().boss_remove(JSON.parse(b.dataset.rm));
    await loadBossItems(); renderBossList();
  });
  $('#baAdd').onclick = async () => {
    const r = await api().boss_add($('#baTitle').value, $('#baVersion').value, $('#baRole').value, $('#baArtist').value, $('#baSeries').value);
    if (!r.ok) { toast('Not added', r.error, 'err'); return; }
    $('#baTitle').value = ''; $('#baArtist').value = '';
    await loadBossItems(); renderBossList();
  };
  $('#sQuery').addEventListener('input', renderSeriesList);
  $('#sBuild').onclick = buildSeries;
  $('#sList').addEventListener('click', e => { const b = e.target.closest('[data-series]'); if (b) showSeries(b.dataset.series); });
  $('#libDeep').onclick = deepCheck;
  $('#libSeriesFilter').onchange = e => { L.seriesFilter = e.target.value; renderResults(); };
  $('#libConf').addEventListener('click', e => {
    const c = e.target.closest('[data-conf]'); if (!c) return;
    const k = c.dataset.conf; L.conf.has(k) ? L.conf.delete(k) : L.conf.add(k);
    renderResults();
  });
  $('#libDedupe').addEventListener('change', renderResults);
  $('#libTable').addEventListener('change', e => {
    if (e.target.id === 'libAll') {
      const on = e.target.checked;
      visibleRows().forEach(r => on ? L.sel.add(r.path) : L.sel.delete(r.path));
    } else if (e.target.classList.contains('lsel')) {
      const p = e.target.closest('tr').dataset.path;
      e.target.checked ? L.sel.add(p) : L.sel.delete(p);
    } else return;
    renderResults();
  });
  $('#libTable').addEventListener('click', e => {
    const b = e.target.closest('[data-lact]'); if (!b) return;
    const r = L.rows.find(x => x.path === b.closest('tr').dataset.path); if (!r) return;
    b.dataset.lact === 'play' ? playItem(libItem(r)) : addItems([libItem(r)]);
  });
  $('#libTable').addEventListener('dblclick', e => {
    const tr = e.target.closest('tr[data-path]'); if (tr && !e.target.closest('button,input')) api().reveal(tr.dataset.path);
  });
  $('#libQueue').onclick = () => addItems(chosenRows().map(libItem));
  $('#libExport').onclick = exportLib;
  $('#libCopy').onclick = () => { L.copyLayout = 'keep'; $('#copyLayout').querySelectorAll('button').forEach(b => b.classList.toggle('on', b.dataset.v === 'keep')); planCopy(false); };
  $('#copyCancel').onclick = () => { $('#copyModal').hidden = true; };
  $('#copyGo').onclick = runCopy;
  $('#loaderCancel').onclick = () => { api().lib_copy_cancel(); $('#loaderSub').textContent = 'Stopping after this file…'; };
  if (store.get('mode', 'album') === 'library') setMode('library');
}

if (window.pywebview && window.pywebview.api) wireLibrary();
else window.addEventListener('pywebviewready', wireLibrary);
