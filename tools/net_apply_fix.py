# -*- coding: utf-8 -*-
"""应用 netbank 答案校正"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from net_fix_answers import FIX

p = os.path.join(ROOT, 'data', 'net-bank.json')
nb = json.load(open(p, encoding='utf-8'))
n = 0
for q in nb['questions']:
    s = int(q['seq'])
    if s in FIX:
        newa, note = FIX[s]
        old = q.get('a')
        q['a'] = newa
        q['answerNote'] = note
        n += 1
        print('#%d %r -> %r' % (s, old, newa))
json.dump(nb, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('校正', n, '题')