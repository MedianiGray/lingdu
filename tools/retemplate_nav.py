# -*- coding: utf-8 -*-
"""把模板里的顶层 hash 入口改成真实独立页路径（2026-12-22）。"""
import io, sys

P = "/home/user/work/tiku-hub/site/index.template.html"
s = io.open(P, encoding="utf-8").read()

PAIRS = [
    ('<a href="#plat">平台</a>', '<a href="./m/plat/">平台</a>'),
    ('<a href="#bank">题库</a>', '<a href="./b/">题库</a>'),
    ('<a href="#security">网安</a>', '<a href="./s/">网安</a>'),
    ('<a href="#volumes">知识卷</a>', '<a href="./p/">知识卷</a>'),
    ('<a href="#lab">虚练台</a>', '<a href="./l/">虚练台</a>'),
    ('<a href="#notes">记录</a>', '<a href="./m/notes/">记录</a>'),
    ('<a href="#final">期末</a>', '<a href="./m/final/">期末</a>'),
    ('<a href="#final">期末冲刺</a>', '<a href="./m/final/">期末冲刺</a>'),
    ('<a href="#security">网安大纲</a>', '<a href="./s/">网安大纲</a>'),
    ('<a href="#cloud">云盘</a>', '<a href="./m/cloud/">云盘</a>'),
    ('<a href="#vendors">机构</a>', '<a href="./m/vendors/">机构</a>'),
    ('<a href="#cloud">云盘资料</a>', '<a href="./m/cloud/">云盘资料</a>'),
    ('<a href="#resources">资料库</a>', '<a href="./m/resources/">资料库</a>'),
    ('<a href="#wps">云库</a>', '<a href="./m/wps/">云库</a>'),
    ('<a href="#method">背题法</a>', '<a href="./m/method/">背题法</a>'),
    ('<a href="#import">导入</a>', '<a href="./m/import/">导入</a>'),
    ('<a href="#bank">开始刷题</a>', '<a href="./b/">开始刷题</a>'),
    ('<a class="hstat" href="#bank">', '<a class="hstat" href="./b/">'),
    ('<a class="hstat" href="#security">', '<a class="hstat" href="./s/">'),
    ('<a class="hstat" href="#lab">', '<a class="hstat" href="./l/">'),
]

bad = 0
for old, new in PAIRS:
    n = s.count(old)
    if n == 0:
        print("MISS:", old)
        bad += 1
        continue
    s = s.replace(old, new)
    print("%2dx  %s" % (n, new))

io.open(P, "w", encoding="utf-8", newline="\n").write(s)
print("done, misses:", bad)
sys.exit(1 if bad else 0)
