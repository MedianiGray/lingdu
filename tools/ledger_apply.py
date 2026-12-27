# -*- coding: utf-8 -*-
"""把账本值回灌到展示层（2026-12-27）。

配合 ledger.py：ledger 负责「算出真值 + 记下谁写错了」，本脚本负责「把写错的改成真值」。

改的对象（幂等，可反复跑）：
  site/index.template.html   首页模板：meta、四张统计卡、正文里的例数题数
  docs/index.html            首页产物（构建前先改模板，构建后再补一遍）
  docs/b/<库>/index.html     23 个库页：同样四张卡与 meta（这些页没有生成器，是复制出来的）
  README.md                  例表下面的合计句

不动 .bak-* 备份文件。

跑法：python3 -X utf8 tools/ledger_apply.py
      build_site.py 会自己调它，平时不用单独跑。
"""
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import ledger  # noqa: E402


CN_NUM = {1: "一", 2: "二", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七",
          8: "八", 9: "九", 10: "十"}


def _read(p):
    """读全文，返回 (文本, 是否 CRLF)。CRLF 必须原样写回，否则整文件 diff 全是假变化。"""
    try:
        b = io.open(p, "rb").read()
    except Exception:
        return None, False
    crlf = b"\r\n" in b
    return b.decode("utf-8-sig" if b[:3] == b"\xef\xbb\xbf" else "utf-8"), crlf


def _write(p, s, crlf=False):
    if crlf:
        s = re.sub(r"\r?\n", "\r\n", s)
    io.open(p, "w", encoding="utf-8", newline="").write(s)


def fix_html(s, m):
    """把一页 HTML 里的数字对齐账本。只动「结构性位置」，不做全文替换。"""
    n0 = s

    # 1) 未填的占位符
    s = s.replace("__TOTAL__", str(m["bank_total"]))
    s = s.replace("__LIBS__", str(m["bank_libs"]))

    # 2) meta / 正文里的「N例(共) N题」「N例 · N题」
    cn = CN_NUM.get(m["cases"], str(m["cases"]))
    s = re.sub(r"([五六七八九十])例\s*共?\s*[0-9]{3,5}\s*题",
               lambda _x: "%s例共 %d 题" % (cn, m["bank_total"]), s)
    s = re.sub(r"([五六七八九十])例\s*·\s*[0-9]{3,5}\s*题",
               lambda _x: "%s例 · %d 题" % (cn, m["bank_total"]), s)

    # 2b) 顶栏版本行：库页与首页模板里还留着 __SIX__ 原样（「六例 · __SIX__ 题」）
    s = re.sub(r"([五六七八九十])例\s*·\s*__SIX__\s*题",
               lambda _x: "%s例 · %d 题" % (cn, m["bank_total"]), s)
    s = s.replace("__SIX__", str(m["bank_total"]))

    # 3) 题库统计卡：题量 + 库数
    s = re.sub(r'(<b id="hQ"[^>]*>)[0-9]+(</b><span>题 · )[0-9]+( 个库)',
               lambda _x: "%s%d%s%d%s" % (_x.group(1), m["bank_total"], _x.group(2),
                                          m["bank_libs"], _x.group(3)), s)

    # 4) 知识卷卡：925 题 · 181 节
    s = re.sub(r'(<b>)[0-9]{2,4}(</b><span>题 · )[0-9]{2,4}( 节)',
               lambda _x: "%s%d%s%d%s" % (_x.group(1), m["passage_q"], _x.group(2),
                                          m["passage_sec"], _x.group(3)), s)

    # 5) 大纲卡：原来写「2369 知识点 · 8 阶段」，那是外部课程大纲的数，改成站内可勾的条数
    s = re.sub(r'<b>[0-9]{3,4}</b><span>知识点 · [0-9]{1,2} 阶段</span>',
               lambda _x: "<b>%d</b><span>条大纲 · %d 卷</span>" % (m["syl_items"], m["syl_vols"]),
               s)
    s = re.sub(r'<small>网安大纲可勾进度</small>', '<small>三卷大纲可勾进度</small>', s)
    s = re.sub(r"[0-9]{3,4} 个知识点，排成 [0-9]{1,2} 个阶段走",
               lambda _x: "%d 条大纲条目，分 %d 卷走" % (m["syl_items"], m["syl_vols"]), s)

    # 6) 虚练卡：73 关 · 4 个终端 → 真关数 · 真模式数
    s = re.sub(r'(<b id="hLab"[^>]*>)[0-9]+(</b><span>关 · )[0-9]+( 个终端</span>'
               r'<small>)[^<]*(</small>)',
               lambda _x: "%s%d%s%d%sLinux / Python / VRP%s"
               % (_x.group(1), m["lab_levels"], _x.group(2), m["lab_modes"],
                  _x.group(3), _x.group(4)), s)

    return s, (s != n0)


def fix_readme(s, m):
    n0 = s
    cn = CN_NUM.get(m["cases"], str(m["cases"]))
    # 一条规则吃干净：例数 + 合计题数 + 括号里的分项说明 + 句末标点
    s = re.sub(r"[五六七八九十]例合计\s*[0-9]{3,5}\s*题(（[^）]*）)?。?",
               lambda _x: "%s例合计 %d 题（各例子库逐库列在前面）。" % (cn, m["bank_total"]), s)
    return s, (s != n0)


def main():
    m, _libs, _lab, _syl = ledger.measure()

    targets = []
    tpl = os.path.join(ROOT, "site", "index.template.html")
    if os.path.exists(tpl):
        targets.append(tpl)
    idx = os.path.join(ROOT, "docs", "index.html")
    if os.path.exists(idx):
        targets.append(idx)
    bdir = os.path.join(ROOT, "docs", "b")
    if os.path.isdir(bdir):
        for d in sorted(os.listdir(bdir)):
            p = os.path.join(bdir, d, "index.html")
            if os.path.exists(p):
                targets.append(p)

    changed = []
    for p in targets:
        s, crlf = _read(p)
        if s is None:
            continue
        s2, ch = fix_html(s, m)
        if ch:
            _write(p, s2, crlf)
            changed.append(os.path.relpath(p, ROOT))

    rp = os.path.join(ROOT, "README.md")
    s, crlf = _read(rp)
    if s is not None:
        s2, ch = fix_readme(s, m)
        if ch:
            _write(rp, s2, crlf)
            changed.append("README.md")

    print("账本回灌：改了 %d 个文件" % len(changed))
    for c in changed[:30]:
        print("  ", c)
    return m, changed


if __name__ == "__main__":
    main()
