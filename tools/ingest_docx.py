# -*- coding: utf-8 -*-
"""docx 习题集 → 套（set）题库

用法：python tools/ingest_docx.py "路径.docx" <setkey> "<套名>"
输出：data/sets/<setkey>.json + 更新 data/sets/index.json

支持的版面（本套 docx 的实际形态）：
  一、单选题 / 二、多选题 / 三、判断题
  1、题干（可多段，可含代码）
  A. 选项（可多段续写）
  答案：A  /  答案：ABCD  /  答案：正确
"""
import json, os, re, sys, datetime, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "data", "sets")

SEC = re.compile(r'^[一二三四五六七八九十]、\s*(.+)$')
QNO = re.compile(r'^\s*(\d+)\s*[、.．]\s*(.*)$')
OPT = re.compile(r'^\s*([A-D])\s*[.、．]\s*(.*)$')
ANS = re.compile(r'^\s*答\s*案\s*[：:]\s*(.+)$')


def read_paragraphs(path):
    import docx
    doc = docx.Document(path)
    out = []
    for p in doc.paragraphs:
        t = p.text.replace("\u00a0", " ").strip()
        if t:
            out.append(t)
    # 表格里的内容也收（有些卷子把选项放表里）
    for tb in doc.tables:
        for row in tb.rows:
            for cell in row.cells:
                t = cell.text.replace("\u00a0", " ").strip()
                if t:
                    out.append(t)
    return out


def type_of(section):
    s = section.replace(" ", "")
    if "多选" in s or "多项" in s:
        return "m"
    if "判断" in s:
        return "j"
    if "填空" in s:
        return "f"
    return "s"


def parse(path):
    lines = read_paragraphs(path)
    blocks, section = [], None
    for ln in lines:
        m = SEC.match(ln)
        if m and ("题" in m.group(1)):
            section = m.group(1)
            continue
        blocks.append((section, ln))

    items, cur = [], None
    for section, ln in blocks:
        m = QNO.match(ln)
        if m and section:
            if cur:
                items.append(cur)
            cur = {"t": type_of(section), "sec": section, "no": int(m.group(1)),
                   "stem": [m.group(2)], "opts": [], "ans": ""}
            continue
        if cur is None:
            continue
        a = ANS.match(ln)
        if a:
            cur["ans"] = a.group(1).strip()
            continue
        o = OPT.match(ln)
        if o:
            cur["opts"].append([o.group(1), o.group(2).strip()])
            continue
        # 判断题：正确 / 错误 两行
        if cur["t"] == "j" and ln in ("正确", "错误") and len(cur["opts"]) < 2:
            cur["opts"].append([chr(ord("A") + len(cur["opts"])), ln])
            continue
        # 其余：接在最后一段选项/题干后面
        if cur["opts"]:
            cur["opts"][-1][1] = (cur["opts"][-1][1] + " " + ln).strip()
        else:
            cur["stem"].append(ln)
    if cur:
        items.append(cur)

    qs, dropped = [], []
    for it in items:
        stem = " ".join(x for x in it["stem"] if x).strip()
        stem = re.sub(r'\s+', ' ', stem)
        opts = [o[1] for o in it["opts"]]
        ansraw = it["ans"].upper().replace(" ", "").replace(",", "").replace("，", "")
        if it["t"] == "j":
            if it["ans"].startswith("正确") or ansraw in ("A", "对", "√"):
                a = ["A"]
            elif it["ans"].startswith("错误") or ansraw in ("B", "错", "×"):
                a = ["B"]
            else:
                a = []
            if not opts:
                opts = ["正确", "错误"]
        else:
            a = [c for c in ansraw if c in "ABCD"]
            a = sorted(set(a))
        if not stem or len(opts) < 2:
            dropped.append({"no": it["no"], "sec": it["sec"], "why": "题干或选项不足",
                            "stem": stem[:60], "nopts": len(opts)})
            continue
        # 判断题只保留两个选项
        if it["t"] == "j":
            opts = ["正确", "错误"]
        qs.append({"no": it["no"], "t": it["t"], "q": stem, "o": opts,
                   "a": a, "ansRaw": it["ans"]})
    return qs, dropped


def topic_of(text):
    t = text.lower()
    table = [
        ("PostgreSQL", ["postgres", "数据库", "sql", "分区表", "模式", "角色", "pg_", "tpcds", "vacuum", "索引"]),
        ("虚拟化与容器", ["stratovirt", "virt", "虚拟化", "虚拟机", "isula", "docker", "容器",
                          "镜像", "kubernetes", "k8s", "cgroup", "namespace"]),
        ("Shell 与命令", ["shell", "bash", "命令", "脚本", "变量", "循环"]),
        ("存储与文件系统", ["文件系统", "lvm", "lv", "分区", "挂载", "raid", "xfs", "ext4", "磁盘"]),
        ("网络与服务", ["ssh", "网络", "端口", "dns", "http", "nginx", "防火墙", "ip "]),
        ("内核与启动", ["内核", "kernel", "grub", "启动", "systemd", "引导"]),
        ("系统管理", ["用户", "权限", "进程", "内存", "cpu", "日志", "服务", "systemctl"]),
        ("安全与认证", ["iptables", "防火墙", "selinux", "认证", "加密", "证书", "ssh 密钥", "口令"]),
    ]
    for name, kws in table:
        for k in kws:
            if k in t:
                return name
    return "其他"


def main():
    path, key, name = sys.argv[1], sys.argv[2], sys.argv[3]
    qs, dropped = parse(path)
    # 段内题号会重号（单选/多选/判断各自从 1 起），改成全套唯一序号，原号留 sn
    for i, q in enumerate(qs):
        q["sn"] = q["no"]
        q["no"] = i + 1
    os.makedirs(OUT_DIR, exist_ok=True)
    for q in qs:
        q["topic"] = topic_of(q["q"] + " " + " ".join(q["o"]))
    stat = {"n": len(qs),
            "s": sum(1 for q in qs if q["t"] == "s"),
            "m": sum(1 for q in qs if q["t"] == "m"),
            "j": sum(1 for q in qs if q["t"] == "j"),
            "f": sum(1 for q in qs if q["t"] == "f"),
            "withAnswer": sum(1 for q in qs if q["a"]),
            "dropped": len(dropped)}
    payload = {
        "schema": "tkc.set/1",
        "meta": {
            "key": key,
            "name": name,
            "source": os.path.basename(path),
            "uploaded": datetime.date.today().isoformat(),
            "sha1": hashlib.sha1(open(path, "rb").read()).hexdigest()[:12],
            "note": "用户上传的习题集，按套独立存放，不与其他套混库。"
        },
        "stats": stat,
        "questions": qs,
        "dropped": dropped,
    }
    outp = os.path.join(OUT_DIR, key + ".json")
    json.dump(payload, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("写出", outp, "| 题数", stat["n"], "单选", stat["s"], "多选", stat["m"],
          "判断", stat["j"], "| 有答案", stat["withAnswer"], "| 丢弃", len(dropped))

    idxp = os.path.join(OUT_DIR, "index.json")
    idx = json.load(open(idxp, encoding="utf-8")) if os.path.exists(idxp) else {"schema": "tkc.sets/1", "sets": []}
    idx["sets"] = [s for s in idx["sets"] if s.get("key") != key]
    idx["sets"].append({"key": key, "name": name, "source": payload["meta"]["source"],
                        "uploaded": payload["meta"]["uploaded"], "stats": stat})
    idx["sets"].sort(key=lambda s: s["uploaded"])
    json.dump(idx, open(idxp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("索引套数", len(idx["sets"]))


if __name__ == "__main__":
    main()