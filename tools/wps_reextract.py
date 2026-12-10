#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""单独重抽某几个文件，并回写 text-index.json（不重跑全量，避免重复 OCR）。"""
import json, os, sys, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import importlib.util

spec = importlib.util.spec_from_file_location("wx", os.path.join(ROOT, "tools", "wps_extract.py"))
wx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wx)

FILES = os.path.join(ROOT, "data", "wps", "files")
OUT = os.path.join(ROOT, "data", "wps", "text")
IDX = os.path.join(ROOT, "data", "wps", "text-index.json")


def extract_one(fid):
    cand = [f for f in os.listdir(FILES) if f.startswith(fid + ".")]
    if not cand:
        return None
    fn = cand[0]
    ext = fn.rsplit(".", 1)[1].lower()
    p = os.path.join(FILES, fn)
    real = wx.sniff(p, ext)
    if real == "docx":
        text, extra = wx.do_docx(p)
    elif real == "pdf":
        text, extra = wx.do_pdf(p)
    elif real in ("pptx", "potx", "ppsx"):
        text, extra = wx.do_pptx(p)
    elif real == "xlsx":
        text, extra = wx.do_xlsx(p)
    elif real in wx.RAW_EXT:
        text, extra = wx.read_raw(p), {}
    elif real in ("doc", "ppt", "xls"):
        text, extra = wx.do_legacy(p)
    else:
        text, extra = "", {"note": "未支持的格式"}
    text = wx.clean(text)
    if len(text) < 20 and real in ("pdf", "docx", "pptx"):
        t2, e2 = (wx.ocr_pdf(p) if real == "pdf" else wx.ocr_office_media(p))
        if len(wx.clean(t2)) >= 20:
            text, extra = wx.clean(t2), dict(extra, **e2)
            extra["note"] = "没有文字层，逐页/逐图 OCR 取字（可能有识别误差）"
    return {"file": fn, "ext": ext, "text": text, "extra": extra}


def main(ids):
    idx = json.load(open(IDX, encoding="utf-8"))
    by_id = {it["id"]: it for it in idx["items"]}
    for fid in ids:
        r = extract_one(fid)
        if not r:
            print("MISS", fid)
            continue
        json.dump({"id": fid, "n": by_id.get(fid, {}).get("n", r["file"]),
                   "p": by_id.get(fid, {}).get("p", ""), "e": r["ext"],
                   "chars": len(r["text"]), "text": r["text"]},
                  open(os.path.join(OUT, fid + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
        rec = by_id.get(fid) or {"id": fid, "n": r["file"], "p": "", "e": r["ext"],
                                 "topic": "", "bytes": os.path.getsize(os.path.join(FILES, r["file"]))}
        rec.pop("note", None)
        rec.update(r["extra"])
        rec["chars"] = len(r["text"])
        rec["ok"] = len(r["text"]) >= 20
        rec["head"] = r["text"][:120].replace("\n", " ")
        if fid not in by_id:
            idx["items"].append(rec)
        print("%-5s %7d %s" % ("OK" if rec["ok"] else "EMPTY", rec["chars"], rec["n"][:50]),
              rec.get("note", ""))
    idx["items"].sort(key=lambda r: -r["chars"])
    idx["stats"] = {"files": len(idx["items"]), "ok": sum(1 for r in idx["items"] if r.get("ok")),
                    "chars": sum(r["chars"] for r in idx["items"])}
    json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("合计", idx["stats"])


if __name__ == "__main__":
    main(sys.argv[1:])