# -*- coding: utf-8 -*-
"""看一下众元的 html 里有哪些站内文章链接，决定要不要再深抓一层。"""
import io
import re

h = io.open(r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub\data\vendors\raw\01-zhynet-net.html",
            encoding="utf-8", errors="ignore").read()
pat = re.compile(r"""href=["']([^"']*(?:portal|forum)\.php[^"']*)["']""")
seen = []
for u in pat.findall(h):
    if u not in seen:
        seen.append(u)
print(len(seen))
for u in seen[:40]:
    print(u)
