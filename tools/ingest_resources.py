# -*- coding: utf-8 -*-
"""备赛资料 → data/resources.json（资源平台统一资源层，schema tkc.resources/1）

收录四类：
- link：官方学习空间、实验平台、产品文档、公示页（来自相关链接.txt 与两个 pptx 的 hyperlink）
- lab：  相关链接.txt 里 7 大模块实验手册（VPC/ECS/存储/RDS/ELB/CCE/IAM），要点原文照录
- doc：  两个 pptx + 一个参赛手册 pdf（大文件不进仓库，只登记条目，标注为本地资料）
- img：  两份图片题库（网页截图，不进做题台，登记为图片资源）

口径：链接只收资料里真实写出的；不替它补 URL。大文件登记不下载，避免仓库膨胀。
"""
import json, os, re, zipfile
from xml.etree import ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ATT = "/home/user/.doubao/agent_mode/workspace/.sessions/38456844212481282/attachments"
ZIP = os.path.join(ATT, "2026华为ICT大赛备赛资料.zip")

LINKS = [
    ("general", "第十一届华为ICT大赛广西实践赛省资格赛晋级名单公示",
     "https://e.huawei.com/cn/talent/news/#/details?consultationId=6039", "官方公示页"),
    ("general", "第十一届ICT大赛官方大赛学习空间",
     "https://talent.shixizhi.huawei.com/portal/1365189427395223554?pageId=1608380789321072641&activeIndex=-1&sxz-lang=zh_CN",
     "大赛总入口，含任务与学习资源"),
    ("cloud", "ICT大赛实验赛题平台",
     "https://gallery.developer.huaweicloud.com/gallery/competition/guide?f_link_type=f_linkinlinenote&faq=lab-remaining-time",
     "实验赛题说明与操作指引"),
    ("cloud", "云赛道官方学习空间",
     "https://talent.shixizhi.huawei.com/h5/weportal/#/mapFreedom/1621422414293909506",
     "云赛道 7 关学习地图"),
    ("cloud", "华为云 VPC 虚拟私有云文档",
     "https://support.huaweicloud.com/vpc/index.html", "产品官方文档"),
    ("cloud", "华为云 ECS 弹性云服务器文档",
     "https://support.huaweicloud.com/ecs/index.html", "产品官方文档"),
    ("cloud", "华为云 ModelArts 文档",
     "https://support.huaweicloud.com/modelarts/index.html", "AI 开发平台官方文档"),
    ("cloud", "华为云 RDS 关系型数据库文档",
     "https://support.huaweicloud.com/rds/index.html", "产品官方文档"),
    ("cloud", "KooLabs 大赛专属实验平台（正式考试环境）",
     "https://gallery.developer.huaweicloud.com/gallery/competition/", "考试同环境实验"),
    ("cloud", "华为云日常训练实验平台",
     "https://lab.huaweicloud.com/", "沙箱实验"),
    ("general", "华为ICT大赛总览（宣讲PPT链接）",
     "https://e.huawei.com/cn/talent/#/ict/contest?compId=&navType=talentAlliance", "大赛介绍页"),
    ("general", "华为人才在线个人中心",
     "https://e.huawei.com/cn/talent/usercenter/#/realinfosystem", "认证与学习记录"),
    ("general", "华为人才在线首页",
     "https://e.huawei.com", "官方门户"),
]

DOCS = [
    ("第十一届华为ICT大赛-中国赛.pptx", "大赛中国赛宣讲材料，含赛道、赛程与规则", "109 MB"),
    ("第十一届华为ICT大赛中国赛认证成长专项计划赋能-09.03.pptx", "认证成长专项计划说明", "1.6 MB"),
    ("第十一届华为ICT大赛参赛手册.pdf", "18 页参赛手册：报名、赛程、规则与奖项", "16 MB"),
]

IMG_BANKS = [
    ("ICT大赛-云赛道（最新省赛题库）.docx", "60 张网页截图，题干在图里、答案单独成行", "60 题", "cloud"),
    ("华为ict云赛道.docx", "126 张网页截图，含「收起答案」按钮", "126 题", "cloud"),
    ("网络赛道943题-wlan部分.doc", "235 页 / 235 张题目截图（.doc 老格式，约 943 题），文字仅 315 词", "235 图", "net"),
]

MOD = re.compile(r"^模块\s*(\d)[：:]\s*(.+)$")


def parse_manual(text):
    lines = [x.strip() for x in text.splitlines()]
    out, cur = [], None
    for ln in lines:
        m = MOD.match(ln)
        if m:
            if cur:
                out.append(cur)
            cur = {"no": int(m.group(1)), "title": m.group(2).strip(), "points": []}
            continue
        if cur and ln:
            cur["points"].append(ln)
    if cur:
        out.append(cur)
    return out


def pptx_links():
    """从 zip 内两个 pptx 提取 hyperlink，去重。"""
    seen = {x[2] for x in LINKS}
    extra = []
    z = zipfile.ZipFile(ZIP)
    for n in z.namelist():
        if not n.endswith(".pptx"):
            continue
        data = z.read(n)
        import io
        pz = zipfile.ZipFile(io.BytesIO(data))
        for rn in pz.namelist():
            if not rn.endswith(".rels"):
                continue
            try:
                root = ET.fromstring(pz.read(rn))
            except Exception:
                continue
            for el in root:
                if el.get("Type", "").endswith("/hyperlink"):
                    u = el.get("Target", "")
                    if u and u not in seen:
                        seen.add(u)
                        extra.append(u)
    return extra


def build():
    z = zipfile.ZipFile(ZIP)
    txt = ""
    for n in z.namelist():
        if n.endswith("相关链接.txt"):
            txt = z.read(n).decode("utf-8", "ignore")
    manuals = parse_manual(txt)

    items, i = [], 0

    def add(kind, track, title, desc, **kw):
        nonlocal i
        i += 1
        r = {"id": i, "kind": kind, "track": track, "title": title, "desc": desc}
        r.update(kw)
        items.append(r)

    for track, title, url, desc in LINKS:
        add("link", track, title, desc, url=url)
    for u in pptx_links():
        add("link", "general", u, "宣讲材料内链（自动提取）", url=u)
    for m in manuals:
        add("lab", "cloud", "模块 " + str(m["no"]) + " · " + m["title"],
            "；".join(m["points"][:4]), points=m["points"])
    for fn, desc, size in DOCS:
        add("doc", "general", fn, desc, size=size)
    for fn, desc, n, trk in IMG_BANKS:
        add("img", trk, fn, desc, count=n)

    stats = {}
    for it in items:
        stats[it["kind"]] = stats.get(it["kind"], 0) + 1
    return {"schema": "tkc.resources/1", "stats": stats, "items": items}


if __name__ == "__main__":
    d = build()
    dst = os.path.join(ROOT, "data", "resources.json")
    json.dump(d, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("resources:", d["stats"], "total", len(d["items"]))
