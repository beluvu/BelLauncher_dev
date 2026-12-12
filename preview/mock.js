/* Только предпросмотр. Все изменения живут в памяти этой страницы. */
(() => {
  const settings = { nick: 'Player', ramGb: 4, theme: 'dark', version: '1.21.1', loader: 'fabric' };
  const items = [
    { key:'inst:demo', id:'demo', kind:'custom', title:'Северная долина', version:'1.21.1', loader:'fabric', mods:42, ramGb:6, active:true, folder:'isolated' },
    { key:'pack:sky', id:'sky', slug:'sky', kind:'pack', title:'Sky Islands', version:'1.20.1', versionName:'2.0', loader:'forge', mods:87 },
    { key:'ver:1.21.4|vanilla', kind:'version', title:'Minecraft 1.21.4', version:'1.21.4', loader:'vanilla', mods:0 },
    { key:'inst:test', id:'test', kind:'custom', title:'Строительство', version:'1.20.4', loader:'quilt', mods:16, folder:'shared' }
  ];
  const catalog = [{ id:'valley', slug:'valley', title:'Green Valley', author:'Demo', downloads:21000, description:'Пример модпака для предпросмотра', loaders:['fabric'] }];
  const select = key => {
    if (key.startsWith('ver:') && !items.some(i => i.key === key)) {
      const [version,loader] = key.slice(4).split('|');
      items.push({key,kind:'version',title:'Minecraft '+version,version,loader,mods:0});
    }
    const x = items.find(i => i.key === key);
    items.forEach(i => { i.active = i === x; });
    return Object.assign(settings, { version:x.version, loader:x.loader, selectedInstall:x.kind === 'custom' ? x.id : null, selectedModpack:x.kind === 'pack' ? {slug:x.slug} : null });
  };
  const create = a => {
    const id = String(Date.now());
    items.unshift({ ...a, id, key:'inst:' + id, title:a.name || 'Моя сборка', kind:'custom', active:false, mods:a.mods || 0 });
    return { ok:true, data:{ id, name:items[0].title } };
  };
  const remove = id => {
    const index = items.findIndex(i => i.id === id);
    if (index >= 0) items.splice(index, 1);
    if (!items.some(i => i.active)) select(items[0].key);
    return { ok:true, settings };
  };
  const methods = {
    social_me: () => ({ok:true,data:{registered:false}}),
    social_google: () => ({ok:true,data:{needsNick:true}}),
    social_google_cancel: () => true,
    social_register: ({nick}) => ({ok:true,data:{nick}}),
    social_players: () => ({ok:true,data:[{nick:'Alex',online:true},{nick:'Snow',online:false}]}),
    social_chat: () => ({ok:true,data:[]}),
    social_dm_unread: () => ({ok:true,data:[]}),
    state_get: () => ({ settings, info:{version:'1.3.0',social:true}, running:false }),
    state_set: patch => {
      Object.assign(settings,patch);
      if (patch.version || patch.loader) {
        const {version,loader} = settings, key = 'ver:' + version + '|' + loader;
        if (!items.some(i => i.key === key)) items.push({key,kind:'version',title:'Minecraft '+version,version,loader,mods:0});
        select(key);
      }
      return settings;
    },
    installs_list: () => items,
    installs_select: select, installs_create: create, installs_delete: remove, packs_remove: remove,
    installs_get: id => { const x = items.find(i => i.id === id); return {ok:true,data:{...x,name:x.title}}; },
    installs_update: ({id,patch}) => {
      const x = items.find(i => i.id === id);
      Object.assign(x,patch,{title:patch.name});
      if (x.active) select(x.key);
      return {ok:true,settings};
    },
    installs_duplicate: id => { const x = items.find(i => i.id === id); return create({...x,name:x.title+' (копия)',folder:'isolated'}); },
    versions_list: () => ({ latest:'1.21.4', versions:['26.3','1.21.4','1.21.1','1.20.4','1.20.2','1.20.1'].map(id => ({id,type:'release',magmaJava:id==='1.20.1'?null:id.startsWith('26.')?25:id.startsWith('1.20.')?17:21})).concat({id:'24w44a',type:'snapshot'}) }),
    modrinth_search: a => ({items:a.kind === 'modpack' ? catalog.filter(x => x.title.toLowerCase().includes(a.query.toLowerCase())) : [], page:1,pages:1,total:1}),
    modrinth_list_mods: () => [],
    packs_versions: () => ({ok:true,items:[{id:'v1',name:'1.0',mc:['1.21.1'],loaders:['fabric'],type:'release'}]}),
    packs_install: x => {
      items.unshift({...x,key:'pack:'+x.slug,kind:'pack',version:'1.21.1',loader:'fabric',mods:28,versionName:'1.0'});
      return {ok:true,info:x,settings:select(items[0].key)};
    },
    packs_check_update: ({id}) => ({ok:true,available:true,current:items.find(x => x.id===id).versionName,latest:'2.1',latestId:'v2'}),
    packs_update: ({id}) => { items.find(x => x.id===id).versionName='2.1'; return {ok:true,settings}; },
    skins_builtin: () => null,
    logs_list: () => []
  };
  window.addEventListener('DOMContentLoaded', () => {
    window.pywebview = {api:new Proxy(methods,{get:(obj,key) => async (...args) =>
      structuredClone(obj[key] ? obj[key](...args) : {ok:false,error:'Предпросмотр без Python'})})};
    window.dispatchEvent(new Event('pywebviewready'));
  });
})();
