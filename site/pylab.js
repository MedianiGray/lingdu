/* ============================================================
   Python 虚练台：8 关「读代码 → 判输出」
   为什么不做真解释器：页面上跑真 Python 要 WASM 解释器（几 MB），
   而且判分口径容易跑偏；这 8 关考的是语义细节，判「你写的输出」更准。
   判分：把作答和标准答案都归一化（去空白、去引号、小写）后比对，
   每关可列多个等价写法（比如 [1, 9] 和 [1,9]）。
   进度：localStorage 的 ld.py.v1，形如 {done:{p1:true,...}}
   ============================================================ */
(function () {
  var KEY = "ld.py.v1";

  var TASKS = [
    {
      id: "p1", t: "print(3/2) 输出什么",
      ask: "这行会打印什么？原样写出来（不用带 print 括号）。",
      code: "print(3 / 2)",
      hint: "Python 3 的 / 是真除法，结果是浮点；整除要用 //。",
      accept: ["1.5"],
      why: "3/2 = 1.5。若写 3//2 才是 1（向下取整）。"
    },
    {
      id: "p2", t: 'print("lingdu"[1:4]) 输出什么',
      ask: "切片取到的是哪几个字符？把输出写出来。",
      code: 's = "lingdu"\nprint(s[1:4])',
      hint: "切片含头不含尾：[1:4] 是下标 1、2、3 三个字符。",
      accept: ["ing"],
      why: "s = l i n g d u，下标 1、2、3 是 i n g；4 不取。"
    },
    {
      id: "p3", t: "print(sum(range(1, 5))) 输出什么",
      ask: "求和结果是多少？",
      code: "print(sum(range(1, 5)))",
      hint: "range 含头不含尾，1 到 4。",
      accept: ["10"],
      why: "range(1,5) 是 1、2、3、4，和是 10；写成 range(1,6) 才是 15。"
    },
    {
      id: "p4", t: "列表推导输出什么",
      ask: "把打印出来的整个列表写出来，格式照 Python 的样子。",
      code: "print([x * x for x in range(4) if x % 2])",
      hint: "range(4) 是 0、1、2、3；if 只要奇数。",
      accept: ["[1,9]", "[1, 9]"],
      why: "只要 1 和 3，平方得 1 和 9，所以是 [1, 9]。"
    },
    {
      id: "p5", t: "字典 get 的默认值",
      ask: "这一行打印什么？（中文照写）",
      code: 'd = {"a": 1}\nprint(d.get("b", "无"))',
      hint: "键不存在时 get 返回第二个参数，不会报错。",
      accept: ["无"],
      why: 'd 里没有 "b"，get 返回默认值「无」；换成 d["b"] 就会抛 KeyError。'
    },
    {
      id: "p6", t: "默认参数是可变对象",
      ask: "两次调用打印出来的两段，合起来是什么？照 Python 列表的写法，中间用空格隔开。",
      code: "def f(a, l=[]):\n    l.append(a)\n    return l\n\nprint(f(1), f(2))",
      hint: "默认值只在定义时创建一次，两次调用共用同一个列表。",
      accept: ["[1][1,2]", "[1] [1, 2]", "[1][1, 2]", "[1] [1,2]"],
      why: "第一次得 [1]；第二次拿到的还是同一个列表，变成 [1, 2]。要每次独立得写 l=None 再判断。"
    },
    {
      id: "p7", t: "try / except 走到哪一支",
      ask: "打印出来的是哪一行？把输出写出来。",
      code: 'try:\n    print(1 / 0)\nexcept ZeroDivisionError:\n    print("err")',
      hint: "整数除以 0 抛的是 ZeroDivisionError。",
      accept: ["err"],
      why: "1/0 抛 ZeroDivisionError，被 except 接住，打印 err；print(1/0) 那行没有输出。"
    },
    {
      id: "p8", t: "类定义了 __str__ 之后",
      ask: "打印什么？（就是 __str__ 返回的那个字符串，不带引号）",
      code: 'class A:\n    def __str__(self):\n        return "A"\n\nprint(A())',
      hint: "print 对象时调 __str__；没定义它就会打印 <__main__.A object at 0x...>。",
      accept: ["a", "A"],
      why: "print(A()) 走 __str__，返回字符串 A。"
    }
  ];

  var S = { cur: 0, done: {} };

  function load() {
    try {
      var j = JSON.parse(localStorage.getItem(KEY) || "{}");
      S.done = (j && j.done) || {};
    } catch (e) { S.done = {}; }
  }
  function save() {
    try { localStorage.setItem(KEY, JSON.stringify({ done: S.done })); } catch (e) {}
  }
  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }
  function norm(s) {
    return String(s == null ? "" : s).replace(/[\s"'「」]/g, "").toLowerCase();
  }
  function doneCount() {
    var n = 0;
    TASKS.forEach(function (t) { if (S.done[t.id]) n++; });
    return n;
  }

  function renderList() {
    var host = document.getElementById("pyList");
    if (!host) return;
    host.innerHTML = TASKS.map(function (t, i) {
      return '<div class="lt-item' + (i === S.cur ? " on" : "") + '" data-i="' + i + '">' +
        '<span class="lt-dot">' + (S.done[t.id] ? "✓" : "") + "</span>" +
        "<span>" + (i + 1) + ". " + esc(t.t) + "</span></div>";
    }).join("");
    var pg = document.getElementById("pyProg");
    if (pg) pg.textContent = doneCount() + " / " + TASKS.length;
  }

  function renderTask() {
    var t = TASKS[S.cur];
    if (!t) return;
    var code = document.getElementById("pyCode");
    if (code) code.textContent = t.code;
    var brief = document.getElementById("pyBrief");
    if (!brief) return;
    brief.innerHTML = '<div class="lb-b-h"><b>' + (S.cur + 1) + ". " + esc(t.t) + "</b>" +
      (S.done[t.id] ? '<span class="py-tag">已过</span>' : "") + "</div>" +
      '<p class="py-ask">' + esc(t.ask) + "</p>" +
      '<form class="py-form" id="pyForm" autocomplete="off">' +
      '<input id="pyIn" class="py-in" placeholder="在这里写输出，回车提交" spellcheck="false">' +
      '<button type="submit">提交</button>' +
      '<button type="button" id="pyHint">提示</button>' +
      (S.done[t.id] ? '<button type="button" id="pyShow">看解析</button>' : "") +
      "</form>" +
      '<div class="py-out" id="pyOut">' + (S.done[t.id] ? '<p class="py-ok"><b>答案：</b>' + esc(t.accept[0]) + "　" + esc(t.why) + "</p>" : "") + "</div>";

    var form = document.getElementById("pyForm");
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var v = document.getElementById("pyIn").value;
      check(v);
    });
    var hb = document.getElementById("pyHint");
    if (hb) hb.addEventListener("click", function () {
      document.getElementById("pyOut").innerHTML = '<p class="py-hint">' + esc(t.hint) + "</p>";
    });
    var sb = document.getElementById("pyShow");
    if (sb) sb.addEventListener("click", function () {
      document.getElementById("pyOut").innerHTML = '<p class="py-ok"><b>答案：</b>' + esc(t.accept[0]) + "　" + esc(t.why) + "</p>";
    });
    var inp = document.getElementById("pyIn");
    if (inp) inp.focus();
  }

  function check(v) {
    var t = TASKS[S.cur], out = document.getElementById("pyOut");
    var ok = t.accept.some(function (a) { return norm(a) === norm(v); });
    if (ok) {
      S.done[t.id] = true; save(); renderList();
      out.innerHTML = '<p class="py-ok"><b>过了。</b>' + esc(t.why) + "</p>";
      var next = S.cur + 1;
      if (next < TASKS.length) {
        var btn = document.createElement("button");
        btn.className = "py-next";
        btn.textContent = "下一关 →";
        btn.type = "button";
        btn.addEventListener("click", function () { S.cur = next; renderList(); renderTask(); });
        out.appendChild(btn);
      } else {
        var p = document.createElement("p");
        p.className = "py-ok";
        p.innerHTML = "<b>8 关全过了。</b>语义细节这一层可以收；编程题还得自己动手写完整。";
        out.appendChild(p);
      }
    } else {
      out.innerHTML = '<p class="py-no"><b>不对。</b>再看一遍代码：' + esc(t.hint) + "</p>";
    }
  }

  function mount() {
    var host = document.getElementById("labPy");
    if (!host || host._mounted) return;
    host._mounted = true;
    load();
    host.innerHTML = '<div class="labwrap">' +
      '<aside class="labtasks"><div class="lt-h"><span>关卡</span><b id="pyProg">0 / 8</b></div>' +
      '<div id="pyList"></div>' +
      '<div class="lt-h" style="border-top:1px solid var(--line);border-bottom:0;color:var(--mute);font-size:11.5px">' +
      "<span>点关卡看代码</span><span>判输出</span></div></aside>" +
      "<div><div class=\"labbay\"><div class=\"lb-h\"><span class=\"dots\"><i></i><i></i><i></i></span>" +
      '<span class="lb-t">python 3 · 读代码判输出</span><span class="lb-r">' +
      '<button id="pyReset">重来</button></span></div>' +
      '<pre class="pycode" id="pyCode"></pre></div>' +
      '<div class="labbrief" id="pyBrief"></div></div></div>';

    document.getElementById("pyList").addEventListener("click", function (e) {
      var it = e.target.closest ? e.target.closest(".lt-item") : null;
      if (!it) return;
      S.cur = parseInt(it.getAttribute("data-i"), 10) || 0;
      renderList(); renderTask();
    });
    document.getElementById("pyReset").addEventListener("click", function () {
      S.done = {}; save(); renderList(); renderTask();
    });
    renderList(); renderTask();
  }

  window.__LD_PY = { mount: mount, tasks: TASKS, done: function () { load(); return doneCount(); } };
})();
