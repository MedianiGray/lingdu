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

# 教材目录：2026-12-14 用户拍的四页目录（第 I–VIII 页）逐条录入，页码按书上印的。
# 只录「章 / 节 / 目」三级标题，不复述正文——正文那本书还在用户手里。
BOOK = [
    (1, 1, "VRP 基础", [
        ("1.1", "VRP 概述", 0), ("1.2", "通过串口访问 VRP", 0), ("1.3", "eNSP 的安装", 0),
        ("1.4", "VRP 命令行视图", 0), ("1.5", "VRP 命令行在线帮助与自动补全", 0),
        ("1.6", "VRP 常用命令介绍", 0), ("1.7", "VRP 配置文件管理", 0),
        ("1.8", "用 eNSP 模拟串口访问 VRP", 0), ("1.9", "用 eNSP 模拟远程登录", 0),
        ("1.10", "本章小结", 0), ("", "练习题 1", 2),
    ]),
    (2, 17, "静态路由", [
        ("2.1", "路由器与路由基础", 0), ("2.2", "静态路由基础", 0), ("2.3", "LoopBack 口", 0),
        ("2.4", "备份路由（浮动路由）", 0), ("2.5", "本章小结", 0), ("", "练习题 2", 2),
    ]),
    (3, 29, "路由信息协议（RIP）", [
        ("3.1", "RIP 基础", 0), ("3.2", "RIP 防环", 0), ("3.3", "RIP 配置基础", 0),
        ("3.4", "RIP 配置实例", 0), ("3.5", "本章小结", 0), ("", "练习题 3", 2),
    ]),
    (4, 40, "开放最短路径优先（OSPF）", [
        ("4.1", "OSPF 基础", 0), ("4.2", "OSPF 邻居关系", 0), ("4.3", "OSPF 配置基础", 0),
        ("4.4", "单区域 OSPF 配置实例", 0), ("4.5", "多区域 OSPF 配置实例", 0),
        ("4.6", "DR 与 BDR", 0), ("4.7", "本章小结", 0), ("", "练习题 4", 2),
    ]),
    (5, 54, "交换机基础", [
        ("5.1", "交换机工作原理", 0), ("5.2", "交换机的基本参数", 0),
        ("5.3", "交换机配置基础", 0),
        ("5.3.1", "交换机的接口配置", 1), ("5.3.2", "交换机的 MAC 地址表配置", 1),
        ("5.3.3", "使用 Wireshark 捕获数据包", 1),
        ("5.4", "链路聚合", 0),
        ("5.4.1", "链路聚合的应用场景", 1), ("5.4.2", "链路聚合的基本概念", 1),
        ("5.4.3", "链路聚合接口的要求", 1), ("5.4.4", "链路聚合接口的负载均衡机制", 1),
        ("5.4.5", "链路聚合配置", 1),
        ("5.5", "本章小结", 0), ("", "练习题 5", 2),
    ]),
    (6, 66, "VLAN 及 VLAN 间路由", [
        ("6.1", "VLAN 应用场景", 0), ("6.2", "VLAN 帧格式", 0),
        ("6.3", "以太网的链路类型与端口链路类型", 0),
        ("6.3.1", "Access 端口", 1), ("6.3.2", "Trunk 端口", 1), ("6.3.3", "Hybrid 端口", 1),
        ("6.4", "VLAN 划分方法", 0), ("6.5", "VLAN 配置基础", 0),
        ("6.5.1", "创建 VLAN", 1), ("6.5.2", "Access 端口与 Trunk 端口的配置", 1),
        ("6.5.3", "Hybrid 端口的配置", 1),
        ("6.6", "典型的 VLAN 配置实例", 0), ("6.7", "单臂路由", 0),
        ("6.8", "用三层交换机实现 VLAN 间通信", 0), ("6.9", "GVRP", 0),
        ("6.10", "本章小结", 0), ("", "练习题 6", 2),
    ]),
    (7, 91, "生成树协议（STP）", [
        ("7.1", "交换网络的环路问题与 STP", 0),
        ("7.2", "STP 的操作——形成生成树", 0),
        ("7.2.1", "配置 BPDU 帧", 1), ("7.2.2", "选择根桥", 1),
        ("7.2.3", "选择根端口", 1), ("7.2.4", "选择指定端口", 1),
        ("7.3", "端口状态及其变迁", 0), ("7.4", "STP 故障处理", 0),
        ("7.5", "拓扑改变带来的问题", 0), ("7.6", "STP 配置基础", 0),
        ("7.7", "RSTP", 0), ("7.7.1", "RSTP 的生成树计算", 1),
        ("7.7.2", "RSTP 的端口状态及其变迁", 1), ("7.7.3", "RSTP 配置", 1),
        ("7.8", "MSTP", 0), ("7.9", "本章小结", 0), ("", "练习题 7", 2),
    ]),
    (8, 114, "WLAN 组网", [
        ("8.1", "WLAN 概述", 0),
        ("8.2", "WLAN 组网模式", 0), ("8.2.1", "胖 AP 组网模式", 1),
        ("8.2.2", "瘦 AP 组网模式", 1), ("8.2.3", "敏捷分布组网模式", 1),
        ("8.3", "CAPWAP 协议", 0), ("8.4", "WLAN 组网配置", 0),
        ("8.4.1", "AC+AP 配置基础", 1), ("8.4.2", "WLAN 二层旁挂式组网实例", 1),
        ("8.4.3", "WLAN 三层旁挂式组网实例", 1),
        ("8.5", "本章小结", 0), ("", "练习题 8", 2),
    ]),
    (9, 134, "PPP 与 PPPoE", [
        ("9.1", "PPP 与 PPPoE 应用场景", 0), ("9.2", "PPP 简介", 0),
        ("9.3", "PPP 配置基础", 0), ("9.4", "PPPoE 简介", 0), ("9.5", "PPPoE 配置", 0),
        ("9.5.1", "PPPoE 服务器配置", 1), ("9.5.2", "PPPoE 客户端配置", 1),
        ("9.6", "本章小结", 0), ("", "练习题 9", 2),
    ]),
    (10, 145, "访问控制列表（ACL）", [
        ("10.1", "ACL 应用场景", 0), ("10.2", "ACL 的类别与规则", 0),
        ("10.3", "ACL 配置基础", 0), ("10.4", "本章小结", 0), ("", "练习题 10", 2),
    ]),
    (11, 150, "网络地址转换（NAT）", [
        ("11.1", "NAT 简介", 0), ("11.2", "NAT 配置基础", 0),
        ("11.3", "NAT 配置实例", 0), ("11.4", "本章小结", 0), ("", "练习题 11", 2),
    ]),
    (12, 161, "IPSec VPN", [
        ("12.1", "IPSec VPN 应用场景", 0), ("12.2", "IPSec 框架", 0),
        ("12.3", "IPSec VPN 配置实例", 0),
        ("12.3.1", "手动配置 IPSec VPN", 1), ("12.3.2", "自动协商配置 IPSec VPN", 1),
        ("12.4", "本章小结", 0), ("", "练习题 12", 2),
    ]),
    (13, 169, "综合组网实例", [
        ("13.1", "网络应用场景描述", 0), ("13.2", "网络拓扑与主要技术方案", 0),
        ("13.3", "VLAN 及网段规划", 0), ("13.4", "网络配置", 0),
        ("13.4.1", "总部的 VLAN 配置", 1), ("13.4.2", "总部的 DHCP 配置", 1),
        ("13.4.3", "总部的路由配置", 1), ("13.4.4", "总部的 NAT 部署", 1),
        ("13.4.5", "总部的 WLAN 配置", 1), ("13.4.6", "分部的单臂路由配置", 1),
        ("13.4.7", "分部的 DHCP 配置", 1), ("13.4.8", "分部的 PPPoE 配置", 1),
        ("13.4.9", "分部的 Easy NAT 部署", 1), ("13.4.10", "ISP 之间的路由配置", 1),
        ("13.4.11", "总部与分部之间的 IPSec VPN 配置", 1),
        ("13.5", "本章小结", 0), ("", "练习题 13", 2),
    ]),
]

