/* ==========================================================================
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