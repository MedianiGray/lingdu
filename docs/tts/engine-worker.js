/* 本站自带朗读引擎 · 后台线程
 * espeak-ng(中文音素化) + piper VITS onnx 推理，产出 22050Hz 单声道 PCM。
 * 不依赖系统语音：模型和 wasm 都随站点走，离线也能念。
 */
var STATE = { ready: false, model: '', cfg: null, sess: null, sr: 22050, base: '', asset: '', ort: '', mirrors: [] };
var MODELS = { medium: 'zh_CN-huayan-medium.onnx' };
var CACHE = 'ld-tts-v2';

function url(name) {
  return STATE.base + name;
}

/* 模型下载：先试 Range 分片并行（单连接常被限速），不支持就整包下 */
/* 多源竞速：GitHub Pages 在国内慢，先拿 256KB 探针比一下各个镜像谁快，再照最快的那个下 */
async function pickSrc(u, mirrors) {
  var name = u.split('/').pop();
  var base = u.slice(0, u.length - name.length);
  var list = [base];
  (mirrors || []).forEach(function (m) { if (m && list.indexOf(m) < 0) list.push(m); });
  if (list.length < 2) return base;
  var probes = list.map(function (b) {
    return new Promise(function (res) {
      var t0 = Date.now(), ac = new AbortController();
      var tm = setTimeout(function () { try { ac.abort(); } catch (e) { } res(null); }, 4500);
      fetch(b + name, { headers: { Range: 'bytes=0-262143' }, signal: ac.signal })
        .then(function (r) { if (!r.ok && r.status !== 206) throw new Error('x'); return r.arrayBuffer(); })
        .then(function () { clearTimeout(tm); res({ b: b, ms: Date.now() - t0 }); })
        .catch(function () { clearTimeout(tm); res(null); });
    });
  });
  var rs = (await Promise.all(probes)).filter(Boolean);
  if (!rs.length) return base;
  rs.sort(function (a, b) { return a.ms - b.ms; });
  if (rs[0].b !== base) self.postMessage({ type: 'mirror', base: rs[0].b, ms: rs[0].ms });
  return rs[0].b;
}

async function fetchModel(u, mirrors, asset) {
  var cache = null;
  try { cache = await caches.open(CACHE); } catch (e) { cache = null; }
  if (cache) {
    try {
      var hit = await cache.match(u);
      if (hit) {
        var ab0 = await hit.arrayBuffer();
        self.postMessage({ type: 'cached', bytes: ab0.byteLength });
        return ab0;
      }
    } catch (e) { }
  }
  var name = u.split('/').pop();
  var src = asset || (await pickSrc(u, mirrors));
  var ab;
  try {
    ab = await grab(src + name);
  } catch (e) {
    /* 国内源不通就退回探针挑最快的那个 */
    src = await pickSrc(u, mirrors);
    ab = await grab(src + name);
  }
  if (cache) { try { await cache.put(u, new Response(ab.slice(0), { headers: { 'content-type': 'application/octet-stream' } })); } catch (e) { } }
  return ab;
}

async function grab(target) {
  var ab = null, total = 0;
  var seg = 8 * 1024 * 1024;
  try {
    /* Range 要预检，有的 CDN 不放行；8 秒拿不到就退回整包下载 */
    var ac = new AbortController();
    var tm = setTimeout(function () { ac.abort(); }, 8000);
    var probe = await fetch(target, { headers: { Range: 'bytes=0-' + (seg - 1) }, signal: ac.signal });
    clearTimeout(tm);
    var cr = probe.headers.get('content-range') || '';
    var m = cr.match(/\/(\d+)/);
    if (probe.status === 206 && m) total = +m[1];
    else if (probe.ok) {
      ab = await probe.arrayBuffer();
      total = 0;
    }
  } catch (e) {
    total = 0;
  }

  if (!ab && total > seg) {
    var n = Math.ceil(total / seg);
    var got = new Array(n), done = 0, arrived = 0;
    var jobs = [];
    for (var i = 0; i < n; i++) {
      (function (i) {
        var a = i * seg, b = Math.min(total, a + seg) - 1;
        jobs.push(fetch(target, { headers: { Range: 'bytes=' + a + '-' + b } }).then(function (r) {
          if (!r.ok && r.status !== 206) throw new Error('分片下载失败 ' + r.status);
          return r.arrayBuffer().then(function (buf) {
            got[i] = new Uint8Array(buf);
            done++; arrived += got[i].length;
            self.postMessage({ type: 'progress', got: arrived, total: total });
          });
        }));
      })(i);
    }
    await Promise.all(jobs);
    var out = new Uint8Array(total), off = 0;
    for (var k = 0; k < n; k++) { out.set(got[k], off); off += got[k].length; }
    ab = out.buffer;
  } else if (!ab) {
    var res = await fetch(target);
    if (!res.ok) throw new Error('模型下载失败 HTTP ' + res.status);
    total = +(res.headers.get('content-length') || 0);
    if (!res.body || total < 1000000) {
      ab = await res.arrayBuffer();
    } else {
      var reader = res.body.getReader(), chunks = [], g = 0, last = 0;
      for (;;) {
        var rr = await reader.read();
        if (rr.done) break;
        chunks.push(rr.value); g += rr.value.length;
        if (g - last > 1024 * 1024) { last = g; self.postMessage({ type: 'progress', got: g, total: total }); }
      }
      var o2 = new Uint8Array(g), p2 = 0;
      for (var j = 0; j < chunks.length; j++) { o2.set(chunks[j], p2); p2 += chunks[j].length; }
      ab = o2.buffer;
    }
  }
  return ab;
}