# 每章建议怎么练：这是我的判断，不是教材原文，页面上明确标「建议」
BOOK_TIP = {
    1: "先过关 1（改名 + 保存），再到 <code>display</code> 系列里熟视图。",
    2: "关 6 默认路由、关 7 明细路由、关 11 浮动静态，一章对三关。",
    3: "虚练台还没做 RIP 关，这章先在网络赛道题库刷选择判断。",
    4: "关 15 单区域、关 16 带宣告的综合；多区域和 DR/BDR 只在题库里考。",
    5: "关 9 链路聚合对应 5.4；MAC 表和 Wireshark 抓包只能上真机或 eNSP。",
    6: "这章最值钱：关 2/3/4/5 是它的主干，关 8、关 10（单臂）、关 16 是它的综合。",
    7: "虚练台没有 STP 关；先按题库 STP 题记根桥/根端口/指定端口的选择顺序。",
    8: "AC+AP 的两套地址规划在拓扑卡「第七次作业」和三份无线作业里，题库 WLAN 228 题配套。",
    9: "PPPoE 服务器/客户端配置虚练台未覆盖，先记报文交互和两条关键命令。",
    10: "关 13 就是这章的实操：ACL 2000 拒网段 + 接口入方向应用。",
    11: "关 14 Easy-IP：ACL 2001 放通内网 + <code>nat outbound</code>，就是 13.4.9 的缩小版。",
    12: "虚练台不覆盖 IPSec；这章按「五元组 + 两阶段」背，题库题量少但必考选择。",
    13: "整本书的合体：25 台设备方案就是这一章，关 16 是它的单机版。",
}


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


