# -*- coding: utf-8 -*-
"""合并所有 explain_net_*.py 到 data/explain.json（键 netbank:<seq>），并做答案一致性自检"""
import json, os, re, sys, glob, importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
D = os.path.join(ROOT, 'data')

files = sorted(glob.glob(os.path.join(ROOT, 'tools', 'explain_net_*.py')))
ALL = {}
for f in files:
    name = os.path.splitext(os.path.basename(f))[0]
    spec = importlib.util.spec_from_file_location(name, f)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    ALL.update(m.DATA)
print('批次文件', len(files), '解析条数', len(ALL), '范围', min(ALL), '-', max(ALL))

nb = json.load(open(os.path.join(D, 'net-bank.json'), encoding='utf-8'))
byno = {}
for q in nb['questions']:
    byno[int(q['seq'])] = q

bad = []
for no, (w, s, d) in ALL.items():
    q = byno.get(no)
    if not q:
        bad.append((no, 'NO-QUESTION'))
        continue
    got = re.match(r'答案\s*([A-Z](?:、[A-Z])*)', w)
    if not got:
        bad.append((no, 'NO-PREFIX'))
        continue
    a1 = ''.join(sorted(got.group(1).replace('、', '')))
    a2 = ''.join(sorted(''.join(q.get('a') or []).replace('、', '')))
    if a1 != a2:
        bad.append((no, '解析=%s 原卷=%s' % (got.group(1), q.get('a'))))
print('答案不一致', len(bad))
for b in bad[:40]:
    print('   ', b)

xp = os.path.join(D, 'explain.json')
ex = json.load(open(xp, encoding='utf-8'))
for no, (w, s, d) in ALL.items():
    ex['netbank:%d' % no] = {'w': w, 's': s, 'd': d}
mb = ex.setdefault('meta', {}).setdefault('banks', {})
for k in ('cloudprov', 'cloudpub', 'basesw', 'netbank', 'hcia', 'cloudexam', 'cloudfinal', 'swtask3', 'rag', 'chain', 'agent'):
    mb[k] = len([x for x in ex if x.startswith(k + ':')])
ex['meta']['total'] = len([x for x in ex if ':' in x])
json.dump(ex, open(xp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('netbank 覆盖 %d/1507；总解析 %d' % (mb['netbank'], ex['meta']['total']))