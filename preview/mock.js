/* Предпросмотр без Python: заглушка pywebview с примерными данными. В настоящем лаунчере не используется. */
(function () {
  var state = {
    info: { version: '1.2.0', social: false }, running: false,
    settings: { nick: 'Player', ramGb: 4, theme: 'light', lang: 'ru', version: '1.21.1', loader: 'fabric' }
  };
  var data = {
    state_get: state,
    installs_list: [],
    installs_list_placeholder: null,
    versions_list: { versions: [{ id: '1.21.1', type: 'release' }, { id: '1.20.4', type: 'release' }], latest: '1.21.1' },
    coins_state: { ok: true, data: { balance: 1250, equipped: {}, themes: [], cases: [], items: [], daily: { available: true } }, error: null },
    social_dm_unread: {},
    logs_read: { name: 'latest.log', text: '[preview] заглушка без Python\n', lines: 1, shown: 1 },
    logs_list: []
  };
  var api = new Proxy({}, {
    get: function (_, name) {
      return function () {
        var v = data[name];
        // мост отдаёт данные как есть; для неизвестных методов — пустой успешный ответ
        return Promise.resolve(v === undefined ? { ok: true, data: {}, error: null } : v);
      };
    }
  });
  // pywebview появляется только после загрузки страницы, как в настоящем окне
  window.addEventListener('DOMContentLoaded', function () {
    window.pywebview = { api: api };
    setTimeout(function () { window.dispatchEvent(new Event('pywebviewready')); }, 0);
  });
})();
