#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""动效实测账：把「我收集了 65 条效果」换成「这些效果现在真挂在多少页、抽样的页里跑没跑起来」。

为什么要有这个脚本：
  /ref/motion/ 原来是一张效果清单——按名字分族、写函数在哪。用户的原话是
  「动态效果只是收集一样」「没有作用在网站实际的内容」。清单回答不了这两句，
  只有实测能回答：哪一页真有脚本、进度线在不在、正文块有没有渐显、数字有没有滚、
  滚到底还剩没剩下没显形的块（那就是白块）。

做法：
  1) 静态扫 docs 下所有 html，数「引了 assets/motion.js」的页（挂载率，可核）；
  2) 抽 14 类代表页，用 Playwright 真跑一遍，量进度线 / 参与块 / 数字滚动 / 目录高亮 /
     滚到底残留隐藏块，任何一项不达标就把这页标红；
  3) 把结果写进 docs/ref/motion/index.html 的 <!--AUDIT:START--> 区域，并落一份
     data/ref/motion-audit.json 当账本。下次重建会重算，不写死任何数。

用法：python3 -X utf8 tools/motion_audit.py        # 扫+量+写页面
      python3 -X utf8 tools/motion_audit.py --check  # 只打判据，不改页面
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")
OUT_HTML = os.path.join(DOCS, "ref", "motion", "index.html")
OUT_JSON = os.path.join(DOCS, "data", "ref", "motion-audit.json")
SRC_HTML = os.path.join(ROOT, "site", "ref", "motion", "index.html")

# 抽样页：一类页面至少一页，覆盖题库、长文、卷、采集、参考库、云盘、虚练、机构
SAMPLES = [
    ("/", "首页地图"),
    ("/b/", "题库分类"),
    ("/q/netbank/", "库目录"),
    ("/q/netbank/1/", "库分段页"),
    ("/p/ict/", "知识卷"),
    ("/exam/", "整卷模拟考"),
    ("/l/", "虚练台"),
    ("/ref/", "参考库首页"),
    ("/ref/links/", "链接归档"),
    ("/ref/links/L406/", "单条记录"),
    ("/live/", "实时采集台"),
    ("/x/07/videos/", "JetRover 课程目录"),
    ("/x/07/videos/e/1-1/", "课程单集"),
    ("/v/", "机构资料"),
    ("/m/", "模块与记录"),
]


def count_mounted():
    total = mounted = 0
    for dirpath, _dirs, files in os.walk(DOCS):
        for f in files:
            if not f.endswith(".html"):
                continue
            total += 1
            p = os.path.join(dirpath, f)
            try:
                s = open(p, encoding="utf-8", errors="ignore").read()
            except OSError:
                continue
            if "assets/motion.js" in s or "../assets/motion.js" in s or "../../assets/motion.js" in s:
                mounted += 1
            elif "/motion.js" in s:
                mounted += 1
    return total, mounted


MEASURE = r"""async ([paths]) => {
  const out = [];
  for (const p of paths) {
    const res = await fetch(p, {method: 'HEAD'});
    if (!res.ok) { out.push({path: p, ok: false, why: 'HTTP ' + res.status}); continue; }
    out.push({path: p, ok: true});
  }
  return out;
}"""


def measure(page_paths):
    """用 Playwright 真跑一遍；没装就返回 None，页面只写静态挂载率，不编造运行数。"""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    base = "http://127.0.0.1:8899"
    rows = []
    with sync_playwright() as p:
        try:
            b = p.chromium.launch(executable_path="/usr/local/bin/chromium", args=["--no-sandbox"])
        except Exception:
            b = p.chromium.launch(args=["--no-sandbox"])
        try:
            pg = b.new_page(viewport={"width": 1280, "height": 900})
            for path, label in page_paths:
                url = base + path
                try:
                    r = pg.goto(url, wait_until="networkidle", timeout=20000)
                    if r is None or r.status >= 400:
                        rows.append({"path": path, "label": label, "ok": False,
                                     "why": "HTTP %s" % (r.status if r else "?")})
                        continue
                    pg.wait_for_timeout(1100)
                    prog = pg.evaluate("!!document.getElementById('ldProg')")
                    blocks = pg.evaluate("document.querySelectorAll('.ldm-a,.ldm-b').length")
                    nums = pg.evaluate("document.querySelectorAll('[data-ldm-num]').length")
                    toc = pg.evaluate("document.querySelectorAll('.ldm-cur').length")
                    pg.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    pg.wait_for_timeout(1300)
                    left = pg.evaluate("document.querySelectorAll('.ldm-a').length")
                    rows.append({"path": path, "label": label, "ok": True,
                                 "prog": bool(prog), "blocks": blocks,
                                 "nums": nums, "toc": toc, "left": left})
                except Exception as e:
                    rows.append({"path": path, "label": label, "ok": False, "why": str(e)[:80]})
        finally:
            b.close()
    return rows


