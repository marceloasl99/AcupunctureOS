/* AcuOS — Mapa Anatômico Interativo de Pontos MTC (SVG)
 * Sincronizado com o plano gerado por IA, dropdown de seleção, novos pontos
 * personalizados, posicionamento por clique no mapa e salvar/confirmar via AJAX.
 */
(function (global) {
  'use strict';

  var SVG_NS = 'http://www.w3.org/2000/svg';

  function norm(s) {
    return String(s || '')
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .toLowerCase()
      .trim();
  }

  function svgEl(tag, attrs, text) {
    var el = document.createElementNS(SVG_NS, tag);
    if (attrs) {
      Object.keys(attrs).forEach(function (k) {
        el.setAttribute(k, String(attrs[k]));
      });
    }
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  }

  function clone(obj) {
    return JSON.parse(JSON.stringify(obj));
  }

  function readJsonScript(id, fallback) {
    var el = document.getElementById(id);
    if (!el) return fallback;
    try { return JSON.parse(el.textContent || ''); } catch (e) { return fallback; }
  }

  function init() {
    var card = document.getElementById('mapaPontosCard');
    if (!card || card.dataset.init === '1') return;
    card.dataset.init = '1';

    var SAVE_URL = card.dataset.saveUrl || '';
    var CSRF = card.dataset.csrf || '';
    var ATLAS = readJsonScript('mapaAtlasData', []);
    var PLANO_IA = readJsonScript('mapaPlanoIAData', []);
    var INICIAL = readJsonScript('mapaEstadoInicialData', { itens: [], confirmado: false, salvo_em: '', confirmado_em: '' });

    // Controles
    var buscaInp = document.getElementById('mapaBuscaPonto');
    var selectPt = document.getElementById('mapaSelectPonto');
    var selectLat = document.getElementById('mapaLatPonto');
    var btnAddDrop = document.getElementById('btnMapaAddDropdown');
    var listaWrap = document.getElementById('mapaListaPontos');
    var btnCarregarIA = document.getElementById('btnMapaCarregarIA');
    var btnDesmarcarTodos = document.getElementById('btnMapaDesmarcar');
    var btnSalvar = document.getElementById('btnMapaSalvar');
    var btnConfirmar = document.getElementById('btnMapaConfirmar');
    var statusEl = document.getElementById('mapaStatusSave');
    var resumoBadge = document.getElementById('mapaResumoBadge');
    var confirmadoBanner = document.getElementById('mapaConfirmadoBanner');

    // Novo ponto personalizado
    var customNome = document.getElementById('mapaCustomNome');
    var customVista = document.getElementById('mapaCustomVista');
    var customLat = document.getElementById('mapaCustomLat');
    var customTec = document.getElementById('mapaCustomTec');
    var btnCustomPos = document.getElementById('btnMapaCustomPos');
    var btnCustomAdd = document.getElementById('btnMapaCustomAdd');
    var avisoPosicionar = document.getElementById('mapaAvisoPosicionar');
    var btnCancelarPos = document.getElementById('btnMapaCancelarPos');

    // Toggles visuais
    var btnToggleAur = document.getElementById('btnMapaToggleAur');
    var btnToggleGuia = document.getElementById('btnMapaToggleGuia');
    var colAur = document.getElementById('mapaColAuricular');
    var colAurZoom = document.getElementById('mapaColAuricularZoom');

    // Hidden inputs submetidos com #formAtendimento
    var inpPontos = document.getElementById('id_pontos');
    var inpMapaJson = document.getElementById('id_pontos_mapa_json');
    var resumoEvolucao = document.getElementById('pontosResumoEvolucao');
    var resumoCount = document.getElementById('pontosResumoCount');

    var state = {
      itens: Array.isArray(INICIAL.itens) ? clone(INICIAL.itens) : [],
      confirmado: !!INICIAL.confirmado,
      salvo_em: INICIAL.salvo_em || '',
      confirmado_em: INICIAL.confirmado_em || '',
      dirty: false,
      mostrarAur: false,
      mostrarGuia: false,
      posTargetId: null, // id do ponto sendo reposicionado, ou '__custom__'
      customCoords: null, // { vista, x, y }
      seq: 1,
    };

    function autoAur() {
      return state.itens.some(function (it) { return it.aplicado && it.vista === 'auricular'; });
    }

    // ---- Busca no Atlas ----
    function buscarAtlasPorTexto(texto) {
      var raw = String(texto || '').trim();
      if (!raw) return null;
      var n = norm(raw);
      var up = raw.toUpperCase();

      if (n.indexOf('aur-') !== -1 || n.indexOf('auricul') !== -1 || n.indexOf('orelha') !== -1) {
        for (var i = 0; i < ATLAS.length; i++) {
          var pa = ATLAS[i];
          if (pa.vista !== 'auricular') continue;
          var cn = norm(pa.codigo).replace('aur-', '');
          if (cn && n.indexOf(cn) !== -1) return pa;
        }
      }

      for (var j = 0; j < ATLAS.length; j++) {
        var p = ATLAS[j];
        var codes = [p.codigo];
        if (p.intl) codes.push(p.intl);
        (p.aliases || []).forEach(function (al) {
          if (/^[A-Z]{1,3}-?[A-Z0-9.]+$/i.test(al)) codes.push(al);
        });
        for (var c = 0; c < codes.length; c++) {
          var cu = String(codes[c]).toUpperCase();
          if (cu.indexOf('AUR-') === 0) continue;
          var rx = new RegExp('(?<![A-Z0-9])' + cu.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '(?![0-9])');
          if (rx.test(up)) return p;
        }
      }

      for (var k = 0; k < ATLAS.length; k++) {
        var p2 = ATLAS[k];
        if (p2.vista === 'auricular') continue;
        var partes = String(p2.nome || '').split('/').map(norm).filter(function (x) { return x.length >= 4; });
        for (var m = 0; m < partes.length; m++) {
          if (n.indexOf(partes[m]) !== -1) return p2;
        }
      }

      var regioes = [
        [['lombar', 'l1', 'l2', 'l3', 'l4', 'l5', 'sacro', 'ciatic', 'glute'], { vista: 'posterior', x: 100, y: 212, bilateral: true }],
        [['cervic', 'nuca', 'occipit', 'pescoco'], { vista: 'posterior', x: 106, y: 74, bilateral: true }],
        [['toracic', 'dorsal', 'escapul'], { vista: 'posterior', x: 96, y: 136, bilateral: true }],
        [['ombro', 'trapezi', 'deltoid'], { vista: 'posterior', x: 76, y: 102, bilateral: true }],
        [['cabeca', 'frontal', 'temporal', 'cefal', 'face'], { vista: 'anterior', x: 106, y: 40, bilateral: true }],
        [['torax', 'peito', 'esterno'], { vista: 'anterior', x: 104, y: 132, bilateral: true }],
        [['abdom', 'umbig', 'epigast', 'hipogast'], { vista: 'anterior', x: 104, y: 206, bilateral: true }],
        [['cotovel', 'antebraco', 'punho', 'mao', 'dedo'], { vista: 'anterior', x: 48, y: 204, bilateral: true }],
        [['quadril', 'coxa', 'joelho', 'patel'], { vista: 'anterior', x: 96, y: 332, bilateral: true }],
        [['panturrilha', 'aquiles'], { vista: 'posterior', x: 98, y: 386, bilateral: true }],
        [['perna', 'tornozel', 'maleol'], { vista: 'anterior', x: 96, y: 420, bilateral: true }],
        [['auricul', 'orelha'], { vista: 'auricular', x: 110, y: 128, bilateral: false }],
      ];
      for (var r = 0; r < regioes.length; r++) {
        var words = regioes[r][0];
        for (var w = 0; w < words.length; w++) {
          if (n.indexOf(words[w]) !== -1) {
            var reg = regioes[r][1];
            return {
              codigo: '',
              nome: raw,
              vista: reg.vista,
              x: reg.x,
              y: reg.y,
              bilateral: reg.bilateral,
              cautela_gestacao: false,
              _fallback: true,
            };
          }
        }
      }
      return null;
    }

    function shortLabel(texto, info) {
      if (info && info.codigo) {
        if (info.codigo === 'ASHI-LOMBAR') return 'Ashi Lomb.';
        if (info.codigo === 'ASHI-CERVICAL') return 'Ashi Cerv.';
        if (info.codigo === 'ASHI-OMBRO') return 'Ashi Ombro';
        if (info.codigo === 'ASHI-JOELHO') return 'Ashi Joel.';
        return info.codigo;
      }
      var limpo = String(texto || '').replace(/\([^)]*\)/g, '').trim();
      if (limpo.length <= 15) return limpo || 'PT';
      var parts = limpo.split(/\s+/);
      if (parts[0].toLowerCase() === 'ashi' && parts.length > 1) return 'Ashi ' + parts[1].slice(0, 7) + '.';
      return limpo.slice(0, 14).trim();
    }

    function formatarTexto() {
      return state.itens
        .filter(function (it) { return it.aplicado; })
        .map(function (it) {
          var lbl = String(it.label || it.codigo || '').trim();
          var lat = String(it.lat || '').trim();
          if (lat && lbl.toLowerCase().indexOf('(' + lat.toLowerCase() + ')') === -1 && lbl.toLowerCase().indexOf(lat.toLowerCase()) === -1) {
            lbl += ' (' + lat + ')';
          }
          return lbl;
        })
        .filter(Boolean)
        .join(', ');
    }

    // ---- Popular dropdown agrupado por meridiano ----
    function popularDropdown(filtro) {
      if (!selectPt) return;
      var q = norm(filtro || '');
      var grupos = {};
      var ordem = [];
      ATLAS.forEach(function (p) {
        var hay = norm([p.codigo, p.intl, p.nome, p.meridiano].concat(p.aliases || []).join(' '));
        if (q && hay.indexOf(q) === -1) return;
        if (!grupos[p.meridiano]) {
          grupos[p.meridiano] = [];
          ordem.push(p.meridiano);
        }
        grupos[p.meridiano].push(p);
      });

      selectPt.innerHTML = '';
      if (!ordem.length) {
        var optEmpty = document.createElement('option');
        optEmpty.value = '';
        optEmpty.textContent = 'Nenhum ponto encontrado — use "Novo ponto" abaixo';
        selectPt.appendChild(optEmpty);
        return;
      }
      var optFirst = document.createElement('option');
      optFirst.value = '';
      optFirst.textContent = q
        ? 'Selecione (' + ATLAS.filter(function (p) {
            return norm([p.codigo, p.intl, p.nome, p.meridiano].concat(p.aliases || []).join(' ')).indexOf(q) !== -1;
          }).length + ' encontrados)…'
        : 'Selecione um ponto no atlas…';
      selectPt.appendChild(optFirst);

      ordem.forEach(function (mer) {
        var og = document.createElement('optgroup');
        og.label = mer;
        grupos[mer].forEach(function (p) {
          var opt = document.createElement('option');
          opt.value = p.codigo;
          var extra = p.intl && p.intl !== p.codigo ? ' / ' + p.intl : '';
          var warn = p.cautela_gestacao ? ' ⚠' : '';
          opt.textContent = p.codigo + extra + ' — ' + p.nome + warn;
          og.appendChild(opt);
        });
        selectPt.appendChild(og);
      });
      if (q && selectPt.options.length === 2) selectPt.selectedIndex = 1;
    }

    // ---- Renderização SVG ----
    function pinPositionsForItem(it) {
      if (it.vista === 'auricular') {
        return [{ x: it.x, y: it.y, labelAnchorSide: it.x > 125 ? 'left' : 'right' }];
      }
      var cx = 120;
      var x = Number(it.x);
      var y = Number(it.y);
      var leftX = Math.min(x, 240 - x);
      var rightX = Math.max(x, 240 - x);

      // Pontos da linha média ou não bilaterais sem lateralidade
      if (!it.bilateral && !it.lat) {
        return [{ x: x, y: y, labelAnchorSide: x < 105 ? 'left' : 'right' }];
      }
      if (Math.abs(x - cx) < 3 && (!it.bilateral || !it.lat)) {
        return [{ x: cx, y: y, labelAnchorSide: 'right' }];
      }
      // Pontos bilaterais: respeita lado anatômico real
      // Anterior: D (dir. do paciente) = esquerda da imagem; E = direita da imagem
      // Posterior: E (esq. do paciente) = esquerda da imagem; D = direita da imagem
      var isAnt = it.vista === 'anterior';
      if (it.lat === 'D') {
        return [{ x: isAnt ? leftX : rightX, y: y, labelAnchorSide: isAnt ? 'left' : 'right' }];
      }
      if (it.lat === 'E') {
        return [{ x: isAnt ? rightX : leftX, y: y, labelAnchorSide: isAnt ? 'right' : 'left' }];
      }
      // Bilateral: marca os dois lados e coloca 1 etiqueta limpa no lado externo
      return [
        { x: leftX, y: y, showLabel: false },
        { x: rightX, y: y, showLabel: true, labelAnchorSide: 'right' },
      ];
    }

    function pinColor(it) {
      if (state.confirmado) return '#059669'; // verde confirmado
      if (it.origem === 'ia') return '#2563eb'; // azul plano IA
      if (it.origem === 'protocolo') return '#0f766e'; // teal protocolo
      return '#7c3aed'; // roxo adicionado pelo profissional
    }

    function renderSingleSvg(vista, layerPinsId, layerGuideId) {
      var pinsLayer = document.getElementById(layerPinsId);
      var guideLayer = document.getElementById(layerGuideId);
      if (!pinsLayer) return;
      pinsLayer.innerHTML = '';
      if (guideLayer) guideLayer.innerHTML = '';

      var maxX = vista === 'auricular' ? 220 : 240;
      var maxY = vista === 'auricular' ? 280 : 470;

      // Guia opcional do atlas (translúcido, desligado por padrão)
      if (guideLayer && state.mostrarGuia) {
        ATLAS.forEach(function (p) {
          if (p.vista !== vista) return;
          var pts = vista === 'auricular' || !p.bilateral
            ? [{ x: p.x, y: p.y }]
            : [{ x: p.x, y: p.y }, { x: 240 - p.x, y: p.y }];
          pts.forEach(function (co) {
            var g = svgEl('g', { class: 'mapa-guide-dot', 'data-codigo': p.codigo });
            g.appendChild(svgEl('circle', {
              cx: co.x, cy: co.y, r: 4,
              fill: p.cautela_gestacao ? 'rgba(220,38,38,0.35)' : 'rgba(100,116,139,0.35)',
              stroke: 'rgba(15,23,42,0.25)', 'stroke-width': 0.8,
            }));
            var t = svgEl('title', null, p.codigo + ' — ' + p.nome + ' (clique p/ adicionar)');
            g.appendChild(t);
            g.addEventListener('click', function (ev) {
              ev.stopPropagation();
              adicionarDoAtlas(p.codigo, p.bilateral ? 'bilateral' : '');
            });
            guideLayer.appendChild(g);
          });
        });
      }

      // Renderiza EXATAMENTE os pontos selecionados/aplicados desta vista
      var ativos = state.itens.filter(function (it) { return it.aplicado && it.vista === vista; });
      var labelQueue = [];

      ativos.forEach(function (it) {
        var cor = pinColor(it);
        var coords = pinPositionsForItem(it);
        var labelText = it.short || it.codigo || it.label;

        coords.forEach(function (co) {
          var g = svgEl('g', { class: 'mapa-pin-active', 'data-id': it.id });
          if (it.cautela_gestacao) {
            g.appendChild(svgEl('circle', {
              cx: co.x, cy: co.y, r: 9.5,
              fill: 'none', stroke: '#dc2626', 'stroke-width': 1.8, 'stroke-dasharray': '3,2',
            }));
          }
          g.appendChild(svgEl('circle', {
            cx: co.x, cy: co.y, r: 7.5,
            fill: cor, 'fill-opacity': 0.2,
          }));
          g.appendChild(svgEl('circle', {
            cx: co.x, cy: co.y, r: 4.8,
            fill: cor, stroke: '#ffffff', 'stroke-width': 1.5,
          }));
          var tip = it.label + (it.lat ? ' (' + it.lat + ')' : '');
          if (it.funcao) tip += ' — ' + it.funcao;
          if (it.tecnica) tip += ' [' + it.tecnica + ']';
          if (it.cautela_gestacao) tip += ' ⚠ Cautela gestação';
          g.appendChild(svgEl('title', null, tip));

          g.addEventListener('click', function (ev) {
            if (state.posTargetId) return; // modo posicionar trata no SVG pai
            ev.stopPropagation();
            destacarLinha(it.id);
          });
          pinsLayer.appendChild(g);

          if (co.showLabel !== false) {
            labelQueue.push({
              id: it.id,
              px: co.x,
              py: co.y,
              side: co.labelAnchorSide || (co.x < maxX / 2 ? 'left' : 'right'),
              text: labelText.slice(0, 15),
              color: cor,
              cautela: !!it.cautela_gestacao,
            });
          }
        });
      });

      // Anti-colisão vertical simples nas etiquetas pill
      ['left', 'right'].forEach(function (side) {
        var bucket = labelQueue.filter(function (l) { return l.side === side; });
        bucket.sort(function (a, b) { return a.py - b.py; });
        var minGap = 17;
        if (bucket.length) bucket[0].ly = bucket[0].py;
        for (var i = 1; i < bucket.length; i++) {
          var prevLy = bucket[i - 1].ly;
          bucket[i].ly = bucket[i].py < prevLy + minGap ? prevLy + minGap : bucket[i].py;
        }
        // Evita estourar a borda inferior (empurra de volta para cima se necessário)
        for (var j = bucket.length - 1; j >= 0; j--) {
          if (bucket[j].ly > maxY - 12) bucket[j].ly = maxY - 12;
          if (j > 0 && bucket[j - 1].ly > bucket[j].ly - minGap) {
            bucket[j - 1].ly = Math.max(12, bucket[j].ly - minGap);
          }
        }
        bucket.forEach(function (l) {
          if (l.ly === undefined) l.ly = l.py;
          l.ly = Math.max(12, Math.min(maxY - 12, l.ly));
          var w = Math.max(30, l.text.length * 6.0 + 10);
          var h = 15;
          var rx;
          if (vista === 'auricular') {
            rx = side === 'right' ? Math.min(maxX - w - 3, l.px + 10) : Math.max(3, l.px - w - 10);
          } else if (l.py >= 90 && l.py <= 265 && l.px >= 74 && l.px <= 166) {
            // Na região do tronco/lombar, alinha etiquetas fora da silhueta com linha-guia limpa
            rx = side === 'right' ? Math.min(maxX - w - 3, Math.max(l.px + 12, 168)) : Math.max(3, Math.min(l.px - w - 12, 72 - w));
          } else {
            var targetEdgeX = side === 'right' ? l.px + 12 : l.px - w - 12;
            rx = Math.max(3, Math.min(maxX - w - 3, targetEdgeX));
          }
          var anchorX = side === 'right' ? rx : rx + w;
          pinsLayer.appendChild(svgEl('line', {
            x1: l.px, y1: l.py, x2: anchorX, y2: l.ly,
            stroke: l.color, 'stroke-width': 0.9, 'stroke-opacity': 0.65,
          }));
          var pill = svgEl('g', { class: 'mapa-pin-label', 'data-id': l.id });
          pill.appendChild(svgEl('rect', {
            x: rx, y: l.ly - h / 2, width: w, height: h, rx: 4,
            fill: l.color, stroke: l.cautela ? '#dc2626' : '#ffffff', 'stroke-width': l.cautela ? 1.2 : 0.8,
          }));
          pill.appendChild(svgEl('text', {
            x: rx + w / 2, y: l.ly + 3.4,
            'text-anchor': 'middle', fill: '#ffffff',
            'font-size': '9', 'font-weight': '700', 'font-family': 'system-ui, sans-serif',
          }, l.text));
          pill.addEventListener('click', function (ev) {
            if (state.posTargetId) return;
            ev.stopPropagation();
            destacarLinha(l.id);
          });
          pinsLayer.appendChild(pill);
        });
      });
    }

    function renderAllSvgs() {
      var showAur = state.mostrarAur || autoAur();
      if (colAur) colAur.classList.toggle('d-none', !showAur);
      if (colAurZoom) colAurZoom.classList.toggle('d-none', !showAur);
      if (btnToggleAur) btnToggleAur.classList.toggle('active', showAur);
      if (btnToggleGuia) btnToggleGuia.classList.toggle('active', state.mostrarGuia);

      renderSingleSvg('anterior', 'pinsAnterior', 'guideAnterior');
      renderSingleSvg('posterior', 'pinsPosterior', 'guidePosterior');
      renderSingleSvg('auricular', 'pinsAuricular', 'guideAuricular');
      // Cópia sincronizada do modal de zoom
      renderSingleSvg('anterior', 'pinsAnteriorZoom', 'guideAnteriorZoom');
      renderSingleSvg('posterior', 'pinsPosteriorZoom', 'guidePosteriorZoom');
      renderSingleSvg('auricular', 'pinsAuricularZoom', 'guideAuricularZoom');

      document.querySelectorAll('.mapa-body-svg').forEach(function (svg) {
        svg.classList.toggle('is-positioning', !!state.posTargetId);
      });
      if (avisoPosicionar) avisoPosicionar.classList.toggle('d-none', !state.posTargetId);
    }

    function destacarLinha(id) {
      var row = listaWrap && listaWrap.querySelector('[data-pt-row="' + id + '"]');
      if (!row) return;
      row.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
      row.classList.add('mapa-pt-flash');
      setTimeout(function () { row.classList.remove('mapa-pt-flash'); }, 1200);
    }

    function renderLista() {
      if (!listaWrap) return;
      listaWrap.innerHTML = '';
      if (!state.itens.length) {
        listaWrap.innerHTML = '<div class="text-muted small py-3 text-center">Nenhum ponto selecionado. Use o dropdown acima ou adicione um ponto personalizado.</div>';
        return;
      }

      state.itens.forEach(function (it) {
        var row = document.createElement('div');
        row.className = 'mapa-pt-row ' + (it.aplicado ? '' : 'is-unchecked');
        row.dataset.ptRow = it.id;

        var origemBadge = it.origem === 'ia'
          ? '<span class="badge bg-primary-subtle text-primary-emphasis border border-primary-subtle">🤖 IA</span>'
          : (it.origem === 'protocolo'
            ? '<span class="badge bg-info-subtle text-info-emphasis border border-info-subtle">📚 Prot.</span>'
            : '<span class="badge bg-purple-subtle border" style="background:#f3e8ff;color:#6b21a8;border-color:#d8b4fe!important">✏️ Novo</span>');
        var warn = it.cautela_gestacao ? ' <span class="badge bg-danger-subtle text-danger border border-danger-subtle" title="Cautela em gestação">⚠</span>' : '';
        var vistaShort = it.vista === 'anterior' ? 'Ant.' : (it.vista === 'posterior' ? 'Post.' : 'Aur.');

        var top = document.createElement('div');
        top.className = 'd-flex align-items-start gap-2';

        var cb = document.createElement('input');
        cb.type = 'checkbox';
        cb.className = 'form-check-input mt-1 flex-shrink-0';
        cb.checked = !!it.aplicado;
        cb.title = 'Marcar como aplicado no mapa e prontuário';
        cb.addEventListener('change', function () {
          it.aplicado = cb.checked;
          markDirty();
          render();
        });

        var infoDiv = document.createElement('div');
        infoDiv.className = 'flex-grow-1 min-w-0';
        infoDiv.innerHTML =
          '<div class="d-flex align-items-center flex-wrap gap-1">' +
            '<strong class="small">' + escapeHtml(it.label) + '</strong>' +
            origemBadge + warn +
            '<span class="badge bg-body-secondary text-body-secondary" style="font-size:.6rem">' + vistaShort + '</span>' +
          '</div>' +
          (it.funcao || it.tecnica
            ? '<div class="text-muted" style="font-size:.72rem; line-height:1.25">' +
                escapeHtml(it.funcao) + (it.tecnica ? ' <em>(' + escapeHtml(it.tecnica) + ')</em>' : '') +
              '</div>'
            : '');

        var actions = document.createElement('div');
        actions.className = 'd-flex align-items-center gap-1 flex-shrink-0';

        // Lateralidade inline
        var latEl = document.createElement('select');
        latEl.className = 'form-select form-select-sm py-0 px-1';
        latEl.style.cssText = 'width:68px;font-size:.72rem';
        latEl.title = 'Lateralidade';
        [['bilateral', 'Bilat.'], ['E', 'Esq.'], ['D', 'Dir.'], ['', '—']].forEach(function (pair) {
          var o = document.createElement('option');
          o.value = pair[0];
          o.textContent = pair[1];
          if ((it.lat || '') === pair[0]) o.selected = true;
          latEl.appendChild(o);
        });
        latEl.addEventListener('change', function () {
          it.lat = latEl.value;
          markDirty();
          render();
        });

        var btnPos = document.createElement('button');
        btnPos.type = 'button';
        btnPos.className = 'btn btn-sm py-0 px-1 ' + (state.posTargetId === it.id ? 'btn-warning' : 'btn-outline-secondary');
        btnPos.title = 'Posicionar/mover este ponto clicando no mapa';
        btnPos.textContent = '📍';
        btnPos.addEventListener('click', function () {
          state.posTargetId = (state.posTargetId === it.id) ? null : it.id;
          renderAllSvgs();
          renderLista();
        });

        var btnDel = document.createElement('button');
        btnDel.type = 'button';
        btnDel.className = 'btn btn-sm btn-outline-danger py-0 px-1';
        btnDel.title = 'Remover ponto';
        btnDel.textContent = '×';
        btnDel.addEventListener('click', function () {
          state.itens = state.itens.filter(function (x) { return x.id !== it.id; });
          if (state.posTargetId === it.id) state.posTargetId = null;
          markDirty();
          render();
        });

        actions.appendChild(latEl);
        actions.appendChild(btnPos);
        actions.appendChild(btnDel);

        top.appendChild(cb);
        top.appendChild(infoDiv);
        top.appendChild(actions);
        row.appendChild(top);
        listaWrap.appendChild(row);
      });
    }

    function escapeHtml(s) {
      return String(s || '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
    }

    function syncFormFields() {
      var texto = formatarTexto();
      var ativos = state.itens.filter(function (it) { return it.aplicado; });
      if (inpPontos) inpPontos.value = texto;
      if (inpMapaJson) inpMapaJson.value = JSON.stringify(state.itens);
      if (resumoBadge) resumoBadge.textContent = ativos.length + ' aplicado' + (ativos.length === 1 ? '' : 's');
      if (resumoCount) resumoCount.textContent = ativos.length;
      if (resumoEvolucao) {
        resumoEvolucao.textContent = texto || 'Nenhum ponto selecionado ainda — use o mapa acima.';
      }
      if (confirmadoBanner) {
        if (state.confirmado && state.confirmado_em) {
          confirmadoBanner.textContent = '✅ ' + ativos.length + ' ponto(s) aplicado(s) confirmado(s) às ' + state.confirmado_em;
          confirmadoBanner.classList.remove('d-none');
        } else {
          confirmadoBanner.classList.add('d-none');
        }
      }
    }

    function markDirty() {
      state.dirty = true;
      state.confirmado = false;
      state.confirmado_em = '';
      if (statusEl) {
        statusEl.textContent = 'Alterações não salvas — clique em "Salvar pontos" ou "Confirmar".';
        statusEl.className = 'small text-warning-emphasis';
      }
    }

    function render() {
      syncFormFields();
      renderLista();
      renderAllSvgs();
    }

    // ---- Ações de inclusão ----
    function adicionarDoAtlas(codigo, latForcada) {
      var p = ATLAS.find(function (x) { return x.codigo === codigo; });
      if (!p) return;
      var lat = latForcada !== undefined ? latForcada : (selectLat ? selectLat.value : '');
      if (!p.bilateral && p.vista !== 'auricular') lat = '';
      var existe = state.itens.find(function (it) {
        return norm(it.codigo) === norm(p.codigo) && it.vista === p.vista;
      });
      if (existe) {
        existe.aplicado = true;
        if (latForcada !== undefined) existe.lat = lat;
        else if (lat) existe.lat = lat;
        markDirty();
        render();
        destacarLinha(existe.id);
        return;
      }
      state.itens.push({
        id: 'atlas_' + p.codigo.toLowerCase().replace(/[^a-z0-9]/g, '') + '_' + (state.seq++),
        codigo: p.codigo,
        short: p.codigo,
        label: p.codigo + ' (' + p.nome + ')',
        vista: p.vista,
        x: p.x,
        y: p.y,
        bilateral: !!p.bilateral,
        lat: lat || (p.bilateral ? 'bilateral' : ''),
        funcao: '',
        tecnica: '',
        origem: 'manual',
        aplicado: true,
        cautela_gestacao: !!p.cautela_gestacao,
        mapeado: true,
      });
      if (p.vista === 'auricular') state.mostrarAur = true;
      markDirty();
      render();
    }

    function adicionarPersonalizado() {
      var nome = (customNome && customNome.value || '').trim();
      if (!nome) {
        if (statusEl) {
          statusEl.textContent = 'Informe o nome ou código do novo ponto.';
          statusEl.className = 'small text-danger';
        }
        if (customNome) customNome.focus();
        return;
      }
      var vistaSel = (customVista && customVista.value) || 'anterior';
      var latSel = customLat ? customLat.value : 'bilateral';
      var tec = (customTec && customTec.value || '').trim();

      var info = buscarAtlasPorTexto(nome);
      var coords = state.customCoords;
      var vista = coords ? coords.vista : (info ? info.vista : vistaSel);
      var x = coords ? coords.x : (info ? info.x : (vista === 'auricular' ? 110 : 120));
      var y = coords ? coords.y : (info ? info.y : (vista === 'auricular' ? 140 : 155));
      var bilateral = coords ? (latSel === 'bilateral') : (info ? !!info.bilateral : (latSel === 'bilateral'));
      if (vista === 'auricular') bilateral = false;

      var newId = 'custom_' + Date.now() + '_' + (state.seq++);
      state.itens.push({
        id: newId,
        codigo: info && info.codigo ? info.codigo : shortLabel(nome, info),
        short: shortLabel(nome, info),
        label: nome,
        vista: vista,
        x: Math.round(x * 10) / 10,
        y: Math.round(y * 10) / 10,
        bilateral: bilateral,
        lat: latSel,
        funcao: '',
        tecnica: tec,
        origem: 'manual',
        aplicado: true,
        cautela_gestacao: !!(info && info.cautela_gestacao),
        mapeado: !!(coords || (info && !info._fallback)),
      });
      if (vista === 'auricular') state.mostrarAur = true;
      state.customCoords = null;
      state.posTargetId = null;
      if (customNome) customNome.value = '';
      if (customTec) customTec.value = '';
      markDirty();
      render();
      destacarLinha(newId);
    }

    function aplicarTextoExterno(texto, origem) {
      var partes = String(texto || '').split(',').map(function (s) { return s.trim(); }).filter(Boolean);
      if (!partes.length) return;
      var novos = [];
      partes.forEach(function (raw) {
        var info = buscarAtlasPorTexto(raw);
        var vista = info ? info.vista : 'anterior';
        var x = info ? info.x : 120;
        var y = info ? info.y : 155;
        var bilateral = info ? !!info.bilateral : true;
        var lat = '';
        if (/\bbilateral\b/i.test(raw)) lat = 'bilateral';
        else if (/\((E|esq)\)/i.test(raw)) lat = 'E';
        else if (/\((D|dir)\)/i.test(raw)) lat = 'D';
        else if (bilateral && vista !== 'auricular') lat = 'bilateral';

        novos.push({
          id: (origem || 'prot') + '_' + Date.now() + '_' + (state.seq++),
          codigo: info && info.codigo ? info.codigo : shortLabel(raw, info),
          short: shortLabel(raw, info),
          label: raw,
          vista: vista,
          x: x,
          y: y,
          bilateral: bilateral,
          lat: lat,
          funcao: '',
          tecnica: '',
          origem: origem || 'protocolo',
          aplicado: true,
          cautela_gestacao: !!(info && info.cautela_gestacao),
          mapeado: !!(info && !info._fallback),
        });
      });
      state.itens = novos;
      markDirty();
      render();
    }

    // ---- Clique nos SVGs (para posicionar novo ponto ou mover existente) ----
    function bindSvgClick(svg) {
      svg.addEventListener('click', function (ev) {
        if (!state.posTargetId) return;
        var ctm = svg.getScreenCTM();
        if (!ctm) return;
        var pt = svg.createSVGPoint();
        pt.x = ev.clientX;
        pt.y = ev.clientY;
        var loc = pt.matrixTransform(ctm.inverse());
        var vista = svg.dataset.vista || 'anterior';
        var maxX = vista === 'auricular' ? 220 : 240;
        var maxY = vista === 'auricular' ? 280 : 470;
        var x = Math.max(8, Math.min(maxX - 8, Math.round(loc.x)));
        var y = Math.max(8, Math.min(maxY - 8, Math.round(loc.y)));

        if (state.posTargetId === '__custom__') {
          state.customCoords = { vista: vista, x: x, y: y };
          if (customVista) customVista.value = vista;
          if (vista === 'auricular') state.mostrarAur = true;
          // Se o usuário já digitou o nome, já adiciona direto!
          if (customNome && customNome.value.trim()) {
            adicionarPersonalizado();
          } else {
            state.posTargetId = null;
            if (statusEl) {
              statusEl.textContent = 'Posição marcada (' + vista + ': ' + x + ',' + y + '). Digite o nome do ponto e clique em "+ Adicionar".';
              statusEl.className = 'small text-primary';
            }
            if (customNome) customNome.focus();
            renderAllSvgs();
          }
          return;
        }

        var alvo = state.itens.find(function (it) { return it.id === state.posTargetId; });
        if (alvo) {
          alvo.vista = vista;
          alvo.x = x;
          alvo.y = y;
          alvo.mapeado = true;
          alvo.bilateral = false; // posição clicada exata no ponto desejado
          alvo.lat = '';
          if (vista === 'auricular') state.mostrarAur = true;
          state.posTargetId = null;
          markDirty();
          render();
          if (statusEl) {
            statusEl.textContent = 'Ponto "' + alvo.short + '" posicionado em ' + vista + '!';
            statusEl.className = 'small text-success';
          }
        }
      });
    }
    document.querySelectorAll('.mapa-body-svg').forEach(bindSvgClick);

    // ---- Salvar / Confirmar via AJAX sem fechar a tela ----
    function persistir(acao) {
      if (!SAVE_URL) return;
      if (btnSalvar) btnSalvar.disabled = true;
      if (btnConfirmar) btnConfirmar.disabled = true;
      if (statusEl) {
        statusEl.textContent = acao === 'confirmar' ? 'Confirmando pontos aplicados…' : 'Salvando pontos…';
        statusEl.className = 'small text-primary';
      }
      fetch(SAVE_URL, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': CSRF,
          'X-Requested-With': 'XMLHttpRequest',
        },
        credentials: 'same-origin',
        body: JSON.stringify({ acao: acao, itens: state.itens }),
      })
        .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); })
        .then(function (res) {
          if (!res.ok || !res.d.ok) {
            if (statusEl) {
              statusEl.textContent = (res.d && res.d.erro) || 'Falha ao salvar pontos.';
              statusEl.className = 'small text-danger';
            }
            return;
          }
          state.dirty = false;
          state.salvo_em = res.d.salvo_em || '';
          state.confirmado = !!res.d.confirmado;
          state.confirmado_em = res.d.confirmado_em || '';
          render();
          if (statusEl) {
            statusEl.textContent = res.d.confirmado
              ? '✅ Confirmados (' + res.d.total_aplicados + ' aplicados) às ' + res.d.confirmado_em
              : '💾 Salvo às ' + res.d.salvo_em + ' (' + res.d.total_aplicados + ' aplicados)';
            statusEl.className = 'small text-success fw-semibold';
          }
        })
        .catch(function () {
          if (statusEl) {
            statusEl.textContent = 'Erro de rede ao salvar pontos. Tente novamente.';
            statusEl.className = 'small text-danger';
          }
        })
        .finally(function () {
          if (btnSalvar) btnSalvar.disabled = false;
          if (btnConfirmar) btnConfirmar.disabled = false;
        });
    }

    // ---- Eventos ----
    if (buscaInp) {
      buscaInp.addEventListener('input', function () { popularDropdown(buscaInp.value); });
      buscaInp.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') {
          e.preventDefault();
          if (selectPt && selectPt.value) {
            adicionarDoAtlas(selectPt.value);
            buscaInp.value = '';
            popularDropdown('');
          }
        }
      });
    }
    if (btnAddDrop) {
      btnAddDrop.addEventListener('click', function () {
        if (!selectPt || !selectPt.value) {
          if (buscaInp) buscaInp.focus();
          return;
        }
        adicionarDoAtlas(selectPt.value);
      });
    }
    if (selectPt) {
      selectPt.addEventListener('change', function () {
        // atualiza lateralidade padrão conforme ponto escolhido
        var p = ATLAS.find(function (x) { return x.codigo === selectPt.value; });
        if (p && selectLat) {
          selectLat.value = (p.bilateral && p.vista !== 'auricular') ? 'bilateral' : '';
        }
      });
    }
    if (btnCustomAdd) btnCustomAdd.addEventListener('click', adicionarPersonalizado);
    if (customNome) {
      customNome.addEventListener('keydown', function (e) {
        if (e.key === 'Enter') { e.preventDefault(); adicionarPersonalizado(); }
      });
    }
    if (btnCustomPos) {
      btnCustomPos.addEventListener('click', function () {
        state.posTargetId = '__custom__';
        renderAllSvgs();
      });
    }
    if (btnCancelarPos) {
      btnCancelarPos.addEventListener('click', function () {
        state.posTargetId = null;
        renderAllSvgs();
        renderLista();
      });
    }
    if (btnCarregarIA) {
      btnCarregarIA.addEventListener('click', function () {
        if (!PLANO_IA.length) return;
        state.itens = clone(PLANO_IA);
        markDirty();
        render();
      });
    }
    if (btnDesmarcarTodos) {
      btnDesmarcarTodos.addEventListener('click', function () {
        state.itens.forEach(function (it) { it.aplicado = false; });
        markDirty();
        render();
      });
    }
    if (btnToggleAur) {
      btnToggleAur.addEventListener('click', function () {
        state.mostrarAur = !state.mostrarAur;
        renderAllSvgs();
      });
    }
    if (btnToggleGuia) {
      btnToggleGuia.addEventListener('click', function () {
        state.mostrarGuia = !state.mostrarGuia;
        renderAllSvgs();
      });
    }
    if (btnSalvar) btnSalvar.addEventListener('click', function () { persistir('salvar'); });
    if (btnConfirmar) btnConfirmar.addEventListener('click', function () { persistir('confirmar'); });

    // Inicializa estado
    popularDropdown('');
    if (state.salvo_em && statusEl && !state.confirmado) {
      statusEl.textContent = 'Último rascunho salvo às ' + state.salvo_em + '.';
      statusEl.className = 'small text-muted';
    }
    render();

    // API global para Protocolos / Repetir última sessão
    global.AcuOSMapaPontos = {
      aplicarTexto: aplicarTextoExterno,
      getEstado: function () { return clone(state); },
    };
  }

  global.AcuOSMapaPontosInit = init;
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})(window);
