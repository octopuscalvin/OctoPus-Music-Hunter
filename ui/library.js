/* OctoPus Music Hunter — Library mode: whole-collection search by composer (every alias) or IIDX boss songs.
   Shares helpers from app.js ($, esc, icon, api, toast, loader, player). */
'use strict';

const L = {
  mode: 'composer',     // composer | boss
  rows: [],             // results from Python
  sel: new Set(),       // selected paths
  conf: new Set(['sure', 'likely', 'check']),
  name: '',
  groupKey: '',
  profile: null,
  bossItems: [],
  missing: [],
  roles: new Set(),
  copyDest: '',
  copyLayout: 'keep',
};
const ROLE_ORDER = ['ONE MORE EXTRA STAGE', 'EXTRA CHALLENGE', 'EXTRA STAGE', 'LAST STAGE', 'FINAL BOSS', 'BOSS'];
const CONF_LABEL = { sure: 'Sure', likely: 'Likely', check: 'Check' };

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
  if (m === 'library') { refreshLib(); requestAnimationFrame(() => document.querySelectorAll('#lib .seg').forEach(s => s._place && s._place())); }
}

async function refreshLib() {
  const st = await api().lib_state();
  $('#libCount').textContent = st.tracks ? `${st.tracks.toLocaleString()} songs · ${fmtBytes(st.bytes)}` : 'Not indexed yet';
  $('#libScanned').textContent = st.last_scan ? `Scanned ${st.last_scan}` : '';
  $('#libRoots').innerHTML = (st.configured_roots || []).map(p => `<div class="lib-root" title="${esc(p)}"><span>${esc(p)}</span><button class="ibtn" data-rmroot="${esc(p)}" title="Stop indexing this folder">${icon('x', 12)}</button></div>`).join('')
    || '<p class="muted small">No music folder yet. Add one, then Rescan.</p>';
  $('#bInfo').textContent = st.boss_count ? `${st.boss_count} boss entries · list built ${st.boss_built}` : 'The boss list is built from RemyWiki the first time you use it.';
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
    const n = jnorm(a.name).replace(/\s/g, '');
    const amb = n.length <= 4 && !/[぀-鿿]/.test(n);
    return `<span class="alias ${amb ? 'amb' : ''} ${a.group ? 'grp' : ''}" title="${amb ? 'Short name: only counted together with a known song title' : ''}${a.group ? ' Group / collaboration' : ''}${a.note ? '\n' + esc(a.note) : ''}">${esc(a.name)}</span>`;
  }).join('');
  setResults('composer', r.rows, r.page, 'alias');
}

// ---------------------------------------------------------------- boss songs
async function loadBossItems() {
  const r = await api().boss_items();
  L.bossItems = r.items || [];
  const versions = [...new Set(L.bossItems.map(i => i.version))].sort(versionSort);
  const cur = $('#bVersion').value;
  $('#bVersion').innerHTML = '<option value="">All versions</option>' + versions.map(v => `<option ${v === cur ? 'selected' : ''}>${esc(v)}</option>`).join('');
  $('#versionList').innerHTML = versions.map(v => `<option value="${esc(v)}">`).join('');
  const roles = ROLE_ORDER.filter(r => L.bossItems.some(i => i.role === r));
  if (!L.roles.size) roles.forEach(r => L.roles.add(r));
  $('#bRoles').innerHTML = roles.map(r => `<button class="chip ${L.roles.has(r) ? 'on' : ''}" data-role="${esc(r)}">${esc(r)}<span class="n">${L.bossItems.filter(i => i.role === r).length}</span></button>`).join('');
}
function versionSort(a, b) {
  const k = v => { const m = v.match(/IIDX\s+(\d+)/) || v.match(/(\d+)(?:st|nd|rd|th) style/); return m ? +m[1] : (/1st/.test(v) ? 1 : 0); };
  return k(a) - k(b) || a.localeCompare(b);
}
async function buildBoss() {
  showLoader('Building the IIDX boss list', 'Reading RemyWiki…');
  const r = await api().boss_build();
  hideLoader();
  if (!r.ok) { toast('Could not build the list', r.error, 'err'); return false; }
  toast('Boss list updated', `${r.count} entries from RemyWiki`, 'pink');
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
  const v = $('#bVersion').value;
  const rows = r.rows.filter(x => (!v || x.boss_version === v) && L.roles.has(x.boss_role));
  L.missing = r.missing.filter(x => (!v || x.version === v) && L.roles.has(x.role));
  setResults('boss', rows, v ? `IIDX boss songs – ${v.replace(/^beatmania /, '')}` : 'IIDX boss songs', 'boss_version');
}

