#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 data/wps/files/ 里的文档抽成纯文本，输出 data/wps/text/<id>.json 与 data/wps/text-index.json。

抽法按格式走：docx 段落+表格、pptx 每页形状、xlsx 每表逐行、pdf 逐页、纯文本直接读。
抽不出字的（扫描版 PDF、加密文档）留 ok=false 与原因，不假装读过。
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = os.path.join(ROOT, "data", "wps", "files")
TODO = os.path.join(ROOT, "data", "wps", "todo.json")
OUT = os.path.join(ROOT, "data", "wps", "text")
IDX = os.path.join(ROOT, "data", "wps", "text-index.json")

RAW_EXT = {"txt", "md", "csv", "json", "html", "htm", "py", "js", "sql", "log",
           "bat", "sh", "c", "cpp", "java", "xml", "yml", "yaml", "ini", "conf"}


def clean(s):
    s = s.replace("\r", "\n")
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def read_raw(p):
    for enc in ("utf-8-sig", "utf-8", "gb18030", "utf-16"):
        try:
            return open(p, encoding=enc).read()
        except Exception:
            continue
    return open(p, encoding="utf-8", errors="replace").read()


def do_docx(p):
    import docx
    d = docx.Document(p)
    parts = [x.text for x in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))
    return "\n".join(parts), {"paras": len(d.paragraphs), "tables": len(d.tables)}


def do_pdf(p):
    from pypdf import PdfReader
    r = PdfReader(p)
    pages = []
    for pg in r.pages:
        try:
            pages.append(pg.extract_text() or "")
        except Exception:
            pages.append("")
    return "\n".join(pages), {"pages": len(r.pages)}


def do_pptx(p):
    from pptx import Presentation
    pr = Presentation(p)
    parts = []
    for i, s in enumerate(pr.slides, 1):
        parts.append("【第 %d 页】" % i)
        for sh in s.shapes:
            if sh.has_text_frame:
                t = sh.text_frame.text.strip()
                if t:
                    parts.append(t)
            if getattr(sh, "has_table", False) and sh.has_table:
                for row in sh.table.rows:
                    parts.append(" | ".join(c.text.strip() for c in row.cells))
    return "\n".join(parts), {"slides": len(pr.slides)}


def do_xlsx(p):
    import openpyxl
    wb = openpyxl.load_workbook(p, data_only=True, read_only=True)
    parts = []
    for ws in wb.worksheets:
        parts.append("【工作表：%s】" % ws.title)
        for row in ws.iter_rows(values_only=True):
            cells = ["" if v is None else str(v) for v in row]
            if any(c.strip() for c in cells):
                parts.append(" | ".join(cells).rstrip(" |"))
    return "\n".join(parts), {"sheets": len(wb.worksheets)}


def main():
    todo = {it["id"]: it for it in json.load(open(TODO, encoding="utf-8"))["items"]}
    os.makedirs(OUT, exist_ok=True)
    index = []
    for fn in sorted(os.listdir(FILES)):
        m = re.match(r"(\d+)\.([A-Za-z0-9]+)$", fn)
        if not m:
            continue
        fid, ext = m.group(1), m.group(2).lower()
        meta = todo.get(fid, {"n": fn, "p": "", "e": ext, "topic": ""})
        p = os.path.join(FILES, fn)
        rec = {"id": fid, "n": meta["n"], "p": meta.get("p", ""), "e": ext,
               "topic": meta.get("topic", ""), "bytes": os.path.getsize(p)}
        try:
            if ext == "docx":
                text, extra = do_docx(p)
            elif ext == "pdf":
                text, extra = do_pdf(p)
            elif ext == "pptx":
                text, extra = do_pptx(p)
            elif ext == "xlsx":
                text, extra = do_xlsx(p)
            elif ext in RAW_EXT:
                text, extra = read_raw(p), {}
            elif ext in ("doc", "ppt", "xls"):
                text, extra = "", {"note": "老版 Office 二进制格式，需另转"}
            elif ext == "rtf":
                raw = read_raw(p)
                text = re.sub(r"\\'([0-9a-f]{2})", "?", raw)
                text = re.sub(r"\\[a-z]+-?\d* ?", "", text)
                text = text.replace("{", "").replace("}", "")
                extra = {}
            else:
                text, extra = "", {"note": "未支持的格式"}
            text = clean(text)
            rec.update(extra)
            rec["chars"] = len(text)
            rec["ok"] = len(text) >= 20
            if not rec["ok"] and ext == "pdf":
                rec["note"] = "PDF 抽不出文字，可能是扫描件"
            rec["head"] = text[:120].replace("\n", " ")
            json.dump({"id": fid, "n": meta["n"], "p": meta.get("p", ""), "e": ext,
                       "chars": rec["chars"], "text": text},
                      open(os.path.join(OUT, fid + ".json"), "w", encoding="utf-8"),
                      ensure_ascii=False)
        except Exception as e:
            rec["ok"] = False
            rec["chars"] = 0
            rec["note"] = type(e).__name__ + ": " + str(e)[:80]
            rec["head"] = ""
        index.append(rec)
        print("%-5s %7d  %s" % ("OK" if rec.get("ok") else "EMPTY", rec["chars"], meta["n"][:52]))

    index.sort(key=lambda r: -r["chars"])
    total_chars = sum(r["chars"] for r in index)
    json.dump({"schema": "ld.wps.text/1",
               "note": "云库文本层：每个文件的正文抽成纯文本，站点按需加载；抽不出字的保留原因",
               "updated": "2026-12-10",
               "stats": {"files": len(index), "ok": sum(1 for r in index if r.get("ok")),
                         "chars": total_chars},
               "items": index},
              open(IDX, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("合计 %d 个文件 / %d 字 / 抽出 %d" % (len(index), total_chars,
                                          sum(1 for r in index if r.get("ok"))))


if __name__ == "__main__":
    main()