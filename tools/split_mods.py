# -*- coding: utf-8 -*-
"""把模板里的顶层模块段（section.sec）拆成 site/mods/<id>.html。

一次性迁移脚本：跑完模板只剩 <!--@mod:id--> 标记，构建时（build_site.py）再把
mods 里的片段拼回去。这样改某个模块只动它自己那个文件，不必在整页里找位置。
"""
import io, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TPL = os.path.join(ROOT, "site", "index.template.html")
MODS = os.path.join(ROOT, "site", "mods")

src = io.open(TPL, encoding="utf-8").read()
open_re = re.compile(r'(?m)^ {2,4}<section class="sec" id="([a-z0-9]+)">')
os.makedirs(MODS, exist_ok=True)


def cut(s, start):
    """从 section 起始位起，按 <section / </section> 配平，返回 (end, block)。"""
    depth, i = 0, start
    while True:
        a = s.find("<section", i)
        b = s.find("</section>", i)
        if b < 0:
            raise SystemExit("section 未闭合")
        if a >= 0 and a < b:
            depth += 1
            i = a + len("<section")
        else:
            depth -= 1
            i = b + len("</section>")
            if depth == 0:
                return i, s[start:i]


out, pos, made = [], 0, []
for m in open_re.finditer(src):
    if m.start() < pos:
        continue
    end, block = cut(src, m.start())
    mid = m.group(1)
    io.open(os.path.join(MODS, mid + ".html"), "w", encoding="utf-8", newline="\n").write(block.rstrip() + "\n")
    out.append(src[pos:m.start()])
    out.append("<!--@mod:%s-->" % mid)
    made.append((mid, len(block)))
    pos = end
out.append(src[pos:])
io.open(TPL, "w", encoding="utf-8", newline="\n").write("".join(out))
print("拆出", len(made), "个模块：")
for mid, n in made:
    print("  %-10s %6d 字符 -> site/mods/%s.html" % (mid, n, mid))
print("模板：%d -> %d 字符" % (len(src), len("".join(out))))
