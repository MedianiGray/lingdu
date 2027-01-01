/* 灵度工坊 · 动效层（全站通用、轻量、可关）
   1) 顶部阅读进度线   2) 内容进入视口渐显上浮   3) 平滑锚点
   尊重 prefers-reduced-motion；不改变任何布局尺寸。 */
(function () {
  if (window.__ldMotion) return;
  window.__ldMotion = 1;
  var rm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var CSS = ''
    + 'html.ldm-smooth{scroll-behavior:smooth}'
    + '#ldProg{position:fixed;left:0;top:0;height:2px;width:0;z-index:97;pointer-events:none;'
    + 'background:linear-gradient(90deg,#0E5A46,#7FD8B8);opacity:0;transition:width .08s linear,opacity .3s}'
    + '#ldProg.on{opacity:.85}'
    + '.ldm-a{opacity:0;transform:translateY(10px)}'
    + '.ldm-b{opacity:1;transform:none;transition:opacity .52s cubic-bezier(.22,.61,.36,1),transform .52s cubic-bezier(.22,.61,.36,1)}'
    + '@media (prefers-reduced-motion: reduce){.ldm-a{opacity:1;transform:none}}';

  var st = document.createElement('style');
  st.id = 'ldMotionStyle';
  st.textContent = CSS;
  document.head.appendChild(st);

  if (rm) return;

  if (document.documentElement) document.documentElement.classList.add('ldm-smooth');

  // 1) 阅读进度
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

  // 2) 渐显
  var sel = 'main > h1,main > h2,main > h3,main > p,main > section,main > table,main > ul,main > ol,'
    + '.wrap > h1,.wrap > .top,.card,.act,.row,.toc li,.ep-row,.grp,'
    + 'main > .ansbox,main > .meta,main > .nav,main > .chips,main > footer,main > ul.opts';
  var nodes = [].slice.call(document.querySelectorAll(sel)).filter(function (el) {
    if (!el || el.hasAttribute('data-ldm-skip')) return false;
    var r = el.getBoundingClientRect();
    return r.height > 6 && r.width > 40;
  });
  if (!nodes.length) return;

  // 首屏内的元素不隐藏（避免加载时闪一下）
  var vh = window.innerHeight;
  var delayed = [];
  nodes.forEach(function (el) {
    if (el.getBoundingClientRect().top > vh * 0.55) {
      el.classList.add('ldm-a');
      delayed.push(el);
    }
  });
  if (!delayed.length) return;

  if (!('IntersectionObserver' in window)) {
    delayed.forEach(function (el) { el.classList.remove('ldm-a'); });
    return;
  }
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (en) {
      if (en.isIntersecting) {
        var el = en.target;
        el.classList.add('ldm-b');
        el.classList.remove('ldm-a');
        io.unobserve(el);
      }
    });
  }, { rootMargin: '0px 0px -6% 0px', threshold: 0.04 });
  delayed.forEach(function (el) { io.observe(el); });

  // 兜底：IntersectionObserver 万一没触发，滚到附近就直接显（不会永久白块）
  var guard = window.setInterval(function () {
    var vh2 = window.innerHeight;
    var left = 0;
    delayed.forEach(function (el) {
      if (el.classList.contains('ldm-a')) {
        left++;
        if (el.getBoundingClientRect().top < vh2 * 1.15) {
          el.classList.add('ldm-b');
          el.classList.remove('ldm-a');
          io.unobserve(el);
        }
      }
    });
    if (!left) window.clearInterval(guard);
  }, 180);
  window.addEventListener('beforeprint', function () {
    delayed.forEach(function (el) { el.classList.add('ldm-b'); el.classList.remove('ldm-a'); });
    window.clearInterval(guard);
  });
})();
