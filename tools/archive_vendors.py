# -*- coding: utf-8 -*-
"""
把三家培训机构的公开页面抓成站内独立存档：网盾、360 智榜样、众元网络。

为什么单独一份：用户口径是"我们是独立的站点，相关的资料也要独立拿一份存一份"，
外链哪天改了、墙了、要登录了，站里得还有当时看到的东西。

输出：
  data/vendors/vendors.json     三家的站点清单 + 摘要 + 原文指路
  data/vendors/raw/<key>-<n>.html   整页原文（含页头注释写明来源与抓取时间）
  data/vendors/raw/<key>-<n>.txt    抽出来的正文纯文本（站内直接读）

抓不动的：写 failed + reason，若本地已有旧文件则回填（old 机制），不编内容。
"""
import io
import json
import os
import re
import ssl
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "data", "vendors")
RAW_DIR = os.path.join(OUT_DIR, "raw")
os.makedirs(RAW_DIR, exist_ok=True)

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

TODAY = "2026-12-22"

# 已经抓过的原文（网盾那几份在 data/security/raw 里），这里只登记，不重复抓
OLD_RAW = {
    "https://www.wangdun.cn/": ("data/security/raw/wangdun-home.html", "浏览器抓的整页"),
    "http://111.170.148.174:12345/dagang.html": ("data/security/raw/dagang.html", "课程大纲整页"),
    "https://study.wangdun.cn/": ("data/security/raw/study-index.html", "学习平台首页"),
}

# 脚本抓不到的：前端渲染的空壳（360 两家）与 EdgeOne 机器人挑战（51CTO），
# 已用内置浏览器打开取正文，落在 raw/br-*.txt。这里登记，正文以它为准。
BROWSER = {
    "https://study.360.net/": "data/vendors/raw/br-360-isc.txt",
    "https://zhongce.360.net/": "data/vendors/raw/br-360-zhongce.txt",
    "https://edu.51cto.com/partner/view/id-503.html": "data/vendors/raw/br-zhongyuan-51cto.txt",
}

VENDORS = [
    {
        "key": "wangdun",
        "name": "网盾科技",
        "kind": "网络安全培训",
        "home": "https://www.wangdun.cn/",
        "intro": "武汉网盾科技，网络安全培训与服务；全栈 AI 渗透班 V7.0 的课程大纲就挂在它自建服务器上。",
        "sites": [
            ("官网首页", "https://www.wangdun.cn/", "品牌与业务介绍"),
            ("学习平台", "https://study.wangdun.cn/", "课程与注册入口"),
            ("课程大纲 · 全栈 AI 渗透班 V7.0", "http://111.170.148.174:12345/dagang.html", "8 阶段 / 17 模块 / 2369 知识点"),
            ("大纲数据源", "http://111.170.148.174:12345/assets/data.js", "window.COURSE_DATA 原始数据"),
        ],
        "todo": "注册链接带 token，站上不公开；要报名自己走平台注册。",
    },
    {
        "key": "360",
        "name": "360 智榜样",
        "kind": "网络安全培训",
        "home": "https://study.360.net/",
        "intro": "360 数字安全集团与湖南智榜样教育合办的网安学习中心；ISC.AI 学苑是它的公开课平台，另有 360 众测做漏洞赏金。",
        "sites": [
            ("ISC.AI 学苑", "https://study.360.net/", "公开课、专题课与认证课"),
            ("360 众测", "https://zhongce.360.net/", "漏洞赏金与项目靶场"),
            ("安全 KER 社区", "https://www.anquanke.com/", "360 系的安全资讯与知识库"),
        ],
        "todo": "飞书 wiki「360 智榜样安全学习资料」要登录才能看，站上只记地址不放内容。",
    },
    {
        "key": "zhongyuan",
        "name": "众元网络",
        "kind": "网络工程 / 数通培训",
        "home": "http://www.zhynet.net/",
        "intro": "长沙众元网络（众元教育），2014 年起做数据通信、网络安全、大数据培训；H3C、深信服、锐捷认证与华为数通是主线，华中区锐捷授权培训。",
        "sites": [
            ("课程介绍 · 总览", "http://www.zhynet.net/portal.php?catid=1&mod=list", "五类课程一页看全"),
            ("网络工程师班", "http://www.zhynet.net/portal.php?mod=view&aid=8", "数通主线，H3C/华为方向"),
            ("网络安全", "http://www.zhynet.net/portal.php?mod=view&aid=1", "安全课程体系"),
            ("云计算架构师班", "http://www.zhynet.net/portal.php?mod=view&aid=7", "云方向课程"),
            ("大数据工程师班", "http://www.zhynet.net/portal.php?mod=view&aid=6", "大数据方向课程"),
            ("新华三认证", "http://www.zhynet.net/portal.php?mod=view&aid=3", "H3C 认证培训"),
            ("锐捷认证", "http://www.zhynet.net/portal.php?mod=view&aid=5", "华中区锐捷授权培训"),
            ("深信服认证", "http://www.zhynet.net/portal.php?mod=view&aid=4", "安全厂商认证"),
            ("讲师 · 唐哥", "http://www.zhynet.net/forum.php?mod=viewthread&tid=13", "华为数通 HCIE No.6030"),
            ("51CTO 合作页", "https://edu.51cto.com/partner/view/id-503.html", "机构简介与在售课程"),
            ("B 站 · 众元网工学习站", "https://www.bilibili.com/video/BV1T4wkzXEzb/", "公开课切片，机构号「众元网工学习站」"),
        ],
        "todo": "主站 zhynet.net 无 www 时连接超时，带 www 与 portal/forum 路径可用。",
    },
]


