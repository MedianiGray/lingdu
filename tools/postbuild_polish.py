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
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CSS_TARGETS = "assets/app.css,q/ld.css,assets/exam.css,assets/course.css"

STEPS = [
    ["tools/normalize_type_spacing.py", "--css", CSS_TARGETS],
    ["tools/normalize_type_spacing.py", "--html"],
    ["tools/inject_a11y.py"],
    # 动效层必须在最后：任何 builder 重写页面都会把 script 标签抹掉，
    # 之前就吃过这个亏——12k 页里只有 1 页挂着动效（ref/links、live、单题页全是裸的）。
    ["tools/add_motion_layer.py"],
    # 动效实测账：把 /ref/motion/ 从「效果清单」改成「这些效果现在真挂在多少页」。
    # 静态挂载率 + 抽样页实跑（本机没起 8899 就只报挂载率，不编运行数）。
    ["tools/motion_audit.py"],
]


def polish(apply=True, quiet=True):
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
    return ok


if __name__ == "__main__":
    sys.exit(0 if polish(apply="--apply" in sys.argv, quiet=False) else 1)
