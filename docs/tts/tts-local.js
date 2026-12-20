/* 本站自带离线朗读引擎 · 主线程外壳
 * - 引擎在 tts/engine-worker.js 里跑（wasm + onnx），不装任何外部服务、不读取系统语音
 * - 两个 worker 并行合成，边播边算下一题，所以「听题」不会一句一等
 * - 语速：慢速靠合成拉长，快速靠播放端变调不变声（preservesPitch），最高 4×
 * 对外：window.TTSLocal
 */
(function (g) {
  var SCRIPT = (document.currentScript && document.currentScript.src) || (location.href);
  var BASE = new URL('.', SCRIPT).href;
  /* 大件（模型 63MB、音素库 18MB、ort wasm 10MB）放国内对象存储，GitHub Pages 只有 ~70KB/s。
     脚本类（worker、ort.min.js）必须同源，仍走 BASE。本地调试直接用本地目录。 */
  var ASSET = (function () {
    try {
      if (/^(localhost|127\.0\.0\.1|\[::1\])$/i.test(location.hostname)) return BASE;
      return 'https://lingdu-tts.tos-cn-beijing.volces.com/';
    } catch (e) { return BASE; }
  })();
  var ORT = BASE + 'ort/';
  /* worker 脚本带上主脚本的版本号，避免浏览器用缓存的旧引擎代码 */
  var QS = SCRIPT.indexOf('?') >= 0 ? SCRIPT.slice(SCRIPT.indexOf('?')) : '';
  /* 模型 63MB，GitHub Pages 在国内拉得很慢；线上时给几个 GitHub 加速镜像，让 worker 探针挑最快的 */
  var MIRRORS = (function () {
    try {
      if (!/github\.io$/i.test(location.hostname)) return [];
      var raw = 'https://raw.githubusercontent.com/MedianiGray/lingdu/main/docs/tts/';
      return [
        'https://ghfast.top/' + raw,
        'https://gh-proxy.com/' + raw,
        'https://ghproxy.net/' + raw
      ];
    } catch (e) { return []; }
  })();

  var S = {
    pool: [], size: 0, ready: 0, model: 'medium', err: '',
    boot: null, seq: 0, wait: {}, audio: null, url: '', cache: new Map(), sr: 22050,
    playing: null, progress: null, starting: false
  };

  function makeWorker() {
    var w = new Worker(BASE + 'engine-worker.js' + QS);
    var slot = { w: w, busy: false, ready: false, id: S.pool.length };
    w.onmessage = function (e) {
      var m = e.data || {};
      if (m.type === 'ready') {
        slot.ready = true;
        S.sr = m.sr || 22050;
        S.ready++;
        pump();
      } else if (m.type === 'progress') {
        if (S.progress) S.progress(m.got / Math.max(1, m.total));
      } else if (m.type === 'pcm') {
        var p = S.wait[m.id];
        slot.busy = false;
        delete S.wait[m.id];
        pump();
        if (p) { p.resolve({ pcm: m.pcm, sr: m.sr, ms: m.ms }); }
      } else if (m.type === 'error') {
        var q = S.wait[m.id];
        slot.busy = false;
        delete S.wait[m.id];
        pump();
        if (q) q.reject(new Error(m.msg));
        else S.err = m.msg;
      }
    };
    w.onerror = function (e) { S.err = (e && e.message) || '引擎线程异常'; };
    S.pool.push(slot);
    return slot;
  }

  /* 排队等空闲 worker 的合成任务 */
  var Q = [];
  function pump() {
    for (var i = 0; i < Q.length; i++) {
      var job = Q[i], slot = null;
      for (var k = 0; k < S.pool.length; k++) {
        if (S.pool[k].ready && !S.pool[k].busy) { slot = S.pool[k]; break; }
      }
      if (!slot) return;
      slot.busy = true;
      Q.splice(i, 1); i--;
      S.wait[job.id] = job;
      slot.w.postMessage({ cmd: 'synth', id: job.id, text: job.text, ls: job.ls, model: S.model, base: BASE, ort: ORT, asset: ASSET, mirrors: MIRRORS });
    }
  }

  function boot(onProg) {
    if (S.boot) { if (onProg) S.progress = onProg; return S.boot; }
    S.progress = onProg || null;
    S.err = '';
    var want = Math.max(1, Math.min(2, Math.floor((navigator.hardwareConcurrency || 2) / 3) || 1));
    S.size = want;
    S.boot = new Promise(function (resolve, reject) {
      var to = setTimeout(function () { reject(new Error(S.err || '引擎加载超时')); }, 240000);
      /* 第一个 worker 先装（模型落进 Cache Storage），装好再逐个起，避免重复下载 */
      var first = makeWorker();
      first.w.postMessage({ cmd: 'init', model: S.model, base: BASE, ort: ORT, asset: ASSET, mirrors: MIRRORS });
      var iv = setInterval(function () {
        if (S.err) { clearInterval(iv); clearTimeout(to); reject(new Error(S.err)); return; }
        if (!first.ready) return;
        clearInterval(iv); clearTimeout(to);
        /* 第一个能出声就先让用户用起来，其余线程后台慢慢起 */
        resolve(true);
        var more = setInterval(function () {
          if (S.err || S.pool.length >= S.size) { clearInterval(more); return; }
          var nw = makeWorker();
          nw.w.postMessage({ cmd: 'init', model: S.model, base: BASE, ort: ORT, asset: ASSET, mirrors: MIRRORS });
        }, 800);
      }, 120);
    });
    return S.boot;
  }

  function toWav(pcm, sr) {
    var n = pcm.length, buf = new ArrayBuffer(44 + n * 2), v = new DataView(buf);
    function ws(o, s) { for (var i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); }
    ws(0, 'RIFF'); v.setUint32(4, 36 + n * 2, true); ws(8, 'WAVEfmt ');
    v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, sr, true); v.setUint32(28, sr * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
    ws(36, 'data'); v.setUint32(40, n * 2, true);
    var o = 44;
    for (var i = 0; i < n; i++) {
      var s = pcm[i];
      s = s < -1 ? -1 : (s > 1 ? 1 : s);
      v.setInt16(o, s < 0 ? s * 0x8000 : s * 0x7fff, true);
      o += 2;
    }
    return new Blob([buf], { type: 'audio/wav' });
  }

  /* 慢速：合成时拉长（自然）；快速：按原速合成，播放端加速（不变调） */
  function plan(rate) {
    var r = Math.max(0.25, Math.min(8, Number(rate) || 1));
    if (r < 1) return { ls: 1 / r, play: 1 };
    /* 4× 以内全靠播放端变速；再快就让合成端一起压缩时长，
       这样 5–8× 也是真快，且音频短一半、CPU 更省，不会卡在合成上 */
    if (r <= 4) return { ls: 1, play: r };
    return { ls: 4 / r, play: 4 };
  }

  function synth(text, rate) {
    var p = plan(rate);
    var key = p.ls + '|' + text;
    if (S.cache.has(key)) return S.cache.get(key);
    var id = ++S.seq;
    var pr = new Promise(function (resolve, reject) {
      var job = { id: id, text: text, ls: p.ls, resolve: resolve, reject: reject };
      Q.push(job);
      pump();
      setTimeout(function () {
        if (S.wait[id] || Q.indexOf(job) >= 0) {
          delete S.wait[id];
          var ix = Q.indexOf(job); if (ix >= 0) Q.splice(ix, 1);
          reject(new Error('合成超时'));
        }
      }, 90000);
    }).then(function (r) { return toWav(r.pcm, r.sr || S.sr); });
    S.cache.set(key, pr);
    if (S.cache.size > 24) { S.cache.delete(S.cache.keys().next().value); }
    return pr;
  }

  function prefetch(text, rate) {
    if (!text || !S.ready) return;
    try { synth(text, rate).catch(function () { }); } catch (e) { }
  }

  function stop() {
    if (S.audio) {
      try { S.audio.onended = null; S.audio.onerror = null; S.audio.pause(); } catch (e) { }
      S.audio = null;
    }
    if (S.playing && S.playing.reject) {
      var r = S.playing; S.playing = null;
      r.reject({ interrupted: true });
    }
  }

  function speak(text, opt) {
    opt = opt || {};
    var p = plan(opt.rate || 1);
    return new Promise(function (resolve, reject) {
      S.playing = { reject: reject };
      synth(text, opt.rate || 1).then(function (blob) {
        if (!S.playing || S.playing.reject !== reject) { reject({ interrupted: true }); return; }
        if (!S.audio) S.audio = new Audio();
        var a = S.audio;
        if (S.url) { try { URL.revokeObjectURL(S.url); } catch (e) { } }
        S.url = URL.createObjectURL(blob);
        a.src = S.url;
        a.preservesPitch = true;
        a.mozPreservesPitch = true;
        a.webkitPreservesPitch = true;
        a.playbackRate = p.play;
        a.onended = function () {
          S.audio = null; S.playing = null; resolve(1);
        };
        a.onerror = function () {
          S.audio = null; S.playing = null; reject(new Error('播放失败'));
        };
        var pr = a.play();
        if (pr && pr.catch) pr.catch(function (e) { S.playing = null; reject(e); });
      }).catch(function (e) {
        S.playing = null;
        reject(e);
      });
    });
  }

  function pause() { if (S.audio) { try { S.audio.pause(); } catch (e) { } } }
  function resume() { if (S.audio) { try { var p = S.audio.play(); if (p && p.catch) p.catch(function () { }); } catch (e) { } } }

  g.TTSLocal = {
    base: BASE,
    boot: boot,
    ensure: function (onProg) { return boot(onProg); },
    speak: speak,
    prefetch: prefetch,
    stop: stop,
    pause: pause,
    resume: resume,
    synth: synth,
    ready: function () { return S.ready > 0; },
    busy: function () { return !!S.audio; },
    state: function () { return { ready: S.ready, size: S.size, err: S.err, booting: !!S.boot }; },
    rateLimit: function () { return { min: 0.25, max: 8, playMax: 4 }; }
  };
})(window);
