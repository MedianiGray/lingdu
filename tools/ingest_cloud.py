# -*- coding: utf-8 -*-
"""把班级云库里散落的"云盘资料"挖出来，整理成结构化清单（2026-12-21）

来由：WPS 云库里有几份笔记/表格，正文里塞的是别人的网盘分享——百度网盘、
夸克、金山文档，带提取码。原件在别人的盘上，随时会失效，但清单本身应该
在站内独立存一份，谁拿到都能照着找。

做法：扫 data/wps/text/*.json（云库 460 份全文抽取），按行找网盘域名，
把「名字 + 类型 + 链接 + 提取码 + 出自哪份文件」拆成一条一条。

输出：data/cloud/links.json
"""
import json
import os
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

ROOT = r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub"
TEXT = os.path.join(ROOT, "data", "wps", "text")
LIB = os.path.join(ROOT, "data", "wps", "library.json")
OUT_DIR = os.path.join(ROOT, "data", "cloud")
OUT = os.path.join(OUT_DIR, "links.json")
TZ = timezone(timedelta(hours=8))

KINDS = [
    ("pan.baidu.com", "baidu", "百度网盘"),
    ("pan.quark.cn", "quark", "夸克网盘"),
    ("quark.cn", "quark", "夸克网盘"),
    ("aliyundrive.com", "ali", "阿里云盘"),
    ("alipan.com", "ali", "阿里云盘"),
    ("123pan.com", "p123", "123 云盘"),
    ("123684.com", "p123", "123 云盘"),
    ("cloud.189.cn", "c189", "天翼云盘"),
    ("drive.uc.cn", "uc", "UC 网盘"),
    ("lanzou", "lanzou", "蓝奏云"),
    ("share.weiyun.com", "weiyun", "腾讯微云"),
    ("pan.xunlei.com", "xunlei", "迅雷云盘"),
    ("caiyun.139.com", "caiyun", "移动云盘"),
    ("kdocs.cn", "kdocs", "金山文档"),
]

URL_RE = re.compile(r"https?://[^\s\"'<>（）()，。；;、]+")
# 云库正文里链接后面常粘着中文（"…gdu1bgo邀请你加入「…"），按可安全出现的字符截断
URL_SAFE = re.compile(r"[A-Za-z0-9\-._~:/?#\[\]@!$&'*+,;=%]*")
PWD_RE = re.compile(r"[提取码密码访问码]{2,3}[:：]?\s*([0-9a-zA-Z]{4,8})")
PWD_Q = re.compile(r"[?&]pwd=([0-9a-zA-Z]{4,8})")


def clean_url(u):
    m = URL_SAFE.match(u)
    s = m.group(0) if m else u
    return s.rstrip(".,;:")


def is_bare_site(u):
    """官网首页这种"链接"不是资料，别混进清单"""
    t = u.rstrip("/")
    return t in ("https://edu.kdocs.cn", "https://www.kdocs.cn", "https://kdocs.cn",
                 "https://pan.baidu.com", "https://pan.quark.cn")
PREF = [
    "通过网盘分享的文件：", "通过网盘分享的文件:", "通过网盘分享的文件",
    "我用夸克网盘分享了", "【金山文档 | WPS云文档】", "【金山文档|WPS云文档】",
    "【金山文档】", "链接:", "链接：", "邀请你加入", "点击链接即可保存。",
    "我用阿里云盘分享了", "我用 123 云盘分享了", "分享文件：",
]


def kind_of(url):
    for dom, k, nm in KINDS:
        if dom in url:
            return k, nm
    return "", ""


def clean(s):
    s = (s or "").strip()
    for p in PREF:
        s = s.replace(p, "")
    # 【金山文档 | xxx】/【文件】/【笔记】 这类壳子，只留里面
    s = re.sub(r"^【[^】]*?[|｜]\s*", "", s)
    s = re.sub(r"^[\[【]?(文件|笔记|图片|表格|附件)[\]】]\s*", "", s)
    s = s.replace("】", "").strip(' 「」"\'“”·—-_[]')
    return re.sub(r"\s+", " ", s).strip()


# 这些不是名字，是版心/提示行，遇到就往上再找一行
BAD_NAME = re.compile(r"^(提取码|链接|密码|访问码|点击链接|打开|相关教学|教学内容|感谢|这里作为|来自|📂|🔗|🌟)|"
                      r"点击链接|无需下载|畅享|支持电视|打开「")


def name_from_line(line):
    """一行里若带名称前缀，取出名称；否则返回空"""
    m = re.search(r"(?:分享的文件|文件)[：:]\s*(.+?)(?:\s*链接|$)", line)
    if m:
        return clean(m.group(1))
    m = re.search(r"【[^】]*?[|｜]\s*([^】]+)】", line)
    if m:
        return clean(m.group(1))
    m = re.search(r"分享了[「『](.+?)[」』]", line)
    if m:
        nm = clean(m.group(1))
        return "" if nm.startswith("来自") else nm
    return ""