// ---------------------------------------------------------------- results sheet
function setResults(mode, rows, name, groupKey) {
  L.mode = mode; L.rows = rows; L.name = name; L.groupKey = groupKey;
  L.sel = new Set(rows.filter(r => r.confidence !== 'check').map(r => r.path));
  if (mode !== 'boss') L.missing = [];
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
    cl.sort((a, b) => (b.lossless - a.lossless) || ((b.bitrate || 0) - (a.bitrate || 0)) || ((b.size || 0) - (a.size || 0)));
    cl.slice(1).forEach(r => dupes.add(r.path));
  }
  return dupes;
}

function visibleRows() { return L.rows.filter(r => L.conf.has(r.confidence)); }
function chosenRows() {
  const dupes = $('#libDedupe').checked ? dupeSet(visibleRows().filter(r => L.sel.has(r.path))) : new Set();
  return visibleRows().filter(r => L.sel.has(r.path) && !dupes.has(r.path));
}

function renderResults() {
  const rows = visibleRows();
  const counts = { sure: 0, likely: 0, check: 0 };
  L.rows.forEach(r => counts[r.confidence]++);
  $('#libTitle').textContent = L.name || 'Results';
  $('#libConf').innerHTML = Object.keys(counts).filter(k => counts[k]).map(k =>
    `<button class="chip ${L.conf.has(k) ? 'on' : ''}" data-conf="${k}" title="${k === 'check' ? 'Weak matches: worth a look before you use them' : ''}">${CONF_LABEL[k]}<span class="n">${counts[k]}</span></button>`).join('');
  const dupes = $('#libDedupe').checked ? dupeSet(rows.filter(r => L.sel.has(r.path))) : new Set();
  const chosen = chosenRows();
  const bytes = chosen.reduce((a, r) => a + (r.size || 0), 0);
  $('#libResCount').textContent = `${chosen.length.toLocaleString()} chosen · ${fmtBytes(bytes)}${dupes.size ? ` · ${dupes.size} duplicates skipped` : ''}`;
  ['#libQueue', '#libCopy', '#libExport'].forEach(s => $(s).disabled = !chosen.length);

  const isBoss = L.mode === 'boss';
  const head = isBoss
    ? ['Title', 'Artist', 'Boss role', 'Match', 'Album', 'Format', 'Length', 'Source']
    : ['Title', 'Artist', 'Matched alias', 'Role', 'Match', 'Album', 'Format', 'Length', 'Why'];
  let html = `<table class="tracks lib-table"><thead><tr><th class="pl"></th><th class="chk"><input type="checkbox" class="cb" id="libAll" title="Select all shown"></th>${head.map(h => `<th>${h}</th>`).join('')}</tr></thead><tbody>`;
  let last = null;
  for (const r of rows) {
    const g = isBoss ? r.boss_version : CONF_LABEL[r.confidence];
    if (g !== last) { last = g; html += `<tr class="grp-row"><td colspan="${head.length + 2}">${esc(g)}</td></tr>`; }
    const on = L.sel.has(r.path);
    const fmt = `${(r.ext || '').toUpperCase()}${r.lossless ? '' : r.bitrate ? ' ' + r.bitrate + 'k' : ''}`;
    const conf = `<span class="conf-tag ${r.confidence}">${CONF_LABEL[r.confidence]}</span>`;
    const play = canPlay(r.path) ? `<button class="ibtn play" data-lact="play" title="Play now">${icon('play', 13)}</button><button class="ibtn add" data-lact="add" title="Add to playlist">${icon('listPlus', 13)}</button>` : '';
    html += `<tr data-path="${esc(r.path)}" class="${on ? '' : 'unsel'} ${dupes.has(r.path) ? 'dupe' : ''}">
      <td class="pl">${play}</td><td class="chk"><input type="checkbox" class="cb lsel" ${on ? 'checked' : ''}></td>
      <td class="title" title="${esc(r.title)}">${esc(r.title)}</td><td title="${esc(r.artist)}">${esc(r.artist || '—')}</td>`;
    if (isBoss) {
      html += `<td>${esc(r.boss_role)}${r.event ? ` <span class="muted">· ${esc(r.event)}</span>` : ''}</td><td>${conf}</td><td title="${esc(r.album)}">${esc(r.album || '—')}</td>
        <td class="fmt">${esc(fmt)}</td><td class="fmt">${fmtLen(r.length)}</td><td class="why" title="${esc(r.sentence)}">${esc(r.sentence)}</td>`;
    } else {
      html += `<td>${esc(r.alias || '—')}</td><td title="${esc(r.game)}">${esc(r.role || '—')}</td><td>${conf}</td><td title="${esc(r.album)}">${esc(r.album || '—')}</td>
        <td class="fmt">${esc(fmt)}</td><td class="fmt">${fmtLen(r.length)}</td><td class="why" title="${esc(r.path)}">${esc(r.reason)}${r.game ? ' · ' + esc(r.game) : ''}</td>`;
    }
    html += '</tr>';
  }
  html += '</tbody></table>';
  if (!rows.length) html = `<div class="lib-empty muted">${L.rows.length ? 'Nothing at the chosen match levels.' : 'No songs found in your library.'}</div>`;
  if (isBoss && L.missing.length) {
    html += `<div class="missing-box"><b>${L.missing.length} boss songs not found in your library:</b> ${L.missing.slice(0, 80).map(m => esc(m.title)).join(' · ')}${L.missing.length > 80 ? ' …' : ''}</div>`;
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
    ['To copy', fmtBytes(r.bytes)], ['Free space', `<span class="${r.fits ? '' : 'bad'}">${free}</span>`],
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
  const byV = {};
  for (const i of L.bossItems) (byV[i.version] = byV[i.version] || []).push(i);
  $('#bossList').innerHTML = Object.keys(byV).sort(versionSort).map(v => `<div class="bl-ver">${esc(v)} · ${byV[v].length}</div>` +
    byV[v].map(i => `<div class="bl-item" title="${esc(i.sentence || '')}"><b>${esc(i.title)}${i.source === 'You' ? ' <span class="you">· added by you</span>' : ''}</b><span>${esc(i.role)}${i.event ? ' · ' + esc(i.event) : ''}</span>
      <button class="ibtn" data-rm='${esc(JSON.stringify({ title: i.title, version: i.version, role: i.role, source: i.source }))}' title="Remove from the list">${icon('x', 12)}</button></div>`).join('')).join('')
    || '<p class="muted small">Empty. Press Update list.</p>';
}

// ---------------------------------------------------------------- wiring
function wireLibrary() {
  seg($('#modeSeg'), setMode);
  seg($('#libSeg'), v => {
    $('#paneComposer').hidden = v !== 'composer';
    $('#paneBoss').hidden = v !== 'boss';
    if (v === 'boss' && !L.bossItems.length) loadBossItems();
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
  $('#bVersion').onchange = () => { if (L.mode === 'boss' && L.rows.length) showBoss(); };
  $('#bRoles').addEventListener('click', e => {
    const c = e.target.closest('[data-role]'); if (!c) return;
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
    const r = await api().boss_add($('#baTitle').value, $('#baVersion').value, $('#baRole').value, $('#baArtist').value);
    if (!r.ok) { toast('Not added', r.error, 'err'); return; }
    $('#baTitle').value = ''; $('#baArtist').value = '';
    await loadBossItems(); renderBossList();
  };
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
