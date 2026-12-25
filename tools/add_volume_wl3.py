# -*- coding: utf-8 -*-
"""生成知识卷《计算机三级网络技术 · 考试模块与上机清单》(id=wl3-exam)。

内容依据：
- 教育部教育考试院《全国计算机等级考试（NCRE）三级网络技术考试大纲（2025 年版）》原文条目（可核事实）；
- H3C/华为 VRP 通用命令骨架（通用语法，具体提示符与参数以考试环境的设备版本为准）；
- 备考顺序属我方判断，卷内已单独标注，不与前两类混写。

重跑本脚本会重写 data/knowledge/wl3-exam.json 并刷新 index.json 里的登记，
正文全部在下面的 SECTIONS 里，改文字直接改这里再跑一次。
"""
import datetime
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KN = os.path.join(ROOT, "data", "knowledge")
OUT = os.path.join(KN, "wl3-exam.json")
IDX = os.path.join(KN, "index.json")
VID = "wl3-exam"
TITLE = "计算机三级网络技术 · 考试模块与上机清单"

SECTIONS = [
    ("考试怎么考（官方口径）", [
        "三级网络技术是上机考试，在仿真网络环境下完成，考试时长 120 分钟，满分 100 分。",
        "题型及分值只有三档：单项选择题 40 分、填空题 40 分、综合应用题 20 分；没有单独的笔试，也没有选择题之外的纸面题。",
        "NCRE 科目设置表里，三级网络技术的科目代码是 25，考核课程代码 335，获证条件是「科目 25 考试合格」。",
        "基本要求第 1 条：了解网络系统规划、管理方法。",
        "基本要求第 2 条：具备中小型网络系统规划、设计的基本能力。",
        "基本要求第 3 条：掌握中小型网络系统组建、设备配置调试的基本技术。",
        "基本要求第 4 条：掌握企事业单位中小型网络系统现场维护与管理基本技术。",
        "基本要求第 5 条：了解网络技术的演进与发展趋势。",
        "三档题型的性质不同：单项选择题考面，填空题考准（多为一空一词或一条命令），综合应用题考「按需求做规划并写出配置」的完整链条。",
        "大纲 2025 年版相对早年的变化点值得注意：考试内容第一条已是「网络规划与设计」，上机操作单独成章，说明考的是「规划—构建—装调—管理」一条线，不是零散名词。",
    ]),
    ("一、网络规划与设计（7 条）", [
        "1. 网络需求分析。",
        "2. 网络规划设计。",
        "3. 网络设备及选型。",
        "4. 网络综合布线方案设计。",
        "5. 接入技术方案设计。",
        "6. IP 地址规划与路由设计。",
        "7. 网络系统安全设计。",
        "这七条里，真正会在综合应用题里被要求「写出来」的主要是第 6 条（IP 地址规划与路由设计）和第 7 条（安全设计里的访问控制），其余多以选择题形态出现。",
    ]),
    ("二、网络构建 · 局域网组网技术（5 条）", [
        "(1) 网线制作方法。",
        "(2) 交换机配置与使用方法。",
        "(3) 交换机端口的基本配置。",
        "(4) 交换机 VLAN 配置。",
        "(5) 交换机 STP 配置。",
        "交换机这一块的顺序是：先能进 system-view，再会配端口（速率/双工/描述），然后才是 VLAN 与 Trunk，最后才是 STP 与端口安全；倒着学最容易卡在 VLAN 上。",
    ]),
    ("二、网络构建 · 路由器配置与使用（5 条）", [
        "(1) 路由器基本操作与配置方法。",
        "(2) 路由器接口配置。",
        "(3) 路由器静态路由配置。",
        "(4) RIP 动态路由配置。",
        "(5) OSPF 动态路由配置。",
        "静态、RIP、OSPF 三条要能互相换算：同一个拓扑，用三种方式各写一遍，考试时给什么写什么，不至于只会一种。",
    ]),
    ("二、网络构建 · 路由器高级功能（5 条）", [
        "(1) 设置路由器为 DHCP 服务器。",
        "(2) 访问控制列表的配置。",
        "(3) 配置 GRE 协议。",
        "(4) 配置 IPSec 协议。",
        "(5) 配置 MPLS 协议。",
        "这五条是填空题的高频出处：DHCP 的地址池三件套（network / gateway-list / dns-list）、ACL 的通配符掩码、GRE 的 tunnel 源与目的，都属于「写错一个参数就全错」的类型。",
    ]),
    ("二、网络构建 · 无线（1 条）", [
        "4. 无线网络设备安装与调试。",
        "无线在三级里分量不重，但 SSID、信道、加密方式（WPA2-PSK）、AP 与 AC 的分工是选择题常客。",
    ]),
    ("三、网络环境与应用系统的安装调试（5 条）", [
        "1. 网络环境配置。",
        "2. WWW 服务器安装调试。",
        "3. E-mail 服务器安装调试。",
        "4. FTP 服务器安装调试。",
        "5. DNS 服务器安装调试。",
        "四种服务的落点是「端口 + 配置文件 + 一条验证命令」：WWW 80/443、FTP 20/21、DNS 53、SMTP 25 与 POP3 110 / IMAP 143，考试爱考端口与记录类型（A、CNAME、MX、PTR）。",
    ]),
    ("四、网络安全技术与网络管理 · 网络安全（5 条）", [
        "(1) 网络防病毒软件与防火墙的安装与使用。",
        "(2) 网站系统管理与维护。",
        "(3) 网络攻击防护与漏洞查找。",
        "(4) 网络数据备份与恢复设备的安装与使用。",
        "(5) 其他网络安全软件的安装与使用。",
        "防火墙这一条要分得清包过滤、状态检测、应用代理三者的差别；漏洞查找记「扫描—验证—修补」的顺序，不要跳步。",
    ]),
    ("四、网络安全技术与网络管理 · 网络管理（4 条）", [
        "(1) 管理与维护网络用户账户。",
        "(2) 利用工具软件监控和管理网络系统。",
        "(3) 查找与排除网络设备故障。",
        "(4) 常用网络管理软件的安装与使用。",
        "网络管理这块的骨架是 SNMP（161/162，trap 是 162 主动上报）与「分层排查」：物理层→链路层→网络层→应用层，考题问「最先查什么」时答案几乎总是物理层。",
    ]),
    ("五、上机操作（官方 4 项）", [
        "在仿真网络环境下完成以下考核内容；注意这一章是独立列出的，说明上机操作本身就是考点。",
        "1. 交换机配置与使用。",
        "2. 路由器基本操作与配置方法。",
        "3. 网络环境与应用系统安装调试的基本方法。",
        "4. 网络管理与安全设备、软件安装、调试的基本方法。",
        "上机操作不是「会打字」就行，考的是「给需求能写出命令」：看到「把 1 号口划进 VLAN 10 并配成 trunk 放行 10、20」要能一口气写出来。",
    ]),
    ("上机命令骨架 · 交换机（H3C / VRP 语法）", [
        "先说明口径：本节命令按 H3C / 华为 VRP 语法写，作用是「对照记忆参数与流程」，不等于考试系统的界面与回显；三级卷面上综合应用题更常见的是填地址、填参数、填协议名。",
        "进入系统视图：system-view；返回上一层 quit；直接回用户视图 return（Ctrl+Z）。",
        "改名与查看：sysname SW1；display current-configuration；display vlan；display interface brief。",
        "端口基本配置：interface GigabitEthernet1/0/1 → description to-PC1 → speed 1000 → duplex full → undo shutdown。",
        "接入口划 VLAN：vlan 10 → port GigabitEthernet1/0/1 → quit；或 interface GigabitEthernet1/0/1 → port access vlan 10。",
        "Trunk 口：interface GigabitEthernet1/0/24 → port link-type trunk → port trunk permit vlan 10 20（或 all）→ port trunk pvid vlan 1。",
        "STP：stp enable；stp mode rstp；stp priority 4096（值越小越优先当根桥）；display stp brief。",
        "端口安全：port-security enable → port-security max-mac-count 2 → port-security port-mode autolearn。",
        "链路聚合：interface Bridge-Aggregation 1 → port link-type trunk → interface GigabitEthernet1/0/1 → port link-aggregation group 1。",
        "端口镜像：mirroring-group 1 local → mirroring-group 1 mirroring-port GigabitEthernet1/0/1 both → mirroring-group 1 monitor-port GigabitEthernet1/0/24。",
    ]),
    ("上机命令骨架 · 路由器与服务（H3C / VRP 语法）", [
        "接口配地址：interface GigabitEthernet0/0 → ip address 192.168.1.1 24 → undo shutdown。",
        "静态路由：ip route-static 0.0.0.0 0 10.1.1.1（默认路由）；ip route-static 192.168.2.0 24 10.1.1.2。",
        "RIP：rip 1 → version 2 → undo summary → network 192.168.1.0 → network 10.0.0.0。",
        "OSPF：ospf 1 router-id 1.1.1.1 → area 0 → network 192.168.1.0 0.0.0.255。",
        "DHCP 服务器：dhcp enable → dhcp server ip-pool p1 → network 192.168.1.0 mask 255.255.255.0 → gateway-list 192.168.1.1 → dns-list 114.114.114.114。",
        "基本 ACL：acl basic 2000 → rule 0 permit source 192.168.1.0 0.0.0.255 → interface GigabitEthernet0/0 → packet-filter 2000 inbound。",
        "NAT 出方向：acl basic 2000 → rule 0 permit source 192.168.1.0 0.0.0.255 → interface GigabitEthernet0/1 → nat outbound 2000。",
        "GRE 隧道：interface Tunnel0 → ip address 10.10.10.1 30 → tunnel-protocol gre → source 200.1.1.1 → destination 200.2.2.2。",
        "保存与重启：save；reboot；查看路由表 display ip routing-table；查看 ACL display acl 2000。",
    ]),
    ("综合应用题：子网划分四步法", [
        "四步：① 把需求按主机数从大到小排序；② 用 2^n−2 ≥ 需求 定出每个子网的主机位数 n，掩码位数 = 32−n；③ 按块大小（2^n）从起始地址往上累加，第一个地址是网络号；④ 每算完一个，写出该子网可用范围（网络号 +1 到广播地址 −1）再进下一个。",
        "有序号的坑：需求 500 台主机时，2^9−2=510 够用，所以主机位 9、掩码 /23 = 255.255.254.0；不要顺手写 /24，那是 254 台。",
        "掩码速查（块大小 / 可用主机数）：/23 → 512 / 510；/24 → 256 / 254；/25 → 128 / 126；/26 → 64 / 62；/27 → 32 / 30；/28 → 16 / 14；/29 → 8 / 6；/30 → 4 / 2。",
        "常见错法一：把网络号和广播地址算成可用地址，可用数是 2^n−2 而不是 2^n。",
        "常见错法二：VLSM 先切小的再切大的，导致大块无处安放；一律先大后小。",
        "常见错法三：路由汇总时忘了「取共同前缀」这一步；把 4 个 /29（如 192.168.1.0/29、.8/29、.16/29、.24/29）汇总成一个 /27（192.168.1.0/27），条件是这 4 块的第三字节落在同一个 32 地址块内。",
        "综合应用题的给分方式是按空给分，所以步骤要写全：子网掩码、网络号、可用范围、默认网关，每个都要落到纸面上，别只写一个 /23 就交。",
    ]),
    ("备考顺序（我方判断，非官方口径）", [
        "以下四段是备考排序，属于价值判断，不是大纲原文；大纲只规定考什么，不规定先学什么。",
        "第一段先锁 40 分单选：它的覆盖最广、单题成本最低，用题库按库分段刷，一天两段，先把面铺满。",
        "第二段补 40 分填空：填空的失分几乎全在「参数写不准」，所以这一段的练法不是刷量，而是把命令骨架抄写到能默写（本卷「上机命令骨架」两节就是清单）。",
        "第三段攻 20 分综合应用：只做一类题——给需求做 IP 规划并写配置；题型再变也是这一条链，练到能在纸上一口气算完四个子网。",
        "第四段整卷计时：120 分钟做一套完整卷，单选控制在 40 分钟内，填空 40 分钟，综合应用留 40 分钟，超时就交，练的是配速而不是分数。",
        "三段取舍的判断依据是单位时间得分：单选 40 分铺面最快，填空 40 分靠默写最稳，综合应用 20 分单题权重最大但容错最低，所以放在已有基础之后。",
    ]),
    ("题量现状：够不够均衡练（2026-12-26 核对）", [
        "先给结论：不够。站里三级网络技术目前只有 6 题「卷结构样板」（演示用）+ 75 题「模块基础题」（打底用），真题 0 题。",
        "6 题样板的分布是 2 单选 + 2 填空 + 2 综合应用，只够验证结构，不够练手。",
        "75 题基础题覆盖 33 个知识点小类：装调服务端口 7、上机命令要素 7、IP 地址 5、VLAN 5、子网划分 4，其余每类 1–3 题；它能铺面，但铺不厚。",
        "按大纲七块摊开算：规划与设计、局域网、路由、路由器高级功能、装调、安全、管理，每一块的真题量都是 0，所以现在谈不上均衡。",
        "目标量是我方判断，不是官方要求：单选 300–400 题（七块各 40–60），填空 150–200 题（参数默写型），综合应用 30–50 题（只练「给需求做 IP 规划并写配置」这一类）。",
        "补量的来源优先级：先拿真题卷（一份卷 40 单选 + 填空题量 + 1 道综合应用，最贴考法），再用参数型基础题补漏；纯知识点题堆到上千也不如十套卷。",
    ]),
    ("三档题型各自怎么熟悉（练法）", [
        "单项选择题（40 分）：练「面」，不练深度。做法是 20 题一段的分段刷，一段控制在 8–10 分钟，错了只看正确项不纠缠解析；一天两段，两周能把七块轮一遍。",
        "填空题（40 分）：练「准」，失分几乎全在参数写不准。做法是把本卷「上机命令骨架」两节和「服务端口」条目当默写清单，遮住答案回忆，写不出来的单独抄三遍；再配合基础题里的填空专项。",
        "综合应用题（20 分）：练「链」，只练一条链——读需求 → 排主机数 → 定掩码 → 算网络号与可用范围 → 写默认网关与配置。一天一道，纸笔手算，不许用计算器算掩码。",
        "三档的时间配比按分值走：40/40/20，所以两周里单选 8 天、填空 8 天、综合应用 4 天，是合理的分配，而不是平均分。",
        "每次练完只做一件事：把错的题按「不会 / 记混 / 看错题」三类记一笔，重做时先做「不会」的，另两类靠次数磨。",
    ]),
    ("要什么软件来实操（按你的机器条件排）", [
        "先分清两件事：卷面上的综合应用题是「填地址、填参数」，用纸笔就能练；而命令行手感要用模拟器，这两件事别互相替代。",
        "首选 Cisco Packet Tracer：安装包三百多 MB，核显与 4G 内存能跑，界面就是三级卷面那种 S0 / E0 接口风格，VLAN、Trunk、STP、静态路由、RIP、OSPF、ACL、DHCP 都能搭；缺点是命令是 Cisco 语法，与国产设备有差异。",
        "要练国产设备语法（H3C / 华为）就用 HCL（新华三云实验室）或 eNSP（华为），两者都依赖 VirtualBox，内存建议 8G 以上；内存吃紧时不要硬装，先把 Packet Tracer 用透。",
        "服务类实操（WWW / FTP / DNS / 邮件）用 Windows 自带 IIS + FileZilla Server + hMailServer + BIND，或者 Linux 里 bind9；只想练端口与目录映射，python -m http.server 8899 就够，几十秒起一个站。",
        "零安装的兜底：站内 /m/vrp/ 虚练台 16 关，打开就能敲命令并判分，配置思路与真实设备一致。",
        "一句实话：模拟器练的是命令与排错思路，考试系统的界面不会一样；别把时间花在背界面上。",
    ]),
    ("站内怎么练：模块入口对照", [
        "按卷刷题：/b/wl3demo/ 是样板卷（结构演示，非真题），真题卷入库后按卷替换，一库一卷、独立网址。",
        "按题型刷：进库页后上方题型条可单选「单项选择题 / 填空题」单独练，题库里带分值与卷名。",
        "分段刷：库页里点「分段刷题」，把一卷切成每段 N 题，一段一段打，每段单独记成绩与错题，适合一天两段。",
        "上机命令手练：/m/vrp/ 虚练台是华为 VRP 的 16 关命令判分环境，用来练手感；注意三级真题卷的拓扑接口常标 S0 / E0（Cisco 风格），综合应用题多以填地址、填参数为主，命令细节以你所在考点的考试环境为准。",
        "听题与背题：题库里可开站内朗读，走路时听；条目型知识卷有遮答案回忆模式，适合填空那 40 分。",
        "记录与错题：/m/notes/ 看本机做题记录、正确率、错题清单；数据只存这台设备的浏览器，换设备要自己导出。",
        "全站模块总目录：/m/ ，题库、知识卷、虚练台、资料库各自一址。",
        "还没有的：整卷计时的模拟考（120 分钟一套、按 40/40/20 自动算分）站里目前没有，只有分段刷与整库刷；这一项挂着，等真题卷入库后再做，先不假装有。",
    ]),
]


