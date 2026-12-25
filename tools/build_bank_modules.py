# -*- coding: utf-8 -*-
"""题库「大分类 → 小模块」独立页（2026-12-26）。

问题：每库一个刷题页，题一多就一条长流水；靠页面里的滚动找不到「VLAN 这块我练过没有」。
做法：给每个库再生成一层——按 topic 切模块，一块一页、一址：

    /b/<库>/              本库刷题页（原有）
    /b/<库>/t/            本库模块目录（每模块一卡：模块名 / 题数 / 题型构成）
    /b/<库>/t/<slug>/     该模块的题面页（题干列表，答案按需展开，可点进单题页）
                          —— 模块超过 80 题时，这一层变成「分段目录」，再往下 /1/ /2/ …

纯静态、无 JS 依赖，标题与路径都稳定，可以直接复制分享。slug 走 ASCII
（「配置 · VLAN」→ config-vlan），认不出的词退回 u+md5 六位，避免中文路径。

跑法：python3 -X utf8 tools/build_bank_modules.py
"""
import hashlib
import html as _html
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
QDIR = os.path.join(DOCS, "data", "q")
BROOT = os.path.join(DOCS, "b")

SKIP_BANKS = {"wl3demo"}
CHUNK = 60          # 超长模块每段题数
SPLIT_OVER = 80     # 模块题数超过这个值，模块页改成分段目录

WORD = {
    "配置": "config", "运维": "ops", "规划": "design", "局域网": "lan", "路由": "route",
    "交换": "switch", "安全": "security", "管理": "manage", "服务": "service",
    "地址": "address", "子网": "subnet", "协议": "proto", "抓包": "capture",
    "排障": "troubleshoot", "监控": "monitor", "命令": "cmd", "变更": "change",
    "无线": "wlan", "终端": "device", "视图": "view", "查询": "query", "聚合": "aggregate",
    "端口": "port", "隔离": "isolate", "接口": "interface", "隧道": "tunnel",
    "冗余": "redundancy", "保存": "save", "名称": "name", "认证": "auth",
    "回退": "rollback", "单臂": "one-arm", "三层": "l3", "接口地址": "if-addr",
    "静态": "static", "默认": "default", "安全运维": "sec-ops", "单臂路由": "one-arm-route",
    "三层交换": "l3-switch", "未分类": "misc", "综合应用": "integrated",
    "基础": "basic", "进阶": "adv", "综合": "mixed", "数通": "dcn",
    # —— 按全站 topic 高频段补（2026-12-26）——
    "其他考点": "other", "其他杂题": "other", "其他": "other", "路由与交换": "route-switch",
    "虚拟化": "virt", "网络安全": "netsec", "公共基础": "common", "基础概念与生态": "concept",
    "AI 与昇腾生态": "ai-ascend", "桌面云": "desktop-cloud", "数据库": "db",
    "计算机系统": "sys", "Agent与智能体": "agent", "数据结构与算法": "ds-algo",
    "Linux": "linux", "子网划分": "subnet", "大模型技术": "llm", "党的基础知识": "party",
    "框架与工具": "framework", "RAG与检索": "rag", "深度学习基础": "dl",
    "文字": "word", "表格": "sheet", "演示": "slide", "智算与算力形态": "compute",
    "软件工程": "se", "云基础与存储": "cloud-base", "系统管理": "sysadmin",
    "芯片与算力": "chip", "云容器": "container", "机器学学基础": "ml", "机器学习基础": "ml",
    "党史与历程": "party-history", "云迁移": "migration", "指导思想与理论": "theory",
    "张量与计算图": "tensor", "Shell 与命令": "shell", "高级": "adv",
    "存储与 RAID": "storage", "云网络": "cloud-net", "虚拟化与 Fusion": "fusion",
    "虚拟化与容器": "virt-container", "党的纪律与作风": "party-discipline",
    "大数据与流计算": "bigdata", "党的组织制度": "party-org", "MQTT 协议": "mqtt",
    "党员与入党程序": "party-join", "语音与文本": "speech", "开发流程与部署": "devops",
    "云服务与运维": "cloud-ops", "模型压缩与优化": "compress", "云基础与计算": "cloud-basic",
    "网络与协议": "net-proto", "数据与处理": "data", "总线": "bus", "Modbus 协议": "modbus",
    "行业场景": "scenario", "华为云与生态": "huawei-cloud", "视觉与图像": "vision",
    "DTU 与联网": "dtu", "综合布线": "cabling", "党的性质与宗旨": "party-nature",
    "服务端口": "svc-port", "命令要素": "cmd-parts", "交换机": "sw", "知识图谱与多模态": "kg",
    "存储与文件系统": "fs", "网络与服务": "net-svc", "内核与启动": "kernel",
    "端口安全": "port-security", "防火墙": "fw", "加密": "crypto", "云安全": "cloud-sec",
    "云灾备": "dr", "Mosquitto 服务": "mosquitto", "交换机与路由配置": "sw-rt-config",
    "ACL 配置": "acl-config", "NAT 配置": "nat-config", "IP 地址": "ip", "编址": "addressing",
    "云运维": "cloud-ops", "云数据库": "cloud-db", "摄像头与视频": "camera",
    "党章党规": "party-rule", "权限": "perm", "安全与认证": "auth", "以太网": "ethernet",
    "评估与指标": "metric", "云基础概念": "cloud-basic", "硬件架构": "hw",
    "Web": "web", "以太网标准": "eth-std", "证书": "cert", "排查": "troubleshoot",
    "封装": "encap", "网络结构": "net-struct", "云计算基础": "cloud-basic",
    "现场作业规范": "field", "服务管理": "svc-mgmt", "分区": "partition", "设备层次": "layer",
    "传输层": "transport", "接入网": "access", "链路聚合": "aggregate", "邮件": "mail",
    "攻击": "attack", "双机": "ha", "子网规划": "subnet-plan", "服务器与硬件": "server",
    "操作系统": "os", "数据库连接": "db-conn", "模式": "schema", "用户与组": "user-group",
    "数据库类型": "db-type", "数据库运算符": "db-op", "数据库函数": "db-func",
    "表设计": "table", "内存管理": "mem", "备份": "backup", "Samba 服务": "samba",
    "进程间通信": "ipc", "数据模型": "model", "账号管理": "account", "部署": "deploy",
    "运维管理": "ops", "表空间": "tablespace", "网络基础": "net-basic", "软件迁移": "migrate",
    "单臂路由": "one-arm-route", "三层交换": "l3-switch", "接口地址": "if-addr",
    "协议性质": "proto-nature", "收敛": "converge", "协议用途": "proto-use", "哈希": "hash",
    "时间": "time", "故障排查": "troubleshoot", "攻击防护": "protect", "光纤": "fiber",
    "路由表": "route-table", "检测": "detect", "扫描": "scan", "管理协议": "mgmt-proto",
    "体系": "system", "协议号": "proto-num", "转发": "forward", "规划设计": "plan",
    "堆叠": "stack", "分类": "classify", "浮动静态": "float-static", "流量": "traffic",
    "性能": "perf", "日志": "log", "割接": "cutover", "转换": "convert",
    "排错": "troubleshoot", "静态路由": "static-route", "默认路由": "default-route",
    "IP 地址与子网划分": "ip-subnet", "交换机与 VLAN": "sw-vlan", "路由配置": "route-config",
}