def render_block(total, mounted, rows):
    rate = (mounted * 100.0 / total) if total else 0
    h = ['<div class="note">静态扫：docs 下 <b>%d</b> 页 html，其中 <b>%s</b> 页引了'
         ' <code>assets/motion.js</code>（挂载率 %.1f%%）。下面这张表是抽样页的实测运行结果。</div>'
         % (total, format(mounted, ","), rate)]
    if not rows:
        h.append('<div class="note">抽样页这次没量成（本机没起 8899 预览或 Playwright 不可用），'
                 '只报静态挂载率，不编运行数。跑 <code>python3 tools/motion_audit.py</code> 重测。</div>')
        return "\n".join(h)
    h.append('<div class="tbl"><table><thead><tr><th>页</th><th>进度线</th><th>参与块</th>'
             '<th>数字滚动</th><th>目录高亮</th><th>滚到底残留</th></tr></thead><tbody>')
    red = 0
    for r in rows:
        if not r.get("ok"):
            red += 1
            h.append('<tr><td><a href=".%s">%s</a><small>%s</small></td>'
                     '<td colspan="5">没打开：%s</td></tr>'
                     % (r["path"], r["path"], r["label"], r.get("why", "")))
            continue
        bad = (not r["prog"]) or r["blocks"] < 4 or r["left"] != 0
        if bad:
            red += 1
        h.append('<tr class="%s"><td><a href=".%s">%s</a><small>%s</small></td>'
                 '<td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>'
                 % ("bad" if bad else "", r["path"], r["path"], r["label"],
                    "有" if r["prog"] else "无",
                    format(r["blocks"], ","),
                    format(r["nums"], ",") if r["nums"] else "—",
                    format(r["toc"], ",") if r["toc"] else "—",
                    "0" if r["left"] == 0 else "%d 块没显" % r["left"]))
    h.append('</tbody></table></div>')
    h.append('<div class="note">判据（机械）：进度线必须在；参与块 <4 视为「这页没动」（首页那种一屏页'
             '走错峰入场，实测应远大于 4）；滚到底残留必须是 0——留一块就是一块白内容。'
             '本次 %d / %d 页不达标。</div>' % (red, len(rows)))
    return "\n".join(h)


def main():
    check = "--check" in sys.argv
    total, mounted = count_mounted()
    rows = measure([(p, l) for p, l in SAMPLES])
    block = render_block(total, mounted, rows)
    print("动效实测：%d 页 · 挂载 %s 页（%.1f%%）· 抽样 %s"
          % (total, format(mounted, ","), mounted * 100.0 / total if total else 0,
             "%d 页" % len(rows) if rows else "未量"))
    if check:
        return 0
    # 只改产物页：模板留标记，数字每次现算，不把上次的数冻进 site/ 里
    for p in (OUT_HTML,):
        if not os.path.exists(p):
            continue
        s = open(p, encoding="utf-8").read()
        if "<!--AUDIT:START-->" in s:
            head, rest = s.split("<!--AUDIT:START-->", 1)
            _old, tail = rest.split("<!--AUDIT:END-->", 1)
            s = head + "<!--AUDIT:START-->\n" + block + "\n<!--AUDIT:END-->" + tail
            open(p, "w", encoding="utf-8", newline="\n").write(s)
    os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
    json.dump({"total": total, "mounted": mounted, "rows": rows},
              open(OUT_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("已写入 %s 与 %s" % (os.path.relpath(OUT_HTML, ROOT), os.path.relpath(OUT_JSON, ROOT)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
