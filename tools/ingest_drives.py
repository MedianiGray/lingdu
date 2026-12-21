# -*- coding: utf-8 -*-
"""把班级云库里的「网盘学习资料」「各种网络资源」「学校 FTP / VPN」三份清单，
拆成站内可点的结构化数据，并把原文各存一份（2026-12-21）

来源：WPS 云库 共享学习空间/专业学习资料 下的三份 docx，本地已抽好文本在
data/wps/text/<id>.json（id 见 SOURCES）。这里只做搬运与归类，不改原意：

  data/resources/drives.json     网盘直达（平台/链接/提取码）+ 校内入口 + 常用站点
  data/resources/raw/*.txt       三份清单原文，逐字存一份

规矩：带「加入共享文件夹」的邀请链接不公开到站上——等于把内部权限发到公网，
只在本文件里留标记 private，前端跳过。提取码照原样保留，方便直接复制。
"""
import json
import os
import re

ROOT = r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub"
TXT = os.path.join(ROOT, "data", "wps", "text")
OUTDIR = os.path.join(ROOT, "data", "resources")
RAW = os.path.join(OUTDIR, "raw")

SOURCES = [
    ("545644667604", "网盘学习资料.DOCX"),
    ("567265539081", "各种网络资源.docx"),
    ("564708945271", "【学校官方FTP仓库或者web VPN资源】.docx"),
]

URL_RE = re.compile(r"https?://[^\s，。；、）)\]]+")
CODE_RE = re.compile(r"(?:提取码|密码)[:：]?\s*([0-9A-Za-z]{4,8})")
PWD_RE = re.compile(r"[?&]pwd=([0-9A-Za-z]{4,8})")


def load(docid):
    p = os.path.join(TXT, docid + ".json")
    return json.load(open(p, encoding="utf-8"))


def title_before(text, pos):
    """链接前面那行「通过网盘分享的文件：XXX」里的 XXX；没有就取上一段可读文字。"""
    head = text[max(0, pos - 160):pos]
    m = re.search(r"分享的文件[:：]\s*([^\n]+)", head)
    if m:
        return m.group(1).strip()
    m = re.search(r"「([^」]{2,40})」", head)
    if m:
        return m.group(1).strip()
    lines = [x.strip() for x in head.split("\n") if x.strip()]
    return lines[-1][:40] if lines else ""


def platform_of(url):
    if "pan.baidu.com" in url:
        return "百度网盘"
    if "pan.quark.cn" in url:
        return "夸克网盘"
    if "aliyundrive" in url or "alipan" in url:
        return "阿里云盘"
    if "kdocs.cn" in url:
        return "金山文档"
    if "123pan" in url:
        return "123 云盘"
    if "lanzou" in url:
        return "蓝奏云"
    return ""


