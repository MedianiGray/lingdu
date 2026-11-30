#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把模板、引擎、题库数据合成单文件站点 docs/index.html。"""
import json, os, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tpl = open(os.path.join(ROOT, "site", "index.template.html"), encoding="utf-8").read().lstrip("\ufeff")
app = open(os.path.join(ROOT, "site", "app.js"), encoding="utf-8").read()
data = open(os.path.join(ROOT, "data", "questions.json"), encoding="utf-8").read()

if "</script" in app:
    raise SystemExit("app.js 含有 </script，不能内联")
payload = json.loads(data)  # 校验

cloud_path = os.path.join(ROOT, "data", "cloud-space.json")
if os.path.exists(cloud_path):
    payload["cloud"] = json.load(open(cloud_path, encoding="utf-8"))
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))

html = tpl.replace("__BANK_DATA__", data).replace("__APP_JS__", app).replace("__BUILD_DATE__", datetime.date.today().isoformat())
out = os.path.join(ROOT, "docs", "index.html")
open(out, "w", encoding="utf-8", newline="\n").write(html)
print("bytes:", os.path.getsize(out), "questions:", len(json.loads(data)["questions"]))
