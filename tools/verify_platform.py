# -*- coding: utf-8 -*-
"""官网平台验证工作台：把「官方页面上的真实判分」回灌进题库验证层。

与 verify_answers.py 的分工：
- verify_answers.py 只做离线（同源原卷、跨版本比对、模糊语义），结论最多到 consistent / doubt；
- 本脚本负责平台层（platform）：必须在官方页面里真实作答、由官方判分返回对错，
  才有资格写进 platform 层。

子命令：
  probe                 探活：确认浏览器可接管、华为账号是否已登录、当前开着的页面
  dump [--out FILE]     把当前页面正文与候选题目块导出（用于看清测验 DOM）
  join <mapId>          在学习地图页点「加入学习」（走官方 UI，不绕过 SSO）
  apply <judgments.json> 把平台判分结果并入 data/answer-verify.json（可重复执行，幂等）
  report                输出各例平台验证覆盖报告（Markdown）

judgments.json 每条：
  { "source": "官方课程名/测验名", "url": "…", "takenAt": "2026-12-01",
    "q": "题干原文", "o": ["A…","B…",…], "t": "s|m|j|f",
    "chosen": ["B"],                 # 本站在该题提交的选项
    "verdict": "right|wrong",       # 官方判分结果
    "official": ["C"]               # 官方回显的正确答案（拿不到则留空）
  }
"""
import json, os, re, sys, difflib, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
CDP = os.environ.get("TIKU_CDP", "http://127.0.0.1:9222")
TALENT = "https://talent.shixizhi.huawei.com"
THRESH = 0.85

BANK_FILES = [
    ("questions.json", None),
    ("cloud-prov.json", 970000),
    ("base-sw.json", 980000),
    ("net-bank.json", 990000),
    ("cloud-bank.json", 960000),
    ("cloud-exam-2023.json", 1010000),
]


# ---------------------------------------------------------------- 数据装载
def norm(s):
    s = re.sub(r"[\s，。、；：（）()\.\,\;\:？?！!“”\"'’_\-—/]", "", str(s or "")).lower()
    s = s.replace("（多选）", "").replace("（单选）", "").replace("（判断）", "")
    return s


def load_bank():
    rows = []
    for fn, base in BANK_FILES:
        p = os.path.join(DATA, fn)
        if not os.path.exists(p):
            continue
        d = json.load(open(p, encoding="utf-8"))
        for q in d.get("questions") or []:
            qid = q.get("id")
            if qid is None and base is not None:
                key = q.get("seq") if q.get("seq") is not None else q.get("no")
                qid = base + int(key)
            rows.append({
                "id": int(qid),
                "bank": q.get("b") or d.get("meta", {}).get("key") or fn.replace(".json", ""),
                "no": q.get("no"),
                "t": q.get("t"),
                "q": q.get("q") or "",
                "o": q.get("o") or [],
                "a": q.get("a"),
                "af": q.get("af"),
                "nq": norm(q.get("q")),
            })
    return rows


