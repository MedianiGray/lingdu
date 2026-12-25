# -*- coding: utf-8 -*-
"""把"别处收集来的题库"接进站里（2026-12-25）。

用途：别的对话（收集题、批量整理题库的那种）把一批题交过来，不用改一行代码、
不用动 build_site.py，丢一个 JSON 进 inbox/ 或直接给路径，跑这一条就入库：

    python -X utf8 tools/ingest_inbox.py inbox/xxx.json
    python -X utf8 tools/build_site.py          # 出独立库页 /b/<key>/ 与每题一址
    python -X utf8 tools/check_links.py         # 查断链

它做四件事：
  1. 校验：库键、题干、选项、答案、题型能不能成立；不成立就列出来、不落盘。
  2. 规整：题型按形态判（不给 t 也认）、答案统一成 ["A","C"] 这种字母制、
     补 seq / no / topic，算 stats。
  3. 去重：跟站里已有的每一库比题干（归一化后），撞车的题剔掉并报数。
  4. 落盘：写成 data/banks/<key>.json，构建时自动并进题库、自动生成独立网址。

格式（宽松版也认，见 inbox/README.md）：
  {"meta": {"key": "xxx", "name": "库名", "case": "E", "source": "...", "note": "..."},
   "questions": [{"q": "题干", "o": ["A 项", "B 项"], "a": ["A"], "t": "s", "topic": "..."}]}
"""
import argparse
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANKS_DIR = os.path.join(ROOT, "data", "banks")
DATA_DIR = os.path.join(ROOT, "data")

RESERVED = {"all", "wrong", "due", "rand", "star", "cloud", "case", "set", "demo"}
LESSON2K = 4000          # 每个导入库预留的 id 段宽（三级/期末这类大库单库可到 4000 题）
BASE0 = 900000           # 导入库 id 起点（避开既有 97/98/99/101 万段）

JUDGE_O = (("正确", "错误"), ("对", "错"), ("是", "否"), ("TRUE", "FALSE"), ("true", "false"))


def norm(text):
    """题干归一化：只留汉字/字母/数字，用来比重复。"""
    return re.sub(r"[^0-9a-z\u4e00-\u9fff]", "", str(text or "").lower())


def strip_opt(s):
    """去掉选项前面的 "A." "A、" "A)" 前缀。"""
    return re.sub(r"^\s*[A-Ha-h]\s*[\.、．\):：]\s*", "", str(s)).strip()


def to_letters(a, nopt):
    """答案统一成字母列表：支持 "B" / ["B"] / "AB" / "2" / ["2"] / "正确" / ["正确"]。"""
    if a is None or a == "":
        return []
    if isinstance(a, (str, int)):
        a = [a]
    out = []
    judge = None
    for i, (x, y) in enumerate(JUDGE_O):
        if nopt == 2:
            judge = (x, y)
            break
    for v in a:
        s = str(v).strip()
        if not s:
            continue
        if judge and s in judge:
            out.append("A" if s == judge[0] else "B")
            continue
        if s.upper() in ("T", "TRUE") and nopt == 2:
            out.append("A")
            continue
        if s.upper() in ("F", "FALSE") and nopt == 2:
            out.append("B")
            continue
        if re.fullmatch(r"[A-Ha-h]+", s):
            out.extend(c.upper() for c in s)
            continue
        if re.fullmatch(r"\d+", s):
            k = int(s)
            # 1 基（1..n）优先；1 基越界而 0 基在界内时才按 0 基认
            if 1 <= k <= nopt:
                out.append(chr(64 + k))
            elif 0 <= k < nopt:
                out.append(chr(65 + k))
            else:
                out.append(s)
            continue
        out.append(s)
    seen, uniq = set(), []
    for c in out:
        if c not in seen:
            seen.add(c)
            uniq.append(c)
    return uniq


def infer_type(q, nopt, ans):
    t = (q.get("t") or "").strip().lower()
    if t in ("s", "m", "j", "f"):
        return t
    if nopt == 0:
        return "f"
    if nopt == 2:
        texts = tuple(strip_opt(o) for o in q.get("o") or [])
        if texts in JUDGE_O:
            return "j"
        if len(ans) == 1 and str(ans[0]).upper() in ("A", "B") and not q.get("o"):
            return "j"
    if len(ans) >= 2:
        return "m"
    return "s" if nopt >= 2 else "f"