def fetch(url):
    rq = urllib.request.Request(url, headers=UA)
    r = urllib.request.urlopen(rq, timeout=25, context=CTX)
    raw = r.read()
    enc = (r.headers.get("Content-Encoding") or "").lower()
    if "gzip" in enc:
        import gzip
        raw = gzip.decompress(raw)
    elif "deflate" in enc:
        import zlib
        try:
            raw = zlib.decompress(raw)
        except zlib.error:
            raw = zlib.decompress(raw, -zlib.MAX_WBITS)
    ctype = r.headers.get("Content-Type", "")
    charset = "utf-8"
    m = re.search(r"charset=([\w-]+)", ctype, re.I)
    if m:
        charset = m.group(1)
    else:
        m2 = re.search(rb'charset=["\']?([\w-]+)', raw[:3000], re.I)
        if m2:
            charset = m2.group(1).decode("ascii", "ignore")
    try:
        text = raw.decode(charset, "ignore")
    except LookupError:
        text = raw.decode("utf-8", "ignore")
    return r.status, r.geturl(), text


def strip_html(html):
    s = re.sub(r"(?is)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", html)
    s = re.sub(r"(?is)<(header|nav|footer|aside)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?is)<!--.*?-->", " ", s)
    s = re.sub(r"(?i)<br\s*/?>", "\n", s)
    s = re.sub(r"(?i)</(p|div|li|h[1-6]|tr|section)>", "\n", s)
    s = re.sub(r"(?s)<[^>]+>", " ", s)
    s = (s.replace("&nbsp;", " ").replace("&amp;", "&").replace("&lt;", "<")
          .replace("&gt;", ">").replace("&quot;", '"').replace("&#39;", "'"))
    s = re.sub(r"[ \t\u3000]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


def read_clean(body, n=900):
    """导航条、登录提示、菜单这些碎片行先去一遍，摘要从有信息量的段落开始。
    正文段落通常一行 40 字以上，菜单和按钮几乎都很短：先只留长行，不够再放宽。"""
    lines = [ln.strip() for ln in body.split("\n") if ln.strip()]
    long_lines = [ln for ln in lines if len(ln) >= 40]
    keep = long_lines if sum(len(x) for x in long_lines) >= 260 else [x for x in lines if len(x) >= 12]
    return ("\n".join(keep))[:n]


def meta(html):
    def g(pat):
        m = re.search(pat, html, re.I | re.S)
        return re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
    title = g(r"<title[^>]*>(.*?)</title>")
    desc = g(r'<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']')
    if not desc:
        desc = g(r'<meta[^>]+content=["\'](.*?)["\'][^>]+name=["\']description["\']')
    return title, desc


def slug(url, i):
    host = re.sub(r"^https?://", "", url).split("/")[0]
    host = host.replace("www.", "").replace(".", "-")
    return "%02d-%s" % (i, host)


def main():
    # 每次重跑先把上一轮脚本抓的文件清掉（浏览器补抓的 br-*.txt 保留）
    for fn in os.listdir(RAW_DIR):
        if not fn.startswith("br-"):
            try:
                os.remove(os.path.join(RAW_DIR, fn))
            except OSError:
                pass
    out = {"schema": "ld.vendor/1", "updated": TODAY,
           "note": "三家机构的公开页面各存一份在 data/vendors/raw，站内直接可读；"
                   "要登录或带 token 的入口只登记地址，不放内容。",
           "vendors": []}

    stats = {"sites": 0, "ok": 0, "fail": 0, "reuse": 0}

    for v in VENDORS:
        sites = []
        for i, (nm, url, tag) in enumerate(v["sites"], 1):
            rec = {"name": nm, "url": url, "tag": tag, "fetched": "", "ok": False,
                   "title": "", "desc": "", "brief": "", "bytes": 0,
                   "raw": "", "text": "", "reason": ""}
            # 早前抓过的，直接复用原文，不再打一遍
            if url in OLD_RAW:
                rel, why = OLD_RAW[url]
                p = os.path.join(ROOT, rel.replace("/", os.sep))
                if os.path.exists(p):
                    txt = io.open(p, encoding="utf-8", errors="ignore").read()
                    t, d = meta(txt)
                    rec.update(fetched=TODAY, ok=True, title=t or nm, desc=d,
                               brief=read_clean(strip_html(txt)), bytes=len(txt.encode("utf-8")),
                               raw=rel, reason="复用：" + why)
                    stats["reuse"] += 1
                    stats["sites"] += 1
                    stats["ok"] += 1
                    sites.append(rec)
                    continue
            try:
                code, final, html = fetch(url)
                rel = "data/vendors/raw/" + slug(final, i) + ".html"
                t, d = meta(html)
                body = strip_html(html)
                rec.update(fetched=TODAY, ok=True, title=t or nm, desc=d,
                           brief=read_clean(body), bytes=len(html.encode("utf-8")), raw=rel)
                # 原文落盘：加一行页头注释，标明来源与时间
                with io.open(os.path.join(ROOT, rel.replace("/", os.sep)), "w",
                             encoding="utf-8", newline="\n") as f:
                    f.write("<!-- source: %s\n     fetched: %s  status: %s\n     size: %d bytes\n-->\n"
                            % (url, TODAY, code, len(html.encode("utf-8"))))
                    f.write(html)
                trel = rel[:-5] + ".txt"
                with io.open(os.path.join(ROOT, trel.replace("/", os.sep)), "w",
                             encoding="utf-8", newline="\n") as f:
                    f.write("# %s\n# 来源 %s · 抓取 %s\n\n" % (t or nm, url, TODAY))
                    f.write(read_clean(body, 20000))
                rec["text"] = trel
                stats["ok"] += 1
            except Exception as e:
                rec.update(ok=False, reason="%s: %s" % (type(e).__name__, str(e)[:80]))
                stats["fail"] += 1
            # 浏览器补抓的正文优先（脚本拿到的是空壳/挑战页）
            bp = BROWSER.get(url)
            if bp:
                abp = os.path.join(ROOT, bp.replace("/", os.sep))
                if os.path.exists(abp):
                    bt = io.open(abp, encoding="utf-8", errors="ignore").read()
                    body = re.sub(r"(?m)^#.*$", "", bt).strip()
                    first = re.search(r"(?m)^#\s*(.+)$", bt)
                    rec.update(ok=True, bytes=len(bt.encode("utf-8")), raw=bp, text=bp,
                               title=(first.group(1).strip() if first else rec["title"]),
                               brief=re.sub(r"\s+", " ", body)[:900],
                               reason=(rec["reason"] + " · " if rec["reason"] else "") + "浏览器补抓正文")
                    if not rec["fetched"]:
                        rec["fetched"] = TODAY
                    if not rec["ok"]:
                        stats["ok"] += 1
                        stats["fail"] = max(0, stats["fail"] - 1)
            stats["sites"] += 1
            sites.append(rec)
            print(("  OK  " if rec["ok"] else "  FAIL") + "  " + nm + "  " + (rec["reason"] or "")[:60])

        out["vendors"].append({k: v[k] for k in ("key", "name", "kind", "home", "intro", "todo")}
                              | {"sites": sites,
                                 "ok": sum(1 for s in sites if s["ok"]),
                                 "total": len(sites)})

    out["stats"] = stats
    p = os.path.join(OUT_DIR, "vendors.json")
    with io.open(p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("vendors:", stats, "->", len(io.open(p, encoding="utf-8").read().encode("utf-8")), "bytes")


if __name__ == "__main__":
    main()
