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
  function copyText(txt, btn) {
    var orig = btn ? btn.textContent : '';
    function done() {
      if (!btn) return;
      btn.textContent = '✓ Copiado';
      setTimeout(function () { btn.textContent = orig; }, 1400);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(done).catch(function () { fallbackCopy(txt); done(); });
    } else {
      fallbackCopy(txt);
      done();
    }
  }
  function fallbackCopy(txt) {
    var ta = document.createElement('textarea');
    ta.value = txt;
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand('copy'); } catch (e) {}
    document.body.removeChild(ta);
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
  var INIT = readJson('kbInitData', {});

  var BY_COD = {};
  PONTOS.forEach(function (p) { BY_COD[p.codigo] = p; });

  var selectedCod = null;

  // Navegar para a aba Mapas e destacar um ponto
  function jumpToPoint(cod) {
    var alvo = String(cod || '').trim().toUpperCase();
    if (!BY_COD[alvo]) return;
    var tabBtn = document.querySelector('#tabsBaseMtc [data-bs-target="#tab-mapas"]');
    if (tabBtn && window.bootstrap) new bootstrap.Tab(tabBtn).show();
    var angBtn = document.querySelector('#kbAngleBtns [data-angle="todos"]');
    if (angBtn) angBtn.click();
    showPointDetail(alvo);
    var card = document.getElementById('kbPointCard');
    if (card && window.innerWidth < 992) card.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }

  // ===================== ABA 1: MAPAS MULTI-ÂNGULO =====================
  var mapMer = document.getElementById('kbMapMeridiano');
  var mapElem = document.getElementById('kbMapElemento');
  var mapBusca = document.getElementById('kbMapBusca');
  var mapGest = document.getElementById('kbMapGestacao');
  var mapLimpar = document.getElementById('kbMapLimpar');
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
    var prots = p.protocolos_relacionados || [];
    var protsHtml = '';
    if (prots.length) {
      protsHtml =
        '<div class="mt-2 pt-2 border-top">' +
          '<div class="fw-semibold mb-1">📚 Protocolos que usam ' + esc(p.codigo) + ' (' + prots.length + '):</div>' +
          '<div class="d-flex flex-wrap gap-1">' +
            prots.slice(0, 8).map(function (pr) {
              return '<a href="/prontuario/protocolos/?aba=sistemicos&q=' + encodeURIComponent(p.codigo) + '" class="badge bg-body-secondary text-body text-decoration-none border fw-normal" title="' + esc(pr.categoria) + '">' + esc(pr.nome) + '</a>';
            }).join('') +
            (prots.length > 8 ? '<a href="/prontuario/protocolos/?aba=sistemicos&q=' + encodeURIComponent(p.codigo) + '" class="badge bg-primary text-white text-decoration-none">ver todos (' + prots.length + ')</a>' : '') +
          '</div>' +
        '</div>';
    }
    var fichaBadge = p.tem_ficha_completa
      ? '<span class="badge bg-success-subtle text-success border border-success-subtle">ficha completa</span>'
      : '<span class="badge bg-body-secondary text-body-secondary">resumo do atlas</span>';

    pointDetailEl.innerHTML =
      '<div class="d-flex align-items-center justify-content-between gap-2 mb-1">' +
        '<div class="d-flex align-items-center flex-wrap gap-1">' +
          '<span class="fs-5 fw-bold" style="color:' + esc(p.cor) + '">' + esc(p.codigo) + '</span>' +
          '<span class="text-muted fw-semibold">' + intlTxt + '</span>' +
          gestBadge +
        '</div>' +
        '<button type="button" class="btn btn-sm btn-outline-secondary py-0 text-nowrap" id="kbBtnCopyPt">📋 Copiar</button>' +
      '</div>' +
      '<div class="fw-semibold mb-1">' + esc(p.nome) + '</div>' +
      '<div class="d-flex flex-wrap gap-1 mb-2">' +
        '<span class="badge bg-body-secondary text-body-secondary">' + esc(p.meridiano) + '</span>' +
        '<span class="badge" style="background:' + esc(p.cor) + ';color:#fff">' + esc(p.elemento) + '</span>' +
        '<span class="badge border text-body-secondary">' + esc(p.categoria) + '</span>' +
        fichaBadge +
      '</div>' +
      '<div class="mb-2"><strong>Localização:</strong><br>' + esc(p.localizacao) + '</div>' +
      '<div class="mb-2"><strong>Punção:</strong><br>' + esc(p.puncao) + '</div>' +
      '<div class="mb-2"><strong>Ações (MTC):</strong><br>' + esc(p.acoes) + '</div>' +
      '<div class="mb-2"><strong>Principais indicações:</strong><br>' + esc(p.indicacoes) + '</div>' +
      '<div class="rounded p-2 ' + (p.cautela_gestacao ? 'bg-danger-subtle text-danger-emphasis border border-danger-subtle' : 'bg-body-tertiary text-muted') + '">' +
        '<strong>Cautelas:</strong> ' + esc(p.cautelas) +
      '</div>' +
      protsHtml;

    var btnCopy = document.getElementById('kbBtnCopyPt');
    if (btnCopy) {
      btnCopy.addEventListener('click', function () {
        copyText(p.codigo + ' (' + p.nome + ')', btnCopy);
      });
    }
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
    if (mapLimpar) mapLimpar.classList.toggle('d-none', !filtering);
    var matchedCount = 0;
    PONTOS.forEach(function (p) { if (matchMapFilter(p)) matchedCount += 1; });
    if (ptsVisEl) ptsVisEl.textContent = filtering ? (matchedCount + ' filtrados') : (PONTOS.length + ' pontos');

    ['anterior', 'posterior'].forEach(function (vista) {
      var svg = document.getElementById(vista === 'anterior' ? 'kbSvgAnterior' : 'kbSvgPosterior');
      if (!svg) return;
      var layer = svg.querySelector('.kb-pins-layer');
      layer.innerHTML = '';
      PONTOS.filter(function (p) { return p.vista === vista; }).forEach(function (p) {
        drawPin(layer, p, p.x, p.y, matchMapFilter(p), selectedCod === p.codigo, filtering, 4.1);
      });
    });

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
  if (mapLimpar) {
    mapLimpar.addEventListener('click', function () {
      if (mapMer) mapMer.value = '';
      if (mapElem) mapElem.value = '';
      if (mapGest) mapGest.checked = false;
      if (mapBusca) mapBusca.value = '';
      renderAllMaps();
    });
  }
  document.querySelectorAll('.kb-quick-pt').forEach(function (b) {
    b.addEventListener('click', function () { showPointDetail(b.dataset.cod); });
  });

  // ===================== ABA 2: LISTA COMPLETA DE PONTOS (COM EXPANSÃO INLINE) =====================
  var tblBusca = document.getElementById('kbTblBusca');
  var tblMer = document.getElementById('kbTblMeridiano');
  var tblElem = document.getElementById('kbTblElemento');
  var tblGest = document.getElementById('kbTblGestacao');
  var tblSoComp = document.getElementById('kbTblSoCompletas');
  var tblLimpar = document.getElementById('kbTblLimpar');
  var tblBody = document.getElementById('kbTblBody');
  var tblCount = document.getElementById('kbTblCount');
  var expandedCod = null;

  function renderTabela() {
    if (!tblBody) return;
    var q = norm(tblBusca ? tblBusca.value : '');
    var mer = tblMer ? tblMer.value : '';
    var el = tblElem ? tblElem.value : '';
    var onlyG = !!(tblGest && tblGest.checked);
    var onlyC = !!(tblSoComp && tblSoComp.checked);
    if (tblLimpar) tblLimpar.classList.toggle('d-none', !(q || mer || el || onlyG || onlyC));

    var filtered = PONTOS.filter(function (p) {
      if (mer && p.meridiano !== mer) return false;
      if (el && p.elemento !== el) return false;
      if (onlyG && !p.cautela_gestacao) return false;
      if (onlyC && !p.tem_ficha_completa) return false;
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
      tr.className = 'kb-row-click';
      var intl = p.intl && p.intl !== p.codigo ? ' <span class="text-muted">/' + esc(p.intl) + '</span>' : '';
      var gest = p.cautela_gestacao ? ' <span class="badge bg-danger-subtle text-danger" title="Cautela gestação">⚠</span>' : '';
      tr.innerHTML =
        '<td class="text-nowrap fw-semibold"><span class="mapa-leg-dot" style="background:' + esc(p.cor) + '"></span>' + esc(p.codigo) + intl + gest + '</td>' +
        '<td>' + esc(p.nome) + '<div class="d-lg-none text-muted" style="font-size:.7rem">' + esc(p.meridiano) + '</div></td>' +
        '<td class="d-none d-lg-table-cell"><span class="text-muted">' + esc(p.meridiano) + '</span> <span class="badge" style="background:' + esc(p.cor) + ';color:#fff;font-size:.65rem">' + esc(p.elemento) + '</span></td>' +
        '<td class="d-none d-md-table-cell"><span class="badge bg-body-secondary text-body-secondary fw-normal">' + esc(p.categoria) + '</span></td>' +
        '<td class="text-muted">' + esc(p.indicacoes) + '</td>' +
        '<td class="text-end"><button type="button" class="btn btn-sm btn-outline-primary py-0 kb-ver-mapa" data-cod="' + esc(p.codigo) + '">🗺️ Mapa</button></td>';
      tr.addEventListener('click', function (ev) {
        if (ev.target.closest('.kb-ver-mapa')) return;
        expandedCod = expandedCod === p.codigo ? null : p.codigo;
        renderTabela();
      });
      tblBody.appendChild(tr);

      if (expandedCod === p.codigo) {
        var trExp = document.createElement('tr');
        trExp.className = 'kb-row-expand';
        var prots = p.protocolos_relacionados || [];
        var protHtml = prots.length
          ? '<div class="mt-2"><strong>Protocolos relacionados:</strong> ' +
            prots.slice(0, 6).map(function (pr) {
              return '<a href="/prontuario/protocolos/?aba=sistemicos&q=' + encodeURIComponent(p.codigo) + '" class="badge bg-body text-body border text-decoration-none fw-normal me-1">' + esc(pr.nome) + '</a>';
            }).join('') + '</div>'
          : '';
        trExp.innerHTML =
          '<td colspan="6">' +
            '<div class="row g-2 small">' +
              '<div class="col-md-6"><strong>Localização:</strong> ' + esc(p.localizacao) + '</div>' +
              '<div class="col-md-6"><strong>Punção:</strong> ' + esc(p.puncao) + '</div>' +
              '<div class="col-md-6"><strong>Ações MTC:</strong> ' + esc(p.acoes) + '</div>' +
              '<div class="col-md-6"><strong>Cautelas:</strong> ' + esc(p.cautelas) + '</div>' +
            '</div>' +
            protHtml +
          '</td>';
        tblBody.appendChild(trExp);
      }
    });

    tblBody.querySelectorAll('.kb-ver-mapa').forEach(function (btn) {
      btn.addEventListener('click', function (ev) {
        ev.stopPropagation();
        jumpToPoint(btn.dataset.cod);
      });
    });
  }

  [tblMer, tblElem, tblGest, tblSoComp].forEach(function (el) { if (el) el.addEventListener('change', renderTabela); });
  if (tblBusca) tblBusca.addEventListener('input', renderTabela);
  if (tblLimpar) {
    tblLimpar.addEventListener('click', function () {
      if (tblBusca) tblBusca.value = '';
      if (tblMer) tblMer.value = '';
      if (tblElem) tblElem.value = '';
      if (tblGest) tblGest.checked = false;
      if (tblSoComp) tblSoComp.checked = false;
      renderTabela();
    });
  }

  // ===================== ABA 3: CINCO ELEMENTOS =====================
  var elemNodesG = document.getElementById('kbElemNodes');
  var elemDetail = document.getElementById('kbElemDetail');
  var elemById = {};
  ELEMENTOS.forEach(function (e) { elemById[e.id] = e; });
  var selElemId = 'madeira';

  function linkifyPontosChave(txt) {
    return esc(txt).replace(/\b((?:VG|VC|VB|BP|CS|ID|IG|TA|E|B|R|C|P|F)\d{1,2})\b/g, function (m) {
      if (BY_COD[m]) {
        return '<a href="#tab-mapas" class="prot-pt-chip kb-jump-pt py-0 px-1" style="font-size:.72rem" data-cod="' + m + '">' + m + '</a>';
      }
      return m;
    });
  }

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
      '<div class="small bg-body-tertiary rounded p-2"><strong>Pontos-chave (clique p/ mapa):</strong><br>' + linkifyPontosChave(e.pontos_chave) + '</div>';
  }

  // ===================== ABA 4: RELÓGIO ORGÂNICO (DESTAQUE HORA ATUAL) =====================
  (function destacarRelogio() {
    var tbl = document.getElementById('kbRelogioTable');
    var badge = document.getElementById('kbRelogioNowBadge');
    if (!tbl) return;
    var h = new Date().getHours();
    tbl.querySelectorAll('tbody tr').forEach(function (tr) {
      var m = (tr.dataset.hora || '').match(/(\d{2})h–(\d{2})h/);
      if (!m) return;
      var ini = parseInt(m[1], 10);
      var fim = parseInt(m[2], 10);
      var ativo = ini < fim ? (h >= ini && h < fim) : (h >= ini || h < fim);
      if (ativo) {
        tr.classList.add('kb-relogio-agora');
        var td = tr.children[1];
        if (td) td.insertAdjacentHTML('beforeend', ' <span class="badge bg-success ms-1" style="font-size:.65rem">● Agora</span>');
        if (badge) {
          badge.textContent = 'Agora (' + String(h).padStart(2, '0') + 'h): ' + (td ? td.childNodes[0].textContent.trim() : '');
          badge.classList.remove('d-none');
        }
      }
    });
  })();

  // Delegação global para chips .kb-jump-pt (Teoria Básica + 5 Elementos)
  document.addEventListener('click', function (ev) {
    var link = ev.target.closest('.kb-jump-pt');
    if (!link) return;
    ev.preventDefault();
    jumpToPoint(link.dataset.cod);
  });

  // ===================== ABA 5: AURICULOTERAPIA =====================
  var aurPinsLayer = document.getElementById('kbAurPinsLayer');
  var aurZonasLayer = document.getElementById('kbAurZonasLayer');
  var aurDetail = document.getElementById('kbAurDetail');
  var aurZonasToggle = document.getElementById('kbAurZonasToggle');
  var aurLimparProt = document.getElementById('kbAurLimparProt');
  var aurBusca = document.getElementById('kbAurBusca');
  var aurLimparBusca = document.getElementById('kbAurLimparBusca');
  var aurGrupo = '';
  var aurSelId = null;
  var aurProtIds = null;

  function matchAurBusca(p) {
    var q = norm(aurBusca ? aurBusca.value : '');
    if (!q) return true;
    var hay = norm([p.id, p.nome, p.zona, p.funcao, p.indicacoes, p.cautela || ''].join(' '));
    return hay.indexOf(q) !== -1;
  }

  function renderAuriculo() {
    if (!aurPinsLayer) return;
    var q = norm(aurBusca ? aurBusca.value : '');
    if (aurLimparBusca) aurLimparBusca.classList.toggle('d-none', !q);
    aurPinsLayer.innerHTML = '';

    AUR_PONTOS.forEach(function (p) {
      var cor = AUR_CORES[p.grupo] || '#475569';
      var isSel = aurSelId === p.id;
      var inProt = aurProtIds ? aurProtIds.indexOf(p.id) !== -1 : true;
      var inGrupo = aurGrupo ? p.grupo === aurGrupo : true;
      var inBusca = matchAurBusca(p);
      var ativo = inProt && inGrupo && inBusca;
      var dim = (aurProtIds || aurGrupo || q) && !ativo;

      var g = svgEl('g', { class: 'kb-pin' + (isSel ? ' is-selected' : '') + (dim ? ' is-dimmed' : '') });
      if (isSel || (aurProtIds && ativo) || (q && ativo)) {
        g.appendChild(svgEl('circle', { cx: p.x, cy: p.y, r: isSel ? 12 : 10, fill: cor, 'fill-opacity': 0.24 }));
      }
      g.appendChild(svgEl('circle', {
        cx: p.x, cy: p.y, r: isSel ? 7.2 : ((aurProtIds || q) && ativo ? 6.4 : 5.2),
        fill: cor, stroke: '#fff', 'stroke-width': isSel ? 2 : 1.2,
      }));
      if (isSel || (aurProtIds && ativo) || (q && ativo)) {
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

  function ativarProtAur(protId) {
    var prot = AUR_PROTS.find(function (x) { return x.id === protId; });
    if (!prot) return;
    aurGrupo = '';
    aurProtIds = prot.pontos.slice();
    aurSelId = null;
    if (aurBusca) aurBusca.value = '';
    document.querySelectorAll('.kb-aur-filter').forEach(function (b) { b.classList.toggle('active', b.dataset.grupo === ''); });
    if (aurLimparProt) aurLimparProt.classList.remove('d-none');
    if (aurDetail) {
      aurDetail.innerHTML =
        '<div class="d-flex justify-content-between align-items-start gap-2 mb-1">' +
          '<h6 class="mb-0">⭐ Protocolo: ' + esc(prot.nome) + '</h6>' +
          '<button type="button" class="btn btn-sm btn-outline-secondary py-0 text-nowrap" id="kbAurCopyDet">📋 Copiar</button>' +
        '</div>' +
        '<div class="small text-muted mb-1">' + esc(prot.obs) + '</div>' +
        '<div class="small"><strong>Pontos destacados (' + prot.pontos.length + '):</strong> ' +
          prot.pontos.map(function (id) {
            var pp = AUR_PONTOS.find(function (x) { return x.id === id; });
            return pp ? esc(pp.nome) : esc(id);
          }).join(' · ') +
        '</div>';
      var cb = document.getElementById('kbAurCopyDet');
      if (cb) cb.addEventListener('click', function () { copyText(prot.aur_codes || '', cb); });
    }
    renderAuriculo();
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
  if (aurBusca) aurBusca.addEventListener('input', function () { aurProtIds = null; renderAuriculo(); });
  if (aurLimparBusca) aurLimparBusca.addEventListener('click', function () { if (aurBusca) aurBusca.value = ''; renderAuriculo(); });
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
    btn.addEventListener('click', function () { ativarProtAur(btn.dataset.prot); });
  });
  document.querySelectorAll('.kb-aur-copy-btn').forEach(function (btn) {
    btn.addEventListener('click', function () { copyText(btn.dataset.codes || '', btn); });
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
    window.addEventListener('DOMContentLoaded', function () {
      var btnHash = document.querySelector('#tabsBaseMtc [data-bs-target="' + location.hash + '"]');
      if (btnHash && window.bootstrap) bootstrap.Tab.getOrCreateInstance(btnHash).show();
    });
  }

  // Render inicial + Deep-linking (?ponto=, ?aur=, ?prot=)
  renderAllMaps();
  renderTabela();
  renderElementos();
  renderAuriculo();

  if (INIT.ponto && BY_COD[INIT.ponto]) {
    showPointDetail(INIT.ponto);
  }
  if (INIT.prot) {
    ativarProtAur(INIT.prot);
  } else if (INIT.aur) {
    var ap = AUR_PONTOS.find(function (x) { return x.id === INIT.aur; });
    if (ap) {
      aurSelId = ap.id;
      showAurDetail(ap);
      renderAuriculo();
    }
  }
})();