def book_html():
    """教材 13 章：一章一个 details，节/目标页码按书上目录，练法另起一行标『建议』。"""
    out = []
    for no, page, title, secs in BOOK:
        rows = []
        for num, name, level in secs:
            if level == 2:
                rows.append('<li class="bk-li bk-ex"><span class="bk-n">·</span><span class="bk-t">%s</span></li>' % name)
            elif level == 1:
                rows.append('<li class="bk-li bk-sub"><span class="bk-n">%s</span><span class="bk-t">%s</span></li>' % (num, name))
            else:
                rows.append('<li class="bk-li"><span class="bk-n">%s</span><span class="bk-t">%s</span></li>' % (num, name))
        out.append("""
<details class="bk" data-key="第%d章 %s %s %s">
  <summary>
    <span class="idx">%02d</span>
    <span class="tt">第 %d 章　%s</span>
    <span class="meta">pp. %d 起 · %d 个节</span>
  </summary>
  <div class="tbody">
    <ol class="bk-list">%s</ol>
    <p class="hint">练法（建议，不是教材原文）：%s</p>
  </div>
</details>""" % (no, title, page, " ".join(s[1] for s in secs), no, no, title, page,
                len([s for s in secs if s[2] == 0]), "".join(rows), BOOK_TIP.get(no, "")))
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
        "{{BOOK}}": book_html(),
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
  /* 教材目录：一章一卡，节 / 目两级缩进 */
  details.bk{background:#fff;border:1px solid var(--line);border-radius:11px;margin-bottom:9px;overflow:hidden}
  details.bk summary{display:flex;align-items:center;gap:11px;padding:10px 13px;cursor:pointer;list-style:none}
  details.bk summary::-webkit-details-marker{display:none}
  details.bk[open] summary{border-bottom:1px solid var(--line);background:#FCFCFA}
  details.bk .tt{flex:1 1 auto;min-width:0;font-size:14px}
  .bk-list{margin:0;padding:10px 14px 4px 14px;list-style:none;columns:2;column-gap:26px}
  .bk-li{display:flex;gap:9px;padding:4px 0;font-size:13px;break-inside:avoid}
  .bk-n{flex:none;width:46px;color:var(--mute);font-family:var(--mono);font-size:11.5px;padding-top:2px}
  .bk-t{color:var(--ink)}
  .bk-sub{padding-left:14px}
  .bk-sub .bk-t{color:var(--sub);font-size:12.5px}
  .bk-ex .bk-t{color:var(--mute);font-size:12.5px}
  .bk-go{display:inline-block;padding:8px 14px;border-radius:9px;background:var(--brand);color:#fff;text-decoration:none;font-size:13.5px}
  @media (max-width:820px){.bk-list{columns:1}}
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
  <p class="lead">这一页只服务网络一门。上面是老师更正的硬口径，中间是命令速查，接着是教材 13 章的目录（节 / 目 / 页码），下面是把 25 份 eNSP 作业拓扑拆开后的设备表、链路表、题面原文和地址标注——不装 eNSP 也能看清每次作业要求你配成什么样。最后是 16 关 VRP 虚练台入口和缺口清单。</p>

  <div class="count">
    <div class="pill"><b>{{TOPO}}</b>份作业拓扑<i>原始 {{TOPO_RAW}} 份，同结构合并</i></div>
    <div class="pill"><b>{{DEV}}</b>台设备<i>路由器 / 交换机 / AC / PC</i></div>
    <div class="pill"><b>{{LINK}}</b>条链路<i>按 .topo 连线还原</i></div>
    <div class="pill"><b>{{QB}}</b>道题<i>网络赛道题库</i></div>
    <div class="pill"><b>16</b>关虚练台<i>VRP 命令行，按设备状态判分</i></div>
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

  <h2>04 教材 13 章 <small>按书上目录逐条录的，点开看每章的节与目；页码是书上印的</small></h2>
  <div class="find"><input id="qb" type="search" placeholder="搜：ospf / vlan / stp / nat / dhcp / ppp" autocomplete="off"></div>
  {{BOOK}}
  <div class="note">目录来自你拍的四页（第 I–VIII 页）；<b>正文</b>没有随目录一起到手，所以这里只到「节 / 目」这一级，不复述内容。每章后面那句「练法」是我的建议，标了「建议」两个字，不是教材原文。</div>

  <h2>05 虚练台：VRP 16 关 <small>跟着考试顺序练，按设备状态判分，不连真机</small></h2>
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
        <li>链路聚合 <code>Eth-Trunk</code>（<code>mode lacp</code> + 成员口）</li>
        <li>单臂路由：子接口 <code>dot1q termination vid</code></li>
        <li>浮动静态路由：<code>preference 70</code></li>
        <li>DHCP 接口地址池 + <code>dns-list</code></li>
        <li>ACL 2000 拒网段 + <code>traffic-filter inbound</code></li>
        <li>NAT Easy-IP：<code>nat outbound</code></li>
        <li>OSPF 单区域：<code>ospf 1</code> / <code>area 0</code> / <code>network</code></li>
        <li>综合：新 VLAN 接进聚合口与 OSPF</li>
      </ol>
      <p style="margin-top:12px"><a class="bk-go" href="./index.html?lab=vrp#lab">进虚练台开练（16 关）→</a></p>
    </div>
    <div class="card">
      <h3 style="margin-top:0">为什么按这个顺序练</h3>
      <p style="font-size:13.5px;color:var(--sub)">期末配置题的错误九成出在头三步：VLAN 没建、口没划、trunk 没放通。前 8 关把这几个动作练成肌肉记忆，后 8 关接着上聚合、单臂、浮动路由、DHCP、ACL、NAT、OSPF——正好是第 13 章综合题的零件。</p>
      <p style="font-size:13.5px;color:var(--sub)">判分看的是设备状态（VLAN 表、接口 pvid、trunk 允许列表、路由表、地址池、ACL 规则），不是你敲了哪行字；改错会判不过。换关会自动回到用户视图，省得你手动 <code>quit</code>。</p>
      <p style="font-size:13.5px;color:var(--sub)">练完回 <a href="./#bank">网络赛道题库</a>做选择判断，两边考点是同一套。</p>
    </div>
  </div>

  <h2>06 题库分布 <small>1507 题，按题型和知识点分</small></h2>
  <div class="card">
    <p class="mono" style="font-size:13px">单选 {{S}} · 多选 {{M}} · 判断 {{J}} · 填空 {{F}}　｜　{{MODELS}}</p>
    <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px">{{TOPICS}}</div>
    <p style="margin-top:12px"><a href="./#bank">去题库做网络赛道 →</a></p>
  </div>

  <h2>07 缺口清单 <small>哪些已经有了，哪些还缺</small></h2>
  <div class="card">
    <div class="gap"><span>作业拓扑（设备 / 链路 / 题面 / 地址标注）</span><span>25 份 eNSP 工程已解析进本页</span><span class="tag have">已有</span></div>
    <div class="gap"><span>命令口径（VLAN/Trunk/单臂/OSPF/DHCP/NAT）</span><span>按老师更正 + 第八次作业真实配置整理</span><span class="tag have">已有</span></div>
    <div class="gap"><span>题库 + 逐题解析</span><span>{{QB}} 题，1507 题有答案，解析在题库里逐题可看</span><span class="tag have">已有</span></div>
    <div class="gap"><span>虚练台 VRP 16 关</span><span>聚合 / 单臂 / 浮动路由 / DHCP / ACL / NAT / OSPF 都能跑，<a href="./index.html?lab=vrp#lab">进练台</a></span><span class="tag have">已有</span></div>
    <div class="gap"><span>教材目录（13 章 / 节 / 目 + 页码）</span><span>你拍的四页目录已逐条录入，见上面 04</span><span class="tag have">已有</span></div>
    <div class="gap"><span>老师 25 台设备方案正文</span><span>只拿到骨架（角色、连线表、地址规划、命令口径、验证清单），正文 .md 不在本机</span><span class="tag miss">待补</span></div>
    <div class="gap"><span>13 章讲义正文 + E1–E16 实验详解</span><span>目录有了，正文（每个实验的步骤/截图/排错）还没有，现在只到节标题这一级</span><span class="tag miss">待补</span></div>
    <div class="gap"><span>虚练台未覆盖的四块</span><span>STP / WLAN（AC+AP）/ PPPoE / IPSec VPN：只有题库选择判断，没有配置关</span><span class="tag want">下一步</span></div>
    <div class="gap"><span>现场三项</span><span>路由器物理口编号对应、两台 AP 的 SN、Server2 内网地址</span><span class="tag want">现场核</span></div>
  </div>
  <div class="note">把上面两份正文（.md / .docx）发我，这一页就按节拆开补齐：方案按「设备角色 → 连线 → 地址 → 每台命令 → 验证」排，讲义按「章 → 考点 → 实验」排，都不再另开新页。</div>

  <div class="foot">
    灵度工坊 · 网络单页　｜　拓扑数据由 <code>tools/net_topo_parse.py</code> 从 eNSP 工程解析，<code>tools/build_net.py</code> 生成本页　｜　<a href="./">回主站</a>
  </div>
</div>

<script>
(function () {
  /* 两个搜索框各自过滤一片：拓扑库按题面，教材目录按章名+节名 */
  function wire(inputId, sel) {
    var el = document.getElementById(inputId);
    if (!el) return;
    var cards = [].slice.call(document.querySelectorAll(sel));
    el.addEventListener("input", function () {
      var v = el.value.trim().toLowerCase();
      cards.forEach(function (c) {
        var k = (c.getAttribute("data-key") || "").toLowerCase();
        c.style.display = !v || k.indexOf(v) >= 0 ? "" : "none";
      });
    });
  }
  wire("q", "details.topo");
  wire("qb", "details.bk");
})();
</script>
</body>
</html>
"""

if __name__ == "__main__":
    build()
