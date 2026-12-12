/* Локальная библиотека. Выбор игры хранится в Python, фильтры только в этом окне. */
const library = { q: '', kind: 'all', favorites: new Set() };
const starIcon = SVG('<path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-3-5.6 3L7.5 14 3 9.6l6.2-.9z"/>');
const searchIcon = SVG('<circle cx="10.5" cy="10.5" r="6.8"/><path d="m16 16 5 5"/>');
const dotsIcon = SVG('<path stroke-width="3.5" d="M5 12h.01M12 12h.01M19 12h.01"/>');
const checkIcon = SVG('<path d="m5 12 4 4L19 6"/>');
const iconButton = (attrs, title, icon) => `<button class="tool" ${attrs} title="${esc(title)}" aria-label="${esc(title)}">${icon}</button>`;

function blockIcon(x) {
  const tones = {
    magma: ['#ffcc6c','#ff713e','#be3545'], fabric: ['#9ed0ff','#548dee','#315bba'], vanilla: ['#ade986','#64b85f','#35835e'],
    quilt: ['#ffaac6','#dd658c','#aa4568'], forge: ['#ffcc7b','#f69553','#be5b3e'],
    neoforge: ['#ffa286','#f76f4e','#b94839']
  };
  const [a,b,c] = tones[x.loader] || ['#d7bbff','#ad82fa','#7857c5'];
  return `<span class="block-icon">
    <svg viewBox="0 0 32 34" aria-hidden="true">
      <path fill="${a}" d="M1 9 16 1l15 8-15 8z"/>
      <path fill="${b}" d="M1 9l15 8v16L1 25z"/>
      <path fill="${c}" d="m16 17 15-8v16l-15 8z"/>
      <path fill="#fff" opacity=".27" d="m6 9 5-2.7 5 2.7-5 2.7zM16 9l5-2.7L26 9l-5 2.7zM1 14.3 6 17v5.3L1 19.7zm20 0 5-2.7V17l-5 2.7z"/>
      <path fill="#131332" opacity=".13" d="m6 22.3 5 2.7v5.3l-5-2.6zM16 22.3l5-2.6V25l-5 2.7zm10 0 5-2.6V25l-5 2.7z"/>
    </svg>${x.icon ? `<img src="${esc(x.icon)}" alt="" data-hide-err loading="lazy">` : ''}</span>`;
}

function libraryRows(onlyPacks = false) {
  const term = library.q.trim().toLowerCase();
  const fav = x => library.favorites.has(x.key);
  const items = S.installs.filter(x => onlyPacks ? x.kind === 'pack' :
    (library.kind === 'all' || library.kind === x.kind || (library.kind === 'star' && fav(x))) &&
    [x.title, x.version, x.loader, x.versionName].some(v => v && v.toLowerCase().includes(term)));
  items.sort((a,b) => Number(fav(b)) - Number(fav(a)));
  if (!items.length) return `<div class="empty">${onlyPacks ? tr('pk_none_yet') : tr('app_nothing_found')}
    <button class="btn small" ${onlyPacks ? 'data-ptab="find"' : 'data-filter="reset"'}>${tr(onlyPacks ? 'pk_find' : 'lib_reset')}</button></div>`;
  return items.map(x => {
    const key = esc(x.key), slug = esc(x.slug), busy = x.kind === 'pack' && S.pack.busy[x.slug];
    const label = x.kind === 'pack' ? 'Modrinth' : tr(x.kind === 'custom' ? 'ni_' + x.folder : 'app_version');
    return `<article class="library-row ${x.active ? 'chosen' : ''}">
      <button class="select-row" data-select-install="${key}" aria-pressed="${!!x.active}" title="${esc(x.title)} · ${tr('app_pick_btn')}">
        ${blockIcon(x)}
        <span class="row-title"><strong>${esc(x.title)}</strong>
          <small>${label}${x.versionName ? ' · ' + esc(x.versionName) : ''}</small>
        </span>
        <span class="loader">${esc(LOADER[x.loader] || x.loader)} <small>${esc(x.version)}</small></span>
        <span class="count">${ICON.mods} ${x.mods}</span>
        <span class="selection">${x.active ? checkIcon + tr('app_selected') : tr('app_pick_btn')}</span>
      </button>
      <div class="row-tools">
        ${x.kind === 'pack' ? iconButton(`data-act="packupd" data-slug="${slug}"`, tr('pk_check_updates'), ICON.refresh) : ''}
        ${iconButton(`data-star="${key}" aria-pressed="${fav(x)}"`, tr('lib_star'), starIcon)}
        ${iconButton(`data-im="im-open" data-key="${key}"`, tr('im_open_folder'), ICON.folder)}
        ${iconButton(`data-inst-menu="${key}"`, tr('app_actions'), dotsIcon)}
      </div>
      ${busy ? `<div class="pack-line">${esc(busy.text)}</div>` : ''}
    </article>`;
  }).join('');
}
function modCount(n) {
  const form = new Intl.PluralRules(locale()).select(n);
  const words = { ru: ['мод','мода','модов'], uk: ['мод','моди','модів'], be: ['мод','моды','модаў'] };
  if (LANG === 'zh') return n + ' 个模组';
  const forms = words[LANG] || ['mod','mods','mods'];
  return n + ' ' + forms[form === 'one' ? 0 : form === 'few' ? 1 : 2];
}

