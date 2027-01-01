(function () {
  'use strict';

  var slotsEl = Array.prototype.slice.call(document.querySelectorAll('.upload-slot'));
  var runBtn = document.getElementById('runInference');
  var exampleBtn = document.getElementById('loadExample');
  var statusEl = document.getElementById('modelStatus');
  var statusText = document.getElementById('statusText');
  var resultCanvas = document.getElementById('resultCanvas');
  var resultEmpty = document.getElementById('resultEmpty');
  var lesionPctEl = document.getElementById('lesionPct');
  if (!runBtn || !resultCanvas || !slotsEl.length) return;

  var state = {
    slots: { flair: null, dwi: null, adc: null },
    busy: false,
    example: false,
    session: null,
    ortLoaded: false
  };
  var ctx = resultCanvas.getContext('2d');
  var SIZE = 128;
  var THRESHOLD = 0.8;

  function setStatus(text, cls) {
    if (statusText) statusText.textContent = text;
    if (statusEl) statusEl.className = 'model-status' + (cls ? ' ' + cls : '');
  }

  function updateRun() {
    var ready = state.slots.flair && state.slots.dwi && state.slots.adc;
    runBtn.disabled = !ready || state.busy;
    if (!state.busy) runBtn.textContent = state.session ? '重新分割' : '开始本地分割';
  }

  function setSlot(key, img, raw) {
    var slot = slotsEl.find(function (s) { return s.getAttribute('data-slot') === key; });
    if (!slot) return;
    slot.classList.add('has-image');
    var preview = slot.querySelector('.slot-preview img');
    if (preview) preview.src = img.src;
    state.slots[key] = { img: img, raw: !!raw };
    updateRun();
  }

  function readFile(file, key) {
    if (!file) return;
    if (!/^image\//.test(file.type)) {
      setStatus('请选择 PNG 或 JPEG 图片', 'error');
      return;
    }
    var reader = new FileReader();
    reader.onload = function () {
      var img = new Image();
      img.onload = function () {
        state.example = false;
        setSlot(key, img, false);
        setStatus('已载入 ' + key.toUpperCase() + ' 切片，继续选择其余切片', '');
      };
      img.onerror = function () { setStatus('图片读取失败，请换一张图片', 'error'); };
      img.src = reader.result;
    };
    reader.onerror = function () { setStatus('图片读取失败，请重试', 'error'); };
    reader.readAsDataURL(file);
  }

  slotsEl.forEach(function (slot) {
    var key = slot.getAttribute('data-slot');
    var input = slot.querySelector('input[type=file]');
    if (input) {
      input.addEventListener('change', function () {
        var file = input.files && input.files[0];
        readFile(file, key);
        input.value = '';
      });
    }
    slot.addEventListener('dragover', function (e) { e.preventDefault(); slot.classList.add('drag'); });
    slot.addEventListener('dragleave', function () { slot.classList.remove('drag'); });
    slot.addEventListener('drop', function (e) {
      e.preventDefault();
      slot.classList.remove('drag');
      var files = e.dataTransfer && e.dataTransfer.files;
      if (files && files.length) readFile(files[0], key);
    });
  });

  function loadImage(src) {
    return new Promise(function (resolve, reject) {
      var img = new Image();
      img.onload = function () { resolve(img); };
      img.onerror = function () { reject(new Error('failed to load ' + src)); };
      img.src = src;
    });
  }

  if (exampleBtn) {
    exampleBtn.addEventListener('click', function () {
      if (state.busy) return;
      setStatus('正在加载示例病例 #0193…', 'loading');
      exampleBtn.disabled = true;
      var imgs = window.NEUROSEG_DEMO_IMAGES || {
        flair: 'assets/demo/flair.png',
        dwi: 'assets/demo/dwi.png',
        adc: 'assets/demo/adc.png'
      };
      Promise.all([
        loadImage(imgs.flair),
        loadImage(imgs.dwi),
        loadImage(imgs.adc)
      ]).then(function (loaded) {
        var imgs = loaded;
        setSlot('flair', imgs[0], true);
        setSlot('dwi', imgs[1], true);
        setSlot('adc', imgs[2], true);
        state.example = true;
        setStatus('示例病例已载入，点击“开始本地分割”即可运行', 'ready');
      }).catch(function (err) {
        console.error(err);
        setStatus('示例加载失败，请刷新后重试', 'error');
      }).then(function () {
        exampleBtn.disabled = false;
        updateRun();
      });
    });
  }

  function loadOrt() {
    if (window.ort) return Promise.resolve(window.ort);
    if (state.ortLoaded) return Promise.resolve(window.ort);
    return new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      s.src = 'assets/vendor/ort/ort.wasm.min.js';
      s.onload = function () {
        state.ortLoaded = true;
        if (!window.ort) { reject(new Error('onnxruntime missing')); return; }
        window.ort.env.wasm.wasmPaths = 'https://cdn.jsdelivr.net/npm/onnxruntime-web@1.22.0/dist/';
        window.ort.env.wasm.numThreads = 1;
        window.ort.env.logLevel = 'error';
        resolve(window.ort);
      };
      s.onerror = function () { reject(new Error('无法加载 ONNX Runtime')); };
      document.head.appendChild(s);
    });
  }

  function fetchModelBuffer() {
    var cdn = 'https://cdn.jsdelivr.net/gh/nieces008/stroke-lesion-course@main/site/assets/model/cnn.onnx';
    var local = 'assets/model/cnn.onnx';
    function get(url) {
      return fetch(url).then(function (res) {
        if (!res.ok) throw new Error('模型文件加载失败');
        return res.arrayBuffer();
      });
    }
    return get(cdn).catch(function () { return get(local); });
  }

  function ensureSession() {
    if (state.session) return Promise.resolve(state.session);
    return loadOrt().then(function (ort) {
      return fetchModelBuffer().then(function (buf) {
        return ort.InferenceSession.create(buf, {
          executionProviders: ['wasm'],
          graphOptimizationLevel: 'all'
        });
      });
    }).then(function (session) {
      state.session = session;
      return session;
    });
  }

  function robustNorm(gray) {
    var vals = [];
    for (var i = 0; i < gray.length; i++) {
      if (gray[i] > 2) vals.push(gray[i]);
    }
    var out = new Float32Array(SIZE * SIZE);
    if (vals.length < 50) return out;
    vals.sort(function (a, b) { return a - b; });
    var p1 = vals[Math.floor((vals.length - 1) * 0.01)];
    var p99 = vals[Math.floor((vals.length - 1) * 0.99)];
    if (p99 <= p1 + 1e-4) return out;
    for (var j = 0; j < gray.length; j++) {
      if (gray[j] > 2) {
        var v = (gray[j] - p1) / (p99 - p1);
        out[j] = Math.min(1, Math.max(0, v));
      }
    }
    return out;
  }

  function preprocess(img, raw) {
    var c = document.createElement('canvas');
    c.width = SIZE; c.height = SIZE;
    var g = c.getContext('2d', { willReadFrequently: true });
    g.drawImage(img, 0, 0, SIZE, SIZE);
    var d = g.getImageData(0, 0, SIZE, SIZE).data;
    var gray = new Float32Array(SIZE * SIZE);
    for (var i = 0, j = 0; i < d.length; i += 4, j++) {
      gray[j] = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
    }
    if (raw) {
      var out = new Float32Array(SIZE * SIZE);
      for (var k = 0; k < out.length; k++) out[k] = Math.min(1, Math.max(0, gray[k] / 255));
      return out;
    }
    return robustNorm(gray);
  }

  function renderResult(fail, pct, example) {
    var img = state.slots.flair.img;
    ctx.imageSmoothingEnabled = true;
    ctx.clearRect(0, 0, resultCanvas.width, resultCanvas.height);
    ctx.drawImage(img, 0, 0, resultCanvas.width, resultCanvas.height);
    var imageData = ctx.getImageData(0, 0, resultCanvas.width, resultCanvas.height);
    var data = imageData.data;
    var scale = resultCanvas.width / SIZE;
    var color = [228, 87, 86];
    var alpha = 0.52;
    var count = 0;
    for (var y = 0; y < SIZE; y++) {
      for (var x = 0; x < SIZE; x++) {
        if (fail[y * SIZE + x] < THRESHOLD) continue;
        count++;
        var x0 = Math.floor(x * scale), y0 = Math.floor(y * scale);
        var x1 = Math.ceil((x + 1) * scale), y1 = Math.ceil((y + 1) * scale);
        for (var yy = y0; yy < y1; yy++) {
          for (var xx = x0; xx < x1; xx++) {
            if (xx < 0 || yy < 0 || xx >= resultCanvas.width || yy >= resultCanvas.height) continue;
            var p = (yy * resultCanvas.width + xx) * 4;
            data[p] = Math.round(data[p] * (1 - alpha) + color[0] * alpha);
            data[p + 1] = Math.round(data[p + 1] * (1 - alpha) + color[1] * alpha);
            data[p + 2] = Math.round(data[p + 2] * (1 - alpha) + color[2] * alpha);
            data[p + 3] = 255;
          }
        }
      }
    }
    ctx.putImageData(imageData, 0, 0);
    if (resultEmpty) resultEmpty.classList.add('hidden');
    var pctText = (count / (SIZE * SIZE) * 100).toFixed(2) + '%';
    if (lesionPctEl) lesionPctEl.textContent = pctText;
    if (count === 0) {
      setStatus('完成 · 在阈值 0.80 下未检出病灶区域', 'ready');
    } else if (example) {
      setStatus('完成 · 示例病例预测病灶占切片 ' + pctText + '（该例 CNN Dice 0.740）', 'ready');
    } else {
      setStatus('完成 · 预测病灶占切片 ' + pctText, 'ready');
    }
  }

  runBtn.addEventListener('click', function () {
    if (state.busy) return;
    if (!state.slots.flair || !state.slots.dwi || !state.slots.adc) return;
    state.busy = true;
    runBtn.disabled = true;
    runBtn.textContent = '处理中…';
    setStatus(state.session ? '正在推理…' : '正在加载浏览器推理引擎和 CNN 模型（约 16 MB）…', 'loading');

    ensureSession().then(function (session) {
      setStatus('模型已就绪，正在推理…', 'loading');
      var flair = preprocess(state.slots.flair.img, state.slots.flair.raw);
      var dwi = preprocess(state.slots.dwi.img, state.slots.dwi.raw);
      var adc = preprocess(state.slots.adc.img, state.slots.adc.raw);
      var input = new Float32Array(3 * SIZE * SIZE);
      input.set(flair, 0);
      input.set(dwi, SIZE * SIZE);
      input.set(adc, 2 * SIZE * SIZE);
      var tensor = new window.ort.Tensor('float32', input, [1, 3, SIZE, SIZE]);
      var feeds = {};
      feeds[session.inputNames ? session.inputNames[0] : 'input'] = tensor;
      return session.run(feeds);
    }).then(function (results) {
      var name = (state.session.outputNames && state.session.outputNames[0]) ||
        (window.ort && window.ort.InferenceSession ? 'prob' : Object.keys(results)[0]);
      var out = results[name] || results[Object.keys(results)[0]];
      renderResult(out.data, null, state.example);
    }).catch(function (err) {
      console.error(err);
      setStatus('运行失败：' + (err && err.message ? err.message : '未知错误') + '。请刷新页面重试。', 'error');
    }).then(function () {
      state.busy = false;
      updateRun();
    });
  });

  updateRun();
})();
