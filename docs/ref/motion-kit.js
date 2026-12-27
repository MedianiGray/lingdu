/* 灵度 · 动效工具箱 motion-kit.js（2026-12-26）
 * 零依赖、按需调用、不引入第三方库。全部效果在 prefers-reduced-motion 下降级成静态一帧。
 *
 * 用法：
 *   <script src="../../motion-kit.js"></script>
 *   LDMotion.wave(canvasEl, {amp:6, speed:1.2});
 *   LDMotion.venom(buttonEl);
 *   LDMotion.spiral(containerEl);
 *   LDMotion.particles(canvasEl, {text:'灵', color:'#4FBF98'});
 *   LDMotion.ascii(el, {text:'LINGDU'});
 *   LDMotion.shatter(canvasEl, {stage:stageEl});
 *   LDMotion.tilt(el);          // 3D 视差：单容器跟随鼠标倾斜
 *
 * 纪律：一个效果一个函数，谁用谁调；工具页（刷题、背诵）不调这些。
 */
(function () {
  'use strict';
  var K = {};

  /* 静止判定（2026 口径）：以下任一成立就整页不动——
   * 1) URL 带 ?still=1；2) 访客点过「静止」并存了记忆；3) 系统开了减少动画；
   * 4) 设备明显吃紧（≤2 核或 ≤1GB 内存）。动效是附加层，缺了信息照样读全。 */
  var STILL = (function () {
    try {
      if (/[?&]still=1/.test(location.search)) return true;
      var v = localStorage.getItem('ld-still');
      if (v === '1') return true;
      if (v === '0') return false;
    } catch (e) {}
    try {
      if (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches) return true;
    } catch (e) {}
    var hc = navigator.hardwareConcurrency || 8, dm = navigator.deviceMemory || 8;
    if (hc <= 2 || dm <= 1) return true;   /* 真正吃紧才自动降级：4 核机、多数中端手机仍可动 */
    return false;
  })();

  function reduce() { return STILL; }
  K.isStill = function () { return STILL; };
  K.setStill = function (on) {
    try { localStorage.setItem('ld-still', on ? '1' : '0'); } catch (e) {}
    var u = location.pathname + location.hash;
    location.replace(on ? (u + (u.indexOf('?') < 0 ? '?' : '&') + 'still=1') : u);
  };
  /* 标准开关：放在页头，一个按钮，写着当前状态 */
  K.switchUI = function (host) {
    if (!host) return;
    var b = document.createElement('button');
    b.type = 'button';
    var short = window.innerWidth < 560;
    b.textContent = STILL ? (short ? '静止' : '静止 · 点开始动') : (short ? '动态' : '动态 · 点静止');
    b.title = STILL ? '当前为静态版：点一下开启动效' : '当前为动态版：点一下改成静态';
    b.setAttribute('aria-pressed', STILL ? 'true' : 'false');
    b.style.cssText = 'font:600 11.5px/1 -apple-system,"PingFang SC",sans-serif;color:#0E5A46;' +
      'border:1px solid #BFD8CD;background:#fff;border-radius:999px;padding:5px 10px;cursor:pointer';
    b.onclick = function () { K.setStill(!STILL); };
    host.appendChild(b);
  };
  function dpr() { return Math.min(window.devicePixelRatio || 1, 2); }

  function fit(cv) {
    var d = dpr(), w = cv.clientWidth || 300, h = cv.clientHeight || 200;
    cv.width = Math.round(w * d); cv.height = Math.round(h * d);
    var ctx = cv.getContext('2d');
    ctx.setTransform(d, 0, 0, d, 0, 0);
    return { ctx: ctx, w: w, h: h };
  }

  /* ---------- 01 爆炸视图：结构分层的滚动拆解（通用版） ----------
   * 传入 stage，内部 .part[data-dx][data-dy] 按滚动进度平移；文字随零件淡入。
   */
  K.boom = function (stage) {
    var parts = [].slice.call(stage.querySelectorAll('.part'));
    var bar = stage.querySelector('.prg');
    var hint = stage.querySelector('.hint');
    function upd() {
      var r = stage.getBoundingClientRect();
      var total = stage.offsetHeight - innerHeight;
      var p = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 1;
      var e = p < 0.5 ? p / 0.5 : (1 - p) / 0.5;
      e = e * e * (3 - 2 * e);
      for (var i = 0; i < parts.length; i++) {
        var el = parts[i];
        var dx = parseFloat(el.getAttribute('data-dx') || 0) * e;
        var dy = parseFloat(el.getAttribute('data-dy') || 0) * e;
        el.style.transform = 'translate(' + dx.toFixed(2) + 'px,' + dy.toFixed(2) + 'px)';
        var ts = el.querySelectorAll('text');
        for (var j = 0; j < ts.length; j++) ts[j].style.opacity = (e * 0.98).toFixed(3);
      }
      if (bar) bar.style.transform = 'scaleX(' + p.toFixed(3) + ')';
      if (hint) hint.style.opacity = p > 0.06 ? 0 : 1;
    }
    addEventListener('scroll', upd, { passive: true });
    addEventListener('resize', upd);
    upd();
    return { update: upd };
  };

  /* ---------- 03 液态扭曲：逐行正弦位移重绘 ---------- */
  K.wave = function (cv, opt) {
    opt = opt || {};
    var amp = opt.amp || 7, speed = opt.speed || 1.1, text = opt.text || '灵度工坊';
    var src = document.createElement('canvas'), t0 = performance.now(), raf = 0;
    var o = fit(cv);
    function paintSource(w, h) {
      src.width = w; src.height = h;
      var c = src.getContext('2d');
      var g = c.createLinearGradient(0, 0, w, h);
      g.addColorStop(0, '#0B2A22'); g.addColorStop(.55, '#1E7A5F'); g.addColorStop(1, '#4FBF98');
      c.fillStyle = g; c.fillRect(0, 0, w, h);
      c.globalAlpha = .18; c.fillStyle = '#fff';
      for (var x = 0; x < w; x += 26) c.fillRect(x, 0, 1, h);
      for (var y = 0; y < h; y += 26) c.fillRect(0, y, w, 1);
      c.globalAlpha = 1;
      c.fillStyle = 'rgba(6,18,14,.86)'; c.fillRect(0, 0, w, h);
      c.fillStyle = '#EAF6F0';
      c.font = '700 ' + Math.round(Math.min(w, h) * 0.22) + 'px -apple-system,"PingFang SC",sans-serif';
      c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillText(text, w / 2, h / 2 - h * 0.06);
      c.font = '500 ' + Math.round(Math.min(w, h) * 0.062) + 'px ui-monospace,Menlo,monospace';
      c.fillStyle = '#8ED9BC';
      c.fillText('WATER · DISTORTION', w / 2, h / 2 + h * 0.16);
    }
    paintSource(o.w, o.h);
    function frame(now) {
      var t = (now - t0) / 1000 * speed;
      var ctx = o.ctx, w = o.w, h = o.h;
      ctx.clearRect(0, 0, w, h);
      for (var y = 0; y < h; y += 1) {
        var fall = 1 - Math.abs(y / h - 0.5) * 0.8;
        var dx = Math.sin(y * 0.035 + t * 2.1) * amp * fall + Math.sin(y * 0.011 - t) * amp * 0.55 * fall;
        ctx.drawImage(src, 0, y, w, 1, dx, y, w, 1);
      }
      raf = requestAnimationFrame(frame);
    }
    if (reduce()) { o.ctx.drawImage(src, 0, 0, o.w, o.h); return; }
    raf = requestAnimationFrame(frame);
    addEventListener('resize', function () { o = fit(cv); paintSource(o.w, o.h); });
    return { stop: function () { cancelAnimationFrame(raf); } };
  };

  /* ---------- 04 毒液按钮：鼠标靠近时触手跟随 ---------- */
  K.venom = function (btn, opt) {
    if (reduce()) return;   /* 静止：一个触手都不伸 */
    opt = opt || {};
    var reach = opt.reach || 150, color = opt.color || '#4FBF98';
    var box = btn.parentNode, svg, path, core, blob;
    if (getComputedStyle(box).position === 'static') box.style.position = 'relative';
    svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    svg.setAttribute('class', 'vd-svg');
    svg.style.cssText = 'position:absolute;left:0;top:0;width:100%;height:100%;pointer-events:none;overflow:visible;z-index:0';
    path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    path.setAttribute('fill', 'none');
    path.setAttribute('stroke', color);
    path.setAttribute('stroke-width', '10');
    path.setAttribute('stroke-linecap', 'round');
    path.setAttribute('opacity', '0');
    path.style.filter = 'blur(3px)';
    svg.appendChild(path);
    blob = document.createElement('i');
    blob.style.cssText = 'position:absolute;width:34px;height:34px;border-radius:50%;background:' + color +
      ';filter:blur(6px);opacity:0;pointer-events:none;z-index:0;transform:translate(-50%,-50%)';
    box.appendChild(svg); box.appendChild(blob);
    btn.style.position = 'relative'; btn.style.zIndex = '1';
    var cx = 0, cy = 0, mx = 0, my = 0, on = false;
    function center() {
      var r = btn.getBoundingClientRect(), br = box.getBoundingClientRect();
      cx = r.left - br.left + r.width / 2; cy = r.top - br.top + r.height / 2;
    }
    function move(ev) {
      var br = box.getBoundingClientRect();
      mx = ev.clientX - br.left; my = ev.clientY - br.top;
      var d = Math.hypot(mx - cx, my - cy);
      var near = d < reach;
      if (!near && !on) return;
      on = near;
      center();
      var k = near ? Math.max(0, 1 - d / reach) : 0;
      path.setAttribute('opacity', (k * 0.85).toFixed(3));
      blob.style.opacity = (k * 0.75).toFixed(3);
      if (k > 0) {
        // 从按钮中心伸向鼠标，控制点偏向一侧偏移，形成触手弯曲
        var mxp = cx + (mx - cx) * 0.92, myp = cy + (my - cy) * 0.92;
        var nx = -(my - cy), ny = (mx - cx), nl = Math.hypot(nx, ny) || 1;
        var bend = 34 * k;
        var qx = (cx + mxp) / 2 + nx / nl * bend, qy = (cy + myp) / 2 + ny / nl * bend;
        path.setAttribute('d', 'M' + cx + ',' + cy + ' Q' + qx + ',' + qy + ' ' + mxp + ',' + myp);
        path.setAttribute('stroke-width', (4 + 9 * k).toFixed(1));
        blob.style.left = mxp + 'px'; blob.style.top = myp + 'px';
        blob.style.width = blob.style.height = (10 + 26 * k).toFixed(0) + 'px';
      }
    }
    function leave() {
      on = false;
      path.setAttribute('opacity', '0'); blob.style.opacity = '0';
    }
    addEventListener('pointermove', move, { passive: true });
    addEventListener('pointerdown', move, { passive: true });
    box.addEventListener('pointerleave', leave);
    addEventListener('scroll', leave, { passive: true });
    center();
    return { center: center };
  };

  /* ---------- 05 螺旋画廊：卡片绕中心缓慢旋转 ---------- */
  K.spiral = function (root, opt) {
    opt = opt || {};
    var cards = [].slice.call(root.querySelectorAll('[data-sp]'));
    if (!cards.length) return;
    var a0 = 0, rx = 0, ry = 0, t0 = performance.now(), raf;
    root.classList.add('sp-on');
    function layout() {
      rx = root.clientWidth * (opt.rx || 0.36);
      ry = root.clientHeight * (opt.ry || 0.17);
    }
    function frame(now) {
      var t = now / 1000;
      a0 = t * (opt.speed || 0.16);
      for (var i = 0; i < cards.length; i++) {
        var a = a0 + i * Math.PI * 2 / cards.length;
        var x = Math.cos(a) * rx, y = Math.sin(a) * ry;
        var depth = (Math.sin(a) + 1) / 2;              // 0 后 1 前
        var sc = 0.7 + depth * 0.42;
        cards[i].style.transform = 'translate(-50%,-50%) translate(' + x.toFixed(1) + 'px,' + y.toFixed(1) + 'px) scale(' + sc.toFixed(3) + ')';
        cards[i].style.zIndex = String(10 + Math.round(depth * 10));
        cards[i].style.opacity = (0.58 + depth * 0.42).toFixed(2);
      }
      raf = requestAnimationFrame(frame);
    }
    layout();
    if (reduce()) {
      for (var i = 0; i < cards.length; i++) {
        var a = i * Math.PI * 2 / cards.length;
        cards[i].style.transform = 'translate(-50%,-50%) translate(' + (Math.cos(a) * rx).toFixed(1) + 'px,' + (Math.sin(a) * ry).toFixed(1) + 'px) scale(.92)';
        cards[i].style.opacity = 1;
      }
      return;
    }
    raf = requestAnimationFrame(frame);
    addEventListener('resize', layout);
    return { stop: function () { cancelAnimationFrame(raf); } };
  };

  /* ---------- 06 粒子人像 / 粒子字形：文字采样成点，聚合成形 ---------- */
  K.particles = function (cv, opt) {
    opt = opt || {};
    var text = opt.text || '灵', color = opt.color || '#4FBF98';
    var o = fit(cv), pts = [], t0 = performance.now(), raf, touch = null;
    function build() {
      var off = document.createElement('canvas');
      off.width = o.w; off.height = o.h;
      var c = off.getContext('2d');
      c.fillStyle = '#fff';
      var size = Math.min(o.w, o.h) * (text.length > 1 ? 0.34 : 0.66);
      c.font = '800 ' + Math.round(size) + 'px -apple-system,"PingFang SC",sans-serif';
      c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillText(text, o.w / 2, o.h / 2);
      var d = c.getImageData(0, 0, o.w, o.h).data;
      var step = Math.max(2, Math.round(2.2 * dpr()));
      pts = [];
      for (var y = 0; y < o.h; y += step) {
        for (var x = 0; x < o.w; x += step) {
          if (d[(y * o.w + x) * 4 + 3] > 128) {
            var ang = Math.random() * Math.PI * 2, rad = Math.min(o.w, o.h) * (0.5 + Math.random());
            pts.push({ tx: x, ty: y, x: o.w / 2 + Math.cos(ang) * rad, y: o.h / 2 + Math.sin(ang) * rad,
                       s: 0.6 + Math.random() * 1.1, ph: Math.random() * 6.28, ax: 0, ay: 0 });
          }
        }
      }
    }
    function frame(now) {
      var t = (now - t0) / 1000;
      var ctx = o.ctx;
      ctx.clearRect(0, 0, o.w, o.h);
      for (var i = 0; i < pts.length; i++) {
        var p = pts[i];
        var tx = p.tx + Math.sin(t * 1.2 + p.ph) * 2.4;
        var ty = p.ty + Math.cos(t * 1.05 + p.ph) * 2.4;
        if (touch) {
          var dx = p.x - touch.x, dy = p.y - touch.y, dd = Math.hypot(dx, dy), R = 62;
          if (dd < R && dd > 0.1) { var f = (R - dd) / R * 26; tx += dx / dd * f; ty += dy / dd * f; }
        }
        p.x += (tx - p.x) * 0.075; p.y += (ty - p.y) * 0.075;
        ctx.globalAlpha = 0.5 + 0.5 * Math.sin(t * 1.6 + p.ph);
        ctx.fillStyle = color;
        ctx.beginPath(); ctx.arc(p.x, p.y, p.s, 0, 6.2832); ctx.fill();
      }
      ctx.globalAlpha = 1;
      raf = requestAnimationFrame(frame);
    }
    build();
    if (reduce()) {
      o.ctx.clearRect(0, 0, o.w, o.h); o.ctx.fillStyle = color;
      for (var i = 0; i < pts.length; i++) { o.ctx.beginPath(); o.ctx.arc(pts[i].tx, pts[i].ty, pts[i].s, 0, 6.2832); o.ctx.fill(); }
      return;
    }
    raf = requestAnimationFrame(frame);
    cv.addEventListener('pointermove', function (e) {
      var r = cv.getBoundingClientRect(); touch = { x: e.clientX - r.left, y: e.clientY - r.top };
    });
    cv.addEventListener('pointerleave', function () { touch = null; });
    addEventListener('resize', function () { o = fit(cv); build(); });
    return { stop: function () { cancelAnimationFrame(raf); } };
  };

  /* ---------- 08 ASCII 动画：字符重绘 ---------- */
  K.ascii = function (el, opt) {
    opt = opt || {};
    var text = opt.text || 'LINGDU';
    var ramp = ' .:-=+*#%@';
    var off = document.createElement('canvas');
    function cols() {
      // 列数跟着容器宽走：一格约 5.6px，等宽字体才不会撑破
      var w = el.clientWidth || 360;
      return Math.max(20, Math.min(opt.cols || 64, Math.floor(w / 9)));
    }
    function frame(t) {
      var cols = colsNow;
      var rows = Math.max(6, Math.round(cols * 0.34));
      off.width = cols; off.height = rows;
      var c = off.getContext('2d');
      c.fillStyle = '#000'; c.fillRect(0, 0, cols, rows);
      c.fillStyle = '#fff';
      c.font = '700 ' + Math.round(rows * 0.94) + 'px ui-monospace,Menlo,monospace';
      c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillText(text, cols / 2, rows / 2 + Math.sin(t * 1.6) * 0.6);
      // 横向扫描波纹
      var d = c.getImageData(0, 0, cols, rows).data;
      var out = '';
      for (var y = 0; y < rows; y++) {
        for (var x = 0; x < cols; x++) {
          var v = d[(y * cols + x) * 4] / 255;
          var w = 0.5 + 0.5 * Math.sin((x * 0.22) + t * 3.1 + y * 0.4);
          v = Math.min(1, v * (0.65 + 0.5 * w));
          out += ramp[Math.min(ramp.length - 1, Math.round(v * (ramp.length - 1)))];
        }
        out += '\n';
      }
      el.textContent = out;
    }
    var colsNow = cols();
    addEventListener('resize', function () { colsNow = cols(); });
    if (reduce()) { frame(0); return; }
    var t0 = performance.now(), raf;
    function loop(now) { frame((now - t0) / 1000); raf = requestAnimationFrame(loop); }
    raf = requestAnimationFrame(loop);
    return { stop: function () { cancelAnimationFrame(raf); } };
  };

  /* ---------- 10 抖动爆炸：滚动驱动，点阵扩散成光效 ---------- */
  K.shatter = function (cv, opt) {
    opt = opt || {};
    var stage = opt.stage || cv.parentNode, text = opt.text || '灵度';
    var o = fit(cv), dots = [], raf, p = 0;
    function build() {
      var off = document.createElement('canvas');
      off.width = o.w; off.height = o.h;
      var c = off.getContext('2d');
      var g = c.createLinearGradient(0, 0, o.w, o.h);
      g.addColorStop(0, '#0E5A46'); g.addColorStop(1, '#4FBF98');
      c.fillStyle = g; c.fillRect(0, 0, o.w, o.h);
      c.fillStyle = 'rgba(6,20,16,.55)'; c.fillRect(0, 0, o.w, o.h);
      c.fillStyle = '#EAF6F0';
      c.font = '800 ' + Math.round(Math.min(o.w, o.h) * 0.30) + 'px -apple-system,"PingFang SC",sans-serif';
      c.textAlign = 'center'; c.textBaseline = 'middle';
      c.fillText(text, o.w / 2, o.h / 2);
      var d = c.getImageData(0, 0, o.w, o.h).data;
      var step = Math.max(4, Math.round(4.5 * dpr()));
      dots = [];
      var ccx = o.w / 2, ccy = o.h / 2;
      for (var y = 0; y < o.h; y += step) {
        for (var x = 0; x < o.w; x += step) {
          var i = (y * o.w + x) * 4;
          var lum = (d[i] * 0.3 + d[i + 1] * 0.59 + d[i + 2] * 0.11) / 255;
          var dx = x - ccx, dy = y - ccy, dl = Math.hypot(dx, dy) || 1;
          dots.push({ x: x, y: y, lx: dx / dl, ly: dy / dl, lum: lum, k: 0.55 + Math.random() * 0.9,
                      ang: Math.random() * 6.28 });
        }
      }
    }
    function draw() {
      var ctx = o.ctx;
      ctx.clearRect(0, 0, o.w, o.h);
      var maxR = Math.max(o.w, o.h) * 0.78;
      for (var i = 0; i < dots.length; i++) {
        var dt = dots[i];
        var pe = Math.max(0, (p - 0.30) / 0.70);   // 前 30% 保持成形，之后才炸
        var R = pe * maxR * dt.k;
        var swirl = p * 2.6 * (0.5 + dt.lum);
        var x = dt.x + Math.cos(dt.ang + swirl) * R * 0.6 + dt.lx * R * 0.75;
        var y = dt.y + Math.sin(dt.ang + swirl) * R * 0.45 + dt.ly * R * 0.6;
        var a = (1 - pe * 0.55) * (0.35 + dt.lum * 0.75);
        ctx.globalAlpha = Math.max(0, a);
        var s = Math.max(0.7, 1.6 * (1 - pe * 0.4) * (0.6 + dt.lum));
        ctx.fillStyle = dt.lum > 0.55 ? '#EAF6F0' : '#4FBF98';
        ctx.beginPath(); ctx.arc(x, y, s, 0, 6.2832); ctx.fill();
      }
      ctx.globalAlpha = 1;
    }
    function upd() {
      var r = stage.getBoundingClientRect();
      var total = stage.offsetHeight - innerHeight;
      p = total > 0 ? Math.min(1, Math.max(0, -r.top / total)) : 0;
      draw();
    }
    build();
    if (reduce()) { p = 0; draw(); return; }
    addEventListener('scroll', upd, { passive: true });
    addEventListener('resize', function () { o = fit(cv); build(); upd(); });
    upd();
    return { update: upd };
  };

  /* ---------- 09 3D 视差：容器跟随鼠标倾斜，内部 [data-z] 分层位移 ---------- */
  K.tilt = function (el, opt) {
    opt = opt || {};
    var amt = (opt.amt == null ? 8 : opt.amt);      // 最大倾角（度）
    var layers = [].slice.call(el.querySelectorAll('[data-z]'));
    var rx = 0, ry = 0, tx = 0, ty = 0, raf = 0;
    el.style.transformStyle = 'preserve-3d';
    el.style.willChange = 'transform';
    function apply() {
      rx += (tx - rx) * 0.15; ry += (ty - ry) * 0.15;
      el.style.transform = 'perspective(900px) rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg)';
      for (var i = 0; i < layers.length; i++) {
        var z = parseFloat(layers[i].getAttribute('data-z') || 0);
        layers[i].style.transform = 'translateZ(' + z.toFixed(1) + 'px) translate(' +
          (ry / amt * z * 0.28).toFixed(2) + 'px,' + (-rx / amt * z * 0.28).toFixed(2) + 'px)';
      }
      // 收敛就停帧，不在空闲时烧电
      if (Math.abs(tx - rx) < 0.05 && Math.abs(ty - ry) < 0.05) { raf = 0; return; }
      raf = requestAnimationFrame(apply);
    }
    function kick() { if (!raf) raf = requestAnimationFrame(apply); }
    function move(e) {
      /* 触屏：只有按下拖着才跟随，单纯上下滑页不跟着乱转 */
      if (e.pointerType === 'touch' && !pressed) return;
      var r = el.getBoundingClientRect();
      tx = -((e.clientY - r.top) / r.height - 0.5) * 2 * amt;
      ty = ((e.clientX - r.left) / r.width - 0.5) * 2 * amt;
    }
    var pressed = false;
    el.addEventListener('pointerdown', function () { pressed = true; });
    el.addEventListener('pointermove', function (e) { move(e); kick(); });
    el.addEventListener('pointerleave', function () { tx = 0; ty = 0; kick(); });
    /* 触屏没有 pointerleave：松手、手势被打断都回正，别卡在斜着的状态 */
    function release() { pressed = false; tx = 0; ty = 0; kick(); }
    el.addEventListener('pointerup', release);
    el.addEventListener('pointercancel', release);
    if (reduce()) { el.style.transform = 'none'; return; }
    kick();
    return { stop: function () { cancelAnimationFrame(raf); } };
  };

  /* ---------- 11 数字滚动：进视口时从 0 滚到目标值 ---------- */
  K.count = function (el, opt) {
    opt = opt || {};
    var dur = opt.dur || 900;
    var txt = (el.textContent || '').trim();
    var m = txt.match(/^([^\d]*)([\d,]+)(.*)$/);
    if (!m) return;
    var pre = m[1], num = parseFloat(m[2].replace(/,/g, '')), suf = m[3];
    function fmt(v) { return Math.round(v).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ','); }
    if (reduce()) { el.textContent = pre + fmt(num) + suf; return; }
    el.textContent = pre + '0' + suf;
    var done = false;
    function run() {
      if (done) return; done = true;
      var t0 = performance.now();
      function step(now) {
        var p = Math.min(1, (now - t0) / dur);
        var e = 1 - Math.pow(1 - p, 3);
        el.textContent = pre + fmt(num * e) + suf;
        if (p < 1) requestAnimationFrame(step);
        else el.textContent = pre + fmt(num) + suf;
      }
      requestAnimationFrame(step);
    }
    if (!('IntersectionObserver' in window)) { run(); return { play: run }; }
    var io = new IntersectionObserver(function (es) {
      for (var i = 0; i < es.length; i++) {
        if (es[i].isIntersecting) { run(); io.disconnect(); break; }
      }
    }, { threshold: 0.4 });
    io.observe(el);
    return { play: run };
  };

  /* ---------- 12 滚动显现：元素进场错峰浮现（一次性，不重复） ---------- */
  K.reveal = function (target, opt) {
    opt = opt || {};
    var list = (typeof target === 'string') ? [].slice.call(document.querySelectorAll(target)) : [].slice.call(target);
    if (!list.length) return;
    var d = (opt.stagger == null ? 46 : opt.stagger), y = (opt.y == null ? 16 : opt.y);
    var i, el;
    for (i = 0; i < list.length; i++) {
      el = list[i];
      if (reduce() || !('IntersectionObserver' in window)) continue;
      if (!el.getClientRects().length) continue;   // 折叠/隐藏的先不动，展开后再按需处理
      el.style.opacity = '0';
      el.style.transform = 'translateY(' + y + 'px)';
      el.style.transition = 'opacity .46s ease, transform .58s cubic-bezier(.2,.7,.2,1)';
    }
    if (reduce() || !('IntersectionObserver' in window)) return;
    var io = new IntersectionObserver(function (es) {
      var n = 0;
      for (var k = 0; k < es.length; k++) {
        if (!es[k].isIntersecting) continue;
        var node = es[k].target;
        io.unobserve(node);
        (function (node, delay) {
          setTimeout(function () { node.style.opacity = '1'; node.style.transform = 'none'; }, delay * d);
        })(node, n++);
      }
    }, { threshold: 0.1, rootMargin: '0px 0px -6% 0px' });
    for (i = 0; i < list.length; i++) io.observe(list[i]);
  };

  /* ---------- 13 阅读追踪：段落随阅读线由暗转亮，读完保持亮 ---------- */
  K.sweep = function (root, opt) {
    opt = opt || {};
    var line = (opt.line == null ? 0.62 : opt.line);   // 阅读线在视口高度的位置
    var dim = (opt.dim == null ? 0.42 : opt.dim);
    var blocks = [].slice.call(root.querySelectorAll('p,li,h2,h3,blockquote,td'));
    if (!blocks.length) return;
    if (reduce()) return;
    var i, b;
    for (i = 0; i < blocks.length; i++) {
      b = blocks[i];
      if (b.querySelector('pre,table,canvas,svg,img,a.img')) continue;  // 代码块、表格、图不动
      if ((b.textContent || '').length < 12) continue;
      b.style.transition = 'opacity .3s ease';
      b.style.opacity = String(dim);
    }
    var raf = 0;
    function upd() {
      raf = 0;
      var ly = innerHeight * line;
      for (var k = 0; k < blocks.length; k++) {
        var el = blocks[k];
        if (!el.style.transition) continue;
        var r = el.getBoundingClientRect();
        if (r.top < ly) el.style.opacity = '1';
        else if (r.top > ly + 60) el.style.opacity = String(dim);
      }
    }
    addEventListener('scroll', function () { if (!raf) raf = requestAnimationFrame(upd); }, { passive: true });
    addEventListener('resize', upd);
    upd();
    return { update: upd };
  };

  /* ---------- 14 顶栏收起：下滚隐藏、上滚立刻回来 ---------- */
  K.bar = function (hd, opt) {
    if (!hd || reduce()) return;
    opt = opt || {};
    var th = opt.threshold || 8, from = opt.from || 150;
    var last = scrollY, hid = false, ticking = false;
    hd.style.transition = 'transform .3s cubic-bezier(.2,.7,.2,1)';
    hd.style.willChange = 'transform';
    function upd() {
      ticking = false;
      var y = scrollY, dy = y - last;
      if (Math.abs(dy) < th) return;
      if (dy > 0 && y > from && !hid) { hid = true; hd.style.transform = 'translateY(-100%)'; }
      else if (dy < 0 && hid) { hid = false; hd.style.transform = 'none'; }
      last = y;
    }
    addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(upd); }
    }, { passive: true });
  };

  /* ---------- 15 点击涟漪：从按下的位置扩散一圈 ---------- */
  K.ripple = function (target, opt) {
    if (reduce()) return;
    opt = opt || {};
    var color = opt.color || 'rgba(79,191,152,.42)';
    var list = (typeof target === 'string') ? [].slice.call(document.querySelectorAll(target)) : [].slice.call(target);
    for (var i = 0; i < list.length; i++) (function (el) {
      var cs = getComputedStyle(el);
      if (cs.position === 'static') el.style.position = 'relative';
      el.style.overflow = 'hidden';
      el.addEventListener('pointerdown', function (e) {
        var r = el.getBoundingClientRect();
        var s = document.createElement('span');
        var size = Math.max(r.width, r.height) * 2;
        s.style.cssText = 'position:absolute;border-radius:50%;pointer-events:none;background:' + color +
          ';width:' + size + 'px;height:' + size + 'px;left:' + (e.clientX - r.left - size / 2) +
          'px;top:' + (e.clientY - r.top - size / 2) + 'px;transform:scale(0);opacity:.9;' +
          'transition:transform .52s ease-out,opacity .52s ease-out;z-index:0';
        el.appendChild(s);
        requestAnimationFrame(function () { s.style.transform = 'scale(1)'; s.style.opacity = '0'; });
        setTimeout(function () { s.remove(); }, 560);
      });
    })(list[i]);
  };

  /* ---------- 16 磁吸：指针靠近按钮，按钮被吸过去，离开弹回 ---------- */
  K.mag = function (box, opt) {
    opt = opt || {};
    var str = (opt.strength == null ? 0.30 : opt.strength), R = (opt.reach == null ? 90 : opt.reach);
    if (reduce() || !(window.matchMedia && matchMedia('(hover:hover) and (pointer:fine)').matches)) return;
    var items = [].slice.call(box.querySelectorAll(opt.items || 'a,button'));
    function reset(el) {
      el.style.transition = 'transform .5s cubic-bezier(.34,1.56,.64,1)';
      el.style.transform = 'none';
    }
    items.forEach(function (el) {
      el.addEventListener('pointerenter', function () {
        el.style.transition = 'transform .16s ease-out';
      });
      el.addEventListener('pointermove', function (e) {
        var r = el.getBoundingClientRect();
        var cx = r.left + r.width / 2, cy = r.top + r.height / 2;
        var dx = e.clientX - cx, dy = e.clientY - cy;
        var dist = Math.hypot(dx, dy) || 1;
        if (dist > R + Math.max(r.width, r.height) / 2) return;
        el.style.transform = 'translate(' + (dx * str).toFixed(1) + 'px,' + (dy * str).toFixed(1) + 'px)';
      });
      el.addEventListener('pointerleave', function () { reset(el); });
    });
  };

  /* ---------- 17 噪点叠层：细颗粒轻抖，8fps 省电 ---------- */
  K.grain = function (host, opt) {
    opt = opt || {};
    var alpha = (opt.alpha == null ? 0.05 : opt.alpha);
    var cv = document.createElement('canvas');
    cv.setAttribute('aria-hidden', 'true');
    cv.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none;opacity:' +
      alpha + ';mix-blend-mode:overlay;z-index:1';
    var cs = getComputedStyle(host);
    if (cs.position === 'static') host.style.position = 'relative';
    host.appendChild(cv);
    var w = 160, h = 160;
    cv.width = w; cv.height = h;
    var ctx = cv.getContext('2d'), raf = 0, last = 0;
    function paint(now) {
      raf = requestAnimationFrame(paint);
      if (now - last < 120) return;
      last = now;
      var img = ctx.createImageData(w, h), d = img.data;
      for (var i = 0; i < d.length; i += 4) {
        var v = (Math.random() * 255) | 0;
        d[i] = d[i + 1] = d[i + 2] = v; d[i + 3] = 255;
      }
      ctx.putImageData(img, 0, 0);
    }
    if (reduce()) { ctx.fillStyle = '#808080'; ctx.fillRect(0, 0, w, h); return; }
    raf = requestAnimationFrame(paint);
    return { stop: function () { cancelAnimationFrame(raf); cv.remove(); } };
  };

  /* ---------- 18 描线绘制：滚动进度驱动 SVG stroke-dashoffset ---------- */
  K.draw = function (svg, opt) {
    opt = opt || {};
    var paths = [].slice.call(svg.querySelectorAll('path,line,polyline,circle'));
    if (!paths.length) return;
    var lens = [];
    paths.forEach(function (p) {
      var L = 0;
      try { L = p.getTotalLength ? p.getTotalLength() : 240; } catch (e) { L = 240; }
      lens.push(L);
      p.style.strokeDasharray = L + ' ' + L;
      p.style.strokeDashoffset = reduce() ? 0 : L;
    });
    if (reduce()) return;
    var raf = 0;
    function upd() {
      raf = 0;
      var r = svg.getBoundingClientRect();
      var total = innerHeight * 0.85;
      var p = Math.min(1, Math.max(0, (total - r.top) / (total - 60)));
      p = p * p * (3 - 2 * p);
      for (var i = 0; i < paths.length; i++) {
        var seg = opt.stagger ? 0.12 : 0;
        var span = Math.max(0.25, 1 - seg * (paths.length - 1));
        var pi = Math.min(1, Math.max(0, (p - i * seg) / span));
        paths[i].style.strokeDashoffset = (lens[i] * (1 - pi)).toFixed(1);
      }
    }
    addEventListener('scroll', function () { if (!raf) raf = requestAnimationFrame(upd); }, { passive: true });
    addEventListener('resize', upd);
    upd();
    return { update: upd };
  };

  /* ---------- 19 逐句演透：长文按句点亮，滚到哪句亮哪句 ---------- */
  K.sentence = function (root, opt) {
    opt = opt || {};
    if (reduce()) return;
    var line = (opt.line == null ? 0.58 : opt.line);
    var dim = (opt.dim == null ? 0.28 : opt.dim);
    var cap = opt.max || 1400;
    var spans = [];
    var blocks = [].slice.call(root.querySelectorAll(opt.sel || 'p,li'));
    function addSent(frag, text) {
      var sp = document.createElement('span');
      sp.className = 'ld-sent';
      sp.textContent = text;
      sp.style.cssText = 'opacity:' + dim + ';transition:opacity .38s ease';
      frag.appendChild(sp);
      spans.push(sp);
    }
    for (var i = 0; i < blocks.length && spans.length < cap; i++) {
      var b = blocks[i];
      if (b.children.length) continue;                  // 含标签的段落跳过，不动原结构
      var txt = b.textContent || '';
      if (txt.length < 8) continue;
      var parts = txt.split(/([。！？；!?;])/);           // 保留标点，一个字符都不删
      var frag = document.createDocumentFragment(), buf = '';
      for (var j = 0; j < parts.length; j++) {
        buf += parts[j];
        if (j % 2 === 1) { addSent(frag, buf); buf = ''; }
      }
      if (buf) addSent(frag, buf);
      b.textContent = '';
      b.appendChild(frag);
    }
    if (!spans.length) return;
    var raf = 0;
    function upd() {
      raf = 0;
      var ly = innerHeight * line;
      for (var k = 0; k < spans.length; k++) {
        var s = spans[k];
        if (s.offsetParent === null) continue;          // 所在区块没显示，先不动
        var r = s.getBoundingClientRect();
        if (!r.width && !r.height) continue;            // 隐藏容器量出 0，别当成「在阅读线上方」
        if (r.top < ly) { if (s.style.opacity !== '1') s.style.opacity = '1'; }
        else if (r.top > ly + 40) { if (s.style.opacity !== String(dim)) s.style.opacity = String(dim); }
      }
    }
    addEventListener('scroll', function () { if (!raf) raf = requestAnimationFrame(upd); }, { passive: true });
    addEventListener('resize', upd);
    /* 本站的卷页是分节切换（hidden/class 变），切完要按新位置重算，否则整节一次全亮 */
    if (window.MutationObserver) {
      try {
        new MutationObserver(function () { if (!raf) raf = requestAnimationFrame(upd); })
          .observe(root, { attributes: true, subtree: true, attributeFilter: ['hidden', 'class'] });
      } catch (e) {}
    }
    upd();
    return { update: upd, count: spans.length };
  };

  /* ---------- 20 竖纹玻璃：细竖线纹理 + 内高光，纯静态不进帧 ---------- */
  K.glaze = function (host, opt) {
    if (!host) return;
    opt = opt || {};
    var step = opt.step || 7, ink = opt.ink || '14,90,70';
    host.style.backgroundImage =
      'repeating-linear-gradient(90deg,rgba(255,255,255,.62) 0 1px,rgba(255,255,255,0) 1px ' + step + 'px),' +
      'linear-gradient(180deg,rgba(255,255,255,.72),rgba(' + ink + ',.05))';
    host.style.border = '1px solid rgba(' + ink + ',.14)';
    host.style.borderRadius = opt.radius || '14px';
    host.style.boxShadow = 'inset 0 1px 0 rgba(255,255,255,.95),0 1px 3px rgba(' + ink + ',.07)';
  };

  /* ---------- 21 3D 卡片轮换：带文字说明的卡片，按选定方式换场 ----------
   * 用法：LDMotion.deck(root, {mode:'slide'|'cube'|'stack'|'cover', auto:5200})
   * DOM：root 里 [data-deck-stage] 的子节点按顺序当卡片轮换；不带这个属性就取第一层子元素。
   * 换场方式运行时可换（setMode），不必重载页面。骨架样式只注入一次，页面只管卡片内容。
   * 降级：reduce() 时不自动播、不接手势，静态停在当前这张，按钮仍能切——信息不靠动效才读得到。
   */
  var DECK_MODES = ['slide', 'cube', 'stack', 'cover'];
  K.deck = function (root, opt) {
    if (!root) return;
    opt = opt || {};
    var stage = root.querySelector('[data-deck-stage]') || root.firstElementChild;
    if (!stage) return;
    var cards = [].slice.call(stage.children);
    var n = cards.length;
    if (!n) return;
    var at = 0, mode = opt.mode || 'slide', auto = opt.auto || 0;
    var timer = 0, still = reduce();

    if (!document.getElementById('ld-deck-css')) {
      var css = document.createElement('style');
      css.id = 'ld-deck-css';
      css.textContent =
        '[data-deck]{position:relative;perspective:1100px;perspective-origin:50% 46%;' +
          '-webkit-perspective:1100px;touch-action:pan-y}\n' +
        '[data-deck-stage]{position:relative;margin:0;padding:0;list-style:none;' +
          'transform-style:preserve-3d;-webkit-transform-style:preserve-3d}\n' +
        '[data-deck-stage]>*{position:absolute;left:0;right:0;top:0;transform-origin:50% 50%;' +
          'backface-visibility:hidden;-webkit-backface-visibility:hidden;' +
          'transition:transform .62s cubic-bezier(.22,.61,.36,1),opacity .4s ease;' +
          'will-change:transform,opacity}\n' +
        '[data-deck-stage]>*[aria-hidden="true"]{pointer-events:none}\n';
      document.head.appendChild(css);
    }

    function wrap(d) {
      if (opt.loop === false || n < 3) return d;
      if (d > n / 2) d -= n;
      if (d < -n / 2) d += n;
      return d;
    }

    function radius() {
      var w = cards[0].offsetWidth || root.offsetWidth || 360;
      return Math.max(160, w / 2);
    }

    function place(el, d) {
      var far = Math.abs(d), tf, op = 1, r = radius();
      if (mode === 'cube') {
        /* 四面围成一个筒：当前面正对，邻面各转 90° 贴在左右 */
        tf = 'translateZ(-' + r + 'px) rotateY(' + (-d * 90) + 'deg) translateZ(' + r + 'px)';
        op = far > 1 ? 0 : 1;
      } else if (mode === 'stack') {
        /* 叠牌：往后压下去、缩小、变淡，像一摞待翻的卡 */
        tf = 'translate3d(0,' + (d * 15).toFixed(1) + 'px,' + (-far * 64) + 'px) ' +
             'scale(' + Math.max(.68, 1 - far * .07).toFixed(3) + ')';
        op = far > 3 ? 0 : 1;
      } else if (mode === 'cover') {
        /* 侧廊：中间正面，两侧斜插进去 */
        tf = 'translate3d(' + (d * 46).toFixed(1) + '%,0,' + (-far * 130) + 'px) ' +
             'rotateY(' + (-d * 38).toFixed(1) + 'deg) scale(' + Math.max(.7, 1 - far * .1).toFixed(3) + ')';
        op = far > 3 ? 0 : 1;
      } else {
        /* 滑轨（默认）：整张横移带一点转角 */
        tf = 'translate3d(' + (d * 104).toFixed(1) + '%,0,' + (-far * 110) + 'px) ' +
             'rotateY(' + (-d * 10).toFixed(1) + 'deg) scale(' + Math.max(.82, 1 - far * .06).toFixed(3) + ')';
        op = far > 2 ? 0 : 1;
      }
      el.style.transform = tf;
      el.style.opacity = op;
      el.style.zIndex = String(100 - far);
      el.setAttribute('aria-hidden', d === 0 ? 'false' : 'true');
      if (el.setAttribute && el.hasAttribute('data-deck-card') === false) el.setAttribute('data-deck-card', '');
    }

    function layout() {
      for (var i = 0; i < n; i++) place(cards[i], wrap(i - at));
    }

    function sizeStage() {
      var h = 0;
      for (var i = 0; i < n; i++) h = Math.max(h, cards[i].offsetHeight);
      if (h) { stage.style.height = h + 'px'; root.style.minHeight = h + 'px'; }
    }

    function go(i) {
      at = ((i % n) + n) % n;
      layout();
      if (typeof opt.onChange === 'function') opt.onChange(at, cards[at]);
    }
    function next() { go(at + 1); }
    function prev() { go(at - 1); }

    function stop() { if (timer) { clearInterval(timer); timer = 0; } }
    function play() {
      stop();
      if (still || !auto) return;
      timer = setInterval(next, auto);
    }

    /* 手势：横拖换卡，纵拖一律放给页面滚动；按在链接/按钮上不接 */
    var px = null, py = 0, lock = '';
    root.addEventListener('pointerdown', function (e) {
      if (e.target.closest && e.target.closest('a,button,input,select,textarea')) { px = null; return; }
      px = e.clientX; py = e.clientY; lock = '';
    });
    root.addEventListener('pointermove', function (e) {
      if (px === null) return;
      var dx = e.clientX - px, dy = e.clientY - py;
      if (!lock && (Math.abs(dx) > 8 || Math.abs(dy) > 8))
        lock = Math.abs(dx) > Math.abs(dy) * 1.2 ? 'x' : 'y';
    });
    root.addEventListener('pointerup', function (e) {
      if (px === null) return;
      var dx = (e.clientX || 0) - px;
      px = null;
      if (lock !== 'x' || Math.abs(dx) < 44) return;
      if (dx < 0) next(); else prev();
      play();
    });
    root.addEventListener('pointercancel', function () { px = null; });

    root.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowRight') { next(); play(); }
      else if (e.key === 'ArrowLeft') { prev(); play(); }
    });

    sizeStage();
    layout();
    play();
    addEventListener('resize', sizeStage);
    setTimeout(sizeStage, 280);      /* 卡片里的图/字异步撑高后再量一次 */

    return {
      go: go, next: next, prev: prev, stop: stop, play: play,
      setMode: function (m) { if (DECK_MODES.indexOf(m) < 0) return; mode = m; layout(); },
      getMode: function () { return mode; },
      index: function () { return at; },
      count: function () { return n; },
      resize: sizeStage
    };
  };

  window.LDMotion = K;
})();
