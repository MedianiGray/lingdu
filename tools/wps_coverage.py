#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""资料覆盖台账：云库里每一份文件，逐条落到“站内可读 / 抽不出字 / 非文本”三档。

判据只用事实：text-index 里 ok=true 且 chars>=20 才算“站内可读”；
PDF 抽不出字如实标“扫描件，需视觉读取”；图片/压缩包/安装包/镜像/音视频没有文字层，
如实标“非文本，站内只登记”，不假装读过。
"""
import json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data", "wps")
lib = json.load(open(os.path.join(D, "library.json"), encoding="utf-8"))
idx = {r["id"]: r for r in json.load(open(os.path.join(D, "text-index.json"), encoding="utf-8"))["items"]}

TEXT = {"docx", "doc", "xlsx", "xls", "pptx", "ppt", "potx", "ppsx", "pdf", "txt", "md",
        "html", "htm", "sql", "py", "js", "log", "bat", "rtf", "csv", "json", "xml"}
KIND = {"png": "图片", "jpg": "图片", "jpeg": "图片", "gif": "图片", "webp": "图片", "svg": "图片",
        "rar": "压缩包", "zip": "压缩包", "7z": "压缩包", "001": "压缩包", "002": "压缩包",
        "exe": "安装包", "msi": "安装包", "apk": "安装包", "vsix": "安装包",
        "vmdk": "镜像", "iso": "镜像", "img": "镜像",
        "mp4": "音视频", "avi": "音视频", "mov": "音视频", "mp3": "音视频", "mid": "音视频",
        "wav": "音视频", "mkv": "音视频"}


def ext(n):
    return n.rsplit(".", 1)[-1].lower() if "." in n else ""


files = [i for i in lib["items"] if i.get("t") != "dir"]
read, empty, binary = [], [], []
by_topic = collections.defaultdict(lambda: {"text": 0, "ok": 0, "chars": 0, "bin": 0})
for it in files:
    e = ext(it["n"])
    tp = it.get("topic") or "未标"
    r = idx.get(it["id"])
    if e in TEXT:
        by_topic[tp]["text"] += 1
        if r and r.get("ok") and r.get("chars", 0) >= 20:
            read.append({"id": it["id"], "n": it["n"], "e": e, "topic": tp, "p": it.get("p", ""),
                         "chars": r["chars"], "note": r.get("note") or ""})
            by_topic[tp]["ok"] += 1
            by_topic[tp]["chars"] += r["chars"]
        else:
            why = (r or {}).get("note") or ""
            if not why:
                if (it.get("sz") or 0) == 0:
                    why = "云端文件 0 字节，本身没有内容"
                elif e in ("docx", "pptx", "xlsx"):
                    why = "文档里只有空白段落，没有正文"
                else:
                    why = "老版 Office 二进制，本机无转换器" if e in ("doc", "ppt", "xls") else "未抽或抽不出字"
            empty.append({"id": it["id"], "n": it["n"], "e": e, "topic": tp, "p": it.get("p", ""),
                          "sz": it.get("sz", 0), "why": why})
    else:
        binary.append({"id": it["id"], "n": it["n"], "e": e, "topic": tp, "p": it.get("p", ""),
                       "sz": it.get("sz", 0), "kind": KIND.get(e, "其他")})
        by_topic[tp]["bin"] += 1

binkind = collections.Counter(b["kind"] for b in binary)
binext = collections.Counter(b["e"] for b in binary)

# 3+1（华为三门微认证 + 一个升级考）相关的资料单独拎出来结账
import re as _re


def _is31(n, topic):
    """3+1 口径：华为三门微认证 + 一个升级考，只认华为系资料，不把通用 AI/比赛材料混进来。"""
    if topic == "华为与ICT":
        return True
    if any(k in n for k in ("华为", "微认证", "数通", "HCIA", "HCIP", "HCIE")):
        return True
    return bool(_re.search(r"(?<![A-Za-z])(HCIA|HCIP|HCIE)(?![A-Za-z])", n))


cert = []
for it in files:
    e = ext(it["n"])
    n = it["n"]
    if _is31(n, it.get("topic")):
        r = idx.get(it["id"])
        okk = bool(r and r.get("ok") and r.get("chars", 0) >= 20)
        cert.append({"id": it["id"], "n": n, "e": e, "p": it.get("p", ""),
                     "topic": it.get("topic") or "未标",
                     "ok": okk, "chars": (r or {}).get("chars", 0) if okk else 0,
                     "sz": it.get("sz", 0),
                     "why": "" if okk else ((r or {}).get("note") or ("非文本，无文字层" if e not in TEXT else "抽不出字"))})
cert.sort(key=lambda x: (not x["ok"], -x["chars"]))
cert31 = {"total": len(cert), "ok": sum(1 for c in cert if c["ok"]),
          "chars": sum(c["chars"] for c in cert), "items": cert}

# 范围外的另一片：我的云文档（个人工作区），只清点、没搬，如实标注
my = os.path.join(D, "..", "_inbox", "mydocs.json")
outside = []
if os.path.exists(my):
    md = json.load(open(my, encoding="utf-8"))["items"]
    mf = [x for x in md if x[2] != "folder"]
    TEXT_SET = TEXT

    def _e(n):
        return n.rsplit(".", 1)[-1].lower() if "." in n else ""

    mt = [x for x in mf if _e(x[1]) in TEXT_SET]
    outside.append({"name": "我的云文档（个人工作区）", "files": len(mf), "dirs": len(md) - len(mf),
                    "textFiles": len(mt), "textBytes": sum((x[3] or 0) for x in mt),
                    "bytes": sum((x[3] or 0) for x in mf),
                    "note": "已清点目录，还没有逐份搬进站内；pptx/压缩包/镜像占大部分体积，要搬得先挑范围"})
out = {
    "schema": "ld.wps.coverage/1",
    "updated": "2026-12-10",
    "note": ("云库里的每一份文件都在这里有一条：有文字的抽成正文（站内直读、可全文搜），"
             "抽不出字的写明原因，图片/压缩包/安装包/镜像/音视频没有文字层，只登记不冒充已读。"
             "其中 %d 张图片还没做逐张识图，要做可另开一轮。" % len([b for b in binary if b["kind"] == "图片"])),
    "stats": {
        "files": len(files),
        "dirs": len(lib["items"]) - len(files),
        "textFiles": len(read) + len(empty),
        "textOk": len(read),
        "textEmpty": len(empty),
        "chars": sum(v["chars"] for v in by_topic.values()),
        "binary": len(binary),
        "binaryBytes": sum(b.get("sz", 0) for b in binary),
        "binaryByKind": binkind.most_common(),
        "binaryByExt": binext.most_common(12),
    },
    "byTopic": [{"topic": k, **v} for k, v in sorted(by_topic.items(), key=lambda x: -(x[1]["text"] + x[1]["bin"]))],
    "readList": sorted(read, key=lambda x: (x["topic"], -x["chars"])),
    "cert31": cert31,
    "outside": outside,
    "emptyList": sorted(empty, key=lambda x: x["topic"]),
    "binaryList": sorted(binary, key=lambda x: (x["kind"], x["topic"], x["n"])),
}
json.dump(out, open(os.path.join(D, "coverage.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))

s = out["stats"]
print("文件 %d（目录 %d）" % (s["files"], s["dirs"]))
print("文本类 %d：站内可读 %d / 抽不出 %d，共 %d 字" % (s["textFiles"], s["textOk"], s["textEmpty"], s["chars"]))
print("非文本 %d 份 / %.1f MB：%s" % (s["binary"], s["binaryBytes"] / 1e6,
                                  "，".join("%s %d" % (k, v) for k, v in s["binaryByKind"])))
for t in out["byTopic"]:
    print("  %-22s 文本 %3d 可读 %3d  非文本 %3d  %d 字" % (t["topic"], t["text"], t["ok"], t["bin"], t["chars"]))
print("3+1 相关 %d 份：可读 %d，共 %d 字" % (cert31["total"], cert31["ok"], cert31["chars"]))