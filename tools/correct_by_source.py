# -*- coding: utf-8 -*-
"""基于权威来源的答案修正：把多源/官方文档可证实的原卷错误答案改正，并留痕。

与 fix_integrity（结构修复）分开：这里改的是「答案内容」，每条都附可核依据，
写入 data/answer-corrections.json，前端/审计可追溯，不与平台判分混淆。
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NET = os.path.join(ROOT, "data", "net-bank.json")
OUT = os.path.join(ROOT, "data", "answer-corrections.json")

# no -> (旧答案, 新答案, 依据)
CORRECTIONS = {
    87: {
        "id": 990087, "from": ["B"], "to": ["C"],
        "point": "同一条路由的入标签（本地分配）与出标签（下游分配）独立分配，可能相同也可能不同",
        "sources": [
            "https://news.sohu.com/a/1094175055_121425822",
            "https://m.docin.com/touch_new/preview_new.do?id=4777528643",
            "https://m.book118.com/try_down/096012155235011013.pdf",
        ],
        "note": "多份 2026 网络赛道题库一致标 C「可能相同」；原卷 B「一定相同」不成立。",
    },
    710: {
        "id": 990710, "from": ["A", "B"], "to": ["A", "B", "D"],
        "point": "华为 ACL fragment-type 可分别匹配非分片、首片（fragment-spe-first）、后续片（fragment-subseq）",
        "sources": [
            "https://info.support.huawei.com/hedex/api/pages/EDOC1100277650/AZM1016J/06/resources/command/yunshan/RULE-IPV4-BASIC(ACLOM).html",
        ],
        "note": "首片同样可过滤；同题另两变体 990644/990894 均为 ABD，原卷 AB 漏选首片 D。",
    },
}


def main():
    d = json.load(open(NET, encoding="utf-8"))
    done = []
    for q in d["questions"]:
        c = CORRECTIONS.get(q["no"])
        if c and q.get("a") == c["from"]:
            q["a"] = c["to"]
            done.append(q["no"])
    json.dump(d, open(NET, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

    record = {
        "schema": "tkc.corrections/1",
        "note": "权威来源可证实的原卷答案修正，逐条附依据；平台逐题判分仍以 platform 为准。",
        "corrected": done,
        "items": {str(k): v for k, v in CORRECTIONS.items()},
    }
    json.dump(record, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("修正题号:", done)


if __name__ == "__main__":
    main()