def build():
    sections, items, chars = [], 0, 0
    for si, (title, lines) in enumerate(SECTIONS, 1):
        its = []
        for ii, text in enumerate(lines, 1):
            its.append({"id": "s%d-%d" % (si, ii), "n": str(ii), "text": text})
            items += 1
            chars += len(text)
        sections.append({"id": "s%d" % si, "title": title, "items": its})

    vol = {
        "schema": "tkh.volume/1",
        "kind": "points",
        "kindLabel": "条目型 · 逐条记忆",
        "title": TITLE,
        "id": VID,
        "sections": sections,
        "stats": {"sections": len(sections), "items": items, "recall": items,
                  "subs": 0, "chars": chars},
        "ingestedAt": datetime.date.today().isoformat(),
        "origin": {"file": "NCRE 三级网络技术考试大纲（2025 年版）+ 站内整理", "sha": "wl3exam01"},
    }
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(vol, f, ensure_ascii=False, indent=1)

    idx = {"schema": "tkh.index/1", "volumes": []}
    if os.path.exists(IDX):
        idx = json.load(open(IDX, encoding="utf-8"))
    rec = {"id": VID, "title": TITLE, "kind": vol["kind"], "kindLabel": vol["kindLabel"],
           "stats": vol["stats"], "ingestedAt": vol["ingestedAt"], "origin": vol["origin"],
           "file": VID + ".json", "bytes": os.path.getsize(OUT)}
    vols = [v for v in idx.get("volumes", []) if v.get("id") != VID]
    vols.append(rec)
    vols.sort(key=lambda v: v.get("ingestedAt") or "", reverse=True)
    idx["volumes"] = vols
    idx["updated"] = datetime.date.today().isoformat()
    with open(IDX, "w", encoding="utf-8", newline="\n") as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)
    print("wl3-exam：%d 节 / %d 条 / %d 字，索引已更新" % (len(sections), items, chars))


if __name__ == "__main__":
    build()