SAFE = re.compile(r"[a-z0-9\-]+$")

CSS = """
:root{--g:#0E5A46;--bg:#F7F7F4;--line:#E3E3DC;--sub:#6B6B62;--card:#fff}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:#1E1E1A;
 font:15px/1.65 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif}
a{color:inherit;text-decoration:none}
.wrap{max-width:760px;margin:0 auto;padding:0 16px 64px}
header{position:sticky;top:0;z-index:5;background:rgba(247,247,244,.94);
 backdrop-filter:blur(8px);border-bottom:1px solid var(--line)}
.bar{max-width:760px;margin:0 auto;padding:10px 16px;display:flex;align-items:center;gap:10px}
.bar .bk{flex:1;min-width:0;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.bar a{padding:5px 11px;border:1px solid var(--line);border-radius:999px;font-size:13px;background:var(--card);white-space:nowrap}
h1{font-size:20px;margin:18px 0 4px;line-height:1.4}
.crumb{font-size:12.5px;color:var(--sub);padding:12px 0 0}
.crumb a{border-bottom:1px dotted #BBB}
.meta{font-size:13px;color:var(--sub);margin:0 0 14px}
.meta b{color:var(--g)}
ul.mods{list-style:none;margin:8px 0 0;padding:0;display:grid;gap:9px}
.ghead{display:flex;align-items:baseline;gap:8px;margin:18px 0 2px;font-size:14px}
.ghead b{font-weight:700;color:var(--g)}
.ghead span{font-size:12.5px;color:var(--sub)}
ul.mods a{display:flex;align-items:center;gap:10px;background:var(--card);border:1px solid var(--line);
 border-radius:13px;padding:12px 14px}
ul.mods .t{flex:1;min-width:0;font-weight:600}
ul.mods .n{color:var(--sub);font-size:13px;font-variant-numeric:tabular-nums}
ul.mods .go{color:var(--g)}
ol.qs{list-style:none;margin:6px 0 0;padding:0}
ol.qs>li{background:var(--card);border:1px solid var(--line);border-radius:12px;margin:9px 0;overflow:hidden}
details>summary{cursor:pointer;padding:12px 14px;font-size:14.5px;line-height:1.6;list-style:none}
details>summary::-webkit-details-marker{display:none}
details>summary .no{color:var(--sub);font-size:12px;margin-right:6px;font-variant-numeric:tabular-nums}
details[open]>summary{border-bottom:1px solid var(--line)}
.body{padding:10px 14px 14px;font-size:14px;line-height:1.7}
.body ol{margin:6px 0;padding-left:22px}
.body .ans{margin-top:9px;color:var(--g);font-weight:600}
.body .tag{display:inline-block;font-size:12px;color:var(--sub);border:1px solid var(--line);
 border-radius:6px;padding:1px 6px;margin-right:6px}
.pager{display:flex;gap:9px;margin-top:18px}
.pager a{flex:1;text-align:center;padding:11px;border:1px solid var(--line);border-radius:11px;background:var(--card);font-size:14px}
.pager a.off{opacity:.4;pointer-events:none}
footer{margin-top:26px;font-size:12px;color:var(--sub);line-height:1.7}
"""


