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

# 三张课程页共用一份样式：site/course.css → docs/assets/course.css。
# 改样式只改 site/course.css，三页同时生效，不要再往单页里内联。
def ship_css():
    src = os.path.join(ROOT, "site", "course.css")
    dst = os.path.join(ROOT, "docs", "assets", "course.css")
    data = open(src, "rb").read()
    open(dst, "wb").write(data)
    return len(data)


def esc(s):
    """看图题那些手写命令里有 < > & ，统一转义。"""
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))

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
        "{{LOOK}}": look_html(),
    }
    for k, v in reps.items():
        html = html.replace(k, v)
    out = os.path.join(ROOT, "docs", "net.html")
    open(out, "w", encoding="utf-8").write(html)
    ship_css()
    print("net.html: %d 字节 | 拓扑 %d 组（原始 %d 份）/ 设备 %d / 链路 %d | 题库 %d"
          % (len(html.encode("utf-8")), len(groups), topo["count"], dev_total, link_total, stats["n"]))


# ---------------------------------------------------------------- 05b 看图题
# 四块没有虚练关的实验：给拓扑、给逐台顺序、给判分要点。
# 命令按 VRP V200R 系列写（客户机 / 服务器两侧都写），不同版本个别关键字有差异，
# 现场以设备上的 ? 帮助为准——这一条也印在页面上，不装成唯一写法。
LOOK = [
    {
        "no": "A",
        "title": "STP：谁当根桥，哪条口被堵",
        "ch": "第 7 章 · 7.2 / 7.7",
        "meta": "2 台交换机 + 2 台 PC",
        "key": "stp 生成树 根桥 root primary priority 阻塞 alternate designated",
        "topo": """        SW1 (优先级 4096，想让它当根)
        /        \\
   GE0/0/1      GE0/0/2
      /            \\
   SW2 ----------- SW3
   GE0/0/3        GE0/0/3      <- 这条互连会被堵一头
     |               |
    PC1             PC2""",
        "steps": [
            ("SW1（系统视图）", "stp mode rstp（或 stp mode stp，按课程要求统一）"),
            ("SW1", "stp root primary —— 等价于把优先级压到 0；想自己指定就 stp priority 4096"),
            ("SW2", "stp root secondary —— 备根，优先级 4096"),
            ("SW3", "什么都不改，让它当普通桥（万一它 MAC 最小，先确认没抢到根）"),
            ("验证", "display stp brief 看每口角色与状态：ROOT / DES / ALTE，FWD 或 DISCARDING"),
        ],
        "judge": [
            ("根桥是不是 SW1", "display stp 顶部 CIST Root/ID 应该是 SW1 的桥 ID（优先级 + MAC）"),
            ("堵的是不是该堵的口", "非根桥之间那条互连，靠根桥一侧是 DES/FWD，另一侧是 ALTE/DISCARDING"),
            ("PC 能不能通", "PC1 ping PC2 通；断掉 SW2 上联，收敛后仍通"),
        ],
        "pit": [
            "只改了 priority 没确认生效：display stp 里根桥 ID 还是别人",
            "把根桥设在接入层交换机上——拓扑变了以后路径全乱",
            "看到 ALTE / DISCARDING 就当故障：那正是防环该有的样子",
            "STP 和 RSTP 混着配：同一广播域里模式不一致会收敛异常，考试统一用一种",
        ],
    },
    {
        "no": "B",
        "title": "WLAN 组网：AC 旁挂，AP 上线，STA 拿地址",
        "ch": "第 8 章 · 8.4.2 二层旁挂 / 8.4.3 三层旁挂",
        "meta": "1 台 AC + 1 台交换机 + 1 台 AP + 1 台 STA",
        "key": "wlan ac ap capwap ssid vap security wpa psk 旁挂 二层 三层",
        "topo": """     AC (旁挂)
       |  GE0/0/1  trunk: 放通 100 101
    SW1 GE0/0/1
       |  GE0/0/2  trunk: pvid 100, 放通 100 101
      AP
       ))) 无线
      STA        <- 业务 VLAN 101，地址由 AC 的 Vlanif101 池发
管理 VLAN 100；业务 VLAN 101""",
        "steps": [
            ("AC：建 VLAN 与地址", "vlan batch 100 101；interface Vlanif100 → ip address 192.168.100.1 24"),
            ("AC：开 DHCP 发管理地址", "dhcp enable；Vlanif100 下 dhcp select interface（管理段先让 AP 拿到地址）"),
            ("AC：指定 CAPWAP 源", "capwap source interface Vlanif100 —— 必须是 AP 能到的三层口"),
            ("AC：建模板", "wlan 视图：security-profile name s1 → security wpa-wpa2 psk pass-phrase *** aes；ssid-profile name p1 → ssid 名字；vap-profile name v1 → service-vlan vlan-id 101 + 绑 s1 / p1"),
            ("AC：下发到 AP 组", "ap-group name g1 → vap-profile v1 wlan 1 radio all；ap auth-mode no-auth（实验环境免认证）"),
            ("SW1", "接 AC 的口 trunk allow-pass vlan 100 101；接 AP 的口 trunk pvid vlan 100 + allow-pass vlan 100 101"),
            ("验证", "display ap all 看 State 是否 nor；STA 连上后能否拿到 101 段地址、ping 通网关"),
        ],
        "judge": [
            ("AP 有没有上线", "display ap all 里 State = nor，不是 flt / cfg"),
            ("CAPWAP 通不通", "AC 能 ping 到 AP 的管理地址；源接口选错就永远不上线"),
            ("业务 VLAN 通不通", "SW1 两个 trunk 都放通了 100 和 101；只放 100 时 STA 拿不到业务地址"),
            ("SSID 能不能搜到", "ssid-profile 绑进了 vap-profile，vap-profile 又下发到 ap-group；漏一环就搜不到"),
        ],
        "pit": [
            "capwap source interface 用了业务网段的三层口，AP 找不到 AC",
            "接 AP 的口漏了 trunk pvid vlan 100，AP 管理报文打不上 VLAN 标签",
            "security-profile 建了但没被 vap-profile 引用，等于没配",
            "三层旁挂时 AC 与 AP 不同网段：要确认 AC 有回程路由，且中间设备放通 CAPWAP（UDP 5246/5247）",
        ],
    },
    {
        "no": "C",
        "title": "PPPoE：服务器拨号池 + 客户端拨上去",
        "ch": "第 9 章 · 9.2 / 9.5",
        "meta": "1 台 PPPoE Server（AR）+ 1 台客户端（AR）",
        "key": "pppoe ppp chap pap dialer virtual-template 拨号 地址池",
        "topo": """  AR1 (Server)  GE0/0/0 --------- GE0/0/0  AR2 (Client)
   10.10.10.1/24                         Dialer1: ip address ppp-negotiate
   地址池 10.10.10.10-10.10.10.20""",
        "steps": [
            ("Server：账号", "aaa → local-user pppoe password cipher *** → local-user pppoe service-type ppp"),
            ("Server：地址池", "ip pool p1 → network 10.10.10.0 mask 255.255.255.0"),
            ("Server：虚拟模板", "interface Virtual-Template1 → ppp authentication-mode chap → ip address 10.10.10.1 24 → remote address pool p1"),
            ("Server：绑到物理口", "interface GigabitEthernet0/0/0 → pppoe-server bind Virtual-Template 1"),
            ("Client：拨号口", "interface Dialer1 → link-protocol ppp → ppp chap user pppoe / ppp chap password cipher *** → ip address ppp-negotiate → dialer bundle 1"),
            ("Client：物理口触发", "interface GigabitEthernet0/0/0 → pppoe-client dial-bundle-number 1"),
            ("Client：默认路由", "ip route-static 0.0.0.0 0.0.0.0 Dialer1"),
            ("验证", "Server：display pppoe-server session all；Client：display interface Dialer1 看是不是 up、地址是不是池里发的"),
        ],
        "judge": [
            ("会话建没建起来", "display pppoe-server session all 有一行，State 是 Up"),
            ("地址发没发出去", "客户端 Dialer1 的 IP 落在 10.10.10.10–20 之间"),
            ("认证方式对不对", "两边 chap / pap 要一致；服务器 chap、客户端 pap 会一直认证失败"),
            ("能不能出去", "客户端 ping 10.10.10.1 通；有默认路由指向 Dialer1"),
        ],
        "pit": [
            "Virtual-Template 建了但没 bind 到物理口，客户端一直停在 PADI 阶段",
            "客户端忘写 dialer bundle，Dialer 口不拨",
            "ip address 写死成和服务器同段，冲突；客户端要用 ppp-negotiate",
            "aaa 里只建了用户没写 service-type ppp，认证直接失败",
        ],
    },
    {
        "no": "D",
        "title": "IPSec VPN：两条内网走公网互通",
        "ch": "第 12 章 · 12.3",
        "meta": "2 台 AR 对等体 + 两侧内网",
        "key": "ipsec ike proposal pre-share acl 3000 policy isakmp esp ah 隧道",
        "topo": """ 内网 192.168.10.0/24 --- AR1 ====公网 202.1.1.0/24==== AR2 --- 内网 192.168.20.0/24
                          202.1.1.1                202.1.1.2
AR1：acl 3000 放 10 段 → 20 段；公网口应用 ipsec policy
AR2：acl 3000 放 20 段 → 10 段（镜像）""",
        "steps": [
            ("两侧：定义感兴趣流", "acl 3000 → rule permit ip source 192.168.10.0 0.0.0.255 destination 192.168.20.0 0.0.0.255（AR2 写反过来的）"),
            ("两侧：IKE 提议", "ike proposal 1 → authentication-method pre-share → encryption-algorithm aes-cbc-128 → dh group2 → authentication-algorithm sha1"),
            ("两侧：对等体", "ike peer ar2 v1 → pre-shared-key cipher *** → remote-address 202.1.1.2（AR2 指 202.1.1.1）"),
            ("两侧：IPSec 提议", "ipsec proposal p1 → esp authentication-algorithm sha1 → esp encryption-algorithm aes"),
            ("两侧：策略", "ipsec policy pol1 10 isakmp → security acl 3000 → ike-peer ar2 → proposal p1"),
            ("两侧：应用到公网口", "interface GigabitEthernet0/0/1 → ipsec policy pol1"),
            ("两侧：去内网的路由", "各自写一条到对端内网的静态路由，下一跳指公网对端"),
            ("验证", "display ike sa 看 Phase 1/2 是否 Established；display ipsec sa 看有没有 SA；内网互 ping"),
        ],
        "judge": [
            ("IKE 通没通", "display ike sa 里两个阶段都是 Established；卡在 phase1 多半是 pre-shared-key 或 proposal 不一致"),
            ("SA 有没有建", "display ipsec sa 有 inbound / outbound 两条，spi 对得上"),
            ("感兴趣流对不对", "两侧 acl 必须镜像；一边放 10→20、一边放 20→10，少一边就只通单向"),
            ("业务通不通", "192.168.10.x ping 192.168.20.x 通；tracert 看不到公网中间跳（被隧道吞了）"),
        ],
        "pit": [
            "acl 只在一边写了，另一边用 any：能建 SA 但流量匹配不上",
            "proposal 参数不一致（aes vs 3des、sha1 vs sha2），IKE 一直协商失败",
            "policy 建了没应用到接口，等于没配",
            "NAT 和 IPSec 同时存在时，NAT 把流量先转了，要在 NAT 的 acl 里 deny 掉去对端内网的流量",
        ],
    },
]


