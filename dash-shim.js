// Pequeño reemplazo local de la API "dash" del dashboard original.
// Datos: window.HZ_DATA (data.js) trae los resultados ya calculados (calcs), el mapa agregado y los límites comunales.
(function () {
  const datasets = {};
  const calcs = {};
  const calcCache = {};
  const draws = [];
  const params = {};

  function ok(data) { const r = {status: 'ok', data, message: null, refreshing: false, truncated: false}; if (Array.isArray(data) && data[0]) r.columns = Object.keys(data[0]); return r; }

  const dash = {
    colors: ['var(--hz-bar)', '#df2e26', '#d97706', '#7c3aed', '#0d9488', '#64748b'],
    data(id) {
      const v = window.hzVista && window.hzVista();
      if (v && id in v.calcs) return ok(v.calcs[id]);
      if (id in datasets) return ok(datasets[id]);
      if (id in calcs) {
        if (!(id in calcCache)) {
          const c = calcs[id];
          const ins = c.inputs.map((i) => dash.data(i).data);
          calcCache[id] = c.fn(...ins);
        }
        return ok(calcCache[id]);
      }
      return {status: 'missing', data: [], message: 'No existe ' + id};
    },
    calc(id, def) { calcs[id] = def; },
    loader() {},
    onData(fn) { fn(); },
    params() { return {...params}; },
    setParams(p) { Object.assign(params, p); dash._rerun(); },
    resetParams() { for (const k in params) delete params[k]; dash._rerun(); },
    setLink() {},
    refresh() {},
    draw(name, def) {
      const d = typeof def === 'function' ? {update: def} : def;
      draws.push({name, d, made: new WeakMap()});
    },
    _run(name) {
      draws.filter((x) => !name || x.name === name).forEach((x) => {
        document.querySelectorAll(`[data-draw="${x.name}"]`).forEach((el) => {
          try {
            if (!x.made.has(el)) { if (x.d.mount) { el.replaceChildren(); x.made.set(el, x.d.mount(el)); } else x.made.set(el, null); }
            if (x.d.update) x.d.update(el, x.made.get(el));
          } catch (e) { console.error('draw', x.name, e); }
        });
      });
    },
    _rerun() { dash._run(); },
    _init(data) {
      datasets.comunas_geo = data.comunas_geo;
      document.querySelectorAll('.dash-skeleton').forEach((e) => e.classList.remove('dash-skeleton'));
      dash._run();
      let w = window.innerWidth;
      window.addEventListener('resize', () => { if (Math.abs(window.innerWidth - w) > 20) { w = window.innerWidth; dash._run(); } });
    },
  };
  const origDraw = dash.draw;
  dash.draw = function (name, def) { if (def === undefined) return dash._run(name); return origDraw(name, def); };
  window.dash = dash;
})();
