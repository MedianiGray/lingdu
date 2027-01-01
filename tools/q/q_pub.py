#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# RULES v1.3.0 · 规矩单一事实源：daometa/rules/INDEX.md
"""q_pub —— 川序·发号人（序）

唯一的写账者：flock 单写者 → 重读最大值 → 连续发号 → 落账 → 写回执 → 移走投递。
  python3 tools/q/q_pub.py --dry          # 只报要发什么号，不写
  python3 tools/q/q_pub.py                # 只落账（不 build 不 push）
  python3 tools/q/q_pub.py --build --push # 落账 + 构建 + 推送（这才是"闸"）
落账前会 git fetch 并对齐 origin/main；push 被拒则重放（重新发号）。
"""
import argparse, fcntl, glob, json, os, re, subprocess, sys, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
LINKS = 'data/ref/links.json'
REVIEW = 'data/ref/review.json'
INBOX = 'data/ref/q/inbox'



def rules_gate(extra=(), quiet=True):
    """规则闸（rules/INDEX.md 第〇节「前置匹配」的机器实现）：规则没挂到位就不许写账本。"""
    cands = ['/home/user/work/daometa/tools/rules/check.py']
    for p in cands + list(extra):
        if os.path.isfile(p):
            r = subprocess.run([sys.executable, p, '--quiet'], capture_output=True, text=True)
            out = (r.stdout or '').strip().splitlines()
            if not quiet:
                print('rules gate: ' + (out[-1] if out else '(无输出)'))
            return r.returncode == 0
    if not quiet:
        print('rules gate: SKIP（找不到 check.py）')
    return True


