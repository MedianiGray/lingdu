# -*- coding: utf-8 -*-
"""带答案 docx 题库 → tkc.bank/1 JSON（第 6/7 库）

源：第三方整理的 ICT 大赛备赛 docx（用户上传，非官方发布）
产物：
  data/cloud-prov.json   云赛道省赛题库（含答案）
  data/base-sw.json      基础软件赛道省赛题库

口径：
- 答案只照抄原卷写出的那一个；原卷没写答案的题 a/af 留空，stats.blank 计数并在 note 写明，不替它编答案。
- 题型按选项形态判：正确/错误、TRUE/FALSE → j；答案字母 ≥2 → m；单字母 → s；无选项 → f（填空）。
- 原卷里无法用选项制呈现的题（拖拽排序题）不入库，stats.dropped 计数，note 写明。
- 题干里的 "(填空题)" 等标记移入 tip，题面文字不动。
"""
import json, os, re
import docx

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

QNO = re.compile(r"^(\d{1,4})\s*[\.、．]\s*(.+)$")
SEC = re.compile(r"^[一二三四五六七八九十]+[、．\.]\s*([^0-9]{1,10})$")
OPT = re.compile(r"^([A-H])\s*[\.、．:：]\s*(.*)$")
ANS = re.compile(r"^答案\s*[:：]\s*(.*)$")
JUDGE_WORDS = ("正确", "错误", "对", "错", "TRUE", "FALSE")
SQLISH = re.compile(r"[();]|^[a-z_]+\(|\bselect\b|\binsert\b|\bcreate\b|\balter\b|\bdrop\b|\bdelete\b|\bupdate\b", re.I)
DROP_HEAD = ("解析：", "解析:", "分析：", "分析:")

TOPICS_CLOUD = [
    ("FusionCompute 虚拟化", r"FusionCompute|Fusionpute|CNA|VRM|DVS|虚拟机|集群|HA|IMC|快照|迁移|内存|CPU|主机"),
    ("FusionAccess 桌面云", r"FusionAccess|FusionAcess|FusionAcces|FusionAceess|HDA|HDC|ITA|WI|vAG|vLB|桌面|链接克隆|完整复制|虚拟机组"),
    ("FusionInsight 大数据", r"FusionInsight|Hadoop|HDFS|Hive|HBase|Spark|Streaming|Oozie|ZooKeeper|Kafka|Loader|ElasticSearch|Flume"),
    ("存储与 RAID", r"RAID|LUN|磁盘|SAN|NAS|iSCSI|存储池|精简|厚置备|多路径|数据存储"),
    ("网络与协议", r"VLAN|TCP|DNS|DHCP|NTP|FTP|HTTPS|HTTP|路由|交换|端口|网关|网卡"),
    ("云服务与运维", r"License|许可证|备份|容灾|监控|告警|日志|升级|补丁|运维|FusionSphere|公有云|私有云|FusionStorage"),
    ("Linux 与操作系统", r"Linux|Windows|RedHat|CentOS|SUSE|openEuler|内核|文件系统|权限"),
]
TOPICS_SW = [
    ("数据库 PostgreSQL", r"PostgreSQL|PG|数据库|分区|索引|角色|表|SQL|tpcds|customer|openGauss|Data Source|schema|视图"),
    ("openEuler 与 Linux", r"openEuler|Linux|shell|内核|文件系统|权限|A-Tune|iSula|StratoVirt|Devkit|用户|目录|命令|进程"),
    ("虚拟化与容器", r"虚拟化|容器|Docker|iSula|StratoVirt|QEMU|镜像|热升级"),
    ("大数据与存储", r"Hadoop|HDFS|Hive|Spark|Kafka|对象存储|存储引擎"),
]


def clean(s):
    s = s.replace("\u200b", "").replace("\xa0", " ").replace("\u3000", " ").strip()
    return re.sub(r"\s+", " ", s)


def lines_of(path):
    d = docx.Document(path)
    return [p.text.strip() for p in d.paragraphs if p.text.strip()]