def look_html():
    out = []
    for it in LOOK:
        steps = "".join("<li><b>%s</b>　<code>%s</code></li>" % (esc(a), esc(b)) for a, b in it["steps"])
        judge = "".join("<tr><td>%s</td><td>%s</td></tr>" % (esc(a), esc(b)) for a, b in it["judge"])
        pit = "".join("<li>%s</li>" % esc(x) for x in it["pit"])
        out.append("""
<details class="topo" data-key="%s %s">
  <summary>
    <span class="idx">%s</span>
    <span class="tt">%s</span>
    <span class="meta">%s · %s</span>
  </summary>
  <div class="tbody">
    <div class="svgwrap" style="padding:12px 14px"><pre style="margin:0;background:none;color:var(--ink);font-size:12px;line-height:1.55">%s</pre></div>
    <b class="lb">逐台配置顺序</b>
    <ol class="levels">%s</ol>
    <b class="lb">判分要点</b>
    <table><thead><tr><th style="width:34%%">看什么</th><th>合格长什么样</th></tr></thead><tbody>%s</tbody></table>
    <b class="lb">常见的四个错</b>
    <ul class="pits">%s</ul>
    <p class="hint">命令按 VRP V200R 系列写；不同版本个别关键字有差异（比如 ike peer 后面的 v1），现场以设备上的 <code>?</code> 帮助为准。</p>
  </div>
</details>""" % (it["title"], it["key"], it["no"], it["title"], it["ch"], it["meta"],
                  esc(it["topo"]), steps, judge, pit))
    return "".join(out)


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>网络 · 路由与交换｜灵度工坊</title>
<meta name="description" content="网络（路由与交换）期末单页：老师三点更正、命令速查、25 份 eNSP 作业拓扑（设备/链路/题面/地址标注）、虚练台关卡、题库分布与待补清单。">
<meta name="theme-color" content="#0E5A46">
<link rel="icon" href='data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="%230E5A46"/><path d="M8 22h16M11 16h10M14 10h4" stroke="%23fff" stroke-width="2.4" stroke-linecap="round"/></svg>'>
<link rel="stylesheet" href="./assets/course.css">
</head>
<body>
<div class="wrap">

  <div class="top">
    <span class="brand">灵度工坊</span>
    <a href="./">← 回主站</a>
    <a href="./#bank">题库</a>
    <a href="./#lab">虚练台</a>
    <a href="./net.html" class="on">网络</a>
    <a href="./linux.html">Linux</a>
    <a href="./python.html">Python</a>
    <a href="./ai31.html">3+1</a>
    <a href="./ledger.html">台账</a>
    <span>网络 · 路由与交换 · 单页</span>
  </div>

  <h1>网络：这场期末要配的、要背的、要排错的</h1>
  <p class="lead">这一页只服务网络一门。上面是老师更正的硬口径，中间是命令速查，接着是教材 13 章的目录（节 / 目 / 页码），下面是把 25 份 eNSP 作业拓扑拆开后的设备表、链路表、题面原文和地址标注——不装 eNSP 也能看清每次作业要求你配成什么样。最后是 16 关 VRP 虚练台、四块多设备看图题（STP / WLAN / PPPoE / IPSec）和缺口清单。</p>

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
      <p style="font-size:13.5px;color:var(--sub)"><b>和国家平台对齐的三件事</b>：每关按判分点赋分（10 分制，缺哪个点写清楚，不是过/不过）；能导出实验报告（关卡明细 + 得分 + 参考命令）；能一键把本关脚本搬到 eNSP 真机做（给型号和连线）。没做的是 3D 场景和拖拽拓扑——那是国家虚拟仿真课程那类大工程的活，这里只保期末用得上的一段。</p>
    </div>
  </div>

  <h2>06 看图题：STP / WLAN / PPPoE / IPSec <small>这四块要多台设备对着配，做不成单机虚练关；给拓扑、逐台顺序、判分要点</small></h2>
  <div class="note">这四章的共同点：一台设备配不出一半，两边得对着配，参数还得镜像。所以没放进虚练台（单机判不了），做成能对着查的图：拓扑 → 逐台顺序 → 判分看什么 → 常见错。<b>命令按 VRP 写，不是这门教材上的原文</b>；版本差异以设备上的 <code>?</code> 为准。</div>
  {{LOOK}}

  <h2>07 题库分布 <small>1507 题，按题型和知识点分</small></h2>
  <div class="card">
    <p class="mono" style="font-size:13px">单选 {{S}} · 多选 {{M}} · 判断 {{J}} · 填空 {{F}}　｜　{{MODELS}}</p>
    <div style="display:flex;gap:10px;flex-wrap:wrap;margin-top:10px">{{TOPICS}}</div>
    <p style="margin-top:12px"><a href="./#bank">去题库做网络赛道 →</a></p>
  </div>

  <h2>08 缺口清单 <small>哪些已经有了，哪些还缺</small></h2>
  <div class="card">
    <div class="gap"><span>作业拓扑（设备 / 链路 / 题面 / 地址标注）</span><span>25 份 eNSP 工程已解析进本页</span><span class="tag have">已有</span></div>
    <div class="gap"><span>命令口径（VLAN/Trunk/单臂/OSPF/DHCP/NAT）</span><span>按老师更正 + 第八次作业真实配置整理</span><span class="tag have">已有</span></div>
    <div class="gap"><span>题库 + 逐题解析</span><span>{{QB}} 题，1507 题有答案，解析在题库里逐题可看</span><span class="tag have">已有</span></div>
    <div class="gap"><span>虚练台 VRP 16 关</span><span>聚合 / 单臂 / 浮动路由 / DHCP / ACL / NAT / OSPF 都能跑，<a href="./index.html?lab=vrp#lab">进练台</a></span><span class="tag have">已有</span></div>
    <div class="gap"><span>教材目录（13 章 / 节 / 目 + 页码）</span><span>你拍的四页目录已逐条录入，见上面 04</span><span class="tag have">已有</span></div>
    <div class="gap"><span>老师 25 台设备方案正文</span><span>只拿到骨架（角色、连线表、地址规划、命令口径、验证清单），正文 .md 不在本机</span><span class="tag miss">待补</span></div>
    <div class="gap"><span>13 章讲义正文 + E1–E16 实验详解</span><span>目录有了，正文（每个实验的步骤/截图/排错）还没有，现在只到节标题这一级</span><span class="tag miss">待补</span></div>
    <div class="gap"><span>四块看图题（STP / WLAN / PPPoE / IPSec）</span><span>拓扑 + 逐台顺序 + 判分要点 + 常见错，见上面 06；命令按 VRP 写，版本差异标注了</span><span class="tag have">已有</span></div>
    <div class="gap"><span>这四块的可判分虚练关</span><span>单机模拟判不了「AP 上线」「IKE 协商」这种跨设备状态；要做得先扩成双设备模拟器，成本高于收益</span><span class="tag want">暂不做</span></div>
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