function renderHome() {
  const x = activeInstall(), ready = !!S.st.version && !!x;
  const title = ready ? x.title : tr('lib_welcome');
  const controls = ready ? `<button class="btn primary launch" data-act="play">${ICON.play} ${tr('app_play')}</button>
      ${x.loader !== 'vanilla' ? `<button class="btn glass-btn" data-nav="mods">${ICON.mods} ${tr('nav_mods')}</button>` : ''}
      ${x.kind === 'custom' ? iconButton(`data-im="im-edit" data-key="${esc(x.key)}"`, tr('im_edit'), ICON.settings) : ''}
      ${iconButton(`data-im="im-open" data-key="${esc(x.key)}"`, tr('im_open_folder'), ICON.folder)}` :
    `<button class="btn primary launch" data-nav="newinstall">${ICON.plus} ${tr('lib_create')}</button>
      <button class="btn glass-btn" data-catalog>${ICON.packs} ${tr('lib_catalog')}</button>`;
  const filters = [['all','lib_all'], ['custom','lib_custom'], ['pack','lib_packs'], ['version','lib_versions'], ['star','lib_star']];
  content().innerHTML = `<section class="landscape">
    <div class="launch-state" id="hstate"></div>
    <h2 title="${esc(title)}">${esc(title)}</h2>
    <div class="launch-info">${ready ? `Minecraft ${esc(x.version)} <i></i> ${esc(LOADER[x.loader] || x.loader)}
      <i></i> ${modCount(x.mods)} <i></i> ${x.ramGb || S.st.ramGb} ${tr('app_gb')} RAM` : tr('lib_hint')}</div>
    <div class="launch-actions">${controls}</div>
    <div class="progress" id="prog"><i></i></div><div id="stxt" role="status"></div>
  </section>
  ${S.installs.length ? `<div class="lib-head"><h2>${tr('lib_title')}</h2><span>${S.installs.length}</span>
    <button class="btn" data-catalog>${ICON.packs} ${tr('lib_catalog')}</button>
    <button class="btn primary" data-nav="newinstall">${ICON.plus} ${tr('lib_create')}</button>
  </div>
  <div class="lib-bar">
    <div class="lib-filters">${filters.map(([id, k]) => `<button data-filter="${id}" aria-pressed="${library.kind === id}">${id === 'star' ? starIcon : ''}${tr(k)}</button>`).join('')}</div>
    <label class="lib-search">${searchIcon}<input type="search" data-in="library" placeholder="${tr('lib_search')}" aria-label="${tr('lib_search')}" value="${esc(library.q)}"></label>
  </div><div id="libraryRows">${libraryRows()}</div>` :
  `<div class="lib-head"><h2>${tr("lib_start")}</h2></div><div class="start-options">${[['versions','versions','lib_vanilla'],['newinstall','mods','lib_build'],['packs','packs','lib_download']].map(([nav,ic,k]) =>
    `<button class="panel" ${nav === 'packs' ? 'data-catalog' : `data-nav="${nav}"`}>${ICON[ic]}<strong>${tr(k)}</strong><small>${tr(k+'_hint')}</small></button>`).join('')}</div>`}`;
  updateProgressDom();
}
function resetLibrary() { library.q = ''; library.kind = 'all'; }
function repaintLibrary() {
  if ($('#libraryRows')) $('#libraryRows').innerHTML = libraryRows();
  if ($('#pmine')) $('#pmine').innerHTML = libraryRows(true);
}
function launchState() {
  return tr(S.running ? 'running' : (S.busyPlay || Object.keys(S.pack.busy).length) ? 'app_loading' : activeInstall() ? 'ready' : 'lib_first');
}
document.addEventListener('input', e => {
  if (e.target.dataset.in === 'library') { library.q = e.target.value; repaintLibrary(); }
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape' && !document.querySelector('dialog[open]')) { closeInstMenu(); closeInstEdit(); }
});
async function toggleFavorite(key) {
  if (library.saving) return;
  const next = new Set(library.favorites);
  if (next.has(key)) next.delete(key); else next.add(key);
  library.saving = true;
  const result = await safe(api.state.set({ favoriteInstalls: [...next] }));
  library.saving = false;
  if (result?.error) return toast(result.error, true);
  library.favorites = next;
  repaintLibrary();
}