def load_lib():
    d = json.load(open(LIB, encoding="utf-8"))
    return {it.get("id"): it for it in d.get("items", [])}


def main():
    lib = load_lib()
    seen = set()
    items = []
    per_src = Counter()
    for fn in sorted(os.listdir(TEXT)):
        if not fn.endswith(".json"):
            continue
        fid = fn[:-5]
        try:
            d = json.load(open(os.path.join(TEXT, fn), encoding="utf-8"))
        except Exception:
            continue
        txt = ""
        if isinstance(d, dict):
            for k in ("text", "body", "content"):
                if isinstance(d.get(k), str) and d[k]:
                    txt = d[k]
                    break
        if not txt:
            continue
        lines = [ln.strip() for ln in txt.split("\n")]
        for i, ln in enumerate(lines):
            urls = URL_RE.findall(ln)
            if not urls:
                continue
            for u in urls:
                k, kn = kind_of(u)
                if not k:
                    continue
                u2 = clean_url(u)
                if is_bare_site(u2) or len(u2) < 16:
                    continue
                if u2 in seen:
                    continue
                seen.add(u2)
                nm = name_from_line(ln)
                if not nm:
                    # 只认紧邻的上一段非空行：往上多找会把上一份分享的名字拿来套
                    j, gaps = i - 1, 0
                    while j >= 0 and gaps < 3 and not lines[j]:
                        j -= 1
                        gaps += 1
                    if j >= 0 and lines[j] and not URL_RE.search(lines[j]):
                        cand = clean(lines[j])
                        if cand and len(cand) <= 48 and not BAD_NAME.search(cand):
                            nm = cand
                pwd = ""
                m = PWD_Q.search(u2)
                if m:
                    pwd = m.group(1)
                if not pwd:
                    m = PWD_RE.search(ln)
                    if m:
                        pwd = m.group(1)
                meta = lib.get(fid) or {}
                if not nm:
                    if k == "kdocs":
                        if "/join/" in u2:
                            nm = "共享文件夹邀请"
                        elif "/folder/" in u2:
                            nm = "班级云库文件夹"
                        elif "/space/" in u2:
                            nm = "云库空间"
                        elif "/l/" in u2:
                            nm = "金山文档 · 单份"
                        else:
                            nm = "金山文档分享"
                    else:
                        nm = kn + (("（提取码 %s）" % pwd) if pwd else "")
                items.append({
                    "name": nm or "未命名",
                    "kind": k,
                    "kindname": kn,
                    "url": u2,
                    "pwd": pwd,
                    "srcId": fid,
                    "srcName": meta.get("n") or "",
                    "srcPath": meta.get("p") or "",
                    "line": ln[:160],
                })
                per_src[fid] += 1

    # 归类：网安学习包 / 工具软件 / 网工材料 / 其他，靠名字关键词粗分
    def bucket(it):
        n = it["name"] + " " + it["srcName"]
        if re.search(r"渗透|网安|漏洞|蜜罐|HFish|安全|红队|靶场|入侵|CTF", n, re.I):
            return "sec"
        if re.search(r"python|pycharm|vmware|server|euler|eNSP|winrar|WPS|设置|工具|软件|镜像|系统", n, re.I):
            return "tool"
        if re.search(r"网络|datacom|华为|HCIP|HCIA|数通|交换|路由|网工", n, re.I):
            return "net"
        return "other"

    for it in items:
        it["cat"] = bucket(it)

    sources = []
    for fid, c in per_src.most_common():
        m = lib.get(fid) or {}
        sources.append({"id": fid, "name": m.get("n") or "", "path": m.get("p") or "", "count": c})

    stat_kind = Counter(i["kindname"] for i in items)
    stat_cat = Counter(i["cat"] for i in items)
    out = {
        "schema": "ld.cloud.links/1",
        "updated": datetime.now(TZ).strftime("%Y-%m-%d %H:%M"),
        "note": "从班级云库 460 份全文里挖出的网盘分享清单。原件在别人的盘上，"
                "存在失效可能；清单本身在站内留一份，链接与提取码照原文抄，未改动。",
        "stats": {
            "items": len(items),
            "sources": len(sources),
            "kinds": dict(stat_kind),
            "cats": dict(stat_cat),
        },
        "sources": sources,
        "items": items,
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print("cloud links:", len(items), "条 ·", len(sources), "份来源")
    for k, v in stat_kind.most_common():
        print("   ", k, v)
    for i in items[:12]:
        print("  -", i["kindname"], "|", i["name"][:34], "|", ("码 " + i["pwd"]) if i["pwd"] else "", "|", i["srcName"][:16])


if __name__ == "__main__":
    main()
