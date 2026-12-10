#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""核账：云库里每一个文件，站内到底有没有“正文”。

只做核对，不改任何东西。输出三张清单：
1) 可抽正文的扩展名里，还没有正文的（这些现在等于只有链接）
2) 本来就不是文本的（图片/压缩包/安装包/音频），站内不可能有正文，只能登记
3) 已有正文的，按主题统计字数

判据：data/wps/text/<id>.json 存在且 ok=true 且 text 非空 → 算“站内可读”。
"""
import json, os, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data", "wps")
lib = json.load(open(os.path.join(D, "library.json"), encoding="utf-8"))
idx = json.load(open(os.path.join(D, "text-index.json"), encoding="utf-8"))
have = {r["id"]: r for r in idx["items"]}

TEXT_EXT = {"docx", "doc", "xlsx", "xls", "pptx", "ppt", "pdf", "txt", "md", "html", "htm",
            "sql", "py", "js", "log", "bat", "rtf", "csv", "json", "xml", "ini", "cfg", "sh"}
BIN_EXT = {"jpg", "jpeg", "png", "gif", "bmp", "webp", "rar", "zip", "7z", "vmdk", "iso", "exe",
           "msi", "mp3", "mid", "wav", "mp4", "avi", "apk", "vsix", "bin", "img"}

files = [it for it in lib["items"] if it.get("t") != "dir"]
miss, binf, ok = [], [], []
for it in files:
    e = (it.get("e") or it["n"].split(".")[-1]).lower().lstrip(".")
    r = have.get(it["id"])
    if r and r.get("ok") and r.get("chars"):
        ok.append(it); continue
    if e in TEXT_EXT:
        miss.append((it, r))
    elif e in BIN_EXT:
        binf.append(it)
    else:
        miss.append((it, r))   # 认不出扩展名的也当待办，别默认放过

print("云库文件总数 %d" % len(files))
print("站内有正文 %d 份 / %d 字" % (len(ok), sum(have[i["id"]]["chars"] for i in ok)))
print("有正文但抽不出字 %d 份" % sum(1 for i in ok if not have[i["id"]].get("ok")))
print("文本类还没正文 %d 份" % len(miss))
print("非文本、只能登记 %d 份" % len(binf))
print()
print("—— 文本类待补（按主题 x 扩展名）——")
c = collections.Counter((it.get("topic") or "未标") + " | " + (it.get("e") or "?") for it, _ in miss)
for k, v in c.most_common():
    print("  %-28s %d" % (k, v))
print()
print("—— 非文本存量（按扩展名）——")
c2 = collections.Counter((it.get("e") or "?").lower() for it in binf)
print("  ", dict(c2.most_common()))
print()
tl = collections.Counter()
for it in ok:
    tl[it.get("topic") or "未标"] += 1
print("—— 已有正文按主题 ——")
for k, v in tl.most_common():
    print("  %-24s %d 份" % (k, v))

json.dump({"missing": [{"id": it["id"], "n": it["n"], "p": it.get("p"), "e": it.get("e"),
                        "topic": it.get("topic"), "bytes": it.get("b"),
                        "why": (r or {}).get("note", "未抽")} for it, r in miss]},
          open(os.path.join(D, "audit-missing.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n待补清单写入 data/wps/audit-missing.json")