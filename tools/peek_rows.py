#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""看 id 13127 / 13214 的原始 CSV 行。"""
import csv, os

p = r"C:\Users\35342\Doubao\chats\2026-11-27\new-chat-3\题库\题库_全量.csv"
rows = list(csv.reader(open(p, encoding="utf-8-sig")))
print("header:", rows[0])
for r in rows:
    if len(r) > 6 and r[6] in ("13127", "13214"):
        for i, c in enumerate(r):
            print("  ", i, repr(c))