def cut_blocks(lines):
    """题号切块；无题号但块已收尾时补块。"""
    blocks, cur, sec = [], None, ""
    for ln in lines:
        if SEC.match(ln) and len(ln) <= 18:
            sec = ln
            continue
        mq = QNO.match(ln)
        if mq:
            if cur:
                blocks.append(cur)
            cur = {"no": int(mq.group(1)), "lines": [mq.group(2)], "ans": None, "sec": sec}
            continue
        if cur is None:
            continue
        ma = ANS.match(ln)
        if ma and cur["ans"] is None:
            cur["ans"] = ma.group(1).strip()
            continue
        if ln.startswith(DROP_HEAD):
            continue
        # 上一块已拿到答案、本行不是选项 → 视为无编号的新题
        if cur["ans"] is not None and len(ln) > 12 and not OPT.match(ln):
            blocks.append(cur)
            cur = {"no": cur["no"] + 1, "lines": [ln], "ans": None, "sec": sec}
            continue
        cur["lines"].append(ln)
    if cur:
        blocks.append(cur)
    return blocks


LETTER_HEAD = re.compile(r"^([A-H])\s*[\.．、:：]\s*\S|^([A-H])(?=[\u4e00-\u9fff])")


def _ltr(x):
    m = LETTER_HEAD.match(x)
    if not m:
        return ""
    return m.group(1) or m.group(2)


def _strip_ltr(x):
    return re.sub(r"^[A-H]\s*[\.．、:：]?\s*", "", x).strip() if _ltr(x) else x


def split_options(lines):
    """块内行 → (题干行, 选项文本列表, 说明)。选项按出现顺序归位，不依赖原卷字母。"""
    lines = [clean(x) for x in lines]
    # 判断题：块末两行就是「正确 / 错误」
    if len(lines) >= 3 and all(x in JUDGE_WORDS for x in lines[-2:]) and len(lines[-3]) >= 6:
        return lines[:-2], lines[-2:], "judge"

    split = None
    for idx in range(1, len(lines)):
        cand = lines[idx]
        if not cand:
            continue
        prev = lines[idx - 1]
        if _ltr(cand) and len(cand) > 3:
            split = idx
            break
        if prev.endswith(("？", "?")) and len(cand) <= 140 and not cand.endswith(("？", "?")):
            split = idx
            break
        # 剩余行全是极短词（命令、参数、选项词）→ 选项区
        if len(cand) <= 22 and (len(lines) - idx) >= 3 \
                and all(len(x) <= 22 and not SQLISH.search(x) for x in lines[idx:]) \
                and not any(x.endswith(("？", "?")) for x in lines[idx:]):
            split = idx
            break
        if prev.endswith(("：", ":")) and len(cand) <= 46 and not SQLISH.search(cand) \
                and not cand.endswith(("？", "?")):
            split = idx
            break
    if split is None:
        return lines, [], "none"

    head, tail = lines[:split], lines[split:]
    letters = [_ltr(x) for x in tail]
    body = [_strip_ltr(x) for x in tail]
    if not all(body):
        return lines, [], "none"
    if all(letters) and letters == sorted(letters) and len(set(letters)) == len(letters):
        note = "lettered" if len(letters) == len(body) else "mixed"
    else:
        note = "reorder"
    return head, body, note


def judge_true(first):
    return first.strip().upper() in ("TRUE", "T") or first.strip() in ("正确", "对")


