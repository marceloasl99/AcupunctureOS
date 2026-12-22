/* AcuOS — Motor universal de gravação de áudio (Desktop + Mobile)
 * Compatível com: macOS & Windows · Chrome, Safari, Firefox, Edge · iOS & Android
 * Engine 1: MediaRecorder com detecção ordenada de codecs + timeslice (Safari/Firefox)
 * Engine 2: Fallback universal PCM 16-bit mono 16 kHz WAV via Web Audio API
 */
(function (global) {
  'use strict';

  var MIME_CANDIDATES = [
    'audio/webm;codecs=opus',
    'audio/webm',
    'audio/ogg;codecs=opus',
    'audio/mp4;codecs=mp4a.40.2',
    'audio/mp4',
  ];

  function isLocalHost() {
    var h = location.hostname;
    return h === 'localhost' || h === '127.0.0.1' || h === '::1' || h === '[::1]';
  }

  function isSecureCtx() {
    if (typeof window.isSecureContext === 'boolean') return window.isSecureContext;
    return location.protocol === 'https:' || isLocalHost();
  }

  function isMobileDevice() {
    var ua = navigator.userAgent || '';
    if (/Android|iPhone|iPad|iPod|Mobile/i.test(ua)) return true;
    // iPadOS Safari reporta MacIntel + maxTouchPoints > 1
    if (navigator.platform === 'MacIntel' && (navigator.maxTouchPoints || 0) > 1) return true;
    return false;
  }

  function cleanMime(m) {
    return (m || '').split(';')[0].trim().toLowerCase();
  }

  function extForMime(mime) {
    var c = cleanMime(mime);
    if (c.indexOf('wav') !== -1) return 'wav';
    if (c.indexOf('mp4') !== -1 || c.indexOf('m4a') !== -1 || c.indexOf('aac') !== -1) return 'm4a';
    if (c.indexOf('ogg') !== -1 || c.indexOf('opus') !== -1) return 'ogg';
    if (c.indexOf('mpeg') !== -1 || c.indexOf('mp3') !== -1) return 'mp3';
    if (c.indexOf('flac') !== -1) return 'flac';
    return 'webm';
  }

  function fmtTime(s) {
    var m = Math.floor(s / 60), r = s % 60;
    return String(m).padStart(2, '0') + ':' + String(r).padStart(2, '0');
  }

  function fmtSize(bytes) {
    if (!bytes) return '0 KB';
    if (bytes < 1024 * 1024) return Math.max(1, Math.round(bytes / 1024)) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  }

  function pickSupportedMime() {
    if (typeof window.MediaRecorder === 'undefined') return null;
    if (typeof window.MediaRecorder.isTypeSupported !== 'function') return '';
    for (var i = 0; i < MIME_CANDIDATES.length; i++) {
      try {
        if (window.MediaRecorder.isTypeSupported(MIME_CANDIDATES[i])) {
          return MIME_CANDIDATES[i];
        }
      } catch (e) { /* continua */ }
    }
    return '';
  }

  // ---- Encoder WAV universal (PCM 16-bit mono, downsample p/ 16 kHz) ----
  function encodeWav16k(floatChunks, inputRate) {
    var totalLen = 0;
    for (var i = 0; i < floatChunks.length; i++) totalLen += floatChunks[i].length;
    var merged = new Float32Array(totalLen);
    var offset = 0;
    for (var j = 0; j < floatChunks.length; j++) {
      merged.set(floatChunks[j], offset);
      offset += floatChunks[j].length;
    }

    var targetRate = 16000;
    var samples;
    if (inputRate > targetRate) {
      var ratio = inputRate / targetRate;
      var newLen = Math.round(merged.length / ratio);
      samples = new Float32Array(newLen);
      for (var k = 0; k < newLen; k++) {
        var pos = k * ratio;
        var idx = Math.floor(pos);
        var frac = pos - idx;
        var a = merged[idx] || 0;
        var b = merged[Math.min(idx + 1, merged.length - 1)] || a;
        samples[k] = a + (b - a) * frac;
      }
    } else {
      targetRate = inputRate;
      samples = merged;
    }

    var buffer = new ArrayBuffer(44 + samples.length * 2);
    var view = new DataView(buffer);
    function writeStr(off, str) {
      for (var s = 0; s < str.length; s++) view.setUint8(off + s, str.charCodeAt(s));
    }
    writeStr(0, 'RIFF');
    view.setUint32(4, 36 + samples.length * 2, true);
    writeStr(8, 'WAVE');
    writeStr(12, 'fmt ');
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true); // PCM
    view.setUint16(22, 1, true); // Mono
    view.setUint32(24, targetRate, true);
    view.setUint32(28, targetRate * 2, true); // byte rate
    view.setUint16(32, 2, true); // block align
    view.setUint16(34, 16, true); // bits per sample
    writeStr(36, 'data');
    view.setUint32(40, samples.length * 2, true);

    var p = 44;
    for (var n = 0; n < samples.length; n++, p += 2) {
      var v = Math.max(-1, Math.min(1, samples[n]));
      view.setInt16(p, v < 0 ? v * 0x8000 : v * 0x7FFF, true);
    }
    return new Blob([buffer], { type: 'audio/wav' });
  }

  function friendlyMicError(err) {
    var name = (err && err.name) || '';
    if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
      return 'Permissão de microfone negada. Clique no cadeado/ícone da barra de endereço para permitir o microfone e verifique Privacidade → Microfone (macOS/Windows). Depois clique em ● Gravar novamente.';
    }
    if (name === 'NotReadableError' || name === 'TrackStartError') {
      return 'O microfone está ocupado ou inacessível (feche Zoom, Teams, Meet ou outro app usando o mic) e tente novamente.';
    }
    if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
      return 'Nenhum microfone detectado neste computador. Conecte um microfone/headset ou use as opções 2 ou 3.';
    }
    if (name === 'SecurityError') {
      return 'O navegador bloqueou o microfone por segurança. Acesse esta página via HTTPS (Nginx Proxy Manager) ou use as opções 2 ou 3.';
    }
    return 'Não foi possível iniciar o microfone (' + (name || 'erro desconhecido') + '). Tente o "Modo compatibilidade (WAV)" abaixo ou use as opções 2 ou 3.';
  }

  function init(root) {
    if (!root || root.dataset.acuosAudioInit === '1') return;
    root.dataset.acuosAudioInit = '1';

    var ENDPOINT = root.dataset.endpoint || '';
    var MODO = root.dataset.modo || 'atendimento';
    var TARGET_SEL = root.dataset.target || '#subjetivo';
    var CSRF = root.dataset.csrf || '';

    var okRow = root.querySelector('.grav-controls');
    var btnStart = root.querySelector('.btn-grav-start');
    var btnPause = root.querySelector('.btn-grav-pause');
    var btnStop = root.querySelector('.btn-grav-stop');
    var timerEl = root.querySelector('.grav-timer');
    var vuWrap = root.querySelector('.grav-vu-wrap');
    var vuBar = root.querySelector('.grav-vu-bar');
    var fallback = root.querySelector('.grav-fallback');
    var micWrap = root.querySelector('.grav-mic-wrap');
    var micSel = root.querySelector('.grav-mic-select');
    var wavChk = root.querySelector('.grav-wav-mode');
    var engineBadge = root.querySelector('.grav-engine-badge');
    var preview = root.querySelector('.grav-preview');
    var previewInfo = root.querySelector('.grav-preview-info');
    var audioEl = preview.querySelector('audio');
    var btnSend = root.querySelector('.btn-grav-send');
    var btnDiscard = root.querySelector('.btn-grav-discard');
    var fileInp = root.querySelector('.grav-file');
    var btnUpload = root.querySelector('.btn-grav-upload');
    var statusEl = root.querySelector('.grav-status');

    var state = {
      mode: null, // 'mr' | 'wav'
      recorder: null,
      stream: null,
      audioCtx: null,
      sourceNode: null,
      procNode: null,
      gainNode: null,
      analyser: null,
      rafId: null,
      chunks: [],
      pcmChunks: [],
      sampleRate: 44100,
      chosenMime: '',
      paused: false,
      recording: false,
      blob: null,
      filename: 'gravacao.webm',
      objUrl: null,
      secs: 0,
      tickId: null,
    };

    function setStatus(msg, cls) {
      statusEl.textContent = msg;
      statusEl.className = 'small mt-1 grav-status ' + (cls || 'text-muted');
    }

    // Ajusta Opção 2: mantém capture="microphone" só em celular/tablet
    if (fileInp && !isMobileDevice()) {
      fileInp.removeAttribute('capture');
    }

    // Verificação de contexto seguro
    var hasGetUserMedia = !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia);
    var secure = isSecureCtx();
    if (!secure || !hasGetUserMedia) {
      if (okRow) okRow.classList.add('d-none');
      if (fallback) fallback.classList.remove('d-none');
    }

    function listarMicrofones() {
      if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices || !micSel) return;
      navigator.mediaDevices.enumerateDevices().then(function (devs) {
        var mics = devs.filter(function (d) { return d.kind === 'audioinput'; });
        if (mics.length <= 1) {
          if (micWrap) micWrap.classList.add('d-none');
          return;
        }
        var prev = micSel.value;
        micSel.innerHTML = '';
        mics.forEach(function (d, idx) {
          var opt = document.createElement('option');
          opt.value = d.deviceId;
          opt.textContent = d.label || ('Microfone ' + (idx + 1));
          micSel.appendChild(opt);
        });
        if (prev) micSel.value = prev;
        if (micWrap) micWrap.classList.remove('d-none');
      }).catch(function () { /* ignora */ });
    }
    if (secure && hasGetUserMedia) {
      listarMicrofones();
      try {
        if (typeof navigator.mediaDevices.addEventListener === 'function') {
          navigator.mediaDevices.addEventListener('devicechange', listarMicrofones);
        }
      } catch (e) { /* ignora */ }
    }

    function stopTracksAndGraph() {
      if (state.rafId) { cancelAnimationFrame(state.rafId); state.rafId = null; }
      if (vuBar) vuBar.style.width = '0%';
      if (vuWrap) vuWrap.classList.add('d-none');
      try { if (state.procNode) { state.procNode.disconnect(); state.procNode.onaudioprocess = null; } } catch (e) {}
      try { if (state.sourceNode) state.sourceNode.disconnect(); } catch (e) {}
      try { if (state.gainNode) state.gainNode.disconnect(); } catch (e) {}
      try { if (state.analyser) state.analyser.disconnect(); } catch (e) {}
      if (state.stream) {
        state.stream.getTracks().forEach(function (t) { try { t.stop(); } catch (e) {} });
      }
      if (state.audioCtx && state.audioCtx.state !== 'closed') {
        try { state.audioCtx.close(); } catch (e) {}
      }
      state.procNode = null;
      state.sourceNode = null;
      state.gainNode = null;
      state.analyser = null;
      state.stream = null;
      state.audioCtx = null;
    }

    function resetTimerAndBtns() {
      if (state.tickId) { clearInterval(state.tickId); state.tickId = null; }
      state.recording = false;
      state.paused = false;
      btnStart.classList.remove('d-none');
      btnPause.classList.add('d-none');
      btnPause.textContent = '⏸ Pausar';
      btnStop.classList.add('d-none');
    }

    function startTimer() {
      state.secs = 0;
      timerEl.textContent = '00:00';
      state.tickId = setInterval(function () {
        if (state.recording && !state.paused) {
          state.secs += 1;
          timerEl.textContent = fmtTime(state.secs);
        }
      }, 1000);
    }

    function startVuMeter(ctx, source) {
      if (!vuWrap || !vuBar) return;
      try {
        var analyser = ctx.createAnalyser();
        analyser.fftSize = 256;
        source.connect(analyser);
        state.analyser = analyser;
        var data = new Uint8Array(analyser.frequencyBinCount);
        vuWrap.classList.remove('d-none');
        function loop() {
          if (!state.recording) return;
          analyser.getByteTimeDomainData(data);
          var sum = 0;
          for (var i = 0; i < data.length; i++) {
            var v = (data[i] - 128) / 128;
            sum += v * v;
          }
          var rms = Math.sqrt(sum / data.length);
          var pct = Math.min(100, Math.round(rms * 280));
          vuBar.style.width = (state.paused ? 0 : pct) + '%';
          vuBar.className = 'progress-bar ' + (pct > 80 ? 'bg-danger' : pct > 35 ? 'bg-success' : 'bg-info');
          state.rafId = requestAnimationFrame(loop);
        }
        state.rafId = requestAnimationFrame(loop);
      } catch (e) { /* VU meter é cosmético */ }
    }

    function showPreview(blob, filename, label) {
      if (!blob || blob.size === 0) {
        if (state.mode === 'mr' && wavChk && !wavChk.checked) {
          wavChk.checked = true;
          setStatus('O gravador nativo gerou 0 bytes. Ativamos automaticamente o "Modo compatibilidade (WAV 16kHz)" — clique em ● Gravar novamente.', 'text-warning');
        } else {
          setStatus('A gravação ficou vazia (0 bytes). Verifique o microfone e tente novamente.', 'text-danger');
        }
        return;
      }
      state.blob = blob;
      state.filename = filename;
      if (state.objUrl) {
        try { URL.revokeObjectURL(state.objUrl); } catch (e) {}
      }
      state.objUrl = URL.createObjectURL(blob);
      audioEl.src = state.objUrl;
      try { audioEl.load(); } catch (e) {} // essencial no Safari/macOS
      if (previewInfo) {
        previewInfo.textContent = (label || extForMime(blob.type).toUpperCase()) + ' · ' + fmtSize(blob.size);
      }
      preview.classList.remove('d-none');
      setStatus('Gravação concluída — ouça abaixo e clique em enviar.', 'text-success');
    }

    function clearPreview() {
      state.blob = null;
      if (state.objUrl) {
        try { URL.revokeObjectURL(state.objUrl); } catch (e) {}
        state.objUrl = null;
      }
      audioEl.removeAttribute('src');
      try { audioEl.load(); } catch (e) {}
      preview.classList.add('d-none');
      timerEl.textContent = '00:00';
      if (engineBadge) engineBadge.textContent = '';
    }

    function requestMicStream() {
      var deviceId = micSel && micSel.value ? micSel.value : '';
      var constraints = {
        audio: {
          echoCancellation: true,
          noiseSuppression: true,
          autoGainControl: true,
        },
      };
      if (deviceId) constraints.audio.deviceId = { exact: deviceId };
      return navigator.mediaDevices.getUserMedia(constraints).catch(function (err) {
        if (err && (err.name === 'OverconstrainedError' || err.name === 'TypeError')) {
          return navigator.mediaDevices.getUserMedia({ audio: true });
        }
        throw err;
      });
    }

    function createAudioCtx() {
      var AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      var ctx = new AC();
      if (ctx.state === 'suspended' && typeof ctx.resume === 'function') {
        ctx.resume().catch(function () {});
      }
      return ctx;
    }

    function startWavEngine(stream, ctx) {
      if (!ctx) throw new Error('Web Audio API indisponível');
      state.mode = 'wav';
      state.pcmChunks = [];
      state.sampleRate = ctx.sampleRate || 44100;

      var src = ctx.createMediaStreamSource(stream);
      var proc = ctx.createScriptProcessor(4096, 1, 1);
      var gain = ctx.createGain();
      gain.gain.value = 0; // sem retorno/microfonia

      proc.onaudioprocess = function (e) {
        if (!state.recording || state.paused) return;
        var input = e.inputBuffer.getChannelData(0);
        state.pcmChunks.push(new Float32Array(input));
      };

      src.connect(proc);
      proc.connect(gain);
      gain.connect(ctx.destination);

      state.sourceNode = src;
      state.procNode = proc;
      state.gainNode = gain;
      startVuMeter(ctx, src);

      if (engineBadge) engineBadge.textContent = 'WAV 16kHz';
      btnPause.classList.remove('d-none');
    }

    function startMediaRecorderEngine(stream, ctx, mime) {
      var opts = {};
      if (mime) opts.mimeType = mime;
      var rec = mime ? new MediaRecorder(stream, opts) : new MediaRecorder(stream);
      state.mode = 'mr';
      state.recorder = rec;
      state.chunks = [];
      state.chosenMime = mime || rec.mimeType || '';

      rec.ondataavailable = function (e) {
        if (e.data && e.data.size > 0) state.chunks.push(e.data);
      };
      rec.onerror = function () {
        setStatus('Erro no gravador nativo. Ative "Modo compatibilidade (WAV)" abaixo e tente novamente.', 'text-danger');
      };
      rec.onstop = function () {
        var firstType = (state.chunks[0] && state.chunks[0].type) || '';
        var realMime = rec.mimeType || firstType || state.chosenMime || 'audio/webm';
        var ext = extForMime(realMime);
        var blob = new Blob(state.chunks, { type: cleanMime(realMime) || 'audio/' + ext });
        stopTracksAndGraph();
        showPreview(blob, 'gravacao.' + ext, ext.toUpperCase());
      };

      // timeslice=500ms melhora confiabilidade em Safari e Firefox
      rec.start(500);

      if (ctx) {
        try {
          var src = ctx.createMediaStreamSource(stream);
          state.sourceNode = src;
          startVuMeter(ctx, src);
        } catch (e) { /* segue sem VU meter */ }
      }

      if (typeof rec.pause === 'function' && typeof rec.resume === 'function') {
        btnPause.classList.remove('d-none');
      } else {
        btnPause.classList.add('d-none');
      }
      if (engineBadge) {
        var label = extForMime(rec.mimeType || mime || 'audio/webm').toUpperCase();
        engineBadge.textContent = label;
      }
    }

    function handleStart() {
      // Cria AudioContext dentro do clique do usuário (requisito Safari/macOS)
      var preCtx = null;
      try { preCtx = createAudioCtx(); } catch (e) { preCtx = null; }

      setStatus('Solicitando acesso ao microfone…', 'text-muted');
      requestMicStream()
        .then(function (st) {
          state.stream = st;
          state.audioCtx = preCtx;
          state.recording = true;
          state.paused = false;
          preview.classList.add('d-none');

          // Atualiza rótulos dos microfones após permissão concedida
          listarMicrofones();

          var forceWav = !!(wavChk && wavChk.checked);
          var mime = forceWav ? null : pickSupportedMime();

          if (!forceWav && mime !== null) {
            try {
              startMediaRecorderEngine(st, preCtx, mime);
            } catch (e) {
              // fallback automático para WAV universal
              startWavEngine(st, preCtx);
            }
          } else {
            startWavEngine(st, preCtx);
          }

          startTimer();
          btnStart.classList.add('d-none');
          btnStop.classList.remove('d-none');
          setStatus('Gravando… fale próximo ao microfone.', 'text-danger');
        })
        .catch(function (err) {
          if (preCtx && preCtx.state !== 'closed') { try { preCtx.close(); } catch (e) {} }
          resetTimerAndBtns();
          // NUNCA esconde o botão Gravar — permite tentar novamente após liberar permissão
          setStatus(friendlyMicError(err), 'text-danger');
        });
    }

    function handlePause() {
      if (!state.recording) return;
      if (state.mode === 'mr' && state.recorder) {
        try {
          if (!state.paused) {
            state.recorder.pause();
            state.paused = true;
            btnPause.textContent = '▶ Retomar';
            setStatus('Gravação pausada.', 'text-muted');
          } else {
            state.recorder.resume();
            state.paused = false;
            btnPause.textContent = '⏸ Pausar';
            setStatus('Gravando…', 'text-danger');
          }
        } catch (e) {
          btnPause.classList.add('d-none');
        }
      } else if (state.mode === 'wav') {
        state.paused = !state.paused;
        btnPause.textContent = state.paused ? '▶ Retomar' : '⏸ Pausar';
        setStatus(state.paused ? 'Gravação pausada.' : 'Gravando…', state.paused ? 'text-muted' : 'text-danger');
      }
    }

    function handleStop() {
      if (!state.recording) return;
      if (state.tickId) { clearInterval(state.tickId); state.tickId = null; }
      var wasMode = state.mode;
      state.recording = false;
      state.paused = false;
      btnStart.classList.remove('d-none');
      btnPause.classList.add('d-none');
      btnPause.textContent = '⏸ Pausar';
      btnStop.classList.add('d-none');

      if (wasMode === 'mr' && state.recorder) {
        try {
          if (state.recorder.state === 'recording' && typeof state.recorder.requestData === 'function') {
            try { state.recorder.requestData(); } catch (e) {}
          }
          if (state.recorder.state !== 'inactive') state.recorder.stop();
          else stopTracksAndGraph();
        } catch (e) {
          stopTracksAndGraph();
          setStatus('Não foi possível finalizar a gravação. Tente o "Modo compatibilidade (WAV)".', 'text-danger');
        }
      } else if (wasMode === 'wav') {
        var sr = state.sampleRate || 44100;
        var chunks = state.pcmChunks.slice();
        state.pcmChunks = [];
        stopTracksAndGraph();
        var wavBlob = encodeWav16k(chunks, sr);
        showPreview(wavBlob, 'gravacao.wav', 'WAV 16kHz');
      } else {
        stopTracksAndGraph();
      }
    }

    function enviarBlob(fileObj, filename) {
      if (!fileObj) { setStatus('Nenhum áudio selecionado.', 'text-danger'); return; }
      if (fileObj.size === 0) { setStatus('Arquivo de áudio vazio (0 bytes).', 'text-danger'); return; }
      var fd = new FormData();
      fd.append('audio', fileObj, filename || fileObj.name || 'gravacao.webm');
      if (MODO === 'anamnese') fd.append('modo', 'audio');
      setStatus('Enviando e transcrevendo áudio (' + fmtSize(fileObj.size) + ')… aguarde alguns segundos.', 'text-primary');
      if (btnSend) btnSend.disabled = true;
      if (btnUpload) btnUpload.disabled = true;

      fetch(ENDPOINT, {
        method: 'POST',
        headers: {
          'X-CSRFToken': CSRF,
          'X-Requested-With': 'XMLHttpRequest',
        },
        credentials: 'same-origin',
        body: fd,
      })
        .then(function (r) {
          var ct = (r.headers.get('content-type') || '').toLowerCase();
          if (r.status === 401 || r.status === 403) {
            return { ok: false, erro: 'Sessão expirada ou bloqueio CSRF (' + r.status + '). Recarregue a página e tente novamente.' };
          }
          if (r.status === 413) {
            return { ok: false, erro: 'Áudio grande demais (acima do limite do servidor).' };
          }
          if (ct.indexOf('application/json') !== -1) {
            return r.json();
          }
          if (MODO === 'anamnese' && r.ok) {
            return { ok: true, mensagem: 'Áudio enviado para a fila da IA! Atualize em instantes para revisar.' };
          }
          return { ok: false, erro: 'Resposta inesperada do servidor (HTTP ' + r.status + ').' };
        })
        .then(function (d) {
          if (!d || !d.ok) {
            setStatus((d && d.erro) || 'Não foi possível transcrever o áudio.', 'text-danger');
            return;
          }
          if (MODO === 'anamnese') {
            setStatus(d.mensagem || 'Áudio enviado para a fila da IA! Atualize em instantes para revisar.', 'text-success');
            return;
          }
          var target = document.querySelector(TARGET_SEL);
          if (target) {
            target.value = (target.value ? target.value.trim() + '\n\n' : '') + d.texto;
            target.dispatchEvent(new Event('input', { bubbles: true }));
            target.focus();
          }
          setStatus('Transcrição adicionada ao campo! (' + (d.formato ? d.formato.toUpperCase() : 'OK') + ')', 'text-success');
        })
        .catch(function () {
          setStatus('Falha ao enviar áudio. Verifique a conexão ou use a opção de texto manual.', 'text-danger');
        })
        .finally(function () {
          if (btnSend) btnSend.disabled = false;
          if (btnUpload) btnUpload.disabled = false;
        });
    }

    btnStart.addEventListener('click', handleStart);
    btnPause.addEventListener('click', handlePause);
    btnStop.addEventListener('click', handleStop);
    if (btnDiscard) btnDiscard.addEventListener('click', clearPreview);
    btnSend.addEventListener('click', function () { enviarBlob(state.blob, state.filename); });
    btnUpload.addEventListener('click', function () {
      var f = fileInp.files && fileInp.files[0];
      if (!f) { setStatus('Selecione um arquivo de áudio primeiro.', 'text-danger'); return; }
      enviarBlob(f, f.name);
    });
  }

  global.AcuOSAudio = { init: init };
})(window);
