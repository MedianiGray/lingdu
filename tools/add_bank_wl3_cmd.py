# -*- coding: utf-8 -*-
"""三级网络技术 · 配置与排错专库（wl3-cmd，非真题，2026-12-26）。

为什么要单独一库：另一个备考对话自己盘出来，H（路由器与交换机配置）只有 36 题、
I（测试与运维）只有 15 题，而这两块正是综合应用题第二道大题和抓包题的落点。
这库专补这两章：一半是「给命令/给场景判结果」，一半是「给现象判原因」。

口径：命令按 H3C / 华为 VRP 通用语法写，界面与回显以考点考试环境为准；
抓包按 Wireshark 显示过滤表达式写。答案全部是唯一参数或唯一结论，不猜。

跑法：python3 -X utf8 tools/add_bank_wl3_cmd.py
产物：data/banks/wl3-cmd.json
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "banks", "wl3-cmd.json")

Q = []


def s(topic, q, o, a):
    Q.append({"t": "s", "topic": topic, "q": q, "o": o, "a": [a]})


def f(topic, q, a):
    Q.append({"t": "f", "topic": topic, "q": q, "o": [], "a": [], "af": a})


# ============ H 章 · 交换机与路由器配置（单选 40） ============
H_S = [
    ("配置 · 视图", "在华为 / 新华三设备上从用户视图进入系统视图的命令是？",
     ["system-view", "configure terminal", "enable", "sysname"], "A"),
    ("配置 · 视图", "从任意视图直接退回用户视图的命令是？",
     ["return", "quit", "exit", "end"], "A"),
    ("配置 · VLAN", "创建 VLAN 10 并进入其视图的命令是？",
     ["vlan 10", "create vlan 10", "interface vlan 10", "vlanif 10"], "A"),
    ("配置 · VLAN", "把一个端口以接入方式划入 VLAN 前，必须先执行的命令是？",
     ["port link-type access", "port default vlan 10", "undo shutdown", "stp enable"], "A"),
    ("配置 · VLAN", "Trunk 口放行全部 VLAN 的命令是？",
     ["port trunk permit vlan all", "port trunk allow-pass all", "port link-type trunk all", "vlan all permit"], "A"),
    ("配置 · VLAN", "三层交换机上给 VLAN 10 配管理地址，应进入的接口是？",
     ["Vlanif 10", "GigabitEthernet0/0/1", "Eth-Trunk 10", "LoopBack 10"], "A"),
    ("配置 · 查询", "查看交换机上所有 VLAN 及其端口成员的命令是？",
     ["display vlan", "display mac-address", "display interface brief", "display current-configuration"], "A"),
    ("配置 · 查询", "查看接口 up/down 与速率的一览表用哪条命令？",
     ["display interface brief", "display vlan", "display arp", "display version"], "A"),
    ("配置 · 查询", "查看交换机 MAC 地址表的命令是？",
     ["display mac-address", "display arp", "display fdb", "display mac-table"], "A"),
    ("配置 · STP", "把当前交换机指定为根桥的命令是？",
     ["stp root primary", "stp priority 0 root", "stp enable root", "stp mode rstp"], "A"),
    ("配置 · STP", "把连接终端的端口设为边缘端口，参数是？",
     ["stp edged-port enable", "stp edge enable", "stp portfast", "stp fast-port"], "A"),
    ("配置 · STP", "关闭接口 STP 的命令是？",
     ["undo stp enable", "stp disable", "no stp", "stp off"], "A"),
    ("配置 · 聚合", "创建编号为 1 的链路聚合接口，命令是？",
     ["interface Eth-Trunk 1", "interface Bridge-Aggregation 1", "interface Port-Channel 1", "interface Agg 1"], "A"),
    ("配置 · 聚合", "把物理端口加入 Eth-Trunk 1 的命令是？",
     ["eth-trunk 1", "channel-group 1 mode on", "aggregation 1", "port trunk 1"], "A"),
    ("配置 · 聚合", "把聚合组工作模式设为 LACP 的命令片段是？",
     ["mode lacp-static", "mode active", "lacp enable mode", "link-aggregation lacp"], "A"),
    ("配置 · 端口安全", "开启端口安全的命令是？",
     ["port-security enable", "port security on", "security-port enable", "switchport port-security"], "A"),
    ("配置 · 端口安全", "限制端口最多学习 2 个 MAC 地址，参数写法是？",
     ["port-security max-mac-num 2", "port-security max-mac-count 2", "port-security limit 2", "port-security 2"], "B"),
    ("配置 · 端口安全", "端口安全违规后丢弃报文但不告警的动作是？",
     ["protect", "restrict", "shutdown", "error-down"], "A"),
    ("配置 · 隔离", "开启端口隔离的命令是？",
     ["port-isolate enable", "isolate port", "port protect", "port-separate enable"], "A"),
    ("配置 · 接口", "在路由器上给接口配 IP 的命令是？",
     ["ip address 192.168.1.1 24", "ip 192.168.1.1/24", "set ip 192.168.1.1 255.255.255.0", "address 192.168.1.1"], "A"),
    ("配置 · 路由", "配置静态路由去往 192.168.2.0/24、下一跳 10.1.1.2 的命令是？",
     ["ip route-static 192.168.2.0 24 10.1.1.2", "ip route 192.168.2.0/24 10.1.1.2",
      "route add 192.168.2.0 mask 24 10.1.1.2", "static route 192.168.2.0 24 10.1.1.2"], "A"),
    ("配置 · 路由", "查看路由表的命令是？",
     ["display ip routing-table", "display route", "show ip route table", "display routing"], "A"),
    ("配置 · RIP", "开启 RIP 并把版本设为 2，正确的顺序是？",
     ["rip 1 → version 2 → network 网段", "version 2 → rip 1 → network", "rip 2 → network", "network → rip 1"], "A"),
    ("配置 · OSPF", "进入 OSPF 进程 1 并指定 Router ID 10.1.1.1 的命令是？",
     ["ospf 1 router-id 10.1.1.1", "ospf 1 id 10.1.1.1", "router ospf 1 id 10.1.1.1", "ospf router-id 10.1.1.1"], "A"),
    ("配置 · OSPF", "把网段宣告进 OSPF 骨干区域，命令片段是？",
     ["network 10.1.1.0 0.0.0.255", "network 10.1.1.0 area 0", "area 0 network 10.1.1.0", "import 10.1.1.0"], "A"),
    ("配置 · OSPF", "查看 OSPF 邻居状态的命令是？",
     ["display ospf peer", "display ospf interface", "display ospf lsdb", "display ospf routing"], "A"),
    ("配置 · DHCP", "开启设备 DHCP 服务功能的命令是？",
     ["dhcp enable", "dhcp server on", "service dhcp", "dhcp start"], "A"),
    ("配置 · DHCP", "让接口使用全局地址池分配地址的命令是？",
     ["dhcp select global", "dhcp select interface", "dhcp pool global", "dhcp use global"], "A"),
    ("配置 · ACL", "创建编号 2000 的基本 ACL，命令是？",
     ["acl number 2000", "acl 2000 basic", "access-list 2000", "acl basic 2000"], "A"),
    ("配置 · ACL", "在接口入方向应用 ACL 3000 的命令是？",
     ["traffic-filter inbound acl 3000", "apply acl 3000 inbound", "acl 3000 inbound", "packet-filter 3000 in"], "A"),
    ("配置 · NAT", "在出口接口上做源 NAT（地址池用 ACL 2000），命令是？",
     ["nat outbound 2000", "nat inside 2000", "ip nat inside source 2000", "nat enable 2000"], "A"),
    ("配置 · NAT", "做一对一静态 NAT 的关键字是？",
     ["nat static", "nat one-to-one", "static nat", "nat server"], "A"),
    ("配置 · 隧道", "配置 GRE 隧道要先创建的接口类型是？",
     ["Tunnel", "LoopBack", "Vlanif", "Eth-Trunk"], "A"),
    ("配置 · 冗余", "配置 VRRP 虚拟 IP 10.1.1.254、组号 1 的命令是？",
     ["vrrp vrid 1 virtual-ip 10.1.1.254", "vrrp 1 ip 10.1.1.254", "vrrp virtual 1 10.1.1.254", "standby 1 ip 10.1.1.254"], "A"),
    ("配置 · 保存", "保存配置的命令是？",
     ["save", "write memory", "copy run start", "commit"], "A"),
    ("配置 · 回退", "命令前加 undo 的作用是？",
     ["取消或删除该配置", "重复上一次命令", "查看该配置", "保存该配置"], "A"),
    ("配置 · 名称", "修改设备名称的命令是？",
     ["sysname SW1", "hostname SW1", "name SW1", "set name SW1"], "A"),
    ("配置 · 认证", "配置 Console 口登录认证方式的命令是？",
     ["authentication-mode password", "login password", "console auth password", "set auth password"], "A"),
    ("配置 · 排错", "改了配置但重启后失效，最可能的原因是？",
     ["没有执行 save", "接口没 up", "ACL 写错", "VLAN 没建"], "A"),
    ("配置 · 单臂路由", "路由器单臂路由的子接口要封装哪种协议？",
     ["802.1Q（dot1q）", "802.3af", "802.1X", "PPP"], "A"),
    ("配置 · 三层交换", "三层交换机实现 VLAN 间互通，除建 SVI 外还必须？",
     ["全局开启路由功能并配路由", "开启 STP", "开启端口安全", "配置 Trunk all"], "A"),
]

for t, q, o, a in H_S:
    s(t, q, o, a)

# ============ I 章 · 测试与运维（单选 40） ============
I_S = [
    ("运维 · 抓包", "Wireshark 只显示 HTTP 流量的过滤表达式是？",
     ["http", "port http", "tcp == http", "http.only"], "A"),
    ("运维 · 抓包", "Wireshark 过滤某台主机收发的所有报文，表达式是？",
     ["ip.addr == 192.168.1.10", "ip.src = 192.168.1.10", "host 192.168.1.10", "addr 192.168.1.10"], "A"),
    ("运维 · 抓包", "Wireshark 过滤 TCP 80 端口，表达式是？",
     ["tcp.port == 80", "tcp 80", "port 80 tcp", "tcp.dst == 80 only"], "A"),
    ("运维 · 抓包", "Wireshark 只看 SYN 报文，表达式是？",
     ["tcp.flags.syn == 1", "tcp.syn", "tcp.flags == syn", "syn == true"], "A"),
    ("运维 · 抓包", "ARP 请求帧的目的 MAC 地址是？",
     ["FF-FF-FF-FF-FF-FF", "00-00-00-00-00-00", "本机 MAC", "网关 MAC"], "A"),
    ("运维 · 抓包", "抓到大量 SYN 包但没有对应的 ACK，最可能是？",
     ["SYN Flood 攻击或目标端口未开放", "正常网页访问", "DNS 解析", "组播通信"], "A"),
    ("运维 · 抓包", "同一 IP 反复出现不同 MAC 的 ARP 应答，最可能是？",
     ["ARP 欺骗（中间人）", "交换机故障", "DNS 污染", "MTU 不匹配"], "A"),
    ("运维 · 抓包", "网络中广播包占比异常高、交换机 CPU 飙升，典型原因是？",
     ["广播风暴（多为环路引起）", "光纤断裂", "NTP 不同步", "证书过期"], "A"),
    ("运维 · 抓包", "交换机 MAC 地址表频繁变化、同一 MAC 出现在多个端口，典型原因是？",
     ["二层环路", "ARP 老化", "VLAN 划分错误", "光模块不匹配"], "A"),
    ("运维 · 抓包", "只有大包不通、小包能通，最可能是？",
     ["MTU / 分片问题", "DNS 故障", "ACL 全禁", "网关错误"], "A"),
    ("运维 · 命令", "查看本机 ARP 缓存的命令是？",
     ["arp -a", "arp -s", "route print", "netstat -r"], "A"),
    ("运维 · 命令", "查看本机所有监听端口与连接的命令是？",
     ["netstat -an", "ping -t", "tracert", "ipconfig /flushdns"], "A"),
    ("运维 · 命令", "查看本机 MAC、DNS、是否由 DHCP 获取，用哪条命令最合适？",
     ["ipconfig /all", "ipconfig /renew", "netstat -s", "arp -a"], "A"),
    ("运维 · 命令", "排查域名解析问题，最直接的工具是？",
     ["nslookup", "ping 网关", "arp -a", "netstat -an"], "A"),
    ("运维 · 命令", "测试目标主机某个端口是否开放，最轻量的做法是？",
     ["telnet 目标IP 端口", "ping 目标IP", "tracert 目标IP", "arp -d"], "A"),
    ("运维 · 命令", "查看数据包从本机到目标经过哪些跳，用？",
     ["tracert", "ping", "netstat", "nslookup"], "A"),
    ("运维 · 命令", "tracert 结果里出现 * * * 通常表示？",
     ["该跳不回应 ICMP 超时或过滤了探测包", "网络已断开", "本机故障", "DNS 错误"], "A"),
    ("运维 · 排障", "ping 网关不通，第一步应先查？",
     ["本机 IP、掩码、网关与链路状态", "DNS 服务器", "浏览器缓存", "防火墙策略"], "A"),
    ("运维 · 排障", "分层排查的正确顺序是？",
     ["物理层 → 数据链路层 → 网络层 → 应用层", "应用层 → 物理层 → 网络层", "网络层 → 应用层 → 物理层", "随机挑一层"], "A"),
    ("运维 · 排障", "用一台确定正常的设备替换可疑设备来定位故障，这种方法叫？",
     ["替换法", "抓包法", "基线法", "割接法"], "A"),
    ("运维 · 排障", "在核心交换机做端口镜像的目的是？",
     ["把流量复制一份给分析主机抓包", "提高带宽", "隔离广播", "做链路冗余"], "A"),
    ("运维 · 排障", "判断网络是否正常的“基线”指的是？",
     ["正常状态下的流量与性能记录，用于对比", "设备的出厂配置", "最新的补丁", "机柜布线图"], "A"),
    ("运维 · 排障", "用户报“网页打不开但能 ping 通服务器”，最该先查？",
     ["DNS 解析与 80/443 端口连通性", "网线水晶头", "交换机电源", "光模块型号"], "A"),
    ("运维 · 排障", "DHCP 客户端拿不到地址，最可能的原因不包括？",
     ["DHCP 中继未配置", "地址池耗尽", "接入端口不在对应 VLAN", "显示器分辨率"], "D"),
    ("运维 · 排障", "交换机端口被置为 error-down，常见原因是？",
     ["触发了端口安全、环路保护或 BPDU 保护", "网线太长", "VLAN 号太大", "IP 地址冲突"], "A"),
    ("运维 · 排障", "光口链路不稳定、误码增多，最该先查？",
     ["光功率与尾纤清洁度", "IP 地址", "DNS", "ACL"], "A"),
    ("运维 · 排障", "千兆链路协商成了百兆，最常见的原因是？",
     ["网线只有 4 芯通或线序/水晶头压接不合格", "IP 冲突", "DNS 故障", "防火墙策略"], "A"),
    ("运维 · 排障", "定位光纤断点位置使用的仪器是？",
     ["OTDR（光时域反射仪）", "万用表", "测线仪", "频谱仪"], "A"),
    ("运维 · 监控", "采集设备流量做趋势分析，常用的技术是？",
     ["NetFlow / sFlow", "DHCP", "STP", "VRRP"], "A"),
    ("运维 · 监控", "设备主动上报异常事件给管理站，用的是 SNMP 的？",
     ["Trap", "Get", "Set", "Walk"], "A"),
    ("运维 · 监控", "日志服务器收不到设备日志，除 514 端口外还要确认？",
     ["设备到服务器的路由与日志级别", "设备型号", "机柜位置", "显示器"], "A"),
    ("运维 · 监控", "时间不同步会导致日志难以对时，应先检查？",
     ["NTP 服务器可达与时间源配置", "DNS", "ACL", "VLAN"], "A"),
    ("运维 · 变更", "网络变更（割接）前必须完成的第一件事是？",
     ["备份现有配置与拓扑", "重启所有设备", "清空路由表", "更换所有网线"], "A"),
    ("运维 · 变更", "变更失败需要回退，前提是？",
     ["有变更前的配置备份与回退方案", "设备在保修期", "有人在场", "使用新设备"], "A"),
    ("运维 · 无线", "无线用户频繁掉线、速率低，最该先查？",
     ["信道干扰、AP 功率与终端信号强度", "DNS 配置", "ACL", "NAT 表"], "A"),
    ("运维 · 安全运维", "终端报“IP 地址冲突”，最可能是？",
     ["同网段有重复 IP 或 DHCP 地址池重叠", "网关故障", "DNS 错误", "光模块故障"], "A"),
    ("运维 · 安全运维", "内网出现大量异常对外连接，第一步应？",
     ["定位源主机并抓包确认，再隔离该主机", "重启核心交换机", "清空 ARP 表", "关闭防火墙"], "A"),
    ("运维 · 抓包", "Wireshark 抓包文件常用扩展名是？",
     [".pcap / .pcapng", ".txt", ".docx", ".iso"], "A"),
    ("运维 · 抓包", "在交换机上把多个端口的流量复制到同一端口方便抓包，这种镜像叫？",
     ["多对一（本地）镜像", "远程镜像", "链路聚合", "端口隔离"], "A"),
    ("运维 · 抓包", "判断一次 TCP 连接是否被拒绝，应重点看？",
     ["SYN 之后是否收到 RST", "是否有 ARP 请求", "DNS 查询次数", "ICMP 类型"], "A"),
]

for t, q, o, a in I_S:
    s(t, q, o, a)

# ============ 填空 35 条：配置参数 ============
H_F = [
    ("配置 · 视图", "从任意视图直接退回用户视图的命令是（　）。", "return"),
    ("配置 · 视图", "命令前加（　）表示取消或删除该配置。", "undo"),
    ("配置 · VLAN", "创建 VLAN 20 并进入其视图的命令是 vlan（　）。", "20"),
    ("配置 · VLAN", "把端口设为接入方式的命令是 port link-type（　）。", "access"),
    ("配置 · VLAN", "Trunk 口放行全部 VLAN，参数写 port trunk permit vlan（　）。", "all"),
    ("配置 · VLAN", "三层交换机上给 VLAN 配网关地址的接口类型是（　）。", "Vlanif"),
    ("配置 · STP", "把交换机指定为根桥的命令是 stp root（　）。", "primary"),
    ("配置 · STP", "把接终端的端口设为边缘端口：stp（　）-port enable。", "edged"),
    ("配置 · 聚合", "链路聚合逻辑接口的类型是（　）。", "Eth-Trunk"),
    ("配置 · 聚合", "把物理口加入聚合组的命令是（　）1。", "eth-trunk"),
    ("配置 · 端口安全", "端口安全违规后丢弃报文且不告警的动作参数是（　）。", "protect"),
    ("配置 · 隔离", "同一交换机上让端口之间不能互访，开启的命令是 port-isolate（　）。", "enable"),
    ("配置 · 接口地址", "给接口配地址的命令是 ip address 192.168.1.1（　）（掩码长度写法）。", "24"),
    ("配置 · 静态路由", "静态路由命令三要素的顺序是：目的网络、掩码、（　）。", "下一跳"),
    ("配置 · 默认路由", "默认路由的目的网络与掩码写作 0.0.0.0（　）。", "0"),
    ("配置 · RIP", "RIP 版本设为 2 的命令是 version（　）。", "2"),
    ("配置 · OSPF", "OSPF 进程 1 指定 Router ID：ospf 1 router-id（　）（点分十进制）。", "10.1.1.1"),
    ("配置 · OSPF", "把网段宣告进 OSPF 的骨干区域，区域号是（　）。", "0"),
    ("配置 · OSPF", "查看 OSPF 邻居的命令是 display ospf（　）。", "peer"),
    ("配置 · DHCP", "开启 DHCP 服务功能的命令是 dhcp（　）。", "enable"),
    ("配置 · DHCP", "接口使用全局地址池的命令是 dhcp select（　）。", "global"),
    ("配置 · ACL", "基本 ACL 的编号范围是 2000–2999，创建时命令是 acl（　）2000。", "number"),
    ("配置 · ACL", "高级 ACL 的编号从（　）起。", "3000"),
    ("配置 · ACL", "在接口入方向应用 ACL 3000：traffic-filter（　）acl 3000。", "inbound"),
    ("配置 · NAT", "在接口出方向做源 NAT：nat（　）2000。", "outbound"),
    ("配置 · NAT", "一对一静态 NAT 的关键字是 nat（　）。", "static"),
    ("配置 · 隧道", "GRE 隧道要创建的接口类型是（　）。", "Tunnel"),
    ("配置 · 冗余", "VRRP 组号 1、虚拟 IP：vrrp（　）1 virtual-ip x.x.x.x。", "vrid"),
    ("配置 · 保存", "保存配置的命令是（　）。", "save"),
    ("配置 · 名称", "修改设备名：sysname（　）。", "SW1"),
    ("配置 · 认证", "Console 口用密码认证：authentication-mode（　）。", "password"),
    ("配置 · 查询", "查看接口 up/down 一览的命令是 display interface（　）。", "brief"),
    ("配置 · 查询", "查看 MAC 地址表的命令是 display（　）。", "mac-address"),
    ("配置 · 排错", "单臂路由的子接口需要封装（　）（协议名）。", "802.1Q"),
    ("配置 · 单臂", "路由器单臂路由依赖以太网子接口，子接口编号与 VLAN 号通常（　）（一致/无关）。", "一致"),
]

for t, q, a in H_F:
    f(t, q, a)

# ============ 填空 35 条：运维与判读 ============
I_F = [
    ("运维 · 抓包", "Wireshark 只看 HTTP 流量的表达式是（　）。", "http"),
    ("运维 · 抓包", "只看某台主机收发的报文：ip.addr（　）192.168.1.10。", "=="),
    ("运维 · 抓包", "只看 TCP 80 端口：tcp.port（　）80。", "=="),
    ("运维 · 抓包", "只看 SYN 报文：tcp.flags.syn（　）1。", "=="),
    ("运维 · 抓包", "ARP 请求的目的 MAC 是（　）（写成 FF:FF:FF:FF:FF:FF 形式）。", "FF:FF:FF:FF:FF:FF"),
    ("运维 · 抓包", "大量 SYN 没有对应 ACK，通常判为（　）攻击或端口未开。", "SYN Flood"),
    ("运维 · 抓包", "同一 IP 出现不同 MAC 的 ARP 应答，判为（　）欺骗。", "ARP"),
    ("运维 · 抓包", "MAC 地址表抖动 + 广播占比高，通常判为二层（　）。", "环路"),
    ("运维 · 抓包", "只有大包不通，通常判为（　）不匹配。", "MTU"),
    ("运维 · 抓包", "Wireshark 抓包文件常见扩展名是 .（　）。", "pcap"),
    ("运维 · 命令", "查看本机 ARP 缓存：arp（　）。", "-a"),
    ("运维 · 命令", "查看本机监听端口：netstat（　）。", "-an"),
    ("运维 · 命令", "查看完整 IP 配置（含 MAC、DNS、DHCP）：ipconfig（　）。", "/all"),
    ("运维 · 命令", "排查 DNS 解析用（　）命令。", "nslookup"),
    ("运维 · 命令", "测试端口是否开放：telnet 目标IP（　）。", "端口号"),
    ("运维 · 命令", "查看路径逐跳：tracert（　）。", "目标IP"),
    ("运维 · 命令", "ping 显示 Request timed out 表示（　）。", "无应答/超时"),
    ("运维 · 命令", "ping 本机回环地址是 127.0.0.（　）。", "1"),
    ("运维 · 排障", "分层排查顺序：物理层 → 数据链路层 → 网络层 →（　）层。", "应用"),
    ("运维 · 排障", "用正常设备替换可疑设备定位故障，叫（　）法。", "替换"),
    ("运维 · 排障", "在核心交换机上做端口（　），把流量复制给分析主机。", "镜像"),
    ("运维 · 排障", "交换机 CPU 突然飙高，先怀疑广播风暴或（　）攻击。", "ARP"),
    ("运维 · 排障", "端口被置 error-down，多为触发端口安全或（　）保护。", "环路"),
    ("运维 · 排障", "千兆降为百兆，先查网线是否 8 芯全通与（　）压接。", "水晶头"),
    ("运维 · 排障", "定位光纤断点用（　）仪。", "OTDR"),
    ("运维 · 排障", "光口误码高，先查光功率与（　）清洁度。", "尾纤"),
    ("运维 · 监控", "设备主动上报事件用的是 SNMP 的（　）报文。", "Trap"),
    ("运维 · 监控", "日志服务器默认 UDP 端口是（　）。", "514"),
    ("运维 · 监控", "时间同步协议 NTP 使用 UDP 端口（　）。", "123"),
    ("运维 · 监控", "syslog 级别数字越（　），严重程度越高。", "小"),
    ("运维 · 监控", "采集流量做趋势分析常用 NetFlow 或（　）。", "sFlow"),
    ("运维 · 变更", "变更前必须先（　）现有配置与拓扑。", "备份"),
    ("运维 · 变更", "变更失败要有（　）方案，把配置恢复到变更前状态。", "回退"),
    ("运维 · 无线", "无线速率低先查信道（　）与 AP 功率。", "干扰"),
    ("运维 · 安全运维", "终端报 IP 冲突，多为同网段重复 IP 或 DHCP 地址池（　）。", "重叠"),
]

for t, q, a in I_F:
    f(t, q, a)


def main():
    from collections import Counter
    c = Counter(x["t"] for x in Q)
    by_topic = {}
    for x in Q:
        by_topic[x["topic"]] = by_topic.get(x["topic"], 0) + 1
    doc = {
        "meta": {
            "key": "wl3-cmd",
            "name": "三级网络技术 · 配置与排错（H/I 章 · 非真题）",
            "case": "E",
            "source": "按 2025 版大纲「网络构建 · 路由器配置」「上机操作」与「网络管理」条目自编；命令为 H3C / 华为 VRP 通用语法，抓包为 Wireshark 显示过滤",
            "note": "专补另两个来源最薄的两块：路由器与交换机配置、测试与运维（抓包判读）。命令回显以考点考试环境为准；非真题原题。",
        },
        "questions": Q,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)
    print("wl3-cmd：%d 题（%s），覆盖 %d 个知识点小类" %
          (len(Q), " / ".join("%s %d" % (k, v) for k, v in c.items()), len(by_topic)))
    for k in sorted(by_topic, key=lambda x: -by_topic[x]):
        print("  %-18s %d" % (k, by_topic[k]))


if __name__ == "__main__":
    main()
