# -*- coding: utf-8 -*-
"""生成网络（路由与交换）独立页 docs/net.html。

为什么单开一页：网络这门是拓扑 + 命令 + 实验报告三样一起用，塞进题库站首页
会和另外三科互相挤；独立成页可以只服务「这场期末怎么配、怎么排错」。

数据来源分三档，页面上不混：
  1. 可核：.topo 解析出的设备 / 链路 / 题面原文、题库统计、VRP 关卡、085 配置原文
  2. 我的推论：把题面归到哪一类实验、缺口有多大
  3. 待补：老师 25 台方案正文、13 章讲义正文、E1–E16 实验详解
"""
import json
import os
import sys
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(p):
    return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))


def dedupe(items):
    """同一份作业常被反复另存（第五次作业存了 4 个副本）。按设备+链路结构去重。"""
    groups = {}
    for it in items:
        sig = json.dumps(
            {"dev": sorted((x["name"], x["model"]) for x in it["devices"]),
             "lnk": sorted((l["a"], l["ai"], l["b"], l["bi"]) for l in it["links"])},
            ensure_ascii=False, sort_keys=True)
        g = groups.setdefault(sig, {"items": [], "order": it.get("no", 999)})
        g["items"].append(it)
        g["order"] = min(g["order"], it.get("no", 999))
    out = []
    for g in sorted(groups.values(), key=lambda x: x["order"]):
        main = max(g["items"], key=lambda x: (len(x["notes"]), len(x["title"] or "")))
        out.append({"main": main, "copies": [i["file"] for i in g["items"]]})
    return out


def svg_for(it, w=680):
    ds = it["devices"]
    if not ds:
        return ""
    xs = [d["x"] for d in ds]
    ys = [d["y"] for d in ds]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    pad = 26
    span_x = max(1.0, x1 - x0)
    span_y = max(1.0, y1 - y0)
    scale = (w - pad * 2) / span_x
    h = int(span_y * scale + pad * 2)
    h = max(70, min(300, h))

    def px(x):
        return round(pad + (x - x0) * scale, 1)

    def py(y):
        return round(pad + (y - y0) * scale, 1)

    pos = {d["name"]: (px(d["x"]), py(d["y"])) for d in ds}
    parts = ['<svg viewBox="0 0 %d %d" width="100%%" height="%d" role="img" aria-label="%s 拓扑">'
             % (w, h, h, it["title"])]
    parts.append('<rect width="%d" height="%d" fill="#FCFCFA"/>' % (w, h))
    for l in it["links"]:
        if l["a"] in pos and l["b"] in pos:
            parts.append('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#9DB3AC" stroke-width="1.6"/>'
                         % (pos[l["a"]][0], pos[l["a"]][1], pos[l["b"]][0], pos[l["b"]][1]))
    for d in ds:
        x, y = pos[d["name"]]
        router = d["model"].startswith("AR") or d["model"].startswith("NE")
        fill = "#0E5A46" if router else ("#C79A2E" if d["model"].startswith("AC") else "#4B6B62")
        parts.append('<circle cx="%s" cy="%s" r="4.6" fill="%s"/>' % (x, y, fill))
        parts.append('<text x="%s" y="%s" font-size="9.5" fill="#3C4448" font-family="monospace">%s</text>'
                     % (round(x + 6, 1), round(y - 5, 1), d["name"]))
    parts.append("</svg>")
    return "".join(parts)


def note_block(it):
    longs = [n for n in it["notes"] if len(n) > 24]
    ips = [n for n in it["notes"] if len(n) <= 24 and ("/" in n or n.count(".") == 3)]
    out = []
    if longs:
        txt = longs[0].replace("\r\n", "\n").replace("\n", "<br>")
        out.append('<div class="task"><b>作业要求（拓扑里原样存的标注）</b><p>%s</p></div>' % txt)
    if ips:
        out.append('<div class="ips"><b>拓扑上标的地址</b>%s</div>'
                   % "".join('<code>%s</code>' % i for i in ips[:14]))
    return "".join(out)


