/* 灵度工坊 · 题库角落小入口（课程）
   右下角一个胶囊，点开是这一站的四门课单页。
   依赖：无。路径由本脚本自身 src 推出，放哪一层都能用。 */
(function () {
  if (window.__ldCorner) return;
  window.__ldCorner = 1;

  var me = document.currentScript || (function () {
    var all = document.getElementsByTagName('script');
    return all[all.length - 1];
  })();
  var base = '';
  if (me && me.src) base = me.src.replace(/assets\/corner\.js(\?.*)?$/, '');

  var ITEMS = [
    ['x/07/videos/', 'JetRover 三合一 ROS 机器人', 'Orin Nano 2025 · 78 集逐集解析'],
    ['x/07/', 'JetRover 资料包', '板卡 / 镜像 / 例程下载'],
    ['net.html', '网络 · 路由与交换', '拓扑 / 命令 / 排错'],
    ['linux.html', 'Linux 系统管理', '命令速查 / 26 考点 / 8 关'],
    ['python.html', 'Python 程序设计', '语法速查 / 36 考点 / 26 题'],
    ['ai31.html', '3+1 技术链', 'RAG / Agent / 实践']
  ];

  var CSS = ''
    + '#ldCorner{position:fixed;right:14px;bottom:calc(16px + env(safe-area-inset-bottom));z-index:88;'
    + 'font:13px/1.4 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;'
    + '--cb:#fff;--ci:#15191C;--cl:#E5E7E8;--ca:#0E5A46;--cs:#6B7280;--csh:0 6px 18px rgba(21,25,28,.10)}'
    + 'html[data-theme="dark"] #ldCorner,body.dark #ldCorner,.dark #ldCorner{--cb:#151b20;--ci:#E6EAEE;--cl:#2a333b;--ca:#7FD8B8;--cs:#93A1AC;--csh:0 6px 18px rgba(0,0,0,.45)}'
    + '#ldCorner *{box-sizing:border-box}'
    + '#ldCorner .ldc-btn{display:flex;align-items:center;gap:6px;cursor:pointer;border:1px solid var(--cl);'
    + 'background:var(--cb);color:var(--ca);font-weight:600;font-size:13px;padding:9px 14px;border-radius:999px;'
    + 'box-shadow:var(--csh);opacity:.9;transition:opacity .15s,transform .15s}'
    + '#ldCorner .ldc-btn:hover{opacity:1;transform:translateY(-1px)}'
    + '#ldCorner .ldc-btn i{font-style:normal;font-size:11px;color:var(--cs);transform:rotate(0);transition:transform .15s}'
    + '#ldCorner.ldc-open .ldc-btn i{transform:rotate(180deg)}'
    + '#ldCorner .ldc-panel{position:absolute;right:0;bottom:calc(100% + 8px);width:246px;background:var(--cb);'
    + 'border:1px solid var(--cl);border-radius:14px;box-shadow:var(--csh);padding:6px;display:none;'
    + 'max-height:min(60vh,420px);overflow:auto}'
    + '#ldCorner.ldc-open .ldc-panel{display:block}'
    + '#ldCorner .ldc-h{padding:6px 10px 4px;font-size:11px;letter-spacing:.4px;color:var(--cs)}'
    + '#ldCorner a{display:block;padding:8px 10px;border-radius:9px;color:var(--ci);text-decoration:none}'
    + '#ldCorner a:hover{background:rgba(14,90,70,.08)}'
    + '#ldCorner a b{display:block;font-weight:600;font-size:13px}'
    + '#ldCorner a span{display:block;font-size:11px;color:var(--cs);margin-top:1px}';

  var style = document.createElement('style');
  style.id = 'ldCornerStyle';
  style.textContent = CSS;
  document.head.appendChild(style);

  var wrap = document.createElement('div');
  wrap.id = 'ldCorner';
  wrap.setAttribute('data-ld-corner', '1');

  var btn = document.createElement('div');
  btn.className = 'ldc-btn';
  btn.setAttribute('role', 'button');
  btn.setAttribute('tabindex', '0');
  btn.setAttribute('aria-label', '课程入口');
  btn.innerHTML = '<span>课程</span><i>▴</i>';

  var panel = document.createElement('div');
  panel.className = 'ldc-panel';
  panel.innerHTML = '<div class="ldc-h">这一站的课</div>'
    + ITEMS.map(function (it) {
      return '<a href="' + base + it[0] + '"><b>' + it[1] + '</b><span>' + it[2] + '</span></a>';
    }).join('');

  wrap.appendChild(panel);
  wrap.appendChild(btn);
  document.body.appendChild(wrap);

  function toggle(open) {
    var on = typeof open === 'boolean' ? open : !wrap.classList.contains('ldc-open');
    wrap.classList.toggle('ldc-open', on);
    btn.querySelector('i').textContent = on ? '▾' : '▴';
  }
  btn.addEventListener('click', function (e) { e.stopPropagation(); toggle(); });
  btn.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); }
  });
  document.addEventListener('click', function (e) {
    if (!wrap.contains(e.target)) toggle(false);
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') toggle(false);
  });
})();
