#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把上传的 docx 材料收成"知识卷" JSON。

设计原则：
- 先原样收集，再按结构编录。原文（docx）另存 _src/ 以便回溯与重跑。
- 不强求一套模式通吃：每卷声明自己的 kind（points 条目型 / corpus 长文型），
  前端按 kind 选渲染与记忆策略；后续新结构只需新增 kind，不动已有卷。

用法：python3 tools/ingest_knowledge.py --docx <知识点.docx> --zip <文章.zip>
"""
import argparse, hashlib, json, os, re, shutil, sys, zipfile
import datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "knowledge")
SRC = os.path.join(OUT, "_src")

ITEM_RE = re.compile(r"^\s*(\d{1,3})\s*[.．、]\s*(.+)$")
CHAPTER_HINT_RE = re.compile(r"^\s*(第[一二三四五六七八九十]+[章节]|导\s*言|结\s*语|结束语|后\s*记)")
DATE_RE = re.compile(r"^[（(]\s*[一〇二三四五六七八九零]{2,}|^[（(]\s*\d{4}")


def read_docx(path):
    import docx
    d = docx.Document(path)
    lines = []
    for p in d.paragraphs:
        t = (p.text or "").strip()
        t = t.replace("\u3000", " ").strip()
        if t:
            lines.append(t)
    return lines


def sha256(path, n=10):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()[:n]


def is_item(line):
    return bool(ITEM_RE.match(line))


def is_subpoint(line):
    """（1）（2）这类子项，或短句补充。"""
    return bool(re.match(r"^\s*[（(]\s*\d{1,2}\s*[)）]", line))


def looks_like_title(line):
    """短行、无收尾标点、不是（1）子项——可能是章标题，也可能是条目内的小标题。"""
    return (
        len(line) <= 34
        and not line.endswith(("。", "；", "：", "）", ")", "”", "?", ";", "?"))
        and not is_subpoint(line)
    )


def build_points(lines, meta):
    """编号条目型：章节 -> 条目（可含小标题分组）-> 展开段。

    判据：标题行后面第一条编号若为 1，是章标题（编号重新起算）；否则是条目内的
    小标题（编号接续），只作分组显示，不切章。小标题连续出现时逐个暂存，不互相覆盖。
    """
    sections = []
    cur_sec = None
    cur_item = None
    cur_sub = None
    pending_title = None
    preface = []

    def open_section(title):
        sec = {"id": "s%d" % (len(sections) + 1), "title": title, "items": []}
        sections.append(sec)
        return sec

    def flush_title(kind):
        """把暂存标题落位：kind=section 开新章，kind=sub 存为分组标题。"""
        nonlocal cur_sec, cur_sub, pending_title
        if not pending_title:
            return
        if kind == "section":
            cur_sec = open_section(pending_title)
            cur_sub = None
        else:
            if cur_sec is None:
                cur_sec = open_section("正文")
            cur_sub = {"sub": pending_title, "paras": []}
            cur_sec["items"].append(cur_sub)
        pending_title = None

    for raw in lines:
        line = raw.strip()
        if not line:
            continue

        m = ITEM_RE.match(line)
        if m:
            n = int(m.group(1))
            if pending_title:
                flush_title("section" if n == 1 else "sub")
            if cur_sec is None:
                cur_sec = open_section("正文")
            cur_item = {"id": "%s-%s" % (cur_sec["id"], m.group(1)), "n": m.group(1),
                        "text": m.group(2).strip()}
            cur_sec["items"].append(cur_item)
            continue

        if CHAPTER_HINT_RE.match(line) or looks_like_title(line):
            # 上一条暂存标题还没有归属，先落位
            if pending_title:
                flush_title("sub")
            pending_title = line
            cur_item = None
            cur_sub = None
            continue

        # 普通段落：一律归到最近的锚点（上一条目 or 上一个小标题），保证正文不丢
        anchor = cur_item if cur_item is not None else cur_sub
        if anchor is not None:
            key = "detail" if "n" in anchor else "paras"
            anchor.setdefault(key, []).append(line)
        elif cur_sec is not None and cur_sec["items"]:
            last = cur_sec["items"][-1]
            last.setdefault("detail" if "n" in last else "paras", []).append(line)
        elif cur_sec is not None:
            cur_sec.setdefault("notes", []).append(line)
        else:
            preface.append(line)

    if pending_title:
        flush_title("sub")

    if preface:
        sections.insert(0, {"id": "s0", "title": "卷首", "preface": preface, "items": []})
        for i, s in enumerate(sections):
            s["id"] = "s%d" % i

    items = sum(1 for s in sections for i in s["items"] if "n" in i)
    return {
        "schema": "tkh.volume/1",
        "kind": "points",
        "kindLabel": "条目型 · 逐条记忆",
        "title": meta["title"],
        "sections": sections,
        "stats": {
            "sections": len([s for s in sections if s["items"] or s.get("preface") or s.get("notes")]),
            "items": items,
            "recall": items,
            "subs": sum(1 for s in sections for i in s["items"] if "sub" in i),
            "chars": sum(len(i.get("text", "")) + sum(len(x) for x in i.get("detail", []))
                         + sum(len(x) for x in i.get("paras", []))
                         for s in sections for i in s["items"]),
        },
    }


def build_corpus(articles, meta):
    """长文型：篇 -> 段。"""
    arts = []
    for idx, (name, lines) in enumerate(articles, 1):
        title = lines[0] if lines else os.path.splitext(name)[0]
        when = ""
        body_start = 1
        if len(lines) > 1 and DATE_RE.match(lines[1]):
            when = lines[1].strip("（）() ")
            body_start = 2
        paras = [x for x in lines[body_start:] if len(x) > 0]
        arts.append({
            "id": "a%d" % idx,
            "title": re.sub(r"\s+", "", title),
            "when": when,
            "paras": paras,
            "chars": sum(len(p) for p in paras),
            "src": name,
        })
    return {
        "schema": "tkh.volume/1",
        "kind": "corpus",
        "kindLabel": "长文型 · 分段诵读",
        "title": meta["title"],
        "articles": arts,
        "stats": {
            "articles": len(arts),
            "paras": sum(len(a["paras"]) for a in arts),
            "recall": sum(1 for a in arts for p in a["paras"] if len(p) >= 18),
            "chars": sum(a["chars"] for a in arts),
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--docx", help="应知应会知识点 docx")
    ap.add_argument("--zip", help="文章合集 zip")
    ap.add_argument("--docx-id", default="hist-gangyao")
    ap.add_argument("--docx-title", default="《中国近现代史纲要》应知应会知识点（2026 版）")
    ap.add_argument("--zip-id", default="mao-articles")
    ap.add_argument("--zip-title", default="毛泽东著作选读（六篇）")
    args = ap.parse_args()

    os.makedirs(SRC, exist_ok=True)
    index_path = os.path.join(OUT, "index.json")
    index = {"schema": "tkh.index/1", "volumes": []}
    if os.path.exists(index_path):
        index = json.load(open(index_path, encoding="utf-8"))

    today = datetime.date.today().isoformat()

    if args.docx:
        src = os.path.join(SRC, os.path.basename(args.docx))
        shutil.copyfile(args.docx, src)
        lines = read_docx(args.docx)
        # 首行是同名标题时并入 title
        if lines and lines[0].startswith("《"):
            lines = lines[1:]
        vol = build_points(lines, {"title": args.docx_title})
        vol.update({"id": args.docx_id, "ingestedAt": today,
                    "origin": {"file": os.path.basename(args.docx), "sha": sha256(args.docx)}})
        put_volume(vol)
        record(index, vol, os.path.join(OUT, args.docx_id + ".json"))
        print("points:", args.docx_id, vol["stats"])

    if args.zip:
        src = os.path.join(SRC, os.path.basename(args.zip))
        shutil.copyfile(args.zip, src)
        arts = []
        tmp = os.path.join("/tmp", "tk-ingest-%d" % os.getpid())
        os.makedirs(tmp, exist_ok=True)
        with zipfile.ZipFile(args.zip) as z:
            for n in sorted(z.namelist()):
                if not n.lower().endswith(".docx"):
                    continue
                z.extract(n, tmp)
                arts.append((os.path.basename(n), read_docx(os.path.join(tmp, n))))
        vol = build_corpus(arts, {"title": args.zip_title})
        vol.update({"id": args.zip_id, "ingestedAt": today,
                    "origin": {"file": os.path.basename(args.zip), "sha": sha256(args.zip)}})
        put_volume(vol)
        record(index, vol, os.path.join(OUT, args.zip_id + ".json"))
        print("corpus:", args.zip_id, vol["stats"])

    index["updated"] = today
    json.dump(index, open(index_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("index volumes:", [(v["id"], v["kind"]) for v in index["volumes"]])


def put_volume(vol):
    path = os.path.join(OUT, vol["id"] + ".json")
    json.dump(vol, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    vol["_bytes"] = os.path.getsize(path)


def record(index, vol, path):
    entry = {k: vol[k] for k in ("id", "title", "kind", "kindLabel", "stats", "ingestedAt", "origin")}
    entry["file"] = os.path.basename(path)
    entry["bytes"] = os.path.getsize(path)
    index["volumes"] = [v for v in index["volumes"] if v["id"] != vol["id"]] + [entry]


if __name__ == "__main__":
    main()
