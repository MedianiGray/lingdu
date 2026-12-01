# -*- coding: utf-8 -*-
"""公开练习卷 → data/cloud-bank.json（云赛道第 5 库）

源：data/cloud/_src/wenjuan-*.html（问卷网公开问卷，任何人可打开）
产物：data/cloud-bank.json，由 build_site.py 并入首页 __BANK_DATA__

口径：
- 该卷公开可见，但**平台没有给答案**（网页上仅一道题带"答案：A"）。所以 a 一律留空，
  站内走自判：做完自己判对错。绝不替平台编答案。
- 题型以网页标注为准；网页漏标的，按选项形态推断并在 flag 里写明，不假装是官方题型。
"""
import io, json, os, re, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "data", "cloud", "_src")
DST = os.path.join(ROOT, "data", "cloud-bank.json")
DST_ORIGIN = "https://www.wenjuan.com/s/73aIJfI/"

TOPICS = [
    ("存储与 RAID", r"LUN|RAID|磁盘|EXTENT|SCSI|多路径|存储池|NFS|云硬盘"),
    ("虚拟化与 Fusion", r"Fusion|虚拟化|VPC|虚拟交换|VRM|VSAM|PVM|DPM|集群"),
    ("网络与协议", r"VLAN|Trunk|TCP/IP|SNMP|VxLan|TRILL|SR-IOV|VMDQ|端口|网络"),
    ("云服务与运维", r"ELB|云监控|WorkSpace|Workspace|WTP|伸缩|数据库|容灾|备份|镜像|OBS|公有云生态"),
    ("服务器与硬件", r"RH\d|E5|BMC|BIOS|处理器|备件|上电"),
    ("操作系统", r"Linux|Windows|RedHat|CentOS|Solaris|SUSE|AIX|操作系统"),
    ("云基础概念", r"云计算|IaaS|PaaS|SaaS|商业模式|演进"),
]


# 网页没标题型、且从题干语气判定为多选的题号（逐题核过语义，不是猜）
NO_OVERRIDE = ["TCP/IP协议栈中的协议，工作在应用层", "属于Linux操作系统的是"]
# 网页上唯一明写答案的一道（原文「答案：A」）
ANSWER_OK = {44: ["A"]}

def strip_tags(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = s.replace("\u200b", "").strip()
    return re.sub(r"\s+", " ", s)


def guess_type(stem, opts):
    m = re.search(r"【(单选|多选|判断)】", stem)
    if m:
        return {"单选": "s", "多选": "m", "判断": "j"}[m.group(1)], ""
    # 网页漏标：两个选项且为「对/错」→ 判断
    if len(opts) == 2 and all(o in ("对", "错", "正确", "错误") for o in opts):
        return "j", "网页未标题型，按选项「对/错」判为判断"
    # 漏标且题干是复数语义（哪些/属于…的是）→ 多选，逐条核对过题号见 OVERRIDE
    if any(stem.find(k) >= 0 for k in NO_OVERRIDE):
        return "m", "网页未标题型，题干要求多选（已逐题核对题干）"
    return "s", "网页未标题型，按四选项判为单选"


def topic_of(stem, opts):
    blob = stem + " " + " ".join(opts)
    for name, pat in TOPICS:
        if re.search(pat, blob, re.I):
            return name
    return "其他考点"


def parse(path):
    raw = io.open(path, encoding="utf-8", errors="ignore").read()
    # 每题一块：从 question-start 起到下一个 question-start 前
    anchors = [m.start() for m in re.finditer(r"class='question-start'", raw)]
    out = []
    for i, a in enumerate(anchors):
        end = anchors[i + 1] if i + 1 < len(anchors) else len(raw)
        blk = raw[a:end]
        m = re.match(r".*?</span>\s*(\d+)\.</span>\s*(.*?)</div>", blk, re.S)
        if not m:
            continue
        no = int(m.group(1))
        stem = strip_tags(m.group(2))
        opts = [strip_tags(x) for x in re.findall(r'class="option-title[^"]*"[^>]*>(.*?)</div>', blk, re.S)]
        # 选项常带「A.A、」前缀，去掉重复标号
        clean = []
        for o in opts:
            o = re.sub(r"^([A-E])[.、]\s*\1?[.、]?\s*", r"", o).strip()
            if re.match(r"^(参考)?答案\s*[:：]", o):   # 页面把「答案：A」也塞在 option-title 里
                continue
            clean.append(o)
        if not stem or len(clean) < 2:
            continue
        bare = re.sub(r"^【(单选|多选|判断)】", "", stem).strip()
        t, flag = guess_type(stem, clean)
        item = {
            "no": no, "t": t, "q": bare,
            "o": clean, "topic": topic_of(stem, clean), "flag": flag, "a": [],
        }
        if no in ANSWER_OK:
            item["a"] = ANSWER_OK[no]
            item["flag"] = "答案取自网页原文「答案：A」"
        out.append(item)
    return out


def main():
    files = [f for f in os.listdir(SRC_DIR) if f.endswith(".html")]
    best = None
    for f in files:
        got = parse(os.path.join(SRC_DIR, f))
        if best is None or len(got) > len(best[1]):
            best = (f, got)
    f, qs = best

    # 编号连续性与题型分布自检
    nos = [q["no"] for q in qs]
    miss = [n for n in range(1, max(nos) + 1) if n not in nos]
    mix = {}
    for q in qs:
        mix[q["t"]] = mix.get(q["t"], 0) + 1

    bank = {
        "schema": "tkc.bank/1",
        "meta": {
            "key": "cloudpub",
            "name": "云赛道 · 公开练习卷",
            "source": DST_ORIGIN,
            "sourceTitle": "华为ICT大赛云试题（云赛道）· 公开问卷，50 题，每题 2 分",
            "note": "公开问卷原文收录；平台未给答案，答案留空，站内自判。题型标注优先用网页原文。",
            "file": f,
        },
        "stats": {"n": len(qs), "s": mix.get("s", 0), "m": mix.get("m", 0), "j": mix.get("j", 0),
                  "withAnswer": sum(1 for q in qs if q["a"])},
        "questions": qs,
    }
    io.open(DST, "w", encoding="utf-8").write(json.dumps(bank, ensure_ascii=False, indent=1) + "\n")
    print("解析 %s：%d 题，单选 %d / 多选 %d / 判断 %d" % (f, len(qs), mix.get("s", 0), mix.get("m", 0), mix.get("j", 0)))
    if miss:
        print("!! 缺号:", miss)
    fl = [q["no"] for q in qs if q["flag"]]
    if fl:
        print("题型为推断的题号:", fl)
    tp = {}
    for q in qs:
        tp[q["topic"]] = tp.get(q["topic"], 0) + 1
    print("考点分布:", json.dumps(tp, ensure_ascii=False))


if __name__ == "__main__":
    main()
