#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把本地一批文件合并成「一条提交」，经 GitHub Git Data API 直写远端。

什么时候用它（判据）
--------------------
git 到 github.com 的握手不稳（clone/fetch 卡在 TLS、22 端口被断、HTTP/2 抖动），
但 api.github.com 的 443 还通 —— 这时走内容/树接口直写，服务端照样生成真实 commit，
Pages 照样构建，别人 fetch 照样拿到，跟 git push 没有区别。

它比 git push 强的两点：
  1. 只依赖 HTTPS 到 api.github.com，不依赖 git 的传输层；
  2. 一次能把任意多个文件合成一条提交（不像逐文件调 contents 接口会产生碎片提交）。
弱的一点：它不搬 .git 里的对象，所以本地历史与远端可能分叉，长期还是应回到 git push。
本次写完建议紧接着 `git fetch && git reset --hard origin/main` 把本地对齐。

并发安全
--------
写之前会重新 GET 一次 ref 的 sha 做乐观锁。远端在这期间被推过就中止（除非 --force），
避免把别人的改动覆盖掉。这是上一轮踩过的坑：两个会话同时在改同一仓库。

用法
----
  export GITHUB_TOKEN=ghp_xxx           # 需要 repo 写权限；也可用 GH_PAT 或 --token-file
  python3 tools/gh_api_push.py --dry-run            # 只看会动哪些文件、base 是谁
  python3 tools/gh_api_push.py -m "参考库：006 条 + R27"
  python3 tools/gh_api_push.py --paths docs/ref/links/index.html \
      --paths data/ref/links.json -m "只提这两个"

