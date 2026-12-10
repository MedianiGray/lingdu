/* ==========================================================================
   灵度工坊 · VRP 命令行模拟器 v0.1
   照 eNSP / VRP 的视图与命令行为实现：用户视图 <Huawei> → 系统视图 [Huawei]
   → 接口视图 [Huawei-GigabitEthernet0/0/1]。判分看设备状态，不看命令文本。
   ========================================================================== */
(function () {
  var escF = function (s) {
    return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  };

  var KEY = "ld.vrp.v1";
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
      if (j.dev && j.dev.ifs) {
        D = j.dev;
        D.hist = D.hist || [];
        D.view = "user";
        D.ctx = null;
      }
    } catch (e) {}
  }
  function saveState() {
    try {
      localStorage.setItem(KEY, JSON.stringify({ done: done, dev: { sysname: D.sysname, saved: D.saved, vlans: D.vlans, ifs: D.ifs, routes: D.routes } }));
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
    var m = t.match(/^(g|ge|gi|gig|giga|gigab|gigabi|gigabit|gigabitet|gigabitethernet)0\/0\/([1-4])$/i);
    if (m) return "GigabitEthernet0/0/" + m[2];
    m = t.match(/^(vlanif|vlan)(\d+)$/i);
    if (m) return "Vlanif" + parseInt(m[2], 10);
    m = t.match(/^(lo|loop|loopback)(\d*)$/i);
    if (m) return "LoopBack" + (m[2] || "0");
    return null;
  }

  var VLIMIT = 4094;
  function portCarries(ifc, vid) {
    if (ifc.shut) return false;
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
      if (g.kind === "eth" && portCarries(g, v)) any = true;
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
    return "[" + D.sysname + "-" + (D.ctx === "GigabitEthernet0/0/1" || D.ctx === "GigabitEthernet0/0/2" ||
      D.ctx === "GigabitEthernet0/0/3" || D.ctx === "GigabitEthernet0/0/4" ? D.ctx : D.ctx) + "]";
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
    Object.keys(D.vlans).sort(function (a, b) { return a - b; }).forEach(function (v) {
      if (v === "1") return;
      L.push("vlan " + v);
      if (D.vlans[v].name && D.vlans[v].name !== "default") L.push(" name " + D.vlans[v].name);
      L.push("#");
    });
    Object.keys(D.ifs).forEach(function (k) {
      var f = D.ifs[k];
      if (f.kind === "eth") {
        var need = f.link !== "access" || f.pvid !== 1 || f.shut || f.desc;
        if (!need) return;
        L.push("interface " + k);
        if (f.desc) L.push(" description " + f.desc);
        if (f.link !== "access") L.push(" port link-type " + f.link);
        if (f.link === "access" && f.pvid !== 1) L.push(" port default vlan " + f.pvid);
        if (f.link === "trunk") {
          L.push(" port trunk allow-pass vlan " + compressVlan(f.allow));
        }
        if (f.shut) L.push(" shutdown");
        L.push("#");
      } else if (f.kind === "vlanif") {
        if (f.vlan === 1 && !f.ip) return;
        L.push("interface " + k);
        if (f.desc) L.push(" description " + f.desc);
        if (f.ip) L.push(" ip address " + f.ip + " " + prefixToMask(f.mask));
        if (f.shut) L.push(" shutdown");
        L.push("#");
      }
    });
    D.routes.forEach(function (r) {
      L.push("ip route-static " + r.dst + " " + r.mask + " " + r.nh);
      L.push("#");
    });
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
        if (f.kind === "eth" && portCarries(f, parseInt(v, 10))) ports.push(ifaceShort(k));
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
    D.routes.forEach(function (r) {
      var p = maskToPrefix(r.mask);
      L.push(padR(r.dst + "/" + (p === null ? 32 : p), 20) + "Static  60   0           RD  " + padR(r.nh, 16) + r.iface);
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
          } else { bad(errWrong(p || t)); return; }
        }
        enterView("iface", nm);
        return;
      }
      if (kw(t, "ip") && kw(p, "route-static")) {
        var dst = tokens[2], mask = tokens[3], nh = tokens[4];
        if (ip2n(dst) === null) { bad(errWrong(dst || p)); return; }
        var pk = maskToPrefix(mask);
        if (pk === null && /^\d+$/.test(mask || "")) { pk = parseInt(mask, 10); mask = prefixToMask(pk); }
        if (pk === null) { bad(errWrong(mask || p)); return; }
        if (ip2n(nh) === null) { bad(errWrong(nh || p)); return; }
        var ifn = "NULL0";
        allIPv4().forEach(function (x) { if (!ifn || ifn === "NULL0") { if (sameNet(x.ip, nh, x.p)) ifn = x.n; } });
        var dup = false;
        D.routes.forEach(function (r) { if (r.dst === dst && r.mask === mask) { r.nh = nh; r.iface = ifn; dup = true; } });
        if (!dup) D.routes.push({ dst: dst, mask: mask, nh: nh, iface: ifn });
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
      if (kw(t, "undo")) return doUndo(tokens.slice(1), "iface", f);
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
    if (kw(a, "ip")) {
      if (kw(b, "routing-table")) { out(showRouting()); return; }
      if (kw(b, "interface")) { out(showIfBrief()); return; }
      out(errUnrec("ip " + b)); return;
    }
    if (kw(a, "interface")) { out(showIfBrief()); return; }
    if (kw(a, "history")) { out((D.hist || []).map(function (h, i) { return padL(i + 1, 4) + "  " + h; }).join("\n") || ""); return; }
    bad(errUnrec(a || "display"));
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
      answer: "interface GigabitEthernet0/0/1\nport link-type access\nport default vlan 10\nquit\ninterface GigabitEthernet0/0/2\nport link-type access\nport default vlan 20",
      test: function () {
        var a = D.ifs["GigabitEthernet0/0/1"], b = D.ifs["GigabitEthernet0/0/2"];
        return a.link === "access" && a.pvid === 10 && !a.shut && b.link === "access" && b.pvid === 20 && !b.shut;
      }
    },
    {
      id: "t4", t: "Trunk 口放通 VLAN",
      brief: "GE0/0/3 设为 trunk，并放通 VLAN 10 和 VLAN 20（上联口用）。",
      hint: "port link-type trunk → port trunk allow-pass vlan 10 20。",
      answer: "interface GigabitEthernet0/0/3\nport link-type trunk\nport trunk allow-pass vlan 10 20",
      test: function () {
        var f = D.ifs["GigabitEthernet0/0/3"];
        return f.link === "trunk" && f.allow.indexOf(10) > -1 && f.allow.indexOf(20) > -1 && !f.shut;
      }
    },
    {
      id: "t5", t: "Vlanif 配网关地址",
      brief: "Vlanif10 配 <code>192.168.10.1/24</code>，Vlanif20 配 <code>192.168.20.1/24</code>，两个都得是 up。",
      hint: "interface Vlanif10 → ip address 192.168.10.1 24。Vlanif 要 up，先得有属于该 VLAN 的端口 up。",
      answer: "interface Vlanif10\nip address 192.168.10.1 255.255.255.0\nquit\ninterface Vlanif20\nip address 192.168.20.1 255.255.255.0",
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
      answer: "ip route-static 0.0.0.0 0.0.0.0 192.168.10.254\ndisplay ip routing-table",
      test: function () {
        return D.routes.some(function (r) { return r.dst === "0.0.0.0" && r.mask === "0.0.0.0" && r.nh === "192.168.10.254"; });
      }
    },
    {
      id: "t7", t: "明细路由 + 接口描述",
      brief: "加明细路由 <code>172.16.0.0/16</code> 下一跳 <code>192.168.20.254</code>；再给 GE0/0/4 加描述 <code>to-PC</code>。",
      hint: "ip route-static 172.16.0.0 255.255.0.0 192.168.20.254；接口视图 description to-PC。",
      answer: "ip route-static 172.16.0.0 255.255.0.0 192.168.20.254\ninterface GigabitEthernet0/0/4\ndescription to-PC",
      test: function () {
        var okR = D.routes.some(function (r) { return r.dst === "172.16.0.0" && r.mask === "255.255.0.0" && r.nh === "192.168.20.254"; });
        return okR && D.ifs["GigabitEthernet0/0/4"].desc === "to-PC";
      }
    },
    {
      id: "t8", t: "综合：加一个 VLAN 全链路",
      brief: "新建 VLAN 30；GE0/0/4 划入 VLAN 30（access）；GE0/0/3 的 trunk 再放通 30；Vlanif30 配 <code>192.168.30.1/24</code>；加路由 <code>10.0.0.0/8</code> 下一跳 <code>192.168.30.254</code>。",
      hint: "一关串起建 VLAN、接入口、trunk、三层接口、静态路由五件事。",
      answer: "vlan batch 30\ninterface GigabitEthernet0/0/4\nport link-type access\nport default vlan 30\nquit\ninterface GigabitEthernet0/0/3\nport trunk allow-pass vlan 30\nquit\ninterface Vlanif30\nip address 192.168.30.1 255.255.255.0\nquit\nip route-static 10.0.0.0 255.0.0.0 192.168.30.254",
      test: function () {
        var f4 = D.ifs["GigabitEthernet0/0/4"], f3 = D.ifs["GigabitEthernet0/0/3"], v30 = D.ifs["Vlanif30"];
        return !!D.vlans["30"] && f4.link === "access" && f4.pvid === 30 &&
          f3.allow.indexOf(30) > -1 && !!v30 && v30.ip === "192.168.30.1" && v30.mask === 24 && vlanifUp("Vlanif30") &&
          D.routes.some(function (r) { return r.dst === "10.0.0.0" && r.mask === "255.0.0.0" && r.nh === "192.168.30.254"; });
      }
    }
  ];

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
    box.innerHTML = '<div class="lb-ti">第 ' + (cur + 1) + " 关 · " + escF(tk.t) +
      (done[tk.id] ? ' <span style="color:var(--brand);font-size:12px">已通过</span>' : "") + "</div>" +
      "<div>" + tk.brief + "</div>" +
      '<div class="lb-row"><button class="lb-btn" id="vrHint">给点提示</button>' +
      '<button class="lb-btn" id="vrCfg">看当前配置</button>' +
      '<button class="lb-btn" id="vrReset">重置设备</button></div>' +
      '<div class="lb-ans" id="vrAns">参考命令：<pre style="margin:6px 0 0;white-space:pre-wrap">' + escF(tk.answer) + "</pre></div>";
    var h = document.getElementById("vrHint"), a = document.getElementById("vrAns");
    if (h) h.addEventListener("click", function () {
      a.classList.add("show");
      push('<span class="lb-tip">提示：' + escF(tk.hint) + "</span>", "lb-tip");
    });
    var c = document.getElementById("vrCfg");
    if (c) c.addEventListener("click", function () { run("display current-configuration"); });
    var r = document.getElementById("vrReset");
    if (r) r.addEventListener("click", function () {
      if (!confirm("把 VRP 设备恢复出厂（不动已通关记录）？")) return;
      var keep = done;
      D = blankDev();
      done = keep;
      saveState();
      var t = term(); if (t) t.innerHTML = "";
      banner();
      push('<span class="lb-tip">设备已恢复出厂配置。</span>', "lb-tip");
      var wh = document.getElementById("vrWhere");
      if (wh) wh.textContent = promptStr();
    });
  }

  function markDone(tk) {
    if (done[tk.id]) return;
    done[tk.id] = true;
    saveState();
    push('<span class="lb-ok">✓ 第 ' + (cur + 1) + " 关通过：" + escF(tk.t) + "</span>", "lb-ok");
    renderList(); renderBrief(); bootPlat();
    var next = -1;
    for (var i = cur + 1; i < TASKS.length; i++) if (!done[TASKS[i].id]) { next = i; break; }
    if (next < 0) for (var j = 0; j < TASKS.length; j++) if (!done[TASKS[j].id]) { next = j; break; }
    if (next > -1) {
      setTimeout(function () {
        cur = next; renderList(); renderBrief();
        push('<span class="lb-dim">下一关：' + escF(TASKS[next].t) + "</span>", "lb-dim");
      }, 900);
    } else {
      push('<span class="lb-ok">VRP 8 关全过。判分看的是设备状态，不是命令文本：改错会判不过。</span>', "lb-ok");
    }
  }

  function bootPlat() {
    try { if (window.__LD_PLAT_REFRESH) window.__LD_PLAT_REFRESH(); } catch (e) {}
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
    system: ["sysname", "vlan", "interface", "ip route-static", "display", "undo", "quit", "return", "save"],
    eth: ["port link-type", "port default vlan", "port trunk allow-pass vlan", "port trunk pvid vlan",
      "description", "shutdown", "undo", "display", "quit", "return"],
    vlanif: ["ip address", "description", "shutdown", "undo", "display", "quit", "return"]
  };
  function cands() {
    if (D.view === "user") return CAND.user;
    if (D.view === "system") return CAND.system;
    var f = D.ifs[D.ctx] || {};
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
    push('<span class="lb-dim">VRP v0.1 · 华为 S5700 交换机模拟（不连真机）：视图、命令缩写、错误提示都按 VRP 来。</span>', "lb-dim");
    push('<span class="lb-tip">第 1 关：system-view → sysname SW1 → quit → save → y。输入 ? 看当前视图可用命令。</span>', "lb-tip");
    push('<span class="lb-dim">当前：' + escF(promptStr()) + "</span>", "lb-dim");
  }

  function mount() {
    var host = document.getElementById("labVrp");
    if (!host || host._built) return;
    host._built = true;
    host.innerHTML =
      '<div class="labwrap"><aside class="labtasks">' +
      '<div class="lt-h"><span>VRP 关卡</span><b id="vrProg">0 / 8</b></div><div id="vrList"></div>' +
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
      if (v.trim()) run(v);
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

  /* 模式切换：Linux / VRP */
  function switchMode(mode) {
    var lin = document.getElementById("labLinux");
    var vrp = document.getElementById("labVrp");
    if (!lin || !vrp) return;
    if (mode === "vrp") { mount(); lin.hidden = true; vrp.hidden = false; }
    else { lin.hidden = false; vrp.hidden = true; }
    document.querySelectorAll("#labModes button").forEach(function (b) {
      b.classList.toggle("on", b.getAttribute("data-lm") === mode);
    });
    try { localStorage.setItem("ld.labmode", mode); } catch (e) {}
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
    switchMode(last);
  }

  window.__LD_VRP = { run: run, dev: function () { return D; }, tasks: TASKS, done: function () { return done; } };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();