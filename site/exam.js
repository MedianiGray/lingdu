/* 灵度工坊 · 整卷计时模拟考引擎（2026-12-26）
   数据来自 data/exam.js 的 window.__EXAM__；页面用 <body data-exam="<id>"> 指定卷。
   判分：单选/多选/判断按答案集合；填空按参考答案归一化比对（全半角、空格、量词、末标点）。 */
(function () {
  "use strict";
  var E = window.__EXAM__ || { exams: [] };
  var root = document.getElementById("app");
  var bar = document.getElementById("bar");
  var clockEl = document.getElementById("clock");
  var ttlEl = document.getElementById("ttl");
  var id = document.body.getAttribute("data-exam") || "";
  var ex = null;
  for (var i = 0; i < (E.exams || []).length; i++) if (E.exams[i].id === id) ex = E.exams[i];

  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function fmt(n) { return (Math.round(n * 10) / 10).toString(); }
  function mmss(sec) {
    sec = Math.max(0, Math.round(sec));
    var m = Math.floor(sec / 60), s = sec % 60;
    return (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s;
  }

  if (!ex) {
    root.innerHTML = '<div class="card"><h1>没有这份卷</h1><p class="sub">地址里的卷编号对不上，回 <a href="./">模拟考首页</a> 重新选。</p></div>';
    return;
  }
  ttlEl.textContent = ex.title;

  var KEY = "ld.exam." + ex.id;
  var items = ex.items || [];
  var S = { i: 0, ans: {}, flag: {}, remain: (ex.minutes || 120) * 60, started: false, at: 0, prevAt: 0, mode: "intro" };

  /* ---------- 答案归一化 ---------- */
  var MEASURE = /(个|位|条|字节|秒钟|秒|米|块|台|层|跳|台主机)$/;
  function norm(s) {
    var t = String(s == null ? "" : s);
    t = t.replace(/[\uFF01-\uFF5E]/g, function (c) { return String.fromCharCode(c.charCodeAt(0) - 0xFEE0); });
    t = t.replace(/\u3000/g, " ").replace(/\s+/g, "").toLowerCase();
    t = t.replace(/[。．，,；;、：:！!？?“”"'《》·]+$/g, "");
    t = t.replace(MEASURE, "");
    return t;
  }
  function listOf(af) {
    var raw = String(af == null ? "" : af), out = [];
    raw.split(/[\/、;；]|或/).forEach(function (p) {
      p = p.trim();
      if (!p) return;
      out.push(p);
      var m = p.match(/[（(][^）)]*[）)]/g);
      if (m) m.forEach(function (x) { out.push(x.replace(/[（()）]/g, "")); });
    });
    return out.filter(function (x) { return x; });
  }
  function fillOk(it, val) {
    var u = norm(val);
    if (!u) return false;
    var cands = listOf(it.af);
    for (var k = 0; k < cands.length; k++) {
      var n = norm(cands[k]);
      if (!n) continue;
      if (n === u) return true;
      if (isFinite(parseFloat(n)) && isFinite(parseFloat(u)) && parseFloat(n) === parseFloat(u)) return true;
    }
    return false;
  }
  function objOk(it, val) {
    if (!val) return false;
    var a = (it.a || []).map(function (x) { return String(x).toUpperCase(); }).sort().join("");
    var v = val.map(function (x) { return String(x).toUpperCase(); }).sort().join("");
    return a === v;
  }
  function isRight(it) {
    var v = S.ans[it.id];
    if (it.t === "f") return fillOk(it, v);
    return objOk(it, v);
  }
  function hasAns(it) {
    var v = S.ans[it.id];
    if (it.t === "f") return !!(v && String(v).trim());
    return !!(v && v.length);
  }

  /* ---------- 本地存档 ---------- */
  function save() {
    try {
      localStorage.setItem(KEY, JSON.stringify({
        ans: S.ans, flag: S.flag, i: S.i, remain: S.remain,
        started: S.started, at: S.at, prevAt: S.prevAt, mode: S.mode, v: (ex.stamp || 0)
      }));
    } catch (e) {}
  }
  function load() {
    try {
      var raw = localStorage.getItem(KEY);
      if (!raw) return null;
      var o = JSON.parse(raw);
      if (o && o.v && o.v !== (ex.stamp || 0)) return null;
      return o;
    } catch (e) { return null; }
  }
  function clearSave() { try { localStorage.removeItem(KEY); } catch (e) {} }

  /* ---------- 渲染：说明页 ---------- */
  function renderIntro(restored) {
    S.mode = "intro";
    var n = items.length;
    var rows = (ex.sections || []).map(function (s) {
      return '<li><span>' + esc(s.name) + '</span><span class="r"><b>' + s.n + '</b> 题 · ' + fmt(s.score) + ' 分' +
        (s.note ? '<br><span class="n">' + esc(s.note) + '</span>' : '') + '</span></li>';
    }).join("");
    root.innerHTML =
      '<div class="card">' +
      '<h1>' + esc(ex.title) + '</h1>' +
      '<p class="sub">' + esc(ex.sub || "") + '</p>' +
      '<div class="kv"><span>' + ex.minutes + ' 分钟</span><span>满分 ' + ex.total + '</span>' +
      '<span>及格 ' + (ex.pass || 60) + '</span><span>' + n + ' 题</span></div>' +
      '<ul class="secs">' + rows + '</ul>' +
      (restored ? '<p class="note">检测到上次没交卷的作答（剩 <b>' + mmss(S.remain) + '</b>，已答 ' +
        countDone() + ' 题），点下面第二个按钮接着考。</p>' : "") +
      (ex.note ? '<p class="note">' + esc(ex.note) + '</p>' : "") +
      '</div>' +
      '<div style="display:flex;flex-direction:column;gap:9px">' +
      (restored ? '<button class="btn" id="go2">接着上次考（剩 ' + mmss(S.remain) + '）</button>' : "") +
      '<button class="btn' + (restored ? ' ghost' : '') + '" id="go">' + (restored ? "重新开始一份" : "开始考试") + '</button>' +
      '<a class="btn line" href="../">回模拟考首页</a>' +
      '</div>';
    if (restored) {
      document.getElementById("go2").onclick = function () { S.mode = "run"; S.started = true; S.at = Date.now(); S.prevAt = Date.now(); tick(); renderQ(); };
    }
    document.getElementById("go").onclick = function () {
      if (restored) { clearSave(); }
      S = { i: 0, ans: {}, flag: {}, remain: (ex.minutes || 120) * 60, started: true, at: Date.now(), prevAt: Date.now(), mode: "run" };
      save(); tick(); renderQ();
    };
    setClock(S.remain);
    document.getElementById("ops").innerHTML = "";
  }
  function countDone() {
    var c = 0;
    items.forEach(function (it) { if (hasAns(it)) c++; });
    return c;
  }

  /* ---------- 渲染：答题 ---------- */
  function renderQ() {
    S.mode = "run";
    var it = items[S.i];
    if (!it) return renderResult();
    var pills = [];
    pills.push('<span class="pill soft">第 ' + (S.i + 1) + ' / ' + items.length + ' 题</span>');
    if (it.sec) pills.push('<span class="pill">' + esc(it.sec) + '</span>');
    if (it.topic) pills.push('<span class="pill">' + esc(it.topic) + '</span>');
    if (it.group) pills.push('<span class="pill">' + esc(it.group) + '</span>');
    if (it.score) pills.push('<span class="pill">' + fmt(it.score) + ' 分</span>');

    var body = "";
    if (it.t === "f") {
      body = '<div class="fin"><label>填空：写不出的先「标记」，交卷后看参考答案</label>' +
        '<input id="fill" type="text" autocomplete="off" placeholder="在这里写答案" value="' +
        esc(S.ans[it.id] || "") + '"></div>';
    } else {
      var sel = S.ans[it.id] || [];
      body = '<ul class="opts">' + (it.o || []).map(function (o, k) {
        var L = "ABCDEFGH"[k] || (k + 1);
        var on = sel.indexOf(L) >= 0;
        return '<li class="opt' + (on ? " sel" : "") + '" data-k="' + L + '"><span class="k">' + L + '</span><span>' + esc(o) + '</span></li>';
      }).join("") + '</ul>';
    }
    root.innerHTML =
      '<div class="qhead">' + pills.join("") + '</div>' +
      (it.group ? '<p class="grp">' + esc(it.group) + '（同组各空合起来是大题）</p>' : "") +
      '<div class="qbox"><div class="qtext">' + esc(it.q) + '</div>' + body + '</div>';

    if (it.t === "f") {
      var inp = document.getElementById("fill");
      inp.addEventListener("input", function () { S.ans[it.id] = inp.value; save(); paintOps(); });
      inp.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); next(); } });
    } else {
      root.querySelectorAll(".opt").forEach(function (el) {
        el.onclick = function () {
          var k = el.getAttribute("data-k");
          var arr = (S.ans[it.id] || []).slice();
          if (it.t === "m") {
            var idx = arr.indexOf(k);
            if (idx >= 0) arr.splice(idx, 1); else arr.push(k);
          } else arr = (arr.indexOf(k) >= 0 && arr.length === 1) ? [] : [k];
          S.ans[it.id] = arr;
          save(); renderQ();
        };
      });
    }
    paintOps();
  }

  function paintOps() {
    var it = items[S.i];
    var ops = document.getElementById("ops");
    var done = countDone();
    ops.innerHTML = '<div class="in">' +
      '<button class="btn sm line" id="prev">上一题</button>' +
      '<button class="btn sm line" id="mark">' + (S.flag[it.id] ? "取消标记" : "标记") + '</button>' +
      '<span class="cnt">已答 <b>' + done + '</b>/' + items.length + '</span>' +
      '<button class="btn sm line" id="card">答题卡</button>' +
      '<button class="btn sm" id="next">' + (S.i === items.length - 1 ? "最后一题" : "下一题") + '</button>' +
      '</div>';
    document.getElementById("prev").onclick = prev;
    document.getElementById("next").onclick = next;
    document.getElementById("card").onclick = openSheet;
    document.getElementById("mark").onclick = function () { S.flag[it.id] = !S.flag[it.id]; save(); paintOps(); };
    if (bar) {
      var p = items.length ? (S.i + 1) / items.length * 100 : 0;
      bar.style.width = p + "%";
    }
  }
  function prev() { if (S.i > 0) { S.i--; save(); renderQ(); } }
  function next() {
    if (S.i < items.length - 1) { S.i++; save(); renderQ(); }
    else askSubmit();
  }

  /* ---------- 答题卡 ---------- */
  function openSheet() {
    var mask = document.getElementById("mask"), sheet = document.getElementById("sheet");
    var cells = items.map(function (it, k) {
      var cls = "gcell" + (hasAns(it) ? " done" : "") + (S.flag[it.id] ? " flag" : "") + (k === S.i ? " cur" : "");
      return '<button class="' + cls + '" data-i="' + k + '">' + (k + 1) + '</button>';
    }).join("");
    sheet.innerHTML = '<div class="sh"><b>答题卡 · 已答 ' + countDone() + ' / ' + items.length + '</b>' +
      '<button class="btn sm line" id="csh">关闭</button></div>' +
      '<div class="sb"><div class="grid">' + cells + '</div></div>' +
      '<div class="legend"><span>绿框=已答</span><span>橙框=已标记</span><span>深框=当前题</span>' +
      '<span style="flex:1"></span><button class="btn sm" id="sub">交卷</button></div>';
    mask.classList.add("on"); sheet.classList.add("on");
    document.getElementById("csh").onclick = closeSheet;
    mask.onclick = closeSheet;
    document.getElementById("sub").onclick = function () { closeSheet(); askSubmit(); };
    sheet.querySelectorAll(".gcell").forEach(function (c) {
      c.onclick = function () { S.i = parseInt(c.getAttribute("data-i"), 10); save(); closeSheet(); renderQ(); };
    });
  }
  function closeSheet() {
    document.getElementById("mask").classList.remove("on");
    document.getElementById("sheet").classList.remove("on");
  }

  /* ---------- 计时 ---------- */
  var timer = null;
  function setClock(sec) {
    if (!clockEl) return;
    clockEl.textContent = mmss(sec);
    clockEl.classList.toggle("low", sec <= 300);
  }
  function tick() {
    if (timer) clearInterval(timer);
    timer = setInterval(function () {
      if (S.mode !== "run" || !S.started) return;
      var now = Date.now();
      S.remain -= (now - (S.prevAt || now)) / 1000;
      S.prevAt = now;
      if (S.remain <= 0) { S.remain = 0; setClock(0); clearInterval(timer); submit(true); return; }
      setClock(S.remain);
      if (Math.round(S.remain) % 15 === 0) save();
    }, 1000);
  }

  /* ---------- 交卷与判分 ---------- */
  function askSubmit() {
    var done = countDone(), left = items.length - done;
    var msg = left ? ("还有 " + left + " 题没答，交卷后不能改。确定交卷？") : "全部答完，确定交卷？";
    if (window.confirm(msg)) submit(false);
  }
  function submit(auto) {
    S.mode = "result";
    S.used = Math.max(0, (ex.minutes || 120) * 60 - S.remain);
    clearSave();
    renderResult(auto);
  }
  function renderResult(auto) {
    var bySec = [], total = 0, right = 0;
    (ex.sections || []).forEach(function (s) { bySec.push({ name: s.name, got: 0, full: 0, n: 0, rn: 0 }); });
    var wrongs = [];
    items.forEach(function (it) {
      var idx = 0;
      for (var k = 0; k < bySec.length; k++) if (bySec[k].name === it.sec) idx = k;
      var sc = +it.score || 0;
      bySec[idx].full += sc; bySec[idx].n++;
      if (isRight(it)) { bySec[idx].got += sc; bySec[idx].rn++; total += sc; right++; }
      else wrongs.push(it);
    });
    total = Math.round(total * 10) / 10;
    var pass = total >= (ex.pass || 60);
    var rows = bySec.map(function (s) {
      return '<div class="row"><span>' + esc(s.name) + '<span class="r"> · ' + s.rn + '/' + s.n + ' 题</span></span>' +
        '<span><b>' + fmt(s.got) + '</b> / ' + fmt(s.full) + '</span></div>';
    }).join("");

    function wrongBox(it) {
      var mine = S.ans[it.id];
      var myTxt = it.t === "f" ? (mine || "（空）") : ((mine || []).join("") || "（空）");
      var refTxt = it.t === "f" ? (it.af || "") :
        (it.a || []).join("") + "　" + (it.a || []).map(function (L) {
          var k = "ABCDEFGH".indexOf(L); return k >= 0 && it.o && it.o[k] ? it.o[k] : "";
        }).filter(Boolean).join(" ｜ ");
      return '<div class="wrong"><div class="wq">' + esc(it.q) + '</div><div class="wa">' +
        '<span class="tag">' + esc(it.topic || it.sec || "") + '</span>你答：<em>' + esc(myTxt) + '</em><br>' +
        '参考答案：<u>' + esc(refTxt) + '</u></div></div>';
    }
    var wrongHtml = wrongs.map(wrongBox).join("");

    root.innerHTML =
      '<div class="card">' +
      (auto ? '<p class="note"><b>时间到，已自动交卷。</b></p>' : "") +
      '<div class="score"><b class="' + ((ex.pass ? (pass ? "pass" : "fail") : "")) + '">' + fmt(total) + '</b><span>/ ' + ex.total +
      ' 分 · ' + (ex.pass ? (pass ? "及格" : "不及格") : "重做完成") + '</span></div>' +
      '<p class="sub">做对 ' + right + ' / ' + items.length + ' 题 · 用时 ' + mmss(S.used || 0) +
      ' / ' + ex.minutes + ' 分钟 · 及格线 ' + (ex.pass || 60) + '</p>' +
      '<div class="rows">' + rows + '</div>' +
      '</div>' +
      '<div style="display:flex;flex-direction:column;gap:9px">' +
      (wrongs.length ? '<button class="btn" id="redo">只重做错题（' + wrongs.length + ' 题）</button>' : "") +
      '<button class="btn ghost" id="again">整卷再考一次</button>' +
      '<a class="btn line" href="../">回模拟考首页</a>' +
      '</div>' +
      '<h2 style="font-size:16px;margin:20px 0 2px">错题与参考答案</h2>' +
      (wrongs.length
        ? '<div id="wAll" hidden>' + wrongHtml + '</div><div id="wTop">' +
          wrongs.slice(0, 8).map(function (it) { return wrongBox(it); }).join("") + '</div>' +
          (wrongs.length > 8 ? '<button class="btn line wide" id="wMore">展开全部 ' + wrongs.length + ' 条错题</button>' : '')
        : '<p class="empty">没有错题，这份卷你已经通了。</p>');
    clockEl.textContent = mmss(S.used || 0);
    if (bar) bar.style.width = "100%";
    document.getElementById("again").onclick = function () {
      clearSave();
      S = { i: 0, ans: {}, flag: {}, remain: (ex.minutes || 120) * 60, started: true, at: Date.now(), prevAt: Date.now(), mode: "run" };
      setClock(S.remain); if (bar) bar.style.width = "0%"; window.scrollTo(0, 0);
      save(); tick(); renderQ();
    };
    if (wrongs.length) {
      document.getElementById("redo").onclick = function () { redoWrong(wrongs); };
    }
    var moreBtn = document.getElementById("wMore");
    if (moreBtn) {
      moreBtn.onclick = function () {
        document.getElementById("wTop").hidden = true;
        document.getElementById("wAll").hidden = false;
        moreBtn.remove();
      };
    }
    document.getElementById("ops").innerHTML = "";
    window.scrollTo(0, 0);
  }
  function redoWrong(wrongs) {
    var sub = {
      id: ex.id, title: "错题重做 · " + ex.title, sub: "只含上一轮做错的 " + wrongs.length + " 题，计时按每题 2 分钟算。",
      minutes: Math.max(10, wrongs.length * 2), pass: 0, total: wrongs.length, sections: [],
      items: wrongs.map(function (it, k) { return Object.assign({}, it, { score: 1 }); }), stamp: ex.stamp
    };
    var seen = {};
    wrongs.forEach(function (it) {
      var n = it.sec || "题目";
      if (!seen[n]) { seen[n] = { name: n, score: 0, n: 0 }; sub.sections.push(seen[n]); }
      seen[n].score += 1; seen[n].n += 1;
    });
    ex = sub;
    items = sub.items;          // 关键：不换题池的话「只重做错题」还是整卷
    S = { i: 0, ans: {}, flag: {}, remain: sub.minutes * 60, started: true, at: Date.now(), prevAt: Date.now(), mode: "run" };
    timer && clearInterval(timer);
    ttlEl.textContent = sub.title;
    if (bar) bar.style.width = "0%";
    setClock(S.remain);
    window.scrollTo(0, 0);
    tick(); renderQ();
  }

  /* ---------- 启动 ---------- */
  var st = load();
  if (st && st.started && st.mode !== "result") {
    S = { i: st.i || 0, ans: st.ans || {}, flag: st.flag || {}, remain: st.remain, started: true, at: st.at || 0, prevAt: Date.now(), mode: "intro" };
    renderIntro(true);
  } else {
    renderIntro(false);
  }
  if (ex.note && !ex.note.length) delete ex.note;
})();