def load_existing_stems(exclude=None):
    """站里已有的全部题干指纹：三卷源文件 + 导入库 + 构建出来的 data/q/*.js（前 14 库的真身在这）。
    exclude 传某个文件路径时跳过它——改一版重投（--force）不该被自己上一版全拦下。"""
    stems = {}
    paths = [os.path.join(DATA_DIR, f) for f in sorted(os.listdir(DATA_DIR)) if f.endswith(".json")]
    if os.path.isdir(BANKS_DIR):
        paths += [os.path.join(BANKS_DIR, f) for f in sorted(os.listdir(BANKS_DIR)) if f.endswith(".json")]
    _ex = set(os.path.abspath(x) for x in (exclude or []))
    for p in paths:
        if os.path.abspath(p) in _ex:
            continue
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        if not isinstance(d, dict) or d.get("schema") != "tkc.bank/1":
            continue
        key = ((d.get("meta") or {}).get("key")) or os.path.basename(p)
        for q in d.get("questions") or []:
            h = norm(q.get("q"))
            if h:
                stems.setdefault(h, key)
    # 构建产物：data/q/<库>.js 里是 window.__BANK_PARTS__["<库>"]=[...]
    qdir = os.path.join(ROOT, "docs", "data", "q")
    if os.path.isdir(qdir):
        for f in sorted(os.listdir(qdir)):
            if not f.endswith(".js"):
                continue
            if os.path.abspath(os.path.join(qdir, f)) in _ex:
                continue
            try:
                s = open(os.path.join(qdir, f), encoding="utf-8").read()
                m = re.search(r"\]\s*=\s*(\[.*\])\s*;?\s*$", s, re.S)
                arr = json.loads(m.group(1)) if m else []
            except Exception:
                continue
            for q in arr:
                h = norm(q.get("q"))
                if h:
                    stems.setdefault(h, q.get("b") or f[:-3])
    return stems


