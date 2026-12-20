# -*- coding: utf-8 -*-
"""把一套题按「每块若干题」合并成块口播稿（受 120 秒上限约束）。

用法：python tools/make_tts_blocks.py data/sets/basesw.json out.json --max 330
输出：[{group:1, from:1, to:5, chars:312, text:"..."}]
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_tts_script import utter  # noqa: E402


def main():
    src, dst = sys.argv[1], sys.argv[2]
    cap = 330
    if "--max" in sys.argv:
        cap = int(sys.argv[sys.argv.index("--max") + 1])
    data = json.load(open(src, encoding="utf-8"))
    qs = sorted(data.get("questions") or [], key=lambda q: int(q.get("no") or 0))
    blocks, buf, frm, last = [], [], None, None
    def flush():
        if not buf:
            return
        blocks.append({
            "group": len(blocks) + 1,
            "from": frm,
            "to": last,
            "chars": len("".join(buf)),
            "text": "".join(buf),
        })
        buf.clear()
    for q in qs:
        t = utter(q)
        no = int(q.get("no") or 0)
        if buf and (len("".join(buf)) + len(t) > cap):
            flush()
        if not buf:
            frm = no
        buf.append(t)
        last = no
    flush()
    json.dump(blocks, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    chars = sum(b["chars"] for b in blocks)
    print("blocks=%d questions=%d chars=%d maxchars=%d" %
          (len(blocks), len(qs), chars, max(b["chars"] for b in blocks)))
    for b in blocks[:2]:
        print(b["group"], b["from"], "-", b["to"], b["chars"], "字")


if __name__ == "__main__":
    main()