function libraryClick(t) {
  const f = t.closest('[data-filter]'), star = t.closest('[data-star]');
  if (f) {
    if (f.dataset.filter === 'reset') resetLibrary(); else library.kind = f.dataset.filter;
    renderHome();
  } else if (star) {
    toggleFavorite(star.dataset.star);
  } else if (t.closest('[data-catalog]')) {
    S.pack.tab = 'find'; go('packs');
  } else return false;
  return true;
}

/* Диалоги подтверждения и выбора версии работают также с клавиатуры. */
function ask(title, body, action, danger = false) {
  const box = document.createElement('dialog');
  box.className = 'ask-box';
  box.innerHTML = `<form method="dialog">
    <h2>${esc(title)}</h2>${body}
    <footer><button class="btn" autofocus value="cancel">${tr('app_cancel')}</button>
      <button class="btn ${danger ? 'remove' : 'primary'}" value="yes">${esc(action)}</button></footer>
    </form>`;
  document.body.appendChild(box);
  box.showModal();
  return new Promise(resolve => {
    box.onclose = () => {
      resolve(box.returnValue === 'yes' ? (box.querySelector('select')?.value || true) : null);
      box.remove();
    };
  });
}
async function confirmDelete(x) {
  const note = x.folder === 'shared' ? 'lib_removeShared' : 'lib_remove';
  return ask(x.title, `<p>${tr(note)}</p>`, tr('app_delete'), true);
}
function refreshPackUi() {
  repaintLibrary();
  if ($('#presults')) $('#presults').innerHTML = packResults();
  if (S.view === 'home') updateProgressDom();
}
async function changePack(x, update) {
  if (!x || Object.keys(S.pack.busy).length) return;
  if (S.running || S.busyPlay) return toast(tr('lib_close'), true);
  const slug = x.slug;
  S.pack.busy[slug] = { text: tr('app_loading') };
  refreshPackUi();
  try {
    let versionId;
    if (update) {
      const r = await safe(api.packs.checkUpdate({ id: x.id, slug }));
      if (!r?.ok) return toast(fail(r, tr('pk_check_fail')), true);
      if (!r.available) return toast(tr('pk_latest'));
      if (!await ask(x.title, `<p>${esc(r.current || '—')} → <b>${esc(r.latest)}</b></p><p>${tr('lib_updateHint')}</p>`, tr('lib_update'))) return;
      versionId = r.latestId;
    } else {
      const r = await safe(api.packs.versions(x.id));
      if (!r?.ok || !r.items?.length) return toast(fail(r, tr('app_versions_load_fail')), true);
      const compatible = v => (!S.st.version || v.mc.includes(S.st.version)) &&
        (S.st.loader === 'vanilla' || v.loaders.includes(S.st.loader === 'magma' ? 'fabric' : S.st.loader));
      const releases = r.items.filter(v => v.type === 'release');
      const preferred = releases.find(compatible) || r.items.find(compatible) || releases[0] || r.items[0];
      const options = r.items.map(v => `<option value="${esc(v.id)}" ${v === preferred ? 'selected' : ''}>
        ${esc(v.name)} · Minecraft ${esc(v.mc.join(', '))} · ${esc(v.loaders.map(l => LOADER[l] || l).join(', '))} ${v.type !== 'release' ? esc(v.type) : ''}
      </option>`).join('');
      versionId = await ask(x.title, `<label>${tr('lib_release')}<select class="input">${options}</select></label><p>${tr('lib_installHint')}</p>`, tr('app_install'));
      if (!versionId) return;
    }
    if (S.running || S.busyPlay) return toast(tr('lib_close'), true);
    S.pack.busy[slug] = { text: tr(update ? 'pk_updating' : 'pk_starting') };
    refreshPackUi();
    const request = { id: x.id, slug, title: x.title, icon: x.icon, versionId };
    const r = await safe(update ? api.packs.update(request) : api.packs.install(request));
    if (!r?.ok) return toast(fail(r, tr(update ? 'pk_update_fail' : 'pk_install_fail')), true);
    if (r.warning) toast(r.warning, true);
    S.st = r.settings;
    await reloadInstalls();
    toast(update ? tr('pk_updated') : tr('pk_installed_selected', r.info.title));
    if (!update) { resetLibrary(); go('home'); }
    else if (S.view === 'home') renderHome();
  } finally {
    delete S.pack.busy[slug];
    refreshPackUi();
  }
}

