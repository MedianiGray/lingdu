#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""切下一批还没下到的文件（默认 40 个），供“当场签、当场下”用。"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data", "wps")
FILES = os.path.join(D, "files")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 40

need = json.load(open(os.path.join(D, "_need2.json"), encoding="utf-8"))
left = [x for x in need if not (os.path.exists(os.path.join(FILES, "%s.%s" % (x["id"], x["e"])))
                                and os.path.getsize(os.path.join(FILES, "%s.%s" % (x["id"], x["e"]))) > 400)]
batch = left[:N]
json.dump(batch, open(os.path.join(D, "_batch.json"), "w", encoding="utf-8"), ensure_ascii=False)
print("%d/%d 待下，本批 %d" % (len(left), len(need), len(batch)))