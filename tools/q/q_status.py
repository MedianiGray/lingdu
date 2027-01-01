#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# RULES v1.2.0 · 规矩单一事实源：daometa/rules/INDEX.md
"""q_status —— 川序·看账：待发几条、最近回执、账本边界。"""
import glob, json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
IN = os.path.join(ROOT, 'data', 'ref', 'q', 'inbox')
L = json.load(open(os.path.join(ROOT, 'data', 'ref', 'links.json'), encoding='utf-8'))
R = json.load(open(os.path.join(ROOT, 'data', 'ref', 'review.json'), encoding='utf-8'))['items']
wait = glob.glob(os.path.join(IN, '*.json'))
done = sorted(glob.glob(os.path.join(IN, 'done', '*.done.json')))
print('账本：links %d 条（max n=%d）／review %d 条（max id=R%d）'
      % (len(L), max(x['n'] for x in L), len(R), max(int(str(i['id'])[1:]) for i in R)))
print('川里待发：%d 条' % len(wait))
for f in wait:
    p = json.load(open(f, encoding='utf-8'))
    print('  · %s  code=%s  review=%d' % (p.get('_post_id'), p.get('code'), len(p.get('review') or [])))
print('最近回执：')
for f in done[-5:]:
    r = json.load(open(f, encoding='utf-8'))
    print('  · %s %-14s %s n=%s r_ids=%s' % (r['status'], r['code'], r['session'], r['n'], ','.join(r['r_ids']) or '-'))

print('RULES v1.2.0')