/* 音素化：一次调用可以送多句，piper_phonemize 每句吐一行 JSON */
function phonemize(texts) {
  return new Promise(function (resolve, reject) {
    var got = [], want = texts.length, done = false;
    var id = setTimeout(function () {
      if (!done) { done = true; reject(new Error('音素化超时')); }
    }, 30000);
    function finish(err) {
      if (done) return;
      done = true; clearTimeout(id);
      if (err) reject(err); else if (got.length < want) reject(new Error('音素数据不全')); else resolve(got);
    }
    createPiperPhonemize({
      print: function (data) {
        try {
          var j = JSON.parse(data);
          if (j && j.phoneme_ids) { got.push(j.phoneme_ids); if (got.length >= want) finish(); }
        } catch (e) { }
      },
      printErr: function (msg) { if (/error|Error|FATAL/.test(msg)) finish(new Error(String(msg).slice(0, 160))); },
      locateFile: function (f) {
        if (/\.wasm$/.test(f)) return STATE.asset + 'piper_phonemize.wasm';
        if (/\.data$/.test(f)) return STATE.asset + 'piper_phonemize.data';
        return STATE.asset + f;
      }
    }).then(function (mod) {
      try {
        var input = texts.map(function (t) { return { text: String(t) }; });
        mod.callMain(['-l', STATE.cfg.espeak.voice, '--input', JSON.stringify(input), '--espeak_data', '/espeak-ng-data']);
        setTimeout(function () { if (!done && got.length >= want) finish(); }, 50);
      } catch (e) { finish(e); }
    }).catch(function (e) { finish(e); });
  });
}

async function init(model, base, ortBase, mirrors, asset) {
  model = MODELS[model] ? model : 'medium';
  STATE.base = base;
  STATE.asset = asset || base;
  STATE.ort = ortBase || (base + 'ort/');
  STATE.mirrors = mirrors || [];
  if (STATE.ready && STATE.model === model) return;
  STATE.ready = false;
  if (!self.ort) importScripts(STATE.ort + 'ort.min.js');
  if (!self.createPiperPhonemize) importScripts(STATE.asset + 'piper_phonemize.js');
  ort.env.wasm.wasmPaths = STATE.asset;
  ort.env.wasm.numThreads = 1;
  ort.env.logLevel = 'error';
  var file = MODELS[model];
  STATE.cfg = await (await fetch(url(file + '.json'))).json();
  STATE.sr = (STATE.cfg.audio && STATE.cfg.audio.sample_rate) || 22050;
  STATE.sess = await ort.InferenceSession.create(new Uint8Array(await fetchModel(url(file), STATE.mirrors, STATE.asset)), { graphOptimizationLevel: 'basic' });
  STATE.model = model;
  STATE.ready = true;
  self.postMessage({ type: 'ready', model: model, sr: STATE.sr });
}

async function synthOne(ids, lsMul) {
  var inf = STATE.cfg.inference || {};
  var ls = (inf.length_scale || 1) * (lsMul || 1);
  var feeds = {
    input: new ort.Tensor('int64', BigInt64Array.from(ids, function (x) { return BigInt(x); }), [1, ids.length]),
    input_lengths: new ort.Tensor('int64', BigInt64Array.from([BigInt(ids.length)]), [1]),
    scales: new ort.Tensor('float32', Float32Array.from([
      inf.noise_scale != null ? inf.noise_scale : 0.667,
      ls,
      inf.noise_w != null ? inf.noise_w : 0.8
    ]), [3])
  };
  if (STATE.cfg.speaker_id_map && Object.keys(STATE.cfg.speaker_id_map).length) {
    feeds.sid = new ort.Tensor('int64', BigInt64Array.from([0n]), [1]);
  }
  var out = await STATE.sess.run(feeds);
  return out[Object.keys(out)[0]].data;
}

self.onmessage = async function (e) {
  var m = e.data || {};
  try {
    if (m.cmd === 'init') {
      await init(m.model, m.base, m.ort, m.mirrors, m.asset);
    } else if (m.cmd === 'synth') {
      if (!STATE.ready) await init(m.model, m.base, m.ort, m.mirrors, m.asset);
      var t0 = Date.now();
      var idsAll = await phonemize([m.text]);
      var pcm = await synthOne(idsAll[0], m.ls || 1);
      self.postMessage({ type: 'pcm', id: m.id, pcm: pcm, ms: Date.now() - t0, sr: STATE.sr }, [pcm.buffer]);
    }
  } catch (err) {
    self.postMessage({ type: 'error', id: m.id || 0, msg: (err && err.message) || String(err) });
  }
};