def esc(s):
    return _html.escape(str(s or ""), quote=True)


def slugify(topic):
    parts = [p.strip() for p in re.split(r"[·/／|｜>›]+", topic) if p.strip()]
    out = []
    for p in parts:
        low = p.lower().replace(" ", "-")
        if SAFE.match(low):
            out.append(low)
            continue
        if p in WORD:
            out.append(WORD[p])
            continue
        # 「FusionCompute 虚拟化」这种中英混写：拆 token 逐个翻
        toks, ok = [], True
        for w in re.split(r"[\s_]+", p):
            if not w:
                continue
            wl = w.lower()
            if SAFE.match(wl):
                toks.append(wl)
            elif w in WORD:
                toks.append(WORD[w])
            else:
                ok = False
                break
        if ok and toks:
            out.append("-".join(toks))
            continue
        # 中文组合词：切成两段各自查词典（静态路由 → static-route）
        got = None
        for i in range(2, len(p) - 1):
            a, b = p[:i], p[i:]
            if a in WORD and b in WORD:
                got = WORD[a] + "-" + WORD[b]
                break
        out.append(got or ("u" + hashlib.md5(p.encode("utf-8")).hexdigest()[:6]))
    s = "-".join([x for x in out if x]) or ("u" + hashlib.md5(topic.encode("utf-8")).hexdigest()[:6])
    return s[:60]


def load_banks():
    banks = {}
    if not os.path.isdir(QDIR):
        return banks
    for f in sorted(os.listdir(QDIR)):
        if not f.endswith(".js"):
            continue
        t = open(os.path.join(QDIR, f), encoding="utf-8").read()
        i = t.index("]=") + 2
        banks[f[:-3]] = json.loads(t[i:].rstrip().rstrip(";"))
    return banks


def type_name(t):
    return {"s": "单选", "m": "多选", "j": "判断", "f": "填空"}.get(t, "其他")


def page(title, icon_rel, body):
    return ("<!doctype html><html lang=\"zh-CN\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<title>%s</title><link rel=\"icon\" href=\"%sicon.svg\">" % (esc(title), icon_rel)
            + "<style>" + CSS + "</style></head><body>" + body + "</body></html>")


def bar(back_href, back_label, title, bank_href):
    return ('<header><div class="bar"><a href="%s">← %s</a><span class="bk">%s</span>'
            '<a href="%s">本库刷题</a></div></header>'
            % (back_href, esc(back_label), esc(title), bank_href))


def crumb(depth, k, name, module=None):
    p = "../" * depth
    s = ('<div class="crumb"><a href="%s">灵度工坊</a> / <a href="%sb/">题库</a> / '
         '<a href="%sb/%s/">%s</a> / <a href="%sb/%s/t/">模块</a>'
         % (p, p, p, k, esc(name), p, k))
    if module:
        s += " / " + esc(module)
    return s + "</div>"


