#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# RULES v1.7.1 · 规矩单一事实源：daometa/rules/INDEX.md
"""q_post —— 川序·投递口（川）

任意会话把"要入站的东西"写成自己的一个文件，不碰账本。
用法：
  python3 tools/q/q_post.py --session vm-m0cw --file payload.json
  echo '{...}' | python3 tools/q/q_post.py --session vm-m0cw
payload 形如：
  {"code":"Ne2Hj69hb5s","link":{...},"review":[{...},...]}
"""
import argparse, json, os, sys, time, hashlib

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
INBOX = os.path.join(ROOT, 'data', 'ref', 'q', 'inbox')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--session', required=True, help='会话标识，建议 机器-会话短号')
    ap.add_argument('--file', help='payload json 文件；省略则从 stdin 读')
    ap.add_argument('--root', default=ROOT)
    a = ap.parse_args()

    inbox = os.path.join(a.root, 'data', 'ref', 'q', 'inbox')
    os.makedirs(inbox, exist_ok=True)

    raw = open(a.file, encoding='utf-8').read() if a.file else sys.stdin.read()
    p = json.loads(raw)
    if not p.get('code'):
        sys.exit('payload 缺 code')
    if not isinstance(p.get('link'), dict):
        sys.exit('payload 缺 link 对象')

    pid = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()) + '__' + a.session
    # 同一会话同一 code 只留最新一份（幂等）
    for f in os.listdir(inbox):
        if f.endswith('__%s.json' % a.session):
            try:
                old = json.load(open(os.path.join(inbox, f), encoding='utf-8'))
            except Exception:
                continue
            if old.get('code') == p['code']:
                os.remove(os.path.join(inbox, f))
    p['_post_id'] = pid
    p['_session'] = a.session
    p['_at'] = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
    out = os.path.join(inbox, pid + '.json')
    json.dump(p, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('posted %s  code=%s  review=%d 条' % (pid, p['code'], len(p.get('review') or [])))


if __name__ == '__main__':
    main()