def sh(cmd, check=False, cwd=None):
    r = subprocess.run(cmd, shell=True, cwd=cwd or ROOT, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit('命令失败: %s\n%s%s' % (cmd, r.stdout, r.stderr))
    return r.stdout.strip()


def code_of(u):
    m = re.search(r'v\.douyin\.com/([A-Za-z0-9_\-]+)', u or '')
    return m.group(1) if m else (u or '')


def load(path):
    return json.load(open(os.path.join(ROOT, path), encoding='utf-8'))


def save(path, obj):
    json.dump(obj, open(os.path.join(ROOT, path), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def pending():
    d = os.path.join(ROOT, INBOX)
    if not os.path.isdir(d):
        return []
    out = []
    for f in sorted(glob.glob(os.path.join(d, '*.json'))):
        try:
            out.append((f, json.load(open(f, encoding='utf-8'))))
        except Exception as e:
            print('跳过坏文件 %s (%s)' % (os.path.basename(f), e))
    return out


def plan(dry=False):
    """读最新账本 → 给每个 post 定号。返回 (links_rev, posts, plan_rows)"""
    L = load(LINKS)
    R = load(REVIEW)
    have = {code_of(x.get('u', '')) for x in L}
    n = max([x['n'] for x in L] or [0])
    rid = max([int(str(i['id'])[1:]) for i in R['items']] or [0])
    rows, news = [], []
    for f, p in pending():
        c = p['code']
        if c in have:
            rows.append((f, p, None, 'skip'))
            continue
        n += 1
        ids = []
        for _ in (p.get('review') or []):
            rid += 1
            ids.append('R%d' % rid)
        rows.append((f, p, (n, ids), 'publish'))
        have.add(c)
        news.append((n, p, ids))
    return L, R, rows, news


def write_back(L, R, rows, news):
    for n, p, ids in news:
        link = dict(p['link'])
        link['n'] = n
        L.append(link)
        for rid, it in zip(ids, (p.get('review') or [])):
            it = dict(it)
            it['id'] = rid
            R['items'].append(it)
    R['updated'] = time.strftime('%Y-%m-%d')
    save(LINKS, L)
    save(REVIEW, R)
    done = os.path.join(ROOT, INBOX, 'done')
    os.makedirs(done, exist_ok=True)
    for f, p, got, st in rows:
        rc = {'post_id': p.get('_post_id'), 'session': p.get('_session'), 'code': p['code'],
              'status': st, 'n': got[0] if got else None, 'r_ids': got[1] if got else [],
              'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
        json.dump(rc, open(os.path.join(done, os.path.basename(f) + '.done.json'), 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
        os.replace(f, os.path.join(done, os.path.basename(f)))


def sync():
    if sh('git rev-parse --git-dir 2>/dev/null') == '':
        return 'not-a-git-repo'
    sh('git fetch -q origin main')
    if sh('git rev-parse HEAD') != sh('git rev-parse origin/main'):
        dirty = sh('git status --porcelain --untracked-files=no')
        if dirty:
            return 'dirty:' + dirty.replace('\n', ' | ')[:200]
        sh('git reset -q --hard origin/main')
        return 'aligned'
    return 'clean'


def main():
    global ROOT
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--build', action='store_true')
    ap.add_argument('--push', action='store_true')
    ap.add_argument('--no-sync', action='store_true')
    ap.add_argument('--max-replay', type=int, default=3)
    ap.add_argument('--root', default=ROOT)
    ap.add_argument('--no-gate', action='store_true', help='跳过规则闸（仅调试用）')
    a = ap.parse_args()
    ROOT = a.root

    if not a.no_gate and not rules_gate(quiet=False):
        print('规则闸未过：规矩没挂到位，拒绝落账（规则正文见 daometa/rules/INDEX.md）')
        return 7

    os.makedirs(os.path.join(ROOT, INBOX), exist_ok=True)
    lock = open(os.path.join(ROOT, 'data', 'ref', '.q.lock'), 'w')
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print('另一个 q_pub 正在发号，退出（这就是"序"只有一份的证据）')
        return 2

    if not a.dry and not a.no_sync:
        st = sync()
        print('sync:', st.split('\n')[0])
        if st.startswith('dirty'):
            print('工作区有未提交改动，拒绝落账。', st)
            return 3

    for attempt in range(1, a.max_replay + 1):
        L, R, rows, news = plan(a.dry)
        if not rows:
            print('川里没有待发的货')
            return 0
        for f, p, got, st in rows:
            print('  %-6s %-14s %s' % (st, p['code'], ('L%d %s' % (got[0], ','.join(got[1]))) if got else '（已在账上）'))
        if a.dry:
            print('dry-run：共 %d 条待发、%d 条跳过' % (len(news), len(rows) - len(news)))
            return 0

        write_back(L, R, rows, news)
        print('落账：新增 %d 条 links，%d 条 review' % (len(news), sum(len(x[2]) for x in news)))

        if a.build:
            print('build 开始（这一步慢，10–20 分钟）…')
            r = subprocess.run('python3 tools/build_ref.py', shell=True, cwd=ROOT, capture_output=True, text=True)
            print('build rc=%d %s' % (r.returncode, (r.stdout or '').strip().split('\n')[-1]))
            if r.returncode != 0:
                return 4
        if not a.push:
            print('未加 --push：只落账，未提交')
            return 0

        paths = '%s %s docs/ref' % (LINKS, REVIEW) if a.build else '%s %s' % (LINKS, REVIEW)
        sh('git add %s' % paths, check=True)
        msg = 'ref(q): 川序发号 %s' % ', '.join('L%d' % n for n, _, _ in news)
        sh('git -c user.name=MedianiGray -c user.email=medianigray@users.noreply.github.com commit -q -m "%s"' % msg)
        r = subprocess.run('git push -q origin HEAD:main', shell=True, cwd=ROOT, capture_output=True, text=True)
        if r.returncode == 0:
            sh('git fetch -q origin main')
            ok = sh('git rev-parse HEAD') == sh('git rev-parse origin/main')
            print('推送成功，HEAD==origin/main:', ok)
            return 0
        print('推送被拒（第 %d 次），重放：对齐 origin/main 后重新发号' % attempt)
        sh('git reset -q --hard origin/main')
    print('重放次数用尽，未推送成功；投递文件仍在 inbox，可重跑')
    return 5


if __name__ == '__main__':
    sys.exit(main() or 0)