def qlist_html(k, arr, depth=4, pos=None):
    items = []
    for q in arr:
        no = q.get("no")
        bodyq, ans = "", ""
        if q.get("t") in ("s", "m", "j") and q.get("o"):
            opts = "".join("<li>%s．%s</li>" % ("ABCDEFGH"[j] if j < 8 else j + 1, esc(o))
                           for j, o in enumerate(q["o"]))
            bodyq = "<ol>%s</ol>" % opts
            ans = "".join(q.get("a") or [])
        else:
            ans = q.get("af") or ""
        n = (pos or {}).get(q.get("id"))
        qlink = ('<a href="%sq/%s/%s/"><span class="tag">单题一址</span></a>'
                 % ("../" * depth, k, n)) if n else ""
        items.append('<li><details><summary><span class="no">%s</span>%s</summary>'
                     '<div class="body">%s<div class="ans">答案：%s</div>%s</div></details></li>'
                     % (esc(str(no) if no is not None else ""), esc(q.get("q")), bodyq, esc(ans), qlink))
    return '<ol class="qs">' + "".join(items) + "</ol>"


def pager(prev, nxt, up_href):
    def one(href, label, off):
        return '<a class="%s" href="%s">%s</a>' % ("off" if off else "", href, esc(label))
    return ('<div class="pager">%s%s</div>'
            % (one(prev[0] if prev else up_href, ("← " + prev[1]) if prev else "回上层", not prev),
               one(nxt[0] if nxt else up_href, (nxt[1] + " →") if nxt else "回上层", not nxt)))


def write(path, title, icon_rel, body):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8", newline="\n").write(page(title, icon_rel, body))


