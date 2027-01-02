/* 灵度工坊 · 动效层 v2（全站通用、轻量、可关）
   这一层不是「效果清单」，是作用在真实内容上的四件事：
   1) 顶部阅读进度线（长页面才有）
   2) 正文块进视口渐显：按 DOM 顺序错峰，标题/段落/列表项/卡片/表格行都参与
   3) 数字统计从 0 滚到目标值（只认纯数字，别的不动）
   4) 目录当前项高亮（页面里有锚点目录时）
   尊重 prefers-reduced-motion；不改变任何布局尺寸；任何块最终都会显形，不留白。
   由 tools/add_motion_layer.py 注入到全站每个 html，重建后需重跑该注入器。 */
(function () {
  if (window.__ldMotion) return;
  window.__ldMotion = 1;
  var rm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var CSS = ''
    + 'html.ldm-smooth{scroll-behavior:smooth}'
    + '#ldProg{position:fixed;left:0;top:0;height:2px;width:0;z-index:97;pointer-events:none;'
    + 'background:linear-gradient(90deg,#0E5A46,#7FD8B8);opacity:0;transition:width .08s linear,opacity .3s}'
    + '#ldProg.on{opacity:.85}'
    + '.ldm-a{opacity:0;transform:translateY(8px)}'
    + '.ldm-b{opacity:1;transform:none;transition:opacity .5s cubic-bezier(.22,.61,.36,1),transform .5s cubic-bezier(.22,.61,.36,1)}'
    + '.ldm-toc a.ldm-cur{color:inherit;font-weight:650}'
    + '@media (prefers-reduced-motion: reduce){.ldm-a{opacity:1;transform:none}}';
  var st = document.createElement('style');
  st.id = 'ldMotionStyle';
  st.textContent = CSS;
  document.head.appendChild(st);
  if (rm) return;

  if (document.documentElement) document.documentElement.classList.add('ldm-smooth');

  /* ---------- 1) 阅读进度 ---------- */
  var bar = document.createElement('div');
  bar.id = 'ldProg';
  document.body.appendChild(bar);
  var tick = false;
  function paint() {
    tick = false;
    var h = document.documentElement.scrollHeight - window.innerHeight;
    if (h < 220) { bar.classList.remove('on'); return; }
    var p = Math.min(1, Math.max(0, (window.pageYOffset || document.documentElement.scrollTop) / h));
    bar.style.width = (p * 100).toFixed(2) + '%';
    bar.classList.toggle('on', p > 0.01 && p < 0.999);
  }
  window.addEventListener('scroll', function () {
    if (!tick) { tick = true; window.requestAnimationFrame(paint); }
  }, { passive: true });
  window.addEventListener('resize', paint, { passive: true });
  paint();

  /* ---------- 2) 正文块渐显（按结构选，不靠每页写类名） ---------- */
  var root = document.querySelector('main') || document.querySelector('.wrap') || document.body;
  // 候选：块级内容；li/tr 也算，长列表与答案表因此是逐条出现，而不是一口气刷出
  var SEL = 'h1,h2,h3,h4,p,li,tr,figure,blockquote,details,.card,.row,.act,.chip,.ep-row,.grp,.kt>div';
  var all = [].slice.call(root.querySelectorAll(SEL));
  var seen = [];
  all.forEach(function (el) {
    if (el.hasAttribute('data-ldm-skip')) return;
    var r = el.getBoundingClientRect();
    if (r.height <= 6 || r.width <= 40) return;
    if (el.matches('.ldm-a,.ldm-b')) return;
    seen.push(el);
  });
  // 取「最内层」候选：还装着别的候选的块（卡里装着行、行里装着芯片）不参与，
  // 让动效落在真正的内容单元上。之前按最外层取，首页只剩 5 块在动——
  // 39 行/芯片被两张卡片吞掉，等于整页没动。
  seen = seen.filter(function (el) {
    for (var i = 0; i < seen.length; i++) {
      if (seen[i] !== el && el.contains(seen[i])) return false;
    }
    return true;
  });

  var vh = window.innerHeight;
  var delayed = [];
  seen.forEach(function (el) {
    if (el.getBoundingClientRect().top > vh * 0.62) delayed.push(el);
  });
  // 短页（不到 1.8 屏，比如首页地图、目录页）整页本来就都会被看到：
  // 只挑视口外的块等于这页几乎不动。短页全数错峰入场，视觉上是"这页被铺开"。
  var tall = document.documentElement.scrollHeight > vh * 1.8;
  if (!tall && seen.length > delayed.length) {
    delayed = seen.slice(0, 260);
  } else if (delayed.length < 4 && seen.length > delayed.length) {
    delayed = seen.slice(0, 260);
  }
  // 上限：一次最多挂 260 个，长表不至于把观察器堆爆
  if (delayed.length > 260) delayed = delayed.slice(0, 260);

  delayed.forEach(function (el, i) {
    el.classList.add('ldm-a');
    el.style.transitionDelay = Math.min(i * 26, 240) + 'ms';
  });

  function show(el) {
    if (!el.classList.contains('ldm-a')) return;
    el.classList.add('ldm-b');
    el.classList.remove('ldm-a');
    if (io) io.unobserve(el);
  }

  var io = null;
  if ('IntersectionObserver' in window) {
    io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) show(en.target); });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.03 });
    delayed.forEach(function (el) { io.observe(el); });
  } else {
    delayed.forEach(show);
  }

  // 兜底：进入视口 1.15 屏内就显形；不依赖观察器是否触发，绝不留白块
  function sweep() {
    var vh2 = window.innerHeight;
    var left = 0;
    delayed.forEach(function (el) {
      if (el.classList.contains('ldm-a')) {
        left++;
        if (el.getBoundingClientRect().top < vh2 * 1.15) show(el);
      }
    });
    // 到底了就一次清干净：长页（78 集这种一万多像素）滚到末尾时，
    // 观察器有时不补最后几块，留一块就是一块白内容。
    var atEnd = (window.innerHeight + window.pageYOffset) >= (document.documentElement.scrollHeight - 24);
    if (atEnd) { delayed.forEach(show); left = 0; }
    if (!left && guard) { window.clearInterval(guard); guard = 0; }
    return left;
  }
  var guard = window.setInterval(sweep, 200);
  // 滚动时无条件扫一遍（原来守着 guard 判断，一旦清过就再也不扫了）
  window.addEventListener('scroll', function () { sweep(); }, { passive: true });
  window.addEventListener('beforeprint', function () {
    delayed.forEach(function (el) { el.classList.add('ldm-b'); el.classList.remove('ldm-a'); });
    // 裁切揭示也一并解除：打印出来不能是半个标题
    [].slice.call(document.querySelectorAll('[data-ldm-clip]')).forEach(function (h) {
      h.style.clipPath = 'inset(0 0 0 0)';
    });
    if (guard) { window.clearInterval(guard); guard = 0; }
  });
  // 载入 2.4s 后再兜一次：网速慢、图晚到时也不该留着隐藏块
  window.setTimeout(sweep, 2400);

  /* ---------- 3) 数字滚动（统计条这类，值就是数字的才动） ---------- */
  var NUMS = '.kt b,.sum b,.stat b,.meta-bar b,.kpi b';
  [].slice.call(document.querySelectorAll(NUMS)).forEach(function (el) {
    var raw = (el.textContent || '').trim();
    var m = raw.match(/^(\d{1,3}(?:,\d{3})*|\d+)$/);
    if (!m) return;
    var target = parseInt(raw.replace(/,/g, ''), 10);
    if (!target || target > 1e7) return;
    var t0 = 0;
    function step(ts) {
      if (!t0) t0 = ts;
      var k = Math.min(1, (ts - t0) / 420);
      var v = Math.round(target * (1 - Math.pow(1 - k, 3)));
      el.textContent = target >= 1000 ? v.toLocaleString('en-US') : String(v);
      if (k < 1) requestAnimationFrame(step);
      else el.textContent = raw;
    }
    el.setAttribute('data-ldm-num', '1');
    requestAnimationFrame(step);
  });

  /* ---------- 4) 目录当前项（页内有锚点目录时） ---------- */
  var tocLinks = [].slice.call(document.querySelectorAll('.toc a[href^="#"], nav.toc a[href^="#"], .tocnav a[href^="#"]'));
  if (tocLinks.length >= 3) {
    var marks = tocLinks.map(function (a) {
      var id = a.getAttribute('href').slice(1);
      return { a: a, el: id ? document.getElementById(id) : null };
    }).filter(function (x) { return x.el; });
    if (marks.length) {
      var lastCur = null;
      function spy() {
        var y = window.pageYOffset + 120, cur = marks[0];
        for (var i = 0; i < marks.length; i++) if (marks[i].el.offsetTop <= y) cur = marks[i];
        if (cur === lastCur) return;
        if (lastCur) lastCur.a.classList.remove('ldm-cur');
        cur.a.classList.add('ldm-cur');
        lastCur = cur;
      }
      window.addEventListener('scroll', function () { window.requestAnimationFrame(spy); }, { passive: true });
      spy();
    }
  }

  /* ---------- 5) 答句解密：单题页题干先乱码再定格 ---------- */
  // 为什么放在题干上：动效要落在「真正在读的东西」上，而不是装饰。
  // 只跑一次、只为单选题，长度 6–120 字之间才做；减少动画时整段跳过。
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function scramble(el) {
    var full = el.textContent || '';
    if (el.getAttribute('data-ldm-scr') || full.length < 6 || full.length > 120) return;
    el.setAttribute('data-ldm-scr', '1');
    var pool = '▚▞▛▜░▒▓◇◆◈※§#%&@';
    var chars = [].slice.call(full);
    var done = 0, rounds = 9;
    function tick() {
      done++;
      var keep = Math.floor(chars.length * (done / rounds));
      var out = '';
      for (var i = 0; i < chars.length; i++) {
        var c = chars[i];
        if (i < keep || c === ' ' || c === '\n') { out += c; continue; }
        out += pool.charAt(Math.floor(Math.random() * pool.length));
      }
      el.textContent = out;
      if (done < rounds) window.setTimeout(tick, 34);
      else el.textContent = full;
    }
    tick();
  }
  // 单题页：main 里第一个 h1 就是题干本身
  var qh = document.querySelector('main > h1');
  if (qh && document.querySelector('main .opts') && !reduce) scramble(qh);

  /* ---------- 6) 标题裁切揭示：长文页每节标题从左裁入 ---------- */
  // 只给「长文页」（页面里出现 .ldl 段落列表的），不动刷题、不动题干。
  // 判「长文页」：知识卷节页是 main > .no（卷·节号）+ h1 标题 + 六段以上正文，没有 .ldl。
  var longRead = document.querySelector('.ldl') ||
                 (document.querySelector('main .no') && document.querySelectorAll('main > p').length >= 6);
  if (longRead && !reduce) {
    var hs = [].slice.call(document.querySelectorAll('main > h1, main > h2, main > h3'));
    var clippers = [];
    hs.slice(0, 8).forEach(function (h, i) {
      if (h.getAttribute('data-ldm-clip')) return;
      // 首屏标题立刻可见：裁切只给「还在屏外」的标题，别让人前两秒看到空标题
      if (h.getBoundingClientRect().top < window.innerHeight * 0.92) return;
      h.setAttribute('data-ldm-clip', '1');
      h.style.clipPath = 'inset(0 100% 0 0)';
      h.style.transition = 'clip-path .62s cubic-bezier(.22,.9,.25,1) ' + (clippers.length * 70) + 'ms';
      clippers.push(h);
    });
    // 用滚动位置驱动，不靠 IntersectionObserver：实测本站在长文页上 IO 不按时回调，
    // 标题会一直停在「裁到 0 宽」。滚到即开，另有 1.2s 总闸全部放开。
    function revealClip() {
      var vh3 = window.innerHeight;
      for (var i = clippers.length - 1; i >= 0; i--) {
        var h = clippers[i];
        if (h.getBoundingClientRect().top < vh3 * 0.95) {
          h.style.clipPath = 'inset(0 0 0 0)';
          clippers.splice(i, 1);
        }
      }
      if (!clippers.length) {
        window.removeEventListener('scroll', onClipScroll);
        window.clearInterval(clipTick);
      }
    }
    function onClipScroll() { window.requestAnimationFrame(revealClip); }
    window.addEventListener('scroll', onClipScroll, { passive: true });
    var clipTick = window.setInterval(revealClip, 250);
    window.setTimeout(function () {
      clippers.forEach(function (h) { h.style.clipPath = 'inset(0 0 0 0)'; });
      clippers = [];
      window.clearInterval(clipTick);
    }, 1200);
    revealClip();
  }

  /* ---------- 7) 分组聚焦：指针设备上，悬停一组则其余组让位 ---------- */
  // 只是把「看哪一组」这件事显出来，不改尺寸、不影响触屏。
  if (matchMedia('(hover:hover) and (pointer:fine)').matches) {
    var grps = [].slice.call(document.querySelectorAll('.grp'));
    if (grps.length >= 3) {
      grps.forEach(function (g) {
        g.addEventListener('mouseenter', function () {
          grps.forEach(function (o) { if (o !== g) o.classList.add('ldm-dim'); });
        });
        g.addEventListener('mouseleave', function () {
          grps.forEach(function (o) { o.classList.remove('ldm-dim'); });
        });
      });
      var st = document.createElement('style');
      st.textContent = '.grp{transition:opacity .2s ease}.grp.ldm-dim{opacity:.5}';
      document.head.appendChild(st);
    }
  }
})();
