# -*- coding: utf-8 -*-
"""第一轮修正：机械项 + 已判定的双版冲突回写

1. cloudpub 判断题选项统一成「正确 / 错误」（原为 对 / 错，站内比对与展示都不识）
2. 把《任务三：习题集》16 条判定解析回写到「基础软件」库同题，并按判定修正该库答案
   （修正记录写在 answerNote，原值不丢）
3. 库内真重复题打 dupOf 标记（题干、选项、答案三者全同才算）
"""
import json, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")


def norm(s):
    return re.sub(r'[\s，,。.？?：:；;（）()、“”\'’\-—_/]', '', s or "")


def load(fn):
    return json.load(open(os.path.join(D, fn), encoding="utf-8"))


def save(fn, d):
    json.dump(d, open(os.path.join(D, fn), "w", encoding="utf-8"), ensure_ascii=False, indent=1)


# ---------- 1. cloudpub 判断题选项 ----------
pub = load("cloud-bank.json")
n_opt = 0
for q in pub["questions"]:
    if q.get("t") == "j" and (q.get("o") or [])[:2] == ["对", "错"]:
        q["o"] = ["正确", "错误"]
        n_opt += 1
save("cloud-bank.json", pub)
print("判断题选项统一:", n_opt, "题")

# ---------- 2. 双版冲突回写 ----------
sw = load(os.path.join("sets", "swtask3.json"))
bs = load("base-sw.json")
ex = json.load(open(os.path.join(D, "explain.json"), encoding="utf-8"))
xchk = json.load(open(os.path.join(D, "sets", "crosscheck.json"), encoding="utf-8"))

bmap = {}
for q in bs["questions"]:
    bmap[int(q.get("seq") or q.get("no"))] = q
smap = {}
for q in sw["questions"]:
    smap[int(q["no"])] = q

fixed = mirrored = 0
for k, v in (xchk.get("q") or {}).items():
    sk, sno = k.split(":")
    if sk != "swtask3":
        continue
    bno = int(v["no"])
    b = bmap.get(bno)
    s = smap.get(int(sno))
    if not b or not s:
        continue
    newans = s.get("a") or []
    if not newans:
        continue
    old = b.get("a") or []
    if sorted(old) != sorted(newans):
        b["a"] = newans
        b["answerNote"] = ("依《任务三：习题集》同题判定修正（原记 %s）。判定依据见解析。"
                           % ("、".join(old) if old else "空"))
        fixed += 1
    ek = "swtask3:" + sno
    if ek in ex:
        item = dict(ex[ek])
        if bno == 69:
            item["w"] = item["w"].replace("判定本套为对（C 属外部依赖）",
                                          "两版各排除一项：本套排除 C（KVM 属宿主内核能力），库排除 A（BootLoader 是架构成分，排除 A 明显不成立）")
        item["src"] = "《任务三：习题集》与基础软件库双版比对判定"
        ex["basesw:" + str(bno)] = item
        mirrored += 1

json.dump(ex, open(os.path.join(D, "explain.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
mb = ex.setdefault("meta", {}).setdefault("banks", {})
mb["basesw"] = len([k for k in ex if k.startswith("basesw:")])
ex["meta"]["total"] = len([k for k in ex if ":" in k])
json.dump(ex, open(os.path.join(D, "explain.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
save("base-sw.json", bs)
print("基础软件库答案修正:", fixed, "题；解析镜像:", mirrored, "条")

# ---------- 3. 可信度标注：69 题存疑 ----------
av = load("answer-verify.json")
av["doubt"]["980069"] = {"status": "doubt",
                         "reason": "两版转录对 StratoVirt 架构是否含 KVM Hypervisor 说法不同；官方架构图未取得原文，暂按「KVM 不属自身架构」记 A、B、D，考前需按官方图复核"}
av["stats"]["doubt"] = len(av["doubt"])
save("answer-verify.json", av)
print("存疑标注:", av["stats"]["doubt"], "条")

# ---------- 4. 库内真重复 ----------
src = [("questions.json", "hcia"), ("base-sw.json", "basesw"), ("net-bank.json", "netbank"),
       ("cloud-bank.json", "cloudpub"), ("cloud-prov.json", "cloudprov"),
       ("cloud-exam-2023.json", "cloudexam"), ("cloud-prov-final.json", "cloudfinal")]
tot = 0
for fn, key in src:
    d = load(fn)
    qs = d["questions"]
    seen = {}
    n = 0
    for q in qs:
        sig = (norm(q.get("q")), tuple(norm(x) for x in (q.get("o") or [])),
               tuple(sorted(q.get("a") or [])))
        if len(sig[0]) < 10:
            continue
        if sig in seen:
            q["dupOf"] = seen[sig]
            n += 1
        else:
            seen[sig] = q.get("no") or q.get("seq")
    if n:
        save(fn, d)
    print(f'{key:11s} 真重复 {n}')
    tot += n
print("合计标记重复:", tot)