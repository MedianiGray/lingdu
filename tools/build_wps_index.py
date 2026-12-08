#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 WPS【班级云库】抓取结果（raw-nodes.jsonl）整理成站内可用的 library.json。

只收「资料」：班级云库里真正对学习有用的部分（专业学习资料 / 比赛 / 软件 / 题库 / 课件）。
班务、通知、名单、花名册、作业提交、私人权限夹一律不进索引，避免公开站点暴露同学信息。

输入：data/wps/raw-nodes.jsonl   每行 {id,name,path,type,ext,depth}
输出：data/wps/library.json       schema tkh.wps/2
"""
import json, os, re, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "wps", "raw-nodes.jsonl")
DST = os.path.join(ROOT, "data", "wps", "library.json")

GID = "688243159"
ROOT_FOLDER = "2639184363"
ROOT_ID = "529023924204"
SHARE = "【班级云库共享学习空间】广西农职大网络工程技术（本）2502班（便利作业上传，支持独立文件夹自定义权限）"

# 只索引这一棵子树
ALLOW_PREFIX = "共享学习空间/专业学习资料"
# 子树里也不要的目录（练习/活动素材，不是资料）
BLOCK_SEGS = {"练习WPS", "三下乡"}
# 文件名命中即丢弃（个人信息 / 班级事务）
BLOCK_NAME_RE = re.compile(
    r"花名册|名单|学号|统计表|分工|报名|签到|成绩|通讯录|身份证|考勤|班45文件夹|作业提交"
)

RENAME = {
    "班级云库": "",
    SHARE: "共享学习空间",
    "【独立私人别墅】班级同学的独立权限文件夹": "独立权限文件夹",
    "【共享社区】上传作业文件夹": "共享社区",
    "Guangxi Agricultural Vocational and Technical University 学委の校务": "学委の校务",
}

EXT_LABEL = {
    "wps": "文档", "et": "表格", "wpp": "演示", "pdf": "PDF",
    "archive": "压缩包", "text": "文本", "video": "视频",
    "unknown": "其他", "": "其他",
}


def norm_path(path):
    parts = []
    for seg in (path or "").split("/"):
        seg = RENAME.get(seg, seg)
        if seg:
            parts.append(seg)
    return parts


def keep(row):
    parts = norm_path(row["path"])
    p = "/".join(parts)
    if p != ALLOW_PREFIX and not p.startswith(ALLOW_PREFIX + "/"):
        return False
    if any(seg in BLOCK_SEGS for seg in parts + [row["name"]]):
        return False
    if BLOCK_NAME_RE.search(row["name"] or ""):
        return False
    return True


def main():
    rows = []
    seen = set()
    total_raw = 0
    with open(SRC, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            r = json.loads(line)
            total_raw += 1
            if not keep(r):
                continue
            key = ("/".join(norm_path(r["path"])), r["name"], r["type"])
            if key in seen:
                continue
            seen.add(key)
            rows.append(r)

    # 目录 id 索引：路径 -> 目录 id
    dir_id = {}
    for r in rows:
        if r["type"] == "dir":
            dir_id[tuple(norm_path(r["path"]) + [r["name"]])] = r["id"]

    items = []
    for r in rows:
        parts = norm_path(r["path"])
        if r["type"] == "dir":
            fid = r["id"]
        else:
            fid = dir_id.get(tuple(parts))
            i = len(parts) - 1
            while not fid and i >= 0:
                fid = dir_id.get(tuple(parts[: i + 1]))
                i -= 1
            if not fid:
                fid = ROOT_ID
        url = "https://www.kdocs.cn/space/%s/%s/%s" % (GID, ROOT_FOLDER, fid) if fid else ""
        items.append({
            "id": r["id"],
            "n": r["name"],
            "p": "/".join(parts),
            "t": r["type"],
            "e": EXT_LABEL.get(r.get("ext", ""), "其他") if r["type"] == "file" else "目录",
            "d": len(parts) + 1,
            "u": url,
        })

    dirs = [i for i in items if i["t"] == "dir"]
    files = [i for i in items if i["t"] == "file"]
    by_ext = collections.Counter(i["e"] for i in files)
    by_sub = collections.Counter(
        "/".join(i["p"].split("/")[2:3]) or "根层" for i in items
    )

    items.sort(key=lambda i: (0 if i["t"] == "dir" else 1, i["p"], i["n"]))

    out = {
        "schema": "tkh.wps/2",
        "source": "WPS 365 · 【班级云库】· 专业学习资料",
        "note": "只收资料类内容；班务、通知、名单、花名册、作业提交、私人权限夹不入索引",
        "root": "https://www.kdocs.cn/space/%s/%s/529023924204" % (GID, ROOT_FOLDER),
        "updated": "2026-12-08",
        "stats": {
            "dirs": len(dirs),
            "files": len(files),
            "total": len(items),
            "byExt": dict(by_ext.most_common()),
            "bySub": dict(by_sub.most_common()),
            "depth": max((i["d"] for i in items), default=0),
            "scanned": total_raw,
        },
        "items": items,
    }
    os.makedirs(os.path.dirname(DST), exist_ok=True)
    with open(DST, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print("wps:", out["stats"])
    miss = [i["n"] for i in items if not i["u"]]
    print("无链接条目:", len(miss), miss[:5])


if __name__ == "__main__":
    main()