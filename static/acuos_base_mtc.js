/* AcuOS — Base de Conhecimento MTC (interatividade offline) */
(function () {
  'use strict';

  var SVG_NS = 'http://www.w3.org/2000/svg';

  function norm(s) {
    return String(s || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
  }
  function esc(s) {
    return String(s || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function svgEl(tag, attrs, text) {
    var el = document.createElementNS(SVG_NS, tag);
    if (attrs) Object.keys(attrs).forEach(function (k) { el.setAttribute(k, String(attrs[k])); });
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  }
  function readJson(id, fb) {
    var el = document.getElementById(id);
    if (!el) return fb;
    try { return JSON.parse(el.textContent || ''); } catch (e) { return fb; }
  }

  var PONTOS = readJson('kbPontosData', []);
  var LATERAL = readJson('kbLateralData', []);
  var CABECA = readJson('kbCabecaData', []);
  var DISTAL = readJson('kbDistalData', []);
  var ELEMENTOS = readJson('kbElementosData', []);
  var AUR_PONTOS = readJson('kbAurPontosData', []);
  var AUR_CORES = readJson('kbAurCoresData', {});
  var AUR_ZONAS = readJson('kbAurZonasData', []);
  var AUR_PROTS = readJson('kbAurProtData', []);

  var BY_COD = {};
  PONTOS.forEach(function (p) { BY_COD[p.codigo] = p; });

  var selectedCod = null;

  // ===================== ABA 1: MAPAS MULTI-ÂNGULO =====================
  var mapMer = document.getElementById('kbMapMeridiano');
  var mapElem = document.getElementById('kbMapElemento');
  var mapBusca = document.getElementById('kbMapBusca');
  var mapGest = document.getElementById('kbMapGestacao');
  var ptsVisEl = document.getElementById('kbPtsVisiveis');
  var pointDetailEl = document.getElementById('kbPointDetail');

  function matchMapFilter(p) {
    if (!p) return false;
    if (mapMer && mapMer.value && p.meridiano !== mapMer.value) return false;
    if (mapElem && mapElem.value && p.elemento !== mapElem.value) return false;
    if (mapGest && mapGest.checked && !p.cautela_gestacao) return false;
    var q = norm(mapBusca ? mapBusca.value : '');
    if (q) {
      var hay = norm([p.codigo, p.intl, p.nome, p.meridiano, p.categoria, p.indicacoes, p.acoes].concat(p.aliases || []).join(' '));
      if (hay.indexOf(q) === -1) return false;
    }
    return true;
  }

  function hasActiveMapFilter() {
    return !!((mapMer && mapMer.value) || (mapElem && mapElem.value) || (mapGest && mapGest.checked) || (mapBusca && mapBusca.value.trim()));
  }

  function showPointDetail(cod) {
    var p = BY_COD[cod];
    if (!p || !pointDetailEl) return;
    selectedCod = cod;
    var intlTxt = p.intl && p.intl !== p.codigo ? ' / ' + esc(p.intl) : '';
    var gestBadge = p.cautela_gestacao ? '<span class="badge bg-danger ms-1">⚠ Cautela gestação</span>' : '';
    pointDetailEl.innerHTML =
      '<div class="d-flex align-items-center flex-wrap gap-1 mb-1">' +
        '<span class="fs-5 fw-bold" style="color:' + esc(p.cor) + '">' + esc(p.codigo) + '</span>' +
        '<span class="text-muted fw-semibold">' + intlTxt + '</span>' +
        gestBadge +
      '</div>' +
      '<div class="fw-semibold mb-1">' + esc(p.nome) + '</div>' +
      '<div class="d-flex flex-wrap gap-1 mb-2">' +
        '<span class="badge bg-body-secondary text-body-secondary">' + esc(p.meridiano) + '</span>' +
        '<span class="badge" style="background:' + esc(p.cor) + ';color:#fff">' + esc(p.elemento) + '</span>' +
        '<span class="badge border text-body-secondary">' + esc(p.categoria) + '</span>' +
      '</div>' +
      '<div class="mb-2"><strong>Localização:</strong><br>' + esc(p.localizacao) + '</div>' +
      '<div class="mb-2"><strong>Punção:</strong><br>' + esc(p.puncao) + '</div>' +
      '<div class="mb-2"><strong>Ações (MTC):</strong><br>' + esc(p.acoes) + '</div>' +
      '<div class="mb-2"><strong>Principais indicações:</strong><br>' + esc(p.indicacoes) + '</div>' +
      '<div class="rounded p-2 ' + (p.cautela_gestacao ? 'bg-danger-subtle text-danger-emphasis border border-danger-subtle' : 'bg-body-tertiary text-muted') + '">' +
        '<strong>Cautelas:</strong> ' + esc(p.cautelas) +
      '</div>';
    renderAllMaps();
  }

  function drawPin(layer, p, x, y, matched, isSel, filtering, rBase) {
    var g = svgEl('g', { class: 'kb-pin' + (isSel ? ' is-selected' : '') + (filtering && !matched ? ' is-dimmed' : '') });
    if (isSel) {
      g.appendChild(svgEl('circle', { cx: x, cy: y, r: rBase + 5, fill: p.cor, 'fill-opacity': 0.25 }));
    }
    if (p.cautela_gestacao && (!filtering || matched)) {
      g.appendChild(svgEl('circle', { cx: x, cy: y, r: rBase + 3, fill: 'none', stroke: '#dc2626', 'stroke-width': 1.3, 'stroke-dasharray': '2,2' }));
    }
    g.appendChild(svgEl('circle', {
      cx: x, cy: y, r: isSel ? rBase + 1.5 : rBase,
      fill: p.cor, stroke: '#ffffff', 'stroke-width': isSel ? 1.8 : 1.1,
    }));
    if (isSel || (filtering && matched)) {
      var lbl = p.codigo;
      var w = Math.max(24, lbl.length * 5.6 + 8);
      var lx = x > 180 ? x - w - 6 : x + 6;
      if (layer.ownerSVGElement && layer.ownerSVGElement.viewBox.baseVal.width <= 240) {
        lx = Math.max(2, Math.min(240 - w - 2, x > 130 ? x - w - 6 : x + 6));
      }
      g.appendChild(svgEl('rect', { x: lx, y: y - 7, width: w, height: 13, rx: 3, fill: p.cor, opacity: 0.94 }));
      g.appendChild(svgEl('text', { x: lx + w / 2, y: y + 2.5, 'text-anchor': 'middle', fill: '#fff', 'font-size': 8.2, 'font-weight': 700, 'font-family': 'system-ui,sans-serif' }, lbl));
    }
    g.appendChild(svgEl('title', null, p.codigo + ' — ' + p.nome + ' (' + p.categoria + ')'));
    g.addEventListener('click', function () { showPointDetail(p.codigo); });
    layer.appendChild(g);
  }

  function renderAllMaps() {
    var filtering = hasActiveMapFilter();
    var matchedCount = 0;
    PONTOS.forEach(function (p) { if (matchMapFilter(p)) matchedCount += 1; });
    if (ptsVisEl) ptsVisEl.textContent = filtering ? (matchedCount + ' filtrados') : (PONTOS.length + ' pontos');

    // Anterior e Posterior
    ['anterior', 'posterior'].forEach(function (vista) {
      var svg = document.getElementById(vista === 'anterior' ? 'kbSvgAnterior' : 'kbSvgPosterior');
      if (!svg) return;
      var layer = svg.querySelector('.kb-pins-layer');
      layer.innerHTML = '';
      PONTOS.filter(function (p) { return p.vista === vista; }).forEach(function (p) {
        var m = matchMapFilter(p);
        var isSel = selectedCod === p.codigo;
        drawPin(layer, p, p.x, p.y, m, isSel, filtering, 4.1);
      });
    });

    // Lateral, Cabeça e Mão/Pé
    [
      { id: 'kbSvgLateral', list: LATERAL, r: 4.5 },
      { id: 'kbSvgCabeca', list: CABECA, r: 4.8 },
      { id: 'kbSvgDistal', list: DISTAL, r: 4.8 },
    ].forEach(function (cfg) {
      var svg = document.getElementById(cfg.id);
      if (!svg) return;
      var layer = svg.querySelector('.kb-pins-layer');
      layer.innerHTML = '';
      cfg.list.forEach(function (entry) {
        var p = BY_COD[entry.codigo];
        if (!p) return;
        drawPin(layer, p, entry.x, entry.y, matchMapFilter(p), selectedCod === p.codigo, filtering, cfg.r);
      });
    });
  }

  // Botões de filtro por ângulo
  document.querySelectorAll('#kbAngleBtns button').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var ang = btn.dataset.angle;
      document.querySelectorAll('#kbAngleBtns button').forEach(function (b) { b.classList.toggle('active', b === btn); });
      document.querySelectorAll('.kb-angle-card').forEach(function (card) {
        var show = ang === 'todos' || card.dataset.angle === ang;
        card.classList.toggle('d-none', !show);
        if (ang !== 'todos' && show) {
          card.classList.remove('col-md-4', 'col-md-6', 'col-6');
          card.classList.add('col-12', 'kb-angle-solo');
        } else {
          card.classList.remove('kb-angle-solo', 'col-12');
          if (card.dataset.angle === 'cabeca' || card.dataset.angle === 'distal') {
            card.classList.add('col-12', 'col-md-6');
          } else {
            card.classList.add('col-6', 'col-md-4');
          }
        }
      });
    });
  });

  [mapMer, mapElem, mapGest].forEach(function (el) { if (el) el.addEventListener('change', renderAllMaps); });
  if (mapBusca) mapBusca.addEventListener('input', renderAllMaps);
  document.querySelectorAll('.kb-quick-pt').forEach(function (b) {
    b.addEventListener('click', function () { showPointDetail(b.dataset.cod); });
  });

  // ===================== ABA 2: LISTA COMPLETA DE PONTOS =====================
  var tblBusca = document.getElementById('kbTblBusca');
  var tblMer = document.getElementById('kbTblMeridiano');
  var tblElem = document.getElementById('kbTblElemento');
  var tblGest = document.getElementById('kbTblGestacao');
  var tblBody = document.getElementById('kbTblBody');
  var tblCount = document.getElementById('kbTblCount');

  function renderTabela() {
    if (!tblBody) return;
    var q = norm(tblBusca ? tblBusca.value : '');
    var mer = tblMer ? tblMer.value : '';
    var el = tblElem ? tblElem.value : '';
    var onlyG = !!(tblGest && tblGest.checked);

    var filtered = PONTOS.filter(function (p) {
      if (mer && p.meridiano !== mer) return false;
      if (el && p.elemento !== el) return false;
      if (onlyG && !p.cautela_gestacao) return false;
      if (q) {
        var hay = norm([p.codigo, p.intl, p.nome, p.meridiano, p.categoria, p.indicacoes, p.acoes, p.localizacao].concat(p.aliases || []).join(' '));
        if (hay.indexOf(q) === -1) return false;
      }
      return true;
    });

    if (tblCount) tblCount.textContent = filtered.length;
    tblBody.innerHTML = '';
    if (!filtered.length) {
      tblBody.innerHTML = '<tr><td colspan="6" class="text-center text-muted py-3">Nenhum ponto encontrado com esses filtros.</td></tr>';
      return;
    }

    filtered.forEach(function (p) {
      var tr = document.createElement('tr');
      var intl = p.intl && p.intl !== p.codigo ? ' <span class="text-muted">/' + esc(p.intl) + '</span>' : '';
      var gest = p.cautela_gestacao ? ' <span class="badge bg-danger-subtle text-danger" title="Cautela gestação">⚠</span>' : '';
      tr.innerHTML =
        '<td class="text-nowrap fw-semibold"><span class="mapa-leg-dot" style="background:' + esc(p.cor) + '"></span>' + esc(p.codigo) + intl + gest + '</td>' +
        '<td>' + esc(p.nome) + '<div class="d-lg-none text-muted" style="font-size:.7rem">' + esc(p.meridiano) + '</div></td>' +
        '<td class="d-none d-lg-table-cell"><span class="text-muted">' + esc(p.meridiano) + '</span> <span class="badge" style="background:' + esc(p.cor) + ';color:#fff;font-size:.65rem">' + esc(p.elemento) + '</span></td>' +
        '<td class="d-none d-md-table-cell"><span class="badge bg-body-secondary text-body-secondary fw-normal">' + esc(p.categoria) + '</span></td>' +
        '<td class="text-muted">' + esc(p.indicacoes) + '</td>' +
        '<td class="text-end"><button type="button" class="btn btn-sm btn-outline-primary py-0 kb-ver-mapa" data-cod="' + esc(p.codigo) + '" data-vista="' + esc(p.vista) + '">🗺️ Mapa</button></td>';
      tblBody.appendChild(tr);
    });

    tblBody.querySelectorAll('.kb-ver-mapa').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var tabBtn = document.querySelector('#tabsBaseMtc [data-bs-target="#tab-mapas"]');
        if (tabBtn && window.bootstrap) new bootstrap.Tab(tabBtn).show();
        var angBtn = document.querySelector('#kbAngleBtns [data-angle="todos"]');
        if (angBtn) angBtn.click();
        showPointDetail(btn.dataset.cod);
      });
    });
  }

  [tblMer, tblElem, tblGest].forEach(function (el) { if (el) el.addEventListener('change', renderTabela); });
  if (tblBusca) tblBusca.addEventListener('input', renderTabela);

  // ===================== ABA 3: CINCO ELEMENTOS =====================
  var elemNodesG = document.getElementById('kbElemNodes');
  var elemDetail = document.getElementById('kbElemDetail');
  var elemById = {};
  ELEMENTOS.forEach(function (e) { elemById[e.id] = e; });
  var selElemId = 'madeira';

  function renderElementos() {
    if (!elemNodesG || !elemDetail) return;
    elemNodesG.innerHTML = '';
    ELEMENTOS.forEach(function (e) {
      var active = e.id === selElemId;
      var g = svgEl('g', { style: 'cursor:pointer' });
      if (active) {
        g.appendChild(svgEl('circle', { cx: e.cx, cy: e.cy, r: 44, fill: e.cor, 'fill-opacity': 0.16 }));
      }
      g.appendChild(svgEl('circle', {
        cx: e.cx, cy: e.cy, r: active ? 38 : 34,
        fill: e.cor, stroke: '#ffffff', 'stroke-width': active ? 3.5 : 2,
      }));
      g.appendChild(svgEl('text', { x: e.cx, y: e.cy - 2, 'text-anchor': 'middle', fill: '#fff', 'font-size': 13, 'font-weight': 700 }, e.nome));
      g.appendChild(svgEl('text', { x: e.cx, y: e.cy + 13, 'text-anchor': 'middle', fill: 'rgba(255,255,255,0.9)', 'font-size': 8.5 }, e.estacao.split(' ')[0]));
      g.addEventListener('click', function () { selElemId = e.id; renderElementos(); });
      elemNodesG.appendChild(g);
    });

    var e = elemById[selElemId];
    if (!e) return;
    var mae = elemById[e.gerado_por];
    var filho = elemById[e.gera];
    var neto = elemById[e.controla];
    var avo = elemById[e.controlado_por];
    elemDetail.innerHTML =
      '<div class="d-flex align-items-center gap-2 mb-2">' +
        '<span class="badge fs-6" style="background:' + esc(e.cor) + ';color:#fff">' + esc(e.nome) + '</span>' +
        '<span class="small text-muted">' + esc(e.estacao) + ' · Clima: ' + esc(e.clima) + ' · Sabor: ' + esc(e.sabor) + '</span>' +
      '</div>' +
      '<div class="row g-2 small mb-2">' +
        '<div class="col-sm-6"><div class="border rounded p-2"><strong>Órgãos:</strong> ' + esc(e.zang) + ' / ' + esc(e.fu) + '</div></div>' +
        '<div class="col-sm-6"><div class="border rounded p-2"><strong>Emoção:</strong> ' + esc(e.emocao) + '</div></div>' +
        '<div class="col-sm-6"><div class="border rounded p-2"><strong>Sentido / Tecido:</strong> ' + esc(e.sentido) + ' · ' + esc(e.tecido) + '</div></div>' +
        '<div class="col-sm-6"><div class="border rounded p-2"><strong>Virtude / Pico:</strong> ' + esc(e.virtude) + '<br><span class="text-muted">' + esc(e.hora) + '</span></div></div>' +
      '</div>' +
      '<div class="d-flex flex-wrap gap-2 small mb-2">' +
        '<span class="badge bg-success-subtle text-success-emphasis border border-success-subtle">Mãe (nutre): ' + esc(mae ? mae.nome : '') + '</span>' +
        '<span class="badge bg-primary-subtle text-primary-emphasis border border-primary-subtle">Filho (gera): ' + esc(filho ? filho.nome : '') + '</span>' +
        '<span class="badge bg-warning-subtle text-warning-emphasis border border-warning-subtle">Controla: ' + esc(neto ? neto.nome : '') + '</span>' +
        '<span class="badge bg-secondary-subtle text-secondary-emphasis border">Controlado por: ' + esc(avo ? avo.nome : '') + '</span>' +
      '</div>' +
      '<div class="small mb-1"><strong>Sinais de excesso:</strong> ' + esc(e.excesso) + '</div>' +
      '<div class="small mb-2"><strong>Sinais de deficiência:</strong> ' + esc(e.deficiencia) + '</div>' +
      '<div class="small bg-body-tertiary rounded p-2"><strong>Pontos-chave:</strong> ' + esc(e.pontos_chave) + '</div>';
  }

  // ===================== ABA 5: AURICULOTERAPIA =====================
  var aurPinsLayer = document.getElementById('kbAurPinsLayer');
  var aurZonasLayer = document.getElementById('kbAurZonasLayer');
  var aurDetail = document.getElementById('kbAurDetail');
  var aurZonasToggle = document.getElementById('kbAurZonasToggle');
  var aurLimparProt = document.getElementById('kbAurLimparProt');
  var aurGrupo = '';
  var aurSelId = null;
  var aurProtIds = null; // Array de IDs ou null

  function renderAuriculo() {
    if (!aurPinsLayer) return;
    aurPinsLayer.innerHTML = '';

    AUR_PONTOS.forEach(function (p) {
      var cor = AUR_CORES[p.grupo] || '#475569';
      var isSel = aurSelId === p.id;
      var inProt = aurProtIds ? aurProtIds.indexOf(p.id) !== -1 : true;
      var inGrupo = aurGrupo ? p.grupo === aurGrupo : true;
      var ativo = inProt && inGrupo;
      var dim = (aurProtIds || aurGrupo) && !ativo;

      var g = svgEl('g', { class: 'kb-pin' + (isSel ? ' is-selected' : '') + (dim ? ' is-dimmed' : '') });
      if (isSel || (aurProtIds && ativo)) {
        g.appendChild(svgEl('circle', { cx: p.x, cy: p.y, r: isSel ? 12 : 10, fill: cor, 'fill-opacity': 0.24 }));
      }
      g.appendChild(svgEl('circle', {
        cx: p.x, cy: p.y, r: isSel ? 7.2 : (aurProtIds && ativo ? 6.4 : 5.2),
        fill: cor, stroke: '#fff', 'stroke-width': isSel ? 2 : 1.2,
      }));
      if (isSel || (aurProtIds && ativo)) {
        var lbl = p.nome;
        var w = Math.max(38, lbl.length * 5.2 + 8);
        var lx = p.x > 195 ? p.x - w - 8 : p.x + 8;
        lx = Math.max(3, Math.min(357 - w, lx));
        g.appendChild(svgEl('rect', { x: lx, y: p.y - 7.5, width: w, height: 14, rx: 4, fill: cor, opacity: 0.94 }));
        g.appendChild(svgEl('text', { x: lx + w / 2, y: p.y + 2.8, 'text-anchor': 'middle', fill: '#fff', 'font-size': 8.3, 'font-weight': 700 }, lbl));
      }
      g.appendChild(svgEl('title', null, p.nome + ' (' + p.zona + ')'));
      g.addEventListener('click', function () {
        aurSelId = p.id;
        showAurDetail(p);
        renderAuriculo();
      });
      aurPinsLayer.appendChild(g);
    });
  }

  function showAurDetail(p) {
    if (!aurDetail) return;
    var cor = AUR_CORES[p.grupo] || '#475569';
    var caut = p.cautela ? '<div class="rounded p-2 mt-2 bg-danger-subtle text-danger-emphasis border border-danger-subtle small"><strong>Cautela:</strong> ' + esc(p.cautela) + '</div>' : '';
    aurDetail.innerHTML =
      '<div class="d-flex align-items-center gap-2 mb-1">' +
        '<span class="mapa-leg-dot" style="background:' + esc(cor) + ';width:12px;height:12px"></span>' +
        '<h6 class="mb-0">' + esc(p.nome) + '</h6>' +
        '<span class="badge bg-body-secondary text-body-secondary ms-auto">' + esc(p.zona) + '</span>' +
      '</div>' +
      '<div class="small mb-1"><strong>Função:</strong> ' + esc(p.funcao) + '</div>' +
      '<div class="small"><strong>Indicações:</strong> ' + esc(p.indicacoes) + '</div>' +
      caut;
  }

  if (aurZonasLayer) {
    AUR_ZONAS.forEach(function (z) {
      var w = z.texto.length * 5.2 + 8;
      aurZonasLayer.appendChild(svgEl('rect', { x: z.x - w / 2, y: z.y - 8, width: w, height: 14, rx: 3, fill: 'rgba(15,23,42,0.72)' }));
      aurZonasLayer.appendChild(svgEl('text', { x: z.x, y: z.y + 2, 'text-anchor': 'middle', fill: '#f8fafc', 'font-size': 8.2, 'font-weight': 600 }, z.texto));
    });
  }
  if (aurZonasToggle && aurZonasLayer) {
    aurZonasToggle.addEventListener('change', function () {
      aurZonasLayer.classList.toggle('d-none', !aurZonasToggle.checked);
    });
  }
  document.querySelectorAll('.kb-aur-filter').forEach(function (btn) {
    btn.addEventListener('click', function () {
      aurGrupo = btn.dataset.grupo || '';
      aurProtIds = null;
      if (aurLimparProt) aurLimparProt.classList.add('d-none');
      document.querySelectorAll('.kb-aur-filter').forEach(function (b) { b.classList.toggle('active', b === btn); });
      renderAuriculo();
    });
  });
  document.querySelectorAll('.kb-aur-prot-btn').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var prot = AUR_PROTS.find(function (x) { return x.id === btn.dataset.prot; });
      if (!prot) return;
      aurGrupo = '';
      aurProtIds = prot.pontos.slice();
      aurSelId = null;
      document.querySelectorAll('.kb-aur-filter').forEach(function (b) { b.classList.toggle('active', b.dataset.grupo === ''); });
      if (aurLimparProt) aurLimparProt.classList.remove('d-none');
      if (aurDetail) {
        aurDetail.innerHTML =
          '<h6 class="mb-1">⭐ Protocolo: ' + esc(prot.nome) + '</h6>' +
          '<div class="small text-muted mb-1">' + esc(prot.obs) + '</div>' +
          '<div class="small"><strong>Pontos destacados (' + prot.pontos.length + '):</strong> ' +
            prot.pontos.map(function (id) {
              var pp = AUR_PONTOS.find(function (x) { return x.id === id; });
              return pp ? esc(pp.nome) : esc(id);
            }).join(' · ') +
          '</div>';
      }
      renderAuriculo();
    });
  });
  if (aurLimparProt) {
    aurLimparProt.addEventListener('click', function () {
      aurProtIds = null;
      aurLimparProt.classList.add('d-none');
      renderAuriculo();
    });
  }

  // Persistência da aba na URL (#tab-...)
  document.querySelectorAll('#tabsBaseMtc [data-bs-toggle="tab"]').forEach(function (b) {
    b.addEventListener('shown.bs.tab', function (ev) {
      var alvo = ev.target.getAttribute('data-bs-target') || '';
      if (alvo) history.replaceState(null, '', alvo);
    });
  });
  if (location.hash && location.hash.indexOf('#tab-') === 0) {
    var btnHash = document.querySelector('#tabsBaseMtc [data-bs-target="' + location.hash + '"]');
    if (btnHash && window.bootstrap) new bootstrap.Tab(btnHash).show();
  }

  // Render inicial
  renderAllMaps();
  renderTabela();
  renderElementos();
  renderAuriculo();
})();
