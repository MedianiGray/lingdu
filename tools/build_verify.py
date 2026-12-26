#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""先重建、再跟仓库里的产物逐字节对一遍，证明「产物是构建出来的、不是手改的」。

为什么要有这个动作
------------------
站上的 docs/** 全是构建产物。手改产物能立刻上线，但下一轮重建就被冲掉，
而且没人知道哪些差异是构建漂移、哪些是真改动。做法是：拿当前 commit 里的产物当基准，
跑一遍仓库自带的构建脚本，然后把结果与基准逐字节比。输出三类：

  · 完全一致   → 构建可信，产物确实出自源码（可以放心提交）
  · 有差异     → 差异恰好等于我这轮改的源码（差异清单要能对上改动）
  · 有漂移     → 差异对不上改动，说明产物与源码脱节，先查构建脚本，别提交

上一轮就是靠这个发现「六个产物五个逐字节全同、只有审核台差 1359 字节」，
那 1359 字节正好是新增的一条 R9 —— 一致性本身就是证据。

用法
----
  python3 tools/build_verify.py              # 默认验 /ref/ 与 /ports/（快，几秒）
  python3 tools/build_verify.py --site all   # 连主站一起验（慢，会重写 docs/**）
  python3 tools/build_verify.py --keep       # 保留重建结果（默认验完回滚到 HEAD）
  python3 tools/build_verify.py --quiet      # 只打汇总

退出码：0 一致或有可解释差异；1 有漂移；2 环境不干净跑不了。
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 页面里允许存在、且每次构建都会变的元数据：构建时刻。
# 把它归一掉再比，否则「构建于 17:00」和「构建于 17:05」会让逐字节比对永远报差异，
# 真正的内容漂移就被这行噪音淹没了。
META = re.compile(rb"\d{4}-\d{2}-\d{2} \d{2}:\d{2}")

BUILDS = {
    "ref": [["tools/build_ref.py"]],
    "ports": [["tools/build_ports.py"]],
    "site": [["tools/build_site.py"]],
}
SCOPES = {
    "ref": ["docs/ref"],
    "ports": ["docs/ports"],
    "site": ["docs"],
}


def sh(*args):
    return subprocess.run(list(args), cwd=ROOT, capture_output=True, text=True)


def head_bytes(path):
    """基准版本（HEAD）的字节；HEAD 里没有就是 None。"""
    r = subprocess.run(["git", "show", "HEAD:" + path], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def sha(b):
    return hashlib.sha1(b).hexdigest()[:10]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default="ref,ports", help="ref,ports,all（逗号分隔）")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    keys = (["ref", "ports", "site"] if args.site == "all"
            else [k.strip() for k in args.site.split(",") if k.strip()])
    bad = [k for k in keys if k not in BUILDS]
    if bad:
        raise SystemExit("不认识的 --site：%s（可选 ref / ports / site / all）" % ",".join(bad))

    # 0) 环境：docs/ 必须干净，否则比出来的差异分不清来源
    #    这里用 git diff（读内容）而不是 git status --porcelain：
    #    Windows 上刚写过一遍的文件索引里的 mtime 会显得「可疑」，
    #    status 会先把它们报成 M，实际字节一模一样，白拦一次。
    sh("git", "update-index", "-q", "--refresh")
    dirty = sh("git", "diff", "--name-only", "--", "docs").stdout.strip()
    untracked = sh("git", "ls-files", "--others", "--exclude-standard", "--", "docs").stdout.strip()
    if dirty or untracked:
        print("docs/ 有未提交的改动，先处理再验（否则差异分不清是谁的）：")
        for l in (dirty.splitlines() + ["（新增）" + u for u in untracked.splitlines()])[:20]:
            print("  " + l)
        return 2

    report = {}
    for k in keys:
        for script in BUILDS[k]:
            if not args.quiet:
                print("重跑 %s ..." % " ".join(script))
            r = sh(sys.executable, "-X", "utf8", *script)
            if r.returncode != 0:
                print("构建失败 %s\n%s" % (" ".join(script), (r.stderr or r.stdout)[-1500:]))
                return 2

        # 1) 逐文件比
        same, meta_only, eol_only, diff = 0, [], [], []
        for scope in SCOPES[k]:
            full = os.path.join(ROOT, scope)
            for dirpath, _, files in os.walk(full):
                for fn in files:
                    p = os.path.relpath(os.path.join(dirpath, fn), ROOT)
                    cur = open(os.path.join(ROOT, p), "rb").read()
                    # git 认正斜杠：Windows 上 relpath 给的是反斜杠，直接塞给 git show 会取不到
                    base = head_bytes(p.replace(os.sep, "/"))
                    if base is None:
                        diff.append((p, "新增", len(cur)))
                        continue
                    if base == cur:
                        same += 1
                        continue
                    # Windows 上脚本写文件会把 \n 变 \r\n（一行多 1 字节），
                    # 提交时 git 又归一回去。这种差异不是内容差异，单列一栏，别混进漂移里。
                    if base.replace(b"\r\n", b"\n") == cur.replace(b"\r\n", b"\n"):
                        eol_only.append(p)
                    elif META.sub(b"<TIME>", base.replace(b"\r\n", b"\n")) == \
                            META.sub(b"<TIME>", cur.replace(b"\r\n", b"\n")):
                        meta_only.append((p, len(cur) - len(base)))
                    else:
                        diff.append((p, "改动", len(cur) - len(base)))
        # HEAD 里有、磁盘上没了 = 构建删掉了
        gone = sh("git", "ls-files", "--deleted", "--", *SCOPES[k]).stdout.split()
        for p in gone:
            diff.append((p, "删除", 0))
        report[k] = (same, meta_only, eol_only, diff)

    # 2) 汇总
    print("\n" + "=" * 62)
    total_diff = 0
    for k, (same, meta_only, eol_only, diff) in report.items():
        print("[%s] 逐字节一致 %d 个文件，仅元数据行不同 %d 个，仅换行符不同 %d 个，内容差异 %d 个"
              % (k, same, len(meta_only), len(eol_only), len(diff)))
        for p, dn in meta_only:
            print("   元数据 %+9d B  %s  （只有「构建于 <时刻>」这行不同）" % (dn, p))
        for p in eol_only:
            print("   换行符          %s  （CRLF/LF 之差，git 归一后无差异）" % p)
        for p, kind, dn in diff:
            print("   %-4s %+9d B  %s" % (kind, dn, p))
        total_diff += len(diff)
    print("=" * 62)
    if total_diff == 0:
        print("结论：产物与源码一致（除「构建于」时刻那一行）—— 构建可信，产物确实出自源码。")
    else:
        print("结论：有 %d 个文件与 HEAD 不同。逐个核对是不是这轮改的源码带出来的："
              % total_diff)
        print("      对得上 → 正常，提交时把这些产物和源码一起提；")
        print("      对不上 → 说明产物与源码脱节（有人手改过产物或构建脚本漏了），先查再提。")

    if not args.keep:
        if total_diff == 0:
            # 元数据行也回滚掉，免得每次验完都留一行无关 diff
            sh("git", "checkout", "--", "docs")
            print("\n已回滚重建结果（--keep 可保留）。")
        else:
            # 只回滚 docs（产物区）。回滚范围必须限定，别用 `git checkout -- .`：
            # 那会把同时在改的 tools/、site/ 源码一起抹掉（这一步踩过）。
            r = sh("git", "checkout", "--", "docs")

            print("\n已回滚重建结果（--keep 可保留）。")
            if r.returncode != 0:
                print("回滚失败，手动处理：git checkout -- .")
    return 1 if total_diff else 0


if __name__ == "__main__":
    sys.exit(main())