def match(rows, text, topk=3):
    """把平台题的题干对到本地题库：先精确归一命中，再模糊。"""
    nt = norm(text)
    if not nt:
        return []
    exact = [r for r in rows if r["nq"] == nt]
    if exact:
        return [(1.0, r) for r in exact[:topk]]
    cand = difflib.SequenceMatcher(None, nt, "")  # reuse object
    scored = []
    for r in rows:
        if abs(len(r["nq"]) - len(nt)) > max(40, len(nt) // 2):
            continue
        cand.set_seq1(nt)
        cand.set_seq2(r["nq"])
        if cand.real_quick_ratio() < THRESH or cand.quick_ratio() < THRESH:
            continue
        s = cand.ratio()
        if s >= THRESH:
            scored.append((s, r))
    scored.sort(key=lambda x: -x[0])
    return scored[:topk]


# ---------------------------------------------------------------- 浏览器（CDP）
def attach():
    from playwright.sync_api import sync_playwright
    p = sync_playwright().start()
    b = p.chromium.connect_over_cdp(CDP)
    return p, b, b.contexts[0]


def probe():
    p, b, ctx = attach()
    try:
        print("pages=%d" % len(ctx.pages))
        for i, pg in enumerate(ctx.pages):
            try:
                print("  [%d] %s | %s" % (i, pg.url[:120], pg.title()[:40]))
            except Exception as e:
                print("  [%d] <dead> %s" % (i, e))
        pg = next((x for x in ctx.pages if "talent.shixizhi" in x.url and "uniportal" not in x.url),
                  next((x for x in ctx.pages if "shixizhi" in x.url), ctx.pages[-1]))
        info = pg.evaluate("""async()=>{
          const out={};
          try{const a=await fetch('/api/accounts/users/me',{credentials:'include'});
               const t=await a.text();
               let j=null; try{ j=JSON.parse(t) }catch(e){}
               out.me=[a.status, j&&j.data ? (j.data.realName||j.data.nickName||'(登录)') : (t||'').slice(0,40)];}
          catch(e){ out.me=['ERR',String(e).slice(0,60)]; }
          out.url=location.href; return out;
        }""")
        print("login:", info.get("me"), "url:", info.get("url", "")[:120])
        return 0 if info.get("me", [None])[0] == 200 else 2
    finally:
        p.stop()


def dump(out=None):
    p, b, ctx = attach()
    try:
        pg = next((x for x in ctx.pages if "shixizhi" in x.url), ctx.pages[-1])
        data = pg.evaluate("""()=>{
          const pick=[];
          document.querySelectorAll('div,li,section,article').forEach(e=>{
            const t=(e.innerText||'');
            if(t.length>20 && t.length<1200 && /(单选|多选|判断|填空|正确答案|你的答案|得分)/.test(t)
               && e.querySelectorAll('div,li,section,article').length<8){
              pick.push({cls:e.className, t:t.replace(/\\s+/g,' ').slice(0,400)});
            }
          });
          return {url:location.href, text:(document.body.innerText||'').slice(0,6000), blocks:pick.slice(0,60)};
        }""")
        if out:
            open(out, "w", encoding="utf-8").write(json.dumps(data, ensure_ascii=False, indent=1))
            print("wrote", out, "blocks=%d" % len(data["blocks"]))
        else:
            print(data["url"])
            print(data["text"][:1500])
        return 0
    finally:
        p.stop()


def join(map_id):
    p, b, ctx = attach()
    try:
        pg = next((x for x in ctx.pages if "shixizhi" in x.url), ctx.pages[-1])
        pg.goto("%s/center/privateCenter.htm?schoolId=1365189427395223554&type=studyCenter_LearningTask"
                "&sxz-lang=zh_CN&fromBy=0&mapDetail=3&mapDetailId=%s" % (TALENT, map_id),
                wait_until="domcontentloaded", timeout=40000)
        pg.wait_for_timeout(3500)
        clicked = pg.evaluate("""()=>{
          const btns=[...document.querySelectorAll('button')];
          const b=btns.find(e=>/加入学习/.test(e.innerText));
          if(!b) return 'no-btn';
          b.click(); return 'clicked';
        }""")
        print("join click:", clicked)
        pg.wait_for_timeout(3000)
        # 若弹了「请先加入学习」确认框，点确认
        pg.evaluate("""()=>{
          const btns=[...document.querySelectorAll('button')].filter(e=>/加入学习/.test(e.innerText));
          btns.slice(-1).forEach(e=>e.click());
        }""")
        pg.wait_for_timeout(3000)
        st = pg.evaluate("""async(id)=>{
          const a=await fetch('/api/personal-center/learningMap/open/'+id+'?page=1&pageSize=5&mapType=2&versionType=2',{credentials:'include'});
          const j=await a.json(); return j?.data?.data?.isJoined ?? 'n/a';
        }""", str(map_id))
        print("isJoined =", st, "| url:", pg.url[:110])
        return 0
    finally:
        p.stop()


# ---------------------------------------------------------------- 回填
def apply(path):
    vp = os.path.join(DATA, "answer-verify.json")
    v = json.load(open(vp, encoding="utf-8"))
    app = os.path.join(DATA, "platform-verdicts.json")
    store = json.load(open(app, encoding="utf-8")) if os.path.exists(app) else {
        "schema": "tkc.platform/1", "cases": []}

    rows = load_bank()
    js = json.load(open(path, encoding="utf-8"))
    items = js.get("items") if isinstance(js, dict) else js
    added = matched = 0
    misses = []
    for it in items:
        cands = match(rows, it.get("q", ""))
        if not cands:
            misses.append(it.get("q", "")[:60])
            continue
        # 题干可能同时存在于多个库（如真题卷与认证题库同题）：优先归属指定库
        want = it.get("bank")
        if want:
            same = [c for c in cands if c[1]["bank"] == want]
            if same:
                cands = same
        s, r = cands[0]
        matched += 1
        rec = {
            "id": r["id"], "bank": r["bank"], "no": r["no"], "sim": round(s, 3),
            "stem": (r["q"] or "")[:80], "source": it.get("source"),
            "url": it.get("url"), "takenAt": it.get("takenAt"),
            "chosen": it.get("chosen"), "verdict": it.get("verdict"),
            "official": it.get("official") or [],
            "localAnswer": r["a"],
        }
        # 平台判对，但本地答案与提交选项不同 → 说明本地答案是错的
        if it.get("verdict") == "right":
            if norm(str(r["a"])) != norm(",".join(it.get("chosen") or [])) and s >= 0.95:
                rec["conflict"] = True
        rec["attempts"] = [{
            "attempt": it.get("attempt") or 1, "takenAt": it.get("takenAt"),
            "chosen": it.get("chosen"), "verdict": it.get("verdict"),
            "official": it.get("official") or []}]
        store["cases"].append(rec)
        added += 1

    # 同一题同一来源可能被多次重考测过：按 attempt 号合并，顶层取最近一次
    merged = {}
    for c in store["cases"]:
        cur = merged.get((c["id"], c.get("source")))
        if cur is None:
            c.setdefault("attempts", [])
            if not c["attempts"]:
                c["attempts"] = [{"attempt": 1, "takenAt": c.get("takenAt"),
                                  "chosen": c.get("chosen"), "verdict": c.get("verdict"),
                                  "official": c.get("official") or []}]
            merged[(c["id"], c.get("source"))] = c
            continue
        byno = {a.get("attempt"): a for a in cur["attempts"]}
        for a in c.get("attempts") or []:
            byno[a.get("attempt")] = a
        cur["attempts"] = [byno[k] for k in sorted(byno, key=lambda x: (x is None, x or 0))]
        last = cur["attempts"][-1]
        cur["chosen"] = last.get("chosen")
        cur["verdict"] = last.get("verdict")
        cur["official"] = last.get("official") or []
    store["cases"] = list(merged.values())

    ok_ids = {c["id"] for c in store["cases"] if c.get("verdict") == "right"}
    bad_ids = {c["id"] for c in store["cases"] if c.get("verdict") == "wrong"}
    st = v.setdefault("stats", {})
    st["platform"] = len(ok_ids)
    st["platformTried"] = len(ok_ids | bad_ids)
    st.pop("platform", None) if False else None
    st.setdefault("platform", 0)
    v.setdefault("platform", {})
    for c in store["cases"]:
        v["platform"][str(c["id"])] = "ok" if c.get("verdict") == "right" else "bad"
    v["platformMeta"] = {
        "generated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "totalTried": st["platformTried"], "passed": st["platform"],
        "failed": len(bad_ids), "sources": sorted({c.get("source") or "" for c in store["cases"]}),
    }

    json.dump(v, open(vp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    json.dump(store, open(app, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("matched=%d added=%d misses=%d" % (matched, added, len(misses)))
    print("platform ok=%d tried=%d bad=%d" % (st["platform"], st["platformTried"], len(bad_ids)))
    for m in misses[:10]:
        print("  miss:", m)
    return 0


def report():
    p = os.path.join(DATA, "platform-verdicts.json")
    if not os.path.exists(p):
        print("还没有平台判分记录（platform-verdicts.json 不存在）")
        return 3
    s = json.load(open(p, encoding="utf-8"))
    cases = s["cases"]
    by_src = {}
    for c in cases:
        d = by_src.setdefault(c.get("source") or "-", {"right": 0, "wrong": 0})
        d["right" if c.get("verdict") == "right" else "wrong"] += 1
    print("# 官网平台验证覆盖")
    print("")
    print("| 官方来源 | 平台判对 | 平台判错 | 合计 |")
    print("|---|---|---|---|")
    for k, d in by_src.items():
        print("| %s | %d | %d | %d |" % (k, d["right"], d["wrong"], d["right"] + d["wrong"]))
    print("")
    print("合计 %d 题，其中判对 %d、判错 %d"
          % (len(cases), sum(1 for c in cases if c.get("verdict") == "right"),
             sum(1 for c in cases if c.get("verdict") == "wrong")))
    conf = [c for c in cases if c.get("conflict")]
    if conf:
        print("\n本地答案与平台不一致（需修正）：")
        for c in conf[:20]:
            print("  %s no.%s 本地=%s 官方=%s" % (c["bank"], c["no"], c["localAnswer"], c.get("official")))
    return 0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    cmd = sys.argv[1]
    if cmd == "probe":
        return probe()
    if cmd == "dump":
        out = None
        if "--out" in sys.argv:
            out = sys.argv[sys.argv.index("--out") + 1]
        return dump(out)
    if cmd == "join":
        return join(sys.argv[2])
    if cmd == "apply":
        return apply(sys.argv[2])
    if cmd == "report":
        return report()
    print(__doc__)
    return 1


if __name__ == "__main__":
    sys.exit(main())
