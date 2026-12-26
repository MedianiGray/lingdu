#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成之后的收尾打磨：把「底座」三件事一次做完，让产物与源码始终是同一条流水线出来的。

为什么单列一个步骤
------------------
字号/间距/字重/行高的收敛、以及无障碍动效兜底，改的是产物（docs/** 的 css 与 700 多个页面的内联样式）。
如果只手工改产物，下一轮 build_* 一跑就被冲掉，builder_verify 也会报「产物与源码脱节」。
所以把它做成生成流程的最后一环：

    build_ref.py / build_ports.py / build_site.py 末尾调用 polish()

顺序固定：先收敛样式表（令牌定义在这里），再收敛页面内联（要用到令牌），最后补无障碍兜底。
每一步都幂等，重复跑不会累积改动。

单独用法：
  python tools/postbuild_polish.py            # 干跑，只报账
  python tools/postbuild_polish.py --apply
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_TARGETS = "assets/app.css,q/ld.css,assets/exam.css,assets/course.css"

STEPS = [
    ["tools/normalize_type_spacing.py", "--css", CSS_TARGETS],
    ["tools/normalize_type_spacing.py", "--html"],
    ["tools/inject_a11y.py"],
]


def sync_kit(apply=True):
    """站内底稿目录（site/<子平台>/ → docs/<子平台>/）整棵镜像。

    页面规范这类「自己也用同一套做法」的子页，必须和源码目录逐字节一致，
    否则下一轮 build_* 一跑就丢；这里做成幂等镜像，不留 .bak。
    """
    src_root = ROOT / "site"
    dst_root = ROOT / "docs"
    subs = ["kit"]
    n = 0
    for sub in subs:
        src = src_root / sub
        if not src.is_dir():
            continue
        dst = dst_root / sub
        if not apply:
            print(f"[kit] 待镜像：{src} -> {dst}")
            continue
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst)
        for p in dst.rglob("*"):
            if p.is_file():
                n += 1
    if apply:
        print(f"[kit] 子页已镜像：{n} 个文件")
    return True


def polish(apply=True, quiet=True):
    os.environ["NO_STYLE_BAK"] = "1"     # 产物目录不留 .bak，免得污染构建比对
    apply_flag = "--apply" if apply else "--dry-run"
    ok = True
    for step in STEPS:
        cmd = [sys.executable] + step + [apply_flag]
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if r.returncode != 0:
            ok = False
            print(f"[polish] 失败：{' '.join(step)}\n{r.stdout[-500:]}\n{r.stderr[-800:]}")
        elif not quiet:
            print(f"[polish] {' '.join(step)}")
            print(r.stdout.strip()[-600:])
    if ok and quiet:
        print("[polish] 字号/间距/字重/行高已收敛，无障碍兜底已补齐")
    sync_kit(apply=apply)
    return ok


if __name__ == "__main__":
    sys.exit(0 if polish(apply="--apply" in sys.argv, quiet=False) else 1)
