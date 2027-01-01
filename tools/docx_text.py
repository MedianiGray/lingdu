# -*- coding: utf-8 -*-
"""读 .docx 的正文行（纯标准库）：按段落切行，表格按单元格切，保留列顺序。

为什么不用 python-docx：云端没有这个包，而 docx 就是一个 zip + document.xml，
段落 <w:p>、单元格 <w:tc>、制表 <w:tab/> 三种就够还原试卷的行结构。
"""
import re
import zipfile


def lines(path):
    z = zipfile.ZipFile(path)
    x = z.read("word/document.xml").decode("utf-8")
    # 单元格边界补一个分隔符：两栏排版的选项靠它分左右，不然 A/B/C/D 会粘在一起
    x = x.replace("</w:tc>", "\t</w:tc>")
    x = re.sub(r"</w:p>", "\n", x)
    x = re.sub(r"<w:tab/>", "\t", x)
    x = re.sub(r"<w:br/>", "\n", x)
    x = re.sub(r"<[^>]+>", "", x)
    for a, b in (("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'")):
        x = x.replace(a, b)
    out = []
    for raw in x.split("\n"):
        s = raw.replace("\u00a0", " ").strip()
        if s:
            out.append(s)
    return out
