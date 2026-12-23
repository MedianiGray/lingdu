# -*- coding: utf-8 -*-
"""按章节重排 AI 安全备赛知识库（data/passage/aisec.json）。

问题（2026-12-23 体检发现）：
  1. 88 节里有 83 节的 part 都被写成同一个默认值“联邦学习与隐私计算”，
     目录页于是出现“联邦学习与隐私计算 · 83 节”，把别的章节全吞进去了；
  2. 编号重复：4.1.1 / 5.1.1 / 3.3.1 各出现两次，id 也跟着撞（aisec-4.1.1 等），
     撞 id 的节在“一节一址”里互相顶掉；
  3. 排序按录入顺序，1.1.3 排在 1.2.3 后面，看目录要来回跳。

做法：part 按“章.节”两级重新命名；节内按原编号数值排序后重新连号；
      id 用 aisec-<新编号> 重算；个别放错章的节手工搬（同态加密 4.1 -> 4.2）。
     题量、正文一个字不动，只改 part / no / id / 顺序。
跑法：python -X utf8 tools/fix_passage_aisec.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "data", "passage", "aisec.json")

# “章.节” -> 目录里给人看的分部名
PART = {
    "1.1": "大模型原理",
    "1.2": "大模型攻击技术",
    "1.3": "大模型防御技术",
    "1.4": "数据与模型隐私",
    "2.1": "智能体架构",
    "2.2": "智能体攻击与防护",
    "2.3": "插件与供应链安全",
    "3.1": "多模态生成模型",
    "3.2": "深度伪造与溯源",
    "3.3": "对抗样本与鲁棒性",
    "4.1": "网络安全基础",
    "4.2": "隐私计算",
    "4.3": "Web 应用安全",
    "5.1": "法规与伦理",
    "5.2": "攻防边界与竞赛规范",
}

# 放错章的节：按 (原编号, 标题) 定位，搬到目标“章.节”
MOVE = {
    ("4.1.1", "同态加密"): "4.2",
}


def num(no):
    out = []
    for seg in str(no).split("."):
        try:
            out.append(int(seg))
        except ValueError:
            out.append(0)
    return tuple(out)


def main():
    data = json.load(open(P, encoding="utf-8"))
    lessons = data["lessons"]
    n0, q0 = len(lessons), sum(len(l.get("questions") or []) for l in lessons)

    groups = {}
    for i, l in enumerate(lessons):
        sec = ".".join(str(l["no"]).split(".")[:2])
        sec = MOVE.get((l["no"], l["title"]), sec)
        groups.setdefault(sec, []).append((num(l["no"]), i, l))

    out = []
    for sec in sorted(groups, key=num):
        if sec not in PART:
            raise SystemExit("未命名的章节：%s" % sec)
        items = sorted(groups[sec], key=lambda t: (t[0], t[1]))
        for idx, (_k, _i, l) in enumerate(items, 1):
            l["no"] = "%s.%d" % (sec, idx)
            l["id"] = "aisec-" + l["no"]
            l["part"] = PART[sec]
            out.append(l)

    data["lessons"] = out
    data["stats"] = data.get("stats") or {}
    data["stats"]["lessons"] = len(out)
    data["stats"]["questions"] = sum(len(l.get("questions") or []) for l in out)

    json.dump(data, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    ids = [l["id"] for l in out]
    nos = [l["no"] for l in out]
    print("节数 %d -> %d，题数 %d -> %d，撞 id %d，撞编号 %d"
          % (n0, len(out), q0, data["stats"]["questions"],
             len(ids) - len(set(ids)), len(nos) - len(set(nos))))
    cur = None
    for l in out:
        if l["part"] != cur:
            cur = l["part"]
            print("  [%s]" % cur)
        print("    %-7s %s" % (l["no"], l["title"]))


if __name__ == "__main__":
    main()