def clean_key(key):
    key = re.sub(r"[^a-z0-9_-]", "", str(key or "").lower())
    return key


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", help="投递的 JSON（也可是目录，目录里所有 .json 依次入库）")
    ap.add_argument("--key", help="库键（不给就看 meta.key / 文件名）")
    ap.add_argument("--name", help="库名（不给就看 meta.name）")
    ap.add_argument("--case", help="归到哪一例 A-G；不给就 E（我的上传）")
    ap.add_argument("--dry", action="store_true", help="只校验不落盘")
    ap.add_argument("--force", action="store_true", help="允许覆盖 data/banks 里同键的旧文件")
    ap.add_argument("--keep-dup", action="store_true", help="保留与站里重复的题（默认剔除）")
    a = ap.parse_args()

    srcs = []
    if os.path.isdir(a.src):
        srcs = [os.path.join(a.src, f) for f in sorted(os.listdir(a.src)) if f.endswith(".json")]
    else:
        srcs = [a.src]
    if not srcs:
        print("没有找到可入库的 JSON")
        return 2

    os.makedirs(BANKS_DIR, exist_ok=True)
    existing_stems = None
    existing_keys = set()
    for p in [os.path.join(DATA_DIR, f) for f in os.listdir(DATA_DIR) if f.endswith(".json")] + \
             [os.path.join(BANKS_DIR, f) for f in os.listdir(BANKS_DIR) if f.endswith(".json")]:
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:
            continue
        if isinstance(d, dict) and d.get("schema") == "tkc.bank/1":
            k = ((d.get("meta") or {}).get("key")) or ""
            if k:
                existing_keys.add(k)

    rc = 0
    for src in srcs:
        raw = json.load(open(src, encoding="utf-8"))
        meta = dict(raw.get("meta") or {})
        key = clean_key(a.key or meta.get("key") or os.path.splitext(os.path.basename(src))[0])
        name = (a.name or meta.get("name") or "").strip()
        case = (a.case or meta.get("case") or "E").strip().upper()
        errs, warns = [], []
        existing_stems = load_existing_stems(
            exclude=([os.path.join(BANKS_DIR, key + ".json"),
                      os.path.join(ROOT, "docs", "data", "q", key + ".js")] if a.force else None))

        if not key:
            errs.append("库键为空：用 --key 指定")
        elif key in RESERVED:
            errs.append("库键 %r 是站内保留字，换一个" % key)
        elif key in existing_keys and not a.force and not (os.path.exists(os.path.join(BANKS_DIR, key + ".json"))):
            errs.append("库键 %r 跟站里现有的库撞了，换一个（确实要盖掉导入库就加 --force）" % key)
        if not name:
            errs.append("库名为空：用 --name 或 meta.name")
        if case not in list("ABCDEFG"):
            errs.append("case 只能是 A-G（对应第几例），给的是 %r" % case)

        # 考试结构（可选）：一份卷的子库带 exam，就能按真题题型划分并核对分值
        exam = meta.get("exam") if isinstance(meta.get("exam"), dict) else None
        sec_names = []
        if exam:
            secs = exam.get("sections") or []
            if not isinstance(secs, list) or not secs:
                errs.append("exam.sections 为空：至少给一档题型（name + score）")
            for si, sc in enumerate(secs, 1):
                nm = str((sc or {}).get("name") or "").strip()
                if not nm:
                    errs.append("exam.sections 第 %d 档没有 name" % si)
                elif nm in sec_names:
                    errs.append("exam.sections 里 %r 重名" % nm)
                else:
                    sec_names.append(nm)
            tot = exam.get("total")
            if tot not in (None, ""):
                try:
                    ssum = sum(float((x or {}).get("score") or 0) for x in secs)
                    if abs(ssum - float(tot)) > 1e-6:
                        errs.append("exam 题型分值合计 %.1f 与 total %s 不一致" % (ssum, tot))
                except Exception:
                    errs.append("exam.total 或 sections.score 不是数字")

        qs_in = raw.get("questions") or raw.get("items") or []
        if not isinstance(qs_in, list) or not qs_in:
            errs.append("questions 为空")
        if len(qs_in) > LESSON2K:
            errs.append("单库 %d 题超出 %d 的 id 段宽，拆成两个库" % (len(qs_in), LESSON2K))

        out_q, dups, bad = [], [], []
        seen_here = {}
        for i, q in enumerate(qs_in, 1):
            stem = str(q.get("q") or q.get("question") or "").strip()
            if not stem:
                bad.append("#%d 没有题干" % i)
                continue
            opts = [strip_opt(o) for o in (q.get("o") or q.get("options") or [])]
            fill_af = ""
            if any(not o for o in opts):
                bad.append("#%d 有选项是空的" % i)
                continue
            raw_a = q.get("a", q.get("answer"))
            ans = to_letters(raw_a, len(opts))
            t = infer_type(q, len(opts), ans)
            if t in ("s", "m") and len(opts) < 2:
                bad.append("#%d 判为%s但没有选项" % (i, "单选" if t == "s" else "多选"))
                continue
            if t == "m" and len(ans) < 2:
                bad.append("#%d 判为多选但答案只有 %s" % (i, ",".join(ans) or "空"))
                continue
            if t == "s" and len(ans) > 1:
                bad.append("#%d 判为单选但有 %d 个答案" % (i, len(ans)))
                continue
            if t == "f":
                # 填空题的答案是文字，站里统一放 af（备选答案），a 留空走自判
                if isinstance(raw_a, (list, tuple)):
                    raw_a = " / ".join(str(x) for x in raw_a if str(x).strip())
                ans = []
                fill_af = str(q.get("af") or raw_a or "").strip()
            if ans and t in ("s", "m", "j"):
                wrong = [c for c in ans if not re.fullmatch(r"[A-H]", c) or ord(c) - 65 >= len(opts)]
                if wrong:
                    bad.append("#%d 答案 %s 不在选项范围里" % (i, ",".join(wrong)))
                    continue
            h = norm(stem)
            if h in seen_here:
                dups.append("#%d 与本文件 #%d 重复" % (i, seen_here[h]))
                continue
            seen_here[h] = i
            if h in existing_stems and not a.keep_dup:
                dups.append("#%d 与库 %s 已有题重复" % (i, existing_stems[h]))
                continue
            paper = str(q.get("paper") or "").strip()
            sec = str(q.get("sec") or q.get("section") or "").strip()
            if sec and sec_names and sec not in sec_names:
                bad.append("#%d 的 sec %r 不在 exam.sections 里（可选：%s）"
                           % (i, sec, "、".join(sec_names)))
                continue
            score = q.get("score")
            if score not in (None, ""):
                try:
                    score = float(score)
                    if score <= 0:
                        raise ValueError
                except Exception:
                    bad.append("#%d 的 score %r 不是正数" % (i, q.get("score")))
                    continue
            else:
                score = None
            item = {
                "no": len(out_q) + 1,
                "t": t,
                "q": stem,
                "o": opts,
                "a": ans,
                "af": (fill_af if t == "f" else str(q.get("af") or "")),
                "topic": str(q.get("topic") or "未分类"),
                "tip": str(q.get("tip") or ""),
                "seq": len(out_q) + 1,
            }
            for f in ("answerNote", "doubtNote", "fmt"):
                if q.get(f):
                    item[f] = q[f]
            if paper:
                item["paper"] = paper
            if sec:
                item["sec"] = sec
            if score is not None:
                item["score"] = score
            grp = str(q.get("group") or "").strip()
            if grp:
                item["group"] = grp
            out_q.append(item)

        if not out_q:
            errs.append("一道题都没通过校验")
        if bad:
            errs.append("%d 道题不合格" % len(bad))
        if dups:
            warns.append("剔除重复 %d 道" % len(dups))

        print("=" * 8, os.path.basename(src))
        print("库键 %s / 库名 %s / 归入第 %s 例 / 收 %d 题"
              % (key or "?", name or "?", case, len(out_q)))
        for e in errs:
            print("  ✗", e)
        for w in warns:
            print("  ·", w)
        for b in bad[:12]:
            print("    -", b)
        if len(bad) > 12:
            print("    ...另外 %d 条" % (len(bad) - 12))
        for d in dups[:8]:
            print("    -", d)

        if errs:
            rc = 1
            print("  => 没落盘，改完再跑")
            continue

        base = int(meta.get("base") or 0)
        if not base:
            used = []
            for f in os.listdir(BANKS_DIR):
                if not f.endswith(".json"):
                    continue
                try:
                    used.append(int(((json.load(open(os.path.join(BANKS_DIR, f), encoding="utf-8")).get("meta") or {}).get("base") or 0)))
                except Exception:
                    pass
            used = [u for u in used if u]
            base = (max(used) + LESSON2K) if used else BASE0
        st = {"n": len(out_q), "s": 0, "m": 0, "j": 0, "f": 0,
              "withAnswer": sum(1 for q in out_q if q["a"]), "blank": 0, "dropped": 0}
        for q in out_q:
            st[q["t"]] = st.get(q["t"], 0) + 1
        st["blank"] = sum(1 for q in out_q if not q["a"])
        st["dropped"] = len(qs_in) - len(out_q)
        # 按卷、按题型节的分布 + 分值合计（有 exam 才有意义，没有也给个题数）
        papers, secs = {}, {}
        for q in out_q:
            pk = q.get("paper") or "未标套卷"
            pr = papers.setdefault(pk, {"n": 0, "score": 0.0})
            pr["n"] += 1
            pr["score"] += float(q.get("score") or 0)
            sk = q.get("sec") or "未标题型"
            sr = secs.setdefault(sk, {"n": 0, "score": 0.0})
            sr["n"] += 1
            sr["score"] += float(q.get("score") or 0)
        st["papers"] = papers
        st["secs"] = secs
        if exam:
            print("  结构核对：")
            for pk in papers:
                pr = papers[pk]
                tot = float(exam.get("total") or 0) or 0
                mark = ""
                if tot and pr["score"]:
                    mark = " · 分值合计 %g/%g %s" % (pr["score"], tot, "✓" if abs(pr["score"] - tot) < 1e-6 else "✗ 不等于总分")
                print("    %s：%d 题%s" % (pk, pr["n"], mark))
            for sk in sec_names:
                sr = secs.get(sk) or {"n": 0, "score": 0.0}
                print("    · %s：%d 题，%g 分" % (sk, sr["n"], sr["score"]))

        doc = {
            "schema": "tkc.bank/1",
            "meta": {
                "key": key, "name": name, "case": case, "base": base,
                "source": meta.get("source") or os.path.basename(src),
                "note": meta.get("note") or "由对话投递入库（tools/ingest_inbox.py）",
                # exam（考试结构）跟着 meta 走，build 与目录页都从 meta 读；老库没有就不写
                **({"exam": exam} if exam else {}),
                "ingestedAt": meta.get("ingestedAt") or "",
            },
            "stats": st,
            "questions": out_q,
        }
        dst = os.path.join(BANKS_DIR, key + ".json")
        if a.dry:
            print("  => 校验通过（--dry，未落盘）：单选 %d / 多选 %d / 判断 %d / 填空 %d，有条 %d，无答 %d"
                  % (st["s"], st["m"], st["j"], st["f"], st["withAnswer"], st["blank"]))
            continue
        json.dump(doc, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("  => 已写 %s（题 %d，id 段 %d..%d）" % (os.path.relpath(dst, ROOT), len(out_q), base + 1, base + len(out_q)))
        print("     接着跑：python -X utf8 tools/build_site.py && python -X utf8 tools/check_links.py")

    return rc


if __name__ == "__main__":
    sys.exit(main())