def normalize(block, topics):
    raw = [clean(x) for x in block["lines"]]
    # 原卷自带的"解析：…"行不入题干
    parsed = [x for x in raw if not x.startswith(DROP_HEAD)]
    stem_lines, opts, onote = split_options(parsed)
    stem = " ".join([clean(x) for x in stem_lines if clean(x)])
    tip = []

    if re.search(r"[（(]拖拽题[）)]", stem):
        return None  # 拖拽排序题：无选项制可承载，drop

    m = re.search(r"[（(](填空题?|单选题?|多选题?|判断题?|多选|单选)[）)]", stem)
    if m:
        tip.append("原卷标注：" + m.group(1))
        stem = re.sub(r"[（(](填空题?|单选题?|多选题?|判断题?|多选|单选)[）)]", "", stem).strip()
        stem = re.sub(r"^[，,、\s]+", "", stem)

    ansraw = block["ans"] or ""
    ansnorm = re.sub(r"[;；,，、\s]", "", ansraw)

    if onote == "reorder":
        tip.append("原卷选项字母不规范，已按出现顺序重排为 A/B/C/D")
    judge_opt = onote == "judge" or (len(opts) == 2 and all(o.strip().upper() in ("TRUE", "FALSE", "T", "F") or o.strip() in JUDGE_WORDS for o in opts))
    if judge_opt:
        correct = judge_true(opts[0])
        t, a = "j", ["A"] if correct else ["B"]
        opts = ["正确", "错误"]
        if ansnorm in ("B", "错", "错误", "FALSE", "F") and correct:
            a = ["B"]
        if ansnorm in ("A", "对", "正确", "TRUE", "T") and not correct:
            a = ["A"]
    elif not opts:
        if re.fullmatch(r"[A-H]{1,4}", ansnorm or ""):
            return None  # 题面缺选项、答案却是选项字母：无法呈现，剔除
        t, a = "f", []
        af = re.sub(r"^[答案是：:\s]+", "", ansraw).strip()
        af = re.sub(r"[;；]+$", "", af).strip()
        return {"no": block["no"], "t": t, "q": stem, "o": [], "a": a, "af": af,
                "topic": topic_of(stem, topics), "tip": "；".join(tip + (["原卷未给答案"] if not af else []))}
    else:
        letters = re.findall(r"[A-H]", ansnorm) if re.fullmatch(r"[A-H]+", ansnorm) else []
        a = sorted(set(letters))
        t = "m" if len(a) >= 2 else "s"
        if not a and ansnorm:
            tip.append("原卷答案非选项字母：" + ansraw)
    secname = block.get("sec") or ""
    if "单选" in secname and t == "j":
        tip.append("原卷标题为单选，按形态判为判断")
    if "单选" in secname and t == "m":
        tip.append("原卷标题为单选，答案多项，按多选处理")
    if "多选" in secname and t == "s":
        tip.append("原卷标为多选，答案单项，按单选处理")
    if "判断" in secname and t in ("s", "m"):
        tip.append("原卷标为判断，给的是选项字母，按选择题处理")

    af = ""
    stem = re.sub(r"^\d{1,4}\s*[\.、．]\s*", "", stem).strip()
    qtxt = stem
    return {"no": block["no"], "t": t, "q": qtxt, "o": opts, "a": a, "af": af,
            "topic": topic_of(stem + " " + " ".join(opts), topics), "tip": "；".join(tip)}


def topic_of(blob, topics):
    for name, pat in topics:
        if re.search(pat, blob, re.I):
            return name
    return "其他考点"


def build(src, key, name, topics, note):
    blocks = cut_blocks(lines_of(src))
    qs, dropped = [], 0
    for b in blocks:
        n = normalize(b, topics)
        if n is None:
            dropped += 1
            continue
        if len(n["q"]) < 5:
            dropped += 1
            continue
        qs.append(n)
    for i, q in enumerate(qs, 1):
        q["seq"] = i
    stats = {
        "n": len(qs),
        "s": sum(1 for q in qs if q["t"] == "s"),
        "m": sum(1 for q in qs if q["t"] == "m"),
        "j": sum(1 for q in qs if q["t"] == "j"),
        "f": sum(1 for q in qs if q["t"] == "f"),
        "withAnswer": sum(1 for q in qs if q["a"] or q["af"]),
        "blank": sum(1 for q in qs if not q["a"] and not q["af"]),
        "dropped": dropped,
    }
    return {"schema": "tkc.bank/1",
            "meta": {"key": key, "name": name, "source": os.path.basename(src), "note": note},
            "stats": stats, "questions": qs}


JOBS = [
    ("华为ICT大赛云赛道认证考试复习题库（含答案）.docx", "cloud-prov.json", "cloudprov",
     "云赛道 · 省赛题库（含答案）", TOPICS_CLOUD,
     "第三方整理的备赛 docx，非官方发布；答案照原卷抄录，原卷没写的留空走自判；"
     "原卷里的拖拽排序题不进选项制题库。"),
    ("ICT大赛-计算赛道（最新省赛题库）.docx", "base-sw.json", "basesw",
     "基础软件赛道 · 省赛题库", TOPICS_SW,
     "第三方整理的备赛 docx，非官方发布；属基础软件赛道（openEuler / PostgreSQL 方向），与云赛道分列。"),
]

if __name__ == "__main__":
    ATT = "/home/user/.doubao/agent_mode/workspace/.sessions/38456844212481282/attachments"
    for fn, out, key, name, topics, note in JOBS:
        data = build(os.path.join(ATT, fn), key, name, topics, note)
        dst = os.path.join(ROOT, "data", out)
        json.dump(data, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(out, "→", data["stats"])
