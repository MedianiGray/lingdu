# -*- coding: utf-8 -*-
"""学习空间资源清单 → data/cloud-space.json（站点内云赛道地图）

源：data/cloud-space-src.json（在学习空间页面按 7 关抓下来的原始清单）
产物：data/cloud-space.json（build_site.py 注入首页 __BANK_DATA__.cloud）

原则：只搬清单里真实存在的东西——标题、章、类型、选修/必修、进度备注。
逐条没有独立 URL 的就不编 URL，只在顶部保留学习空间入口。
"""
import io, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "cloud-space-src.json")
DST = os.path.join(ROOT, "data", "cloud-space.json")

EXAM = {
    "title": "第十届华为ICT大赛实践赛-省初赛-云赛道样题",
    "examId": "2080474438973210626",
    "code": "20260724001",
    "score": 1000,
    "minutes": 60,
    "questions": 60,
    "typeMix": {"单选": 25, "多选": 20, "判断": 15},
    "bankMix": {"Cloud": 36, "AI": 24},
    "note": "平台只给总分与对错，不给逐题答案；练习次数无限制，60 分钟倒计时",
    "url": "https://talent.shixizhi.huawei.com/iexam/1365189427395223554/examInfo?examId=2080474438973210626&sxz-lang=zh_CN&source=course&headershow=true&hiddenCrumbs=true",
}


def main():
    src = json.load(io.open(SRC, encoding="utf-8"))
    chapters = []
    for c in src["chapters"]:
        items = []
        for it in c.get("items", []):
            items.append({
                "no": it.get("idx"),
                "kind": it.get("type"),
                "right": it.get("right"),
                "title": it.get("title"),
                "note": it.get("note"),
            })
        chapters.append({
            "no": c["no"],
            "name": c["name"],
            "count": c.get("count", len(items)),
            "items": items,
        })

    out = {
        "generated": src.get("collected_at", ""),
        "space": src.get("space", ""),
        "source": src.get("source", ""),
        "mode": "自判",
        "total_items": src.get("total_items", sum(c["count"] for c in chapters)),
        "distinct_items": src.get("distinct_items", 0),
        "distinct_courses": src.get("distinct_courses", 0),
        "distinct_links": src.get("distinct_links", 0),
        "chapters": chapters,
        "exam": EXAM,
    }
    io.open(DST, "w", encoding="utf-8").write(json.dumps(out, ensure_ascii=False, indent=1) + "\n")

    # 自检：条数与清单口径是否对得上
    n = sum(c["count"] for c in chapters)
    item_n = sum(len(c["items"]) for c in chapters)
    print("chapters %d / 标称 %d 条 / 明细抓到 %d 条" % (len(chapters), n, item_n))
    if n != item_n:
        print("!! 标称与明细不一致，检查源文件")
    for c in chapters:
        print("  %d. %s %d" % (c["no"], c["name"], len(c["items"])))


if __name__ == "__main__":
    main()