def build_bank(k, arr):
    if k in SKIP_BANKS or len(arr) < 12:
        return 0
    name = arr[0].get("bn") or k
    groups, order = {}, []
    for q in arr:
        tp = (q.get("topic") or "").strip() or "未分类"
        if tp not in groups:
            groups[tp] = []
            order.append(tp)
        groups[tp].append(q)
    if len(order) < 2:
        return 0

    pos = {q.get("id"): i + 1 for i, q in enumerate(arr)}   # 与 docs/q/<库>/<序号>/ 对齐
    out = os.path.join(BROOT, k, "t")
    if os.path.isdir(out):
        shutil.rmtree(out)
    os.makedirs(out)

    used, plan = {}, []
    for tp in order:
        s = slugify(tp)
        if s in used:
            used[s] += 1
            s = "%s-%d" % (s, used[s])
        else:
            used[s] = 0 if False else 1
        plan.append((tp, s, groups[tp]))

    # ---- 模块目录：按 topic 前缀再分一层（配置 / 运维 / …）----
    def _item(tp, s, arr2):
        cnt = {}
        for q in arr2:
            cnt[q.get("t")] = cnt.get(q.get("t"), 0) + 1
        mix = " · ".join("%s %d" % (type_name(t), n)
                         for t, n in sorted(cnt.items(),
                                            key=lambda x: "smjf".find(x[0]) if x[0] in "smjf" else 9))
        return ('<li><a href="./%s/"><span class="t">%s</span>'
                '<span class="n">%d 题 · %s</span><span class="go">→</span></a></li>'
                % (s, esc(tp), len(arr2), esc(mix)))

    groups, gorder = {}, []
    for tp, s, arr2 in plan:
        pre = tp.split(" · ")[0] if " · " in tp else ""
        if pre not in groups:
            groups[pre] = []
            gorder.append(pre)
        groups[pre].append((tp, s, arr2))
    lis = []
    for pre in gorder:
        rows = groups[pre]
        if pre and len(gorder) > 1:
            gn = sum(len(r[2]) for r in rows)
            lis.append('</ul><div class="ghead"><b>%s</b><span>%d 块 · %d 题</span></div><ul class="mods">'
                       % (esc(pre), len(rows), gn))
        lis.extend(_item(*r) for r in rows)
    lis_html = "".join(lis)
    if lis_html.startswith("</ul>"):
        lis_html = lis_html[5:]
    body = (bar("../../", "题库", name, "../")
            + '<div class="wrap">' + crumb(3, k, name)
            + "<h1>%s · 模块目录</h1>" % esc(name)
            + '<p class="meta">按知识点切成 <b>%d</b> 块，共 <b>%d</b> 题；一块一页，'
              '哪块练过、哪块还空着，看一眼就知道。</p>' % (len(plan), len(arr))
            + '<ul class="mods">' + lis_html + "</ul>"
            + '<footer>题目来自本库的 topic 字段；要按题型刷、要计时、要听题，'
              '回 <a href="../"><u>本库刷题页</u></a>。答案默认收起，先自己想再看。</footer></div>')
    write(os.path.join(out, "index.html"), "%s · 模块目录 · 灵度工坊" % name, "../../../", body)

    # ---- 一模块一址 ----
    pages = 0
    for i, (tp, s, arr2) in enumerate(plan):
        prev = ("../%s/" % plan[i - 1][1], plan[i - 1][0]) if i > 0 else None
        nxt = ("../%s/" % plan[i + 1][1], plan[i + 1][0]) if i + 1 < len(plan) else None
        d = os.path.join(out, s)
        if len(arr2) <= SPLIT_OVER:
            body = (bar("../", "模块目录", name, "../../")
                    + '<div class="wrap">' + crumb(4, k, name, tp)
                    + "<h1>%s</h1>" % esc(tp)
                    + '<p class="meta">%s · 共 <b>%d</b> 题（点题干展开答案）</p>'
                      % (esc(name), len(arr2))
                    + qlist_html(k, arr2, 4, pos) + pager(prev, nxt, "../")
                    + '<footer>题号与本库刷题页一致；要计时整卷，去 '
                      '<a href="../../../../exam/"><u>整卷模拟考</u></a>。</footer></div>')
            write(os.path.join(d, "index.html"),
                  "%s · %s · 灵度工坊题库" % (tp, name), "../../../../", body)
            pages += 1
            continue
        # 超长模块：本层做分段目录
        parts = [arr2[j:j + CHUNK] for j in range(0, len(arr2), CHUNK)]
        os.makedirs(d, exist_ok=True)
        plis = []
        for pi, part in enumerate(parts):
            plis.append('<li><a href="./%d/"><span class="t">第 %d 段</span>'
                        '<span class="n">题 %s–%s · %d 题</span><span class="go">→</span></a></li>'
                        % (pi + 1, pi + 1, esc(str(part[0].get("no"))), esc(str(part[-1].get("no"))),
                           len(part)))
        body = (bar("../", "模块目录", name, "../../")
                + '<div class="wrap">' + crumb(4, k, name, tp)
                + "<h1>%s</h1>" % esc(tp)
                + '<p class="meta">%s · 共 <b>%d</b> 题，太长所以分段：每段 %d 题。</p>'
                  % (esc(name), len(arr2), CHUNK)
                + '<ul class="mods">' + "".join(plis)
                + "</ul>" + pager(prev, nxt, "../") + "</div>")
        write(os.path.join(d, "index.html"),
              "%s · %s（分段） · 灵度工坊题库" % (tp, name), "../../../../", body)
        pages += 1
        for pi, part in enumerate(parts):
            pv = ("../%d/" % pi, "第 %d 段" % pi) if pi > 0 else None
            nx = ("../%d/" % (pi + 2), "第 %d 段" % (pi + 2)) if pi + 2 <= len(parts) else None
            body = (bar("../../", "分段目录", name, "../../../")
                    + '<div class="wrap">' + crumb(5, k, name, tp)
                    + "<h1>%s · 第 %d 段</h1>" % (esc(tp), pi + 1)
                    + '<p class="meta">%s · 本段 <b>%d</b> 题（点题干展开答案）</p>'
                      % (esc(name), len(part))
                    + qlist_html(k, part, 5, pos) + pager(pv, nx, "../") + "</div>")
            write(os.path.join(d, str(pi + 1), "index.html"),
                  "%s · 第 %d 段 · 灵度工坊题库" % (tp, pi + 1), "../../../../../", body)
            pages += 1
    return pages


def main():
    banks = load_banks()
    if not banks:
        print("没有 docs/data/q/*.js，先跑 build_site.py")
        return
    total, done = 0, []
    for k, arr in banks.items():
        n = build_bank(k, arr)
        if n:
            done.append((k, len(arr), n))
            total += n
    print("模块页：%d 个库 · %d 个页面（模块目录 + 模块页/分段页）" % (len(done), total))
    for k, qn, n in sorted(done, key=lambda r: -r[1])[:10]:
        print("  %-14s %4d 题 → %3d 页" % (k, qn, n))


if __name__ == "__main__":
    main()