def build():
    topo = load("data/net-topo.json")
    bank = load("data/net-bank.json")
    groups = dedupe(topo["items"])
    stats = bank["stats"]
    topics = Counter(q.get("topic") for q in bank["questions"]).most_common()

    dev_total = sum(len(g["main"]["devices"]) for g in groups)
    link_total = sum(len(g["main"]["links"]) for g in groups)
    models = Counter(d["model"] for g in groups for d in g["main"]["devices"]).most_common(8)

    cards = []
    for i, g in enumerate(groups, 1):
        it = g["main"]
        title = (it.get("title") or it["file"]).replace("_", " · ")
        copy_note = ""
        if len(g["copies"]) > 1:
            copy_note = '<span class="dupe">另有 %d 份同结构存档</span>' % (len(g["copies"]) - 1)
        devs = "".join('<tr><td class="mono">%s</td><td>%s</td></tr>' % (d["name"], d["model"])
                       for d in it["devices"])
        lnks = "".join('<tr><td class="mono">%s · %s</td><td class="mono">%s · %s</td><td>%s</td></tr>'
                       % (l["a"], l["ai"], l["b"], l["bi"], "网线" if l["kind"] == "Copper" else l["kind"])
                       for l in it["links"])
        cards.append("""
<details class="topo" data-key="%s %s">
  <summary>
    <span class="idx">%02d</span>
    <span class="tt">%s</span>
    <span class="meta">%d 台 · %d 条链路 %s</span>
  </summary>
  <div class="tbody">
    %s
    <div class="svgwrap">%s</div>
    <div class="two">
      <table><thead><tr><th>设备</th><th>型号</th></tr></thead><tbody>%s</tbody></table>
      <table><thead><tr><th>本端</th><th>对端</th><th>线型</th></tr></thead><tbody>%s</tbody></table>
    </div>
    <p class="hint">接口名按 .topo 里的接口序号还原：路由器主控 GE0/0/0–1，子卡 GE1/0/0、GE2/0/0；交换机 Ethernet 从 0/0/0 起。eNSP 里实际显示以设备为准。</p>
  </div>
</details>""" % (title, " ".join(it["notes"])[:200], i, title, len(it["devices"]), len(it["links"]),
                 copy_note, note_block(it), svg_for(it), devs, lnks))

    html = TEMPLATE
    reps = {
        "{{DEV}}": str(dev_total),
        "{{LINK}}": str(link_total),
        "{{TOPO}}": str(len(groups)),
        "{{TOPO_RAW}}": str(topo["count"]),
        "{{QB}}": str(stats["n"]),
        "{{S}}": str(stats["s"]), "{{M}}": str(stats["m"]),
        "{{J}}": str(stats["j"]), "{{F}}": str(stats["f"]),
        "{{TOPICS}}": "".join('<div class="pill"><b>%d</b>%s</div>' % (n, t) for t, n in topics[:4]),
        "{{MODELS}}": "、".join("%s × %d" % (m, n) for m, n in models[:6]),
        "{{CARDS}}": "".join(cards),
    }
    for k, v in reps.items():
        html = html.replace(k, v)
    out = os.path.join(ROOT, "docs", "net.html")
    open(out, "w", encoding="utf-8").write(html)
    print("net.html: %d 字节 | 拓扑 %d 组（原始 %d 份）/ 设备 %d / 链路 %d | 题库 %d"
          % (len(html.encode("utf-8")), len(groups), topo["count"], dev_total, link_total, stats["n"]))


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>网络 · 路由与交换｜灵度工坊</title>
<meta name="description" content="网络（路由与交换）期末单页：老师三点更正、命令速查、25 份 eNSP 作业拓扑（设备/链路/题面/地址标注）、虚练台关卡、题库分布与待补清单。">
<meta name="theme-color" content="#0E5A46">
<link rel="icon" href='data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="%230E5A46"/><path d="M8 22h16M11 16h10M14 10h4" stroke="%23fff" stroke-width="2.4" stroke-linecap="round"/></svg>'>
<style>
  :root{--bg:#F7F7F4;--card:#FFF;--ink:#15191C;--sub:#5B6166;--mute:#8B9096;--line:#E3E4E0;
    --brand:#0E5A46;--soft:#EDF6F2;--warn:#8A312C;--warnbg:#FBF0EF;--amber:#6D5410;--amberbg:#FDF7E8}
  *{box-sizing:border-box}
  body{margin:0;background:var(--bg);color:var(--ink);
    font:15px/1.8 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif}
  .wrap{max-width:1000px;margin:0 auto;padding:26px 20px 80px}
  a{color:var(--brand)}
  .top{display:flex;align-items:center;gap:10px;flex-wrap:wrap;font-size:12.5px;color:var(--mute);margin-bottom:20px}
  .top a{border:1px solid var(--line);background:#fff;border-radius:7px;padding:6px 12px;text-decoration:none;color:var(--sub)}
  .top a:hover{border-color:var(--brand);color:var(--brand)}
  .top .brand{font-weight:700;color:var(--brand);font-size:13.5px;margin-right:4px}
  h1{font-size:30px;line-height:1.3;margin:0 0 8px;letter-spacing:-.5px}
  .lead{color:var(--sub);font-size:14px;max-width:64ch}
  .count{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:22px 0 8px}
  .pill{border:1px solid var(--line);background:#fff;border-radius:10px;padding:11px 13px;font-size:12px;color:var(--sub)}
  .pill b{display:block;font-size:23px;line-height:1.2;color:var(--brand);font-family:ui-monospace,Menlo,monospace}
  .pill i{font-style:normal;display:block;font-size:11px;color:var(--mute)}
  h2{font-size:18px;margin:38px 0 12px;padding-top:20px;border-top:1px solid var(--line);display:flex;align-items:baseline;gap:10px}
  h2 small{font-size:11.5px;color:var(--mute);font-weight:400}
  h3{font-size:14.5px;margin:20px 0 8px}
  p{margin:8px 0}
  .card{background:#fff;border:1px solid var(--line);border-radius:12px;padding:16px 18px}
  table{width:100%;border-collapse:collapse;font-size:13px;background:#fff}
  th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
  th{background:#FBFBF9;font-size:12px;color:var(--sub);font-weight:600}
  tr:last-child td{border-bottom:0}
  .mono,code{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:12.5px}
  code{background:#F1F3F1;border-radius:4px;padding:1px 5px}
  pre{background:#12211C;color:#D7E6DF;border-radius:9px;padding:13px 15px;overflow:auto;font-size:12.5px;line-height:1.7;margin:8px 0}
  pre b{color:#8FD8BB;font-weight:600}
  .fix{display:grid;grid-template-columns:1fr;gap:0}
  .fix td.ok{color:var(--brand);font-weight:600}
  .fix td.bad{color:var(--warn);text-decoration:line-through;text-decoration-color:#D9A6A2}
  .note{border-left:3px solid var(--amber);background:var(--amberbg);padding:10px 14px;font-size:13px;color:var(--amber);border-radius:0 8px 8px 0;margin:12px 0}
  .warn{border-left:3px solid var(--warn);background:var(--warnbg);padding:10px 14px;font-size:13px;color:var(--warn);border-radius:0 8px 8px 0;margin:12px 0}
  .tip{border-left:3px solid var(--brand);background:var(--soft);padding:10px 14px;font-size:13px;color:#0F5443;border-radius:0 8px 8px 0;margin:12px 0}
  .find{position:sticky;top:0;z-index:5;background:rgba(247,247,244,.94);backdrop-filter:blur(6px);padding:10px 0;margin:6px 0 12px;border-bottom:1px solid var(--line)}
  .find input{width:100%;border:1px solid var(--line);border-radius:9px;padding:9px 13px;font:14px/1.5 inherit;background:#fff}
  .find input:focus{outline:none;border-color:var(--brand)}
  details.topo{background:#fff;border:1px solid var(--line);border-radius:11px;margin-bottom:9px;overflow:hidden}
  details.topo[open]{box-shadow:0 1px 0 rgba(0,0,0,.02)}
  details.topo summary{display:flex;align-items:center;gap:11px;padding:11px 14px;cursor:pointer;list-style:none}
  details.topo summary::-webkit-details-marker{display:none}
  .idx{font:600 11.5px/1 ui-monospace,Menlo,monospace;color:#fff;background:var(--brand);border-radius:5px;padding:5px 7px;flex:none}
  .tt{font-weight:600;font-size:14px;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
  .meta{font-size:11.5px;color:var(--mute);font-family:ui-monospace,Menlo,monospace;white-space:nowrap}
  .dupe{font-size:11px;color:var(--amber);background:var(--amberbg);border:1px solid #EFDFB8;border-radius:999px;padding:1px 8px;white-space:nowrap}
  .tbody{padding:0 14px 15px;border-top:1px solid var(--line)}
  .task b,.ips b{display:block;font-size:12px;color:var(--sub);margin:12px 0 3px}
  .task p{background:#FBFBF9;border:1px solid var(--line);border-radius:8px;padding:9px 12px;font-size:13px;margin:0}
  .ips code{display:inline-block;margin:0 5px 5px 0}
  .svgwrap{border:1px solid var(--line);border-radius:9px;margin:12px 0;overflow:hidden;background:#FCFCFA}
  .two{display:grid;grid-template-columns:1fr 1.35fr;gap:12px}
  .two table{border:1px solid var(--line);border-radius:8px;overflow:hidden}
  .hint{font-size:11.5px;color:var(--mute);margin:10px 0 0}
  .grid2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
  ol.levels{margin:8px 0 0 20px;padding:0;font-size:13.5px}
  ol.levels li{margin:6px 0}
  ol.levels code{font-size:12px}
  .gap{display:grid;grid-template-columns:auto 1fr auto;gap:10px;align-items:baseline;border-bottom:1px dashed var(--line);padding:9px 0;font-size:13.5px}
  .gap:last-child{border-bottom:0}
  .gap .who{font-size:11.5px;color:var(--mute);font-family:ui-monospace,Menlo,monospace}
  .tag{font-size:11px;border-radius:999px;padding:1px 8px;border:1px solid}
  .tag.have{color:var(--brand);border-color:#CFE3DA;background:var(--soft)}
  .tag.miss{color:var(--amber);border-color:#EFDFB8;background:var(--amberbg)}
  .tag.want{color:var(--warn);border-color:#F0CFCC;background:var(--warnbg)}
  .foot{margin-top:44px;padding-top:14px;border-top:1px solid var(--line);font-size:12px;color:var(--mute)}
  .foot a{color:var(--sub)}
  @media (max-width:820px){
    .wrap{padding:20px 14px 64px}
    h1{font-size:24px}
    .count{grid-template-columns:repeat(2,minmax(0,1fr))}
    .pill b{font-size:20px}
    .grid2,.two{grid-template-columns:1fr}
    .tt{white-space:normal}
    details.topo summary{flex-wrap:wrap;gap:6px 10px}
    .meta{order:3}
    table{font-size:12px}
    th,td{padding:7px 6px}
  }
</style>
</head>
<body>
<div class="wrap">

  <div class="top">
    <span class="brand">灵度工坊</span>
    <a href="./">← 回主站</a>
    <a href="./#bank">题库</a>
    <a href="./#lab">虚练台</a>
    <span>网络 · 路由与交换 · 单页</span>
  </div>

  <h1>网络：这场期末要配的、要背的、要排错的</h1>
  <p class="lead">这一页只服务网络一门。上面是老师更正的硬口径，中间是命令速查，下面是把 25 份 eNSP 作业拓扑拆开后的设备表、链路表、题面原文和地址标注——不装 eNSP 也能看清每次作业要求你配成什么样。</p>

  <div class="count">
    <div class="pill"><b>{{TOPO}}</b>份作业拓扑<i>原始 {{TOPO_RAW}} 份，同结构合并</i></div>
    <div class="pill"><b>{{DEV}}</b>台设备<i>路由器 / 交换机 / AC / PC</i></div>
    <div class="pill"><b>{{LINK}}</b>条链路<i>按 .topo 连线还原</i></div>
    <div class="pill"><b>{{QB}}</b>道题<i>网络赛道题库</i></div>
    <div class="pill"><b>8</b>关虚练台<i>VRP 命令行，按配置结果判分</i></div>
  </div>

  <h2>01 老师三点更正 <small>先看这条，配置方案都按这个写</small></h2>
  <div class="card">
    <table class="fix">
      <thead><tr><th style="width:90px">项目</th><th>题目原文（错）</th><th>更正后（对）</th></tr></thead>
      <tbody>
        <tr><td>业务网段</td><td class="bad mono">vlan90 192.168.90.0/22</td><td class="ok mono">vlan90 192.168.90.0/24</td></tr>
        <tr><td>Trunk 放通</td><td class="bad mono">trunk allow-pass vlan &lt;具体列表&gt;</td><td class="ok mono">port trunk allow-pass vlan all</td></tr>
        <tr><td>DHCP 地址池</td><td class="bad mono">dhcp select global</td><td class="ok mono">dhcp select interface（两个池都走接口池）</td></tr>
      </tbody>
    </table>
    <div class="tip">这三条是余老师 12 月初当面更正的，考试按更正后的写；实验环境里原本写的是 <code>vlan 10 20</code> 那种具体列表，两种都留着，见下面 E8 那行。</div>
  </div>

  <h2>02 命令速查 <small>按考试顺序排：二层 → 三层 → 路由 → DHCP → NAT/ACL → 排错</small></h2>

  <h3>二层：VLAN、Access、Trunk</h3>
<pre><b>system-view</b>
vlan batch 10 20 30 90
interface GigabitEthernet0/0/1
 port link-type access
 port default vlan 10
 quit
interface GigabitEthernet0/0/3
 port link-type trunk
 port trunk allow-pass vlan all      <b># 考试统一 all；实验环境原写法见下</b>
 quit</pre>
  <div class="note"><b>E8 速查表那处要按考试口径写：</b>讲义 E8 原表是 <code>port trunk allow-pass vlan 10 20</code>，余老师要求考试统一 <code>allow-pass vlan all</code>。两行都保留，考试抄第二行。</div>

  <h3>链路聚合（Eth-Trunk 2 条）</h3>
<pre>interface Eth-Trunk1
 mode lacp-static
 quit
interface GigabitEthernet0/0/23
 eth-trunk 1
 quit
interface GigabitEthernet0/0/24
 eth-trunk 1
 quit
display eth-trunk 1        <b># 看两个成员口都 Up、LACP 正常</b></pre>

  <h3>三层网关：Vlanif 与单臂路由</h3>
<pre>interface Vlanif10
 ip address 192.168.10.1 255.255.255.0
 quit
<b># 单臂路由（AR3 接交换机那条 trunk 口拆子接口）</b>
interface GigabitEthernet0/0/0.10
 dot1q termination vid 10
 ip address 192.168.10.1 255.255.255.0
 arp broadcast enable
 quit</pre>

  <h3>静态路由与浮动静态</h3>
<pre>ip route-static 172.16.0.0 255.255.0.0 192.168.20.254
ip route-static 172.16.0.0 255.255.0.0 192.168.30.254 preference 70   <b># 备用，主路由断了才顶</b>
display ip routing-table
display ip routing-table protocol static</pre>

  <h3>OSPF 100</h3>
<pre>ospf 100 router-id 1.1.1.1
 area 0
  network 192.168.10.0 0.0.0.255
  network 10.1.1.0 0.0.0.255
  quit
 quit
display ospf peer brief          <b># 期望 FULL</b>
display ospf routing</pre>

  <h3>DHCP：接口池与中继</h3>
<pre><b># 接口池（老师要求两个池都用这个）</b>
dhcp enable
interface GigabitEthernet0/0/1
 ip address 172.16.1.1 255.255.255.0
 dhcp select interface
 dhcp server dns-list 223.5.5.5
 quit
<b># 中继</b>
interface GigabitEthernet1/0/0
 ip address 192.168.100.254 255.255.255.0
 dhcp select relay
 dhcp relay server-ip 10.3.3.2
 quit
display ip pool
display dhcp relay statistics</pre>

  <h3>NAT 与 ACL</h3>
<pre>acl 2000
 rule 5 permit source 192.168.10.0 0.0.0.255
 quit
interface GigabitEthernet0/0/1
 nat outbound 2000
 quit
display nat session all
display acl 2000</pre>

  <h3>无线：AC 与 AP 上线</h3>
<pre>wlan
 ap auth-mode no-auth
 ap-id 0 ap-mac <b># 现场抄 AP 的 MAC</b>
 ap-name AP1
 quit
 security-profile name sp1
  security wpa2 psk pass-phrase <b># 口令</b> aes
  quit
 ssid-profile name ss1
  ssid <b># 无线名</b>
  quit
 vap-profile name vp1
  service-vlan vlan-id 90
  ssid-profile ss1
  security-profile sp1
  quit
display ap all</pre>

  <h2>03 作业拓扑库 <small>点开看题面、设备、连线、地址；搜索框按标题或题面筛</small></h2>
  <div class="find"><input id="q" type="search" placeholder="搜：vrrp / stp / ospf / 静态路由 / vlan / dhcp / 无线" autocomplete="off"></div>
  {{CARDS}}

  <h2>04 虚练台：VRP 8 关 <small>跟着考试顺序练，按配置结果判分</small></h2>
  <div class="grid2">
    <div class="card">
      <ol class="levels">
        <li>改名 + 保存：<code>sysname</code> → <code>save</code></li>
        <li>批量建 VLAN 10 / 20：<code>vlan batch</code></li>
        <li>Access 口划进 VLAN</li>
        <li>Trunk 口放通 VLAN</li>
        <li>Vlanif 配网关（两个都要 up）</li>
        <li>默认路由 + <code>display ip routing-table</code></li>
        <li>明细路由 + 接口描述</li>
        <li>综合：加一个 VLAN 全链路</li>
      </ol>
    </div>
    <div class="card">
      <h3 style="margin-top:0">为什么先练这 8 关</h3>
      <p style="font-size:13.5px;color:var(--sub)">期末配置题的错误九成出在头三步：VLAN 没建、口没划、trunk 没放通。这 8 关就是把这几个动作练成肌肉记忆，判分看的是设备状态，不是你敲了什么。</p>
      <p style="font-size:13.5px;color:var(--sub)">练完回 <a href="./#bank">网络赛道题库</a>做选择判断，两边考点是同一套。</p>
    </div>
  </div>

  <h2>05 题库分布 <small>1507 题，按题型和知识点分</small></h2>
  <div class="card">
    <p class="mono" style="font-size:13px">单选 {{S}} · 多选 {{M}} · 判断 {{J}} · 填空 {{F}}　｜　{{MODELS}}</p>
    <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px">{{TOPICS}}</div>
    <p style="margin-top:12px"><a href="./#bank">去题库做网络赛道 →</a></p>
  </div>

  <h2>06 缺口清单 <small>哪些已经有了，哪些还缺</small></h2>
  <div class="card">
    <div class="gap"><span>作业拓扑（设备 / 链路 / 题面 / 地址标注）</span><span>25 份 eNSP 工程已解析进本页</span><span class="tag have">已有</span></div>
    <div class="gap"><span>命令口径（VLAN/Trunk/单臂/OSPF/DHCP/NAT）</span><span>按老师更正 + 第八次作业真实配置整理</span><span class="tag have">已有</span></div>
    <div class="gap"><span>题库 + 逐题解析</span><span>{{QB}} 题，1507 题有答案，解析在题库里逐题可看</span><span class="tag have">已有</span></div>
    <div class="gap"><span>虚练台 VRP 8 关</span><span>在 <a href="./#lab">练台</a>里可跑</span><span class="tag have">已有</span></div>
    <div class="gap"><span>老师 25 台设备方案正文</span><span>只拿到骨架（角色、连线表、地址规划、命令口径、验证清单），正文 .md 不在本机</span><span class="tag miss">待补</span></div>
    <div class="gap"><span>13 章讲义 + E1–E16 实验详解</span><span>《网络技术课程总结与真机实验指导.docx》正文不在本机，本页只按作业序列排了框架</span><span class="tag miss">待补</span></div>
    <div class="gap"><span>现场三项</span><span>路由器物理口编号对应、两台 AP 的 SN、Server2 内网地址</span><span class="tag want">现场核</span></div>
  </div>
  <div class="note">把上面两份正文（.md / .docx）发我，这一页就按节拆开补齐：方案按「设备角色 → 连线 → 地址 → 每台命令 → 验证」排，讲义按「章 → 考点 → 实验」排，都不再另开新页。</div>

  <div class="foot">
    灵度工坊 · 网络单页　｜　拓扑数据由 <code>tools/net_topo_parse.py</code> 从 eNSP 工程解析，<code>tools/build_net.py</code> 生成本页　｜　<a href="./">回主站</a>
  </div>
</div>

<script>
(function () {
  var q = document.getElementById("q");
  var cards = [].slice.call(document.querySelectorAll("details.topo"));
  if (!q) return;
  q.addEventListener("input", function () {
    var v = q.value.trim().toLowerCase();
    cards.forEach(function (c) {
      var k = (c.getAttribute("data-key") || "").toLowerCase();
      c.style.display = !v || k.indexOf(v) >= 0 ? "" : "none";
    });
  });
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