def main():
    os.makedirs(RAW, exist_ok=True)
    netdisk, school, misc = [], [], []
    src_meta = []
    seen = set()

    for docid, fname in SOURCES:
        d = load(docid)
        text = d.get("text", "")
        with open(os.path.join(RAW, fname.replace(".DOCX", ".txt").replace(".docx", ".txt")),
                  "w", encoding="utf-8", newline="\n") as f:
            f.write("来源：WPS 云库 · %s · %s\n字符：%s\n\n%s\n"
                    % (d.get("p", ""), d.get("n", ""), d.get("chars", ""), text))
        src_meta.append({
            "file": d.get("n"), "id": docid, "path": d.get("p"), "chars": d.get("chars"),
            "raw": "data/resources/raw/" + fname.replace(".DOCX", ".txt").replace(".docx", ".txt"),
        })

        for m in URL_RE.finditer(text):
            url = m.group(0).rstrip(".,);")
            if url in seen:
                continue
            seen.add(url)
            plat = platform_of(url)
            tail = text[m.end():m.end() + 40]
            code = ""
            cm = CODE_RE.search(tail)
            if cm:
                code = cm.group(1)
            else:
                pm = PWD_RE.search(url)
                if pm:
                    code = pm.group(1)
            name = title_before(text, m.start())

            if "kdocs.cn/join" in url:
                # 加入共享文件夹的邀请：能直接拿到别人空间权限，不公开
                misc.append({"name": "班级共享文件夹（邀请链接未公开）", "platform": "金山文档",
                             "url": "", "code": "", "private": True,
                             "note": "原文里有邀请链接，公开到站上等于把内部权限发出去；要加我单独发你。"})
                continue

            if plat:
                netdisk.append({"name": name or (plat + "分享"), "platform": plat,
                                "url": url, "code": code, "note": ""})
            elif "gxnzd" in url or url.startswith("ftp://"):
                nm = name
                if not nm or len(nm) > 30:
                    nm = "校内入口"
                school.append({"name": nm, "platform": "校内", "url": url, "code": "", "note": ""})
            else:
                misc.append({"name": name or url.split("//")[-1].split("/")[0],
                             "platform": url.split("//")[-1].split("/")[0],
                             "url": url, "code": code, "note": ""})

    # 校园那几行的名字取自页面文字，规则抽不准，按原文人工对齐一次
    FIX = {
        "https://xgxtsudent.gxnzd.com.cn/Student/Page/StudentHome.html": "智慧学工 · 学生端",
        "https://vpn.gxnzd.com.cn/login": "资源访问控制系统（VPN）",
        "https://www.gxnzd.edu.cn/": "广西农业职业技术大学官网",
        "https://bgty.gxnzd.edu.cn/": "办公 / 业务系统入口",
        "https://ssl.gxnzd.edu.cn/por/phone_index.csp": "SSL VPN · 手机版入口",
        "https://ssl.gxnzd.edu.cn/portal/#!/login": "SSL VPN 门户",
        "ftp://10.0.91.2": "FTP 仓库 · 10.0.91.2",
        "ftp://10.0.91.200": "FTP 仓库 · 10.0.91.200",
    }
    # 只有内网地址与校内业务系统才标"校内网"；校官网、邮箱公网能开，不跟着标错
    INNER_HOST = ("ftp://10.0.91", "vpn.gxnzd.edu.cn", "ssl.gxnzd.edu.cn",
                  "xgxtsudent.gxnzd", "bgty.gxnzd")
    for it in school:
        if it["url"] in FIX:
            it["name"] = FIX[it["url"]]
        hit = any(h in it["url"] for h in INNER_HOST)
        it["note"] = "只在校内网 / VPN 下可访问" if hit else ("公网可开" if "www.gxnzd.edu.cn" in it["url"] else "")

    MISC_FIX = {
        "https://mail.163.com/": ("网易邮箱", "网页版收发邮件"),
        "https://dappcdn.com/download": ("dAppCDN · 软件下载", "常用软件/工具的分发站"),
    }
    for it in misc:
        if it["url"] in MISC_FIX:
            it["name"], it["note"] = MISC_FIX[it["url"]]

    # 网盘那几包按分享 ID 对名字：原文一段挨着一段，靠"上一行"抽会串行
    NET_FIX = {
        "15ZWmLqLEeJmfXthk0CaRpA": ("渗透测试工具包", "工具包，解压即用"),
        "1VhDm4DF3oE_PuZ2zgtCdvA": ("网安零基础 190 集全套课程", "从零起步的视频课"),
        "1XziAOw49TIAvRRAyxPDo0A": ("HFish 蜜罐 · 反制溯源 · 欺骗防御", "主动防御一侧的实战包"),
        "1kK2IGiOFBTVg2Ca_nwring": ("新盟教育-博雅 · 华为 Datacom 大礼包", "对应网络赛道那几库"),
    }
    for it in netdisk:
        sid = ""
        m = re.search(r"/s/([0-9A-Za-z_\-]+)", it["url"])
        if m:
            sid = m.group(1)
        if sid in NET_FIX:
            it["name"], it["note"] = NET_FIX[sid]
        elif "pan.quark.cn" in it["url"]:
            it["name"] = "夸克分享 · 来自：分享"
            it["note"] = "原文这么写的名字，内容自己点开看"

    groups = [
        {"key": "school", "name": "学校与内网",
         "hint": "校官网、智慧学工、VPN 与 FTP 仓库；带 IP 的只能在校内网或连上 VPN 后打开。",
         "items": school},
        {"key": "misc", "name": "其他入口",
         "hint": "零散但常用的几处。",
         "items": misc},
    ]

    out = {
        "schema": "ld.res.drives/1",
        "updated": "2026-12-21",
        "note": "来源是班级云库里的三份 docx，原文各存一份在 data/resources/raw。"
                "网盘那几包由 data/resources/xpan.json 管（带逐个文件清单），这里只放校内与零散入口，不重复。"
                "邀请类链接不公开，其余链接与提取码按原文保留。",
        "stats": {"school": len(school), "misc": len(misc), "netdisk_in_xpan": len(netdisk),
                  "sources": len(src_meta)},
        "sources": src_meta,
        "groups": groups,
    }
    with open(os.path.join(OUTDIR, "drives.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    for g in groups:
        print("%-8s %d 条" % (g["name"], len(g["items"])))
        for it in g["items"]:
            print("   - %-26s %-8s %s %s" % (it["name"][:26], it["platform"], it["url"][:52], it["code"]))
    print("总:", sum(len(g["items"]) for g in groups), "条 ·",
          os.path.getsize(os.path.join(OUTDIR, "drives.json")), "字节")


if __name__ == "__main__":
    main()
