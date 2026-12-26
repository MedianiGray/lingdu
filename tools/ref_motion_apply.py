# -*- coding: utf-8 -*-
"""把「逐句演透 + 竖纹玻璃」重新注入已有长文页 docs/m/vol-*/index.html。

为什么单独一个脚本：build_site.py 一跑会把整个 docs/index.html 重写，
只为换一处注入就全站重建不划算。这里的注入块与 build_site.VOL_MOTION_HTML 同源，
改那边记得同步改这边；两边都带 ldvol-motion:v2 标记，重复跑不会叠加。
"""
import glob
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, "docs")

BLOCK = """
<!--ldvol-motion:v2-->
<script src="../../ref/motion-kit.js"></script>
<script>
(function(){
  if (!window.LDMotion) return;
  var M = window.LDMotion;
  M.bar(document.querySelector('.hd'), {from: 220});
  var root = document.querySelector('main') || document.body;
  M.sentence(root, {line: 0.58, dim: 0.28});
  ['.hero-r', '.coursenav', '.note'].forEach(function(sel){
    var el = document.querySelector(sel);
    if (el) M.glaze(el, {});
  });
})();
</script>
"""

OLD = re.compile(r"<!--ldvol-motion[^>]*-->[\s\S]*?</script>\s*", re.I)


def main():
    n = 0
    for p in sorted(glob.glob(os.path.join(DOCS, "m", "vol-*", "index.html"))):
        s = open(p, encoding="utf-8").read()
        if "</body>" not in s:
            continue
        s2 = OLD.sub("", s)
        s2 = s2.replace("</body>", BLOCK + "</body>", 1)
        if s2 != s:
            open(p, "w", encoding="utf-8", newline="\n").write(s2)
            n += 1
            print("注入", os.path.relpath(p, ROOT))
    print("共 %d 页" % n)


if __name__ == "__main__":
    main()
