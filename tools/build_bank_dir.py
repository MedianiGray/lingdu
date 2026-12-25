# -*- coding: utf-8 -*-
"""生成 /b/ 题库目录页：大分类 + 小模块 + 即时搜索（2026-12-23 重做）。
原先是一长列绿色大卡，手机上要滑很久；现在按"例/赛道"分组，组内一行一库，
顶部一个搜索框即时过滤，另起一段挂两份长文复习卷的入口。
"""
import io, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def build(ent_rows, case_txt, knowledge_stats):
    rows_by_case = {}
    for row in ent_rows:
        k, bn, n, c = row[0], row[1], row[2], row[3]
        line = row[4] if len(row) > 4 else ""
        mods = row[5] if len(row) > 5 else 0
        rows_by_case.setdefault(c or "?", []).append((k, bn, n, line, mods))

    order = [c for c in ["A", "B", "C", "D", "E", "F", "G"] if c in rows_by_case]
    for c in sorted(rows_by_case):
        if c not in order:
            order.append(c)

    total_q = sum(r[2] for r in ent_rows)
    total_b = len(ent_rows)

    ICON = {"A": "①", "B": "②", "C": "③", "D": "④", "E": "⑦", "F": "⑤", "G": "⑥"}
    SHORT = {"入党积极分子": "入党", "计算机二级": "二级", "网络赛道": "网络", "我的上传": "上传"}

    def short_name(c):
        base = case_txt.get(c, c).split("·")[-1].strip()
        return SHORT.get(base, base)

    chips = ['<button class="chip on" data-c="all">全部 <i>%d</i></button>' % total_b]
    for c in order:
        cnt = len(rows_by_case[c])
        chips.append('<button class="chip" data-c="%s">%s %s <i>%d</i></button>'
                     % (c, ICON.get(c, ""), short_name(c), cnt))
    chips_html = "".join(chips)

    groups = []
    for c in order:
        items = sorted(rows_by_case[c], key=lambda r: -r[2])
        gq = sum(r[2] for r in items)
        _mods_sum = 0
        def _li(k, bn, n, line, mods=0):
            esc = lambda x: x.replace("&", "&amp;").replace("<", "&lt;")
            return ('<li data-k="%s"><a href="%s/">' % (k, k)
                    + '<span class="t">%s</span>' % esc(bn)
                    + '<span class="meta"><b>%d</b> 题</span>' % n
                    + (('<span class="ex">%s</span>' % esc(line)) if line else "")
                    + '<span class="go">→</span></a>'
                    + (('<a class="mod" href="%s/t/">%d 个模块</a>' % (k, mods)) if mods else "")
                    + '</li>')
        lis = "".join(_li(*row) for row in items)
        groups.append(
            '<section class="grp" data-c="%s">'
            '<div class="gh"><b>%s</b><span>%d 库 · %d 题</span></div>'
            '<ul>%s</ul></section>' % (c, case_txt.get(c, c), len(items), gq, lis))
    groups_html = "".join(groups)

    rev = []
    for key, name, desc in [
        ("hist-gangyao", "《中国近现代史纲要》应知应会知识点（2026 版）", "条目型 · 逐条记忆"),
        ("mao-articles", "毛泽东著作选读（六篇）", "长文型 · 分段诵读"),
    ]:
        st = knowledge_stats.get(key) or {}
        cnt = st.get("line") or ""
        rev.append(
            '<li><a href="../m/vol-%s/">'
            '<span class="t">%s</span>'
            '<span class="meta">%s</span>'
            '<span class="go">→</span></a></li>' % (key, name, cnt or desc))
    rev_html = "".join(rev)

    tpl = io.open(os.path.join(ROOT, "site", "bank_dir.html"), encoding="utf-8").read()
    html = (tpl.replace("__CHIPS__", chips_html)
               .replace("__GROUPS__", groups_html)
               .replace("__REV__", rev_html)
               .replace("__BANKS__", str(total_b))
               .replace("__QS__", str(total_q)))
    return html


if __name__ == "__main__":
    # 单独跑：读构建后的库页目录，用于自测
    docs = os.path.join(ROOT, "docs", "b")
    rows = []
    for k in sorted(os.listdir(docs)):
        p = os.path.join(docs, k, "index.html")
        if os.path.isdir(os.path.join(docs, k)) and os.path.exists(p):
            t = io.open(p, encoding="utf-8").read()
            rows.append((k, k, 0, "A"))
    print("standalone 用法：由 build_site.py 调用")