默认取 `git status --porcelain` 里所有改动（含新增、删除）作为提交内容。
"""
import argparse
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 允许指向镜像/自建端点，也方便用本地 mock 把流程跑一遍（见 tools/UPLOAD.md）
API = os.environ.get("GITHUB_API", "https://api.github.com").rstrip("/")
UA = "lingdu-gh-api-push/1.0"


def token_from_env(args):
    if args.token_file:
        with open(args.token_file, encoding="utf-8") as f:
            return f.read().strip()
    for k in ("GITHUB_TOKEN", "GH_PAT", "GH_TOKEN"):
        v = os.environ.get(k)
        if v:
            return v.strip()
    return ""


def api(method, path, body=None, token=""):
    url = API + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("User-Agent", UA)
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            raw = r.read().decode("utf-8", "replace")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:600]
        if e.code == 401:
            raise SystemExit(
                "HTTP 401：token 无效或已过期（Bad credentials）。\n"
                "  要跑这条通道，需要一个有 repo 写权限的 PAT：\n"
                "    export GITHUB_TOKEN=ghp_xxxx   # 或 github_pat_xxxx\n"
                "  没有 token 就走 git push（本机 SSH key 可用，见 tools/UPLOAD.md）。\n"
                "  服务端原文：%s" % detail)
        if e.code == 403:
            raise SystemExit(
                "HTTP 403：多半是限流或权限不足（匿名调用 60 次/小时）。\n"
                "  带 token 再跑；服务端原文：%s" % detail)
        if e.code == 422:
            raise SystemExit("HTTP 422：请求体被拒（多为 sha 过期或路径非法）。\n  原文：%s" % detail)
        raise SystemExit("HTTP %d %s\n  %s\n  %s" % (e.code, e.reason, method, path))
    except urllib.error.URLError as e:
        raise SystemExit(
            "连不上 api.github.com：%s\n"
            "  这条通道本身依赖 HTTPS；如果这个也断，就只能等网络恢复或换机器。" % e)


def git(*args):
    return subprocess.run(["git"] + list(args), cwd=ROOT, capture_output=True,
                          text=True).stdout.strip()


def changed_paths():
    """git status 里的改动，返回 [(状态字母, 路径)]；删除的文件也要提（tree 里置 null）。"""
    out = git("status", "--porcelain")
    rows = []
    for line in out.splitlines():
        if not line.strip():
            continue
        code, path = line[:2].strip() or line[:2], line[3:]
        if " -> " in path:  # 重命名取新路径
            path = path.split(" -> ", 1)[1]
        rows.append((code, path.strip('"')))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default="MedianiGray/lingdu")
    ap.add_argument("--branch", default="main")
    ap.add_argument("-m", "--message", default="")
    ap.add_argument("--paths", action="append", default=[],
                    help="只提这些相对路径；省略则取 git status 全部改动")
    ap.add_argument("--token-file", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="跳过乐观锁（危险，会覆盖远端）")
    args = ap.parse_args()

    token = token_from_env(args)
    rel = args.paths if args.paths else [p for _, p in changed_paths()]
    rel = [p for p in rel if not p.startswith(".git/")]
    if not rel:
        raise SystemExit("没有要提交的文件（工作区干净，也没给 --paths）。")
    missing = [p for p in rel if not os.path.exists(os.path.join(ROOT, p))]
    deleted = set(missing)

    print("仓库 %s  分支 %s" % (args.repo, args.branch))
    print("文件 %d 个（其中删除 %d）" % (len(rel), len(deleted)))

    if args.dry_run:
        for p in rel:
            mark = "删" if p in deleted else "写"
            print("  [%s] %s" % (mark, p))
        if not token:
            print("\n注意：没检测到 token，真跑会 401。")
        print("\n[dry-run] 未发出任何写请求。")
        return

    if not token:
        raise SystemExit(
            "缺 token：export GITHUB_TOKEN=ghp_xxx（需 repo 权限）。\n"
            "  不想办 token 就走 git push，本机 SSH 可用：git push origin main")

    # 1) 取 base
    ref = api("GET", "/repos/%s/git/ref/heads/%s" % (args.repo, args.branch), token=token)
    base_commit = ref["object"]["sha"]
    commit = api("GET", "/repos/%s/git/commits/%s" % (args.repo, base_commit), token=token)
    base_tree = commit["tree"]["sha"]
    print("base commit %s" % base_commit[:9])

    # 2) 逐个建 blob（小文件一次提交里全部内联即可，不必并发）
    entries = []
    for p in rel:
        if p in deleted:
            entries.append({"path": p, "mode": "100644", "type": "blob", "sha": None})
            continue
        full = os.path.join(ROOT, p)
        with open(full, "rb") as f:
            content = f.read()
        blob = api("POST", "/repos/%s/git/blobs" % args.repo, {
            "content": base64.b64encode(content).decode("ascii"),
            "encoding": "base64",
        }, token=token)
        entries.append({"path": p, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        print("  blob %s  %s  (%d B)" % (blob["sha"][:9], p, len(content)))

    # 3) 合成一棵树
    tree = api("POST", "/repos/%s/git/trees" % args.repo,
               {"base_tree": base_tree, "tree": entries}, token=token)

    # 4) 提交前再核一次 ref（乐观锁）：别人刚推过就停下
    ref2 = api("GET", "/repos/%s/git/ref/heads/%s" % (args.repo, args.branch), token=token)
    if ref2["object"]["sha"] != base_commit and not args.force:
        raise SystemExit(
            "远端刚被推进：base %s → 现在 %s。\n"
            "  先 `git fetch && git log --oneline HEAD..origin/main` 看清多了什么，"
            "重新跑本脚本；确认要让位就用 --force（不推荐）。"
            % (base_commit[:9], ref2["object"]["sha"][:9]))

    msg = args.message or "更新：%s" % ", ".join(rel[:3]) + (" 等" if len(rel) > 3 else "")
    new_commit = api("POST", "/repos/%s/git/commits" % args.repo,
                     {"message": msg, "tree": tree["sha"], "parents": [base_commit]}, token=token)

    # 5) 快进 ref
    api("PATCH", "/repos/%s/git/refs/heads/%s" % (args.repo, args.branch),
        {"sha": new_commit["sha"], "force": False}, token=token)

    print("\n提交成功 %s" % new_commit["sha"][:9])
    print("  https://github.com/%s/commit/%s" % (args.repo, new_commit["sha"]))
    print("\n把本地对齐（API 不搬 .git 对象，本地还停在旧 commit）：")
    print("  git fetch origin && git reset --hard origin/%s" % args.branch)


if __name__ == "__main__":
    main()
