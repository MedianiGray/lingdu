#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把某个 docx/pptx 里的内嵌图片全部 OCR（不设上限），结果回写 text/<id>.json 并更新索引。
用法：python -X utf8 tools/wps_ocr_docx.py 545148750371
"""
import json, os, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import importlib.util

spec = importlib.util.spec_from_file_location("wx", os.path.join(ROOT, "tools", "wps_extract.py"))
wx = importlib.util.module_from_spec(spec)
spec.loader.exec_module(wx)

FILES = os.path.join(ROOT, "data", "wps", "files")
OUT = os.path.join(ROOT, "data", "wps", "text")
IDX = os.path.join(ROOT, "data", "wps", "text-index.json")


def main(fid):
    fn = [f for f in os.listdir(FILES) if f.startswith(fid + ".")][0]
    p = os.path.join(FILES, fn)
    parts = []
    with zipfile.ZipFile(p) as z:
        media = [x for x in z.namelist()
                 if x.startswith(("word/media/", "ppt/media/")) and x.lower().endswith((".png", ".jpg", ".jpeg", ".bmp"))]
        print("media", len(media), flush=True)
        for i, m in enumerate(media, 1):
            try:
                t = wx.ocr_image(z.read(m))
            except Exception:
                t = ""
            if t.strip():
                parts.append("【图 %d：%s】\n%s" % (i, m.split("/")[-1], t.strip()))
            if i % 25 == 0:
                print("  %d/%d 累计 %d 字" % (i, len(media), sum(len(x) for x in parts)), flush=True)
    text = wx.clean("\n".join(parts))
    json.dump({"id": fid, "n": fn, "p": "", "e": fn.rsplit(".", 1)[1],
               "chars": len(text), "text": text},
              open(os.path.join(OUT, fid + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    idx = json.load(open(IDX, encoding="utf-8"))
    for it in idx["items"]:
        if it["id"] == fid:
            it["chars"] = len(text)
            it["ok"] = len(text) >= 20
            it["head"] = text[:120].replace("\n", " ")
            it["note"] = "全文为图片版，逐图 OCR 取字（%d 张，可能有识别误差）" % len(media)
            it.pop("media_skipped", None)
    idx["items"].sort(key=lambda r: -r["chars"])
    idx["stats"] = {"files": len(idx["items"]), "ok": sum(1 for r in idx["items"] if r.get("ok")),
                    "chars": sum(r["chars"] for r in idx["items"])}
    json.dump(idx, open(IDX, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("done chars", len(text), "stats", idx["stats"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1])