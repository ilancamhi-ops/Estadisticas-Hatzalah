// Mapa de cobertura (datos agregados): comunas o hexágonos, con filtro por triage despachado.
(function () {
  const estado = {modo: 'comunas', triage: 'Todos'};
  const DOMINIO = [5, 30];
  const color = d3.scaleSequential(DOMINIO, (t) => d3.interpolateYlOrRd(0.12 + 0.83 * t)).clamp(true);
  const fmt1 = d3.format('.1f');
  const M = () => window.hzVista().mapa;

  function hexPath(r) {
    return d3.range(6).map((i) => { const a = Math.PI / 180 * (60 * i - 30); return [r * Math.cos(a), r * Math.sin(a)]; })
      .map((p, i) => (i ? 'L' : 'M') + p[0].toFixed(1) + ',' + p[1].toFixed(1)).join('') + 'Z';
  }
  function tooltip(el) {
    const tip = d3.select(el).append('div').attr('class', 'hz-tip').attr('hidden', true);
    return {
      show(ev, text) {
        tip.attr('hidden', null).text(text);
        const [x, y] = d3.pointer(ev, el); const tw = tip.node().offsetWidth;
        tip.style('left', Math.max(0, Math.min(el.clientWidth - tw, x - tw / 2)) + 'px').style('top', Math.max(0, y - 40) + 'px');
      },
      hide() { tip.attr('hidden', true); },
    };
  }
  const detalle = (r) => `promedio ${fmt1(r.prom)} min · mediana ${fmt1(r.med)} min · ${r.n} caso${r.n > 1 ? 's' : ''}${r.n < 3 ? ' (pocos casos)' : ''}`;

  dash.draw('mapa', (el) => {
    el.replaceChildren();
    const feats = window.HZ_DATA.comunas_geo.features;
    const w = el.clientWidth || 600, h = Math.min(Math.round(w * 0.72), 560);
    const b = window.HZ_DATA.bbox;
    const ext = estado.modo !== 'comunas' && b ? {type: 'MultiPoint', coordinates: [[b[0], b[1]], [b[2], b[3]]]} : {type: 'FeatureCollection', features: feats};
    const proj = d3.geoMercator().fitExtent([[4, 4], [w - 4, h - 4]], ext);
    const path = d3.geoPath(proj);
    const svg = d3.select(el).append('svg').attr('viewBox', `0 0 ${w} ${h}`).style('overflow', 'hidden');
    const tip = tooltip(el);

    if (estado.modo === 'comunas') {
      const by = M().comunas[estado.triage];
      svg.selectAll('path').data(feats).join('path').attr('d', path)
        .attr('stroke', 'var(--color-bg)').attr('stroke-width', 1.2)
        .style('fill', (f) => { const r = by[f.properties.comuna]; return r ? color(r.prom) : 'var(--cds-chart-grid)'; })
        .style('fill-opacity', (f) => { const r = by[f.properties.comuna]; return r && r.n < 3 ? 0.5 : 1; })
        .on('pointerenter pointermove', (ev, f) => { const r = by[f.properties.comuna]; tip.show(ev, `${f.properties.comuna}: ${r ? detalle(r) : 'sin casos'}`); })
        .on('pointerleave', tip.hide);
      const lab = svg.selectAll('g.l').data(feats.filter((f) => by[f.properties.comuna])).join('g').attr('class', 'l')
        .attr('transform', (f) => `translate(${proj([f.properties.lon, f.properties.lat])})`);
      lab.append('text').attr('class', 'lbl').attr('text-anchor', 'middle').attr('dy', -2).text((f) => f.properties.comuna);
      lab.append('text').attr('class', 'lbl').attr('text-anchor', 'middle').attr('dy', 12).style('font-weight', 600)
        .text((f) => { const r = by[f.properties.comuna]; return `${fmt1(r.prom)} min (${r.n})`; });
      return;
    }

    if (estado.modo === 'circ') {
      svg.selectAll('path.c').data(feats).join('path').attr('class', 'c').attr('d', path)
        .style('fill', 'var(--color-panel)').attr('stroke', 'var(--cds-chart-axis)').attr('stroke-width', 0.8);
      const datos = (M().circ || {})[estado.triage] || [];
      const r = d3.scaleSqrt([0, d3.max(datos, (c) => c.n) || 1], [0, Math.max(10, w / 45)]);
      const dom = (c) => [['Rojo', c.rojo], ['Amarillo', c.amarillo], ['Verde', c.verde]].sort((a, b) => b[1] - a[1])[0];
      const TC = {Rojo: 'var(--color-bad)', Amarillo: '#c58a00', Verde: 'var(--color-ok)'};
      svg.append('g').selectAll('circle').data(datos.slice().sort((a, b) => b.n - a.n)).join('circle')
        .attr('transform', (c) => `translate(${proj([c.lon, c.lat])})`).attr('r', (c) => r(c.n))
        .style('fill', (c) => c.rojo + c.amarillo + c.verde ? TC[dom(c)[0]] : 'var(--cds-chart-muted)').style('fill-opacity', 0.6)
        .attr('stroke', 'var(--color-bg)').attr('stroke-width', 0.8)
        .on('pointerenter pointermove', (ev, c) => tip.show(ev, `${c.n} rescates · rojo ${c.rojo} · amarillo ${c.amarillo} · verde ${c.verde}${c.sin ? ` · sin triage ${c.sin}` : ''}`))
        .on('pointerleave', tip.hide);
      svg.selectAll('text.lbl').data(feats.filter((f) => ['Lo Barnechea', 'Las Condes', 'Vitacura', 'Providencia', 'Ñuñoa', 'La Reina'].includes(f.properties.comuna))).join('text')
        .attr('class', 'lbl').attr('text-anchor', 'middle').style('opacity', 0.75)
        .attr('transform', (f) => `translate(${proj([f.properties.lon, f.properties.lat])})`).text((f) => f.properties.comuna);
      return;
    }

    svg.selectAll('path.c').data(feats).join('path').attr('class', 'c').attr('d', path)
      .style('fill', 'var(--color-panel)').attr('stroke', 'var(--cds-chart-axis)').attr('stroke-width', 0.8);
    const pxPorKm = Math.abs(proj([-70.55, -33.40])[1] - proj([-70.55, -33.40 + 1 / 110.574])[1]);
    const d = hexPath(M().hex_km * pxPorKm * 0.97);
    svg.append('g').selectAll('path').data(M().hex[estado.triage]).join('path')
      .attr('transform', (r) => `translate(${proj([r.lon, r.lat])})`).attr('d', d)
      .style('fill', (r) => color(r.prom)).style('fill-opacity', (r) => r.n >= 3 ? 0.95 : 0.55)
      .attr('stroke', 'var(--color-bg)').attr('stroke-width', 0.8)
      .on('pointerenter pointermove', (ev, r) => tip.show(ev, detalle(r)))
      .on('pointerleave', tip.hide);
    svg.selectAll('text.lbl').data(feats.filter((f) => ['Lo Barnechea', 'Las Condes', 'Vitacura', 'Providencia', 'Ñuñoa', 'La Reina'].includes(f.properties.comuna))).join('text')
      .attr('class', 'lbl').attr('text-anchor', 'middle').style('opacity', 0.75)
      .attr('transform', (f) => `translate(${proj([f.properties.lon, f.properties.lat])})`).text((f) => f.properties.comuna);
  });

  dash.draw('mapaleyenda', (el) => {
    el.replaceChildren();
    if (estado.modo === 'circ') {
      const cs = (M().circ || {})[estado.triage] || [];
      const t = document.createElement('span');
      t.textContent = cs.length ? `${d3.sum(cs, (c) => c.n)} rescates en ${cs.length} zonas de ~250 m · tamaño = n.º de rescates · color = triage más frecuente · solo zonas con 3 o más rescates`
        : 'Sin datos de ubicación para esta vista';
      el.append(t);
      return;
    }
    const n = estado.modo === 'comunas'
      ? d3.sum(Object.values(M().comunas[estado.triage]), (r) => r.n)
      : d3.sum(M().hex[estado.triage], (r) => r.n);
    const a = document.createElement('span'); a.textContent = `${DOMINIO[0]} min o menos`;
    const grad = document.createElement('span'); grad.className = 'hz-grad';
    grad.style.background = `linear-gradient(90deg, ${d3.range(0, 1.01, 0.25).map((k) => color(DOMINIO[0] + k * (DOMINIO[1] - DOMINIO[0]))).join(',')})`;
    const b = document.createElement('span'); b.textContent = `${DOMINIO[1]} min o más`;
    const wrap = document.createElement('span'); wrap.append(a, grad, b);
    const t = document.createElement('span');
    t.textContent = `${n} casos · más claro = menos de 3 casos` + (estado.modo === 'hex' ? ' · sin hexágono = sin casos' : ' · gris = sin casos · (n.º de casos)');
    el.append(wrap, t);
  });

  const qs = new URLSearchParams(location.search);
  if (['hex', 'circ'].includes(qs.get('mapa'))) estado.modo = qs.get('mapa');
  if (['Rojo', 'Amarillo', 'Verde'].includes(qs.get('triage'))) estado.triage = qs.get('triage');
  document.querySelectorAll('#mapa-card .hz-seg').forEach((seg) => {
    seg.querySelectorAll('button').forEach((b) => b.classList.toggle('on', b.dataset.v === estado[seg.dataset.group]));
    seg.addEventListener('click', (ev) => {
      const btn = ev.target.closest('button'); if (!btn) return;
      seg.querySelectorAll('button').forEach((b) => b.classList.toggle('on', b === btn));
      estado[seg.dataset.group] = btn.dataset.v;
      dash.draw('mapa'); dash.draw('mapaleyenda');
    });
  });
})();
