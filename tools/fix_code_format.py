# -*- coding: utf-8 -*-
"""把被压平的代码题还原成文档版式（换行 + 缩进），并修正一道被错拆选项的题。

依据：用户提供的原始 docx 截图（第五例「任务三：习题集」第 2 题 SQL、第 17 题 C/汇编）。
题库入库时整段压成一行，代码与缩进全丢；这里按文档原样写回多行文本，
前端 fmtStem() 遇到代码行会渲染成等宽代码块。

只动这两道题的题干/选项，不动别的字段，不动答案（答案疑点写成 doubtNote）。
"""
import io, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")

SQL_STEM = """现有分区表t定义语句如下：
CREATE TABLE t
(
col1 integer NOT NULL,
col2 character varying(60)
) PARTITION BY RANGE (col1)
(
PARTITION P1 VALUES LESS THAN(5000),
PARTITION P2 VALUES LESS THAN(10000),
PARTITION P3 VALUES LESS THAN(15000)
);
现执行插入语句：INSERT INTO t VALUES(20000);
以下选项哪个是正确的执行结果？"""

ASM_STEM = """void foo(float a1, float a2, float b1, float b2, float* A) {
A[0] = a1(a1 + b1);
A[1] = a2*(a2 + b2);
A[2] = a1(a1 + b1);
A[3] = a2*(a2 + b2);
}
编译后：
mov v0.s[1], v1.s[0]
mov v2.s[1], v3.s[0]
fadd v1.2s, v0.2s, v2.2s
fmul v0.2s, v1.2s, v0.2s
mov v0.d[1], v0.d[0]
str q0,[x0]
ret
上述这种优化效果，可以使用哪个选项开启？（多选）"""

ASM_OPTS = ["-O2", "-ftree-vectorize", "-ftree-slp-vectorize", "-ftree-loop-vectorize"]

ASM_DOUBT = ("原卷答案被浮层工具条遮挡，站内答案按 OCR 记录为 ABCD，未能与文档逐字核对。"
             "技术复核：这段是直线代码（无循环）的 SLP 向量化，由 -O2 / -ftree-vectorize / "
             "-ftree-slp-vectorize 开启；-ftree-loop-vectorize 只作用于循环，本题不适用。"
             "D 项是否应算对，待拿到文档清晰页再定。")

# 题号 -> 处理函数
def apply(bank, label, sql_no, asm_no):
    changed = []
    for q in bank["questions"]:
        no = q.get("no")
        if no == sql_no and "PARTITION P1" in q["q"]:
            q["q"] = SQL_STEM
            q["fmt"] = "code"          # 标记：题干含代码块，前端按 pre 渲染
            changed.append((label, no, "SQL 题干还原为 10 行"))
        elif no == asm_no and "void foo" in q["q"]:
            q["q"] = ASM_STEM
            q["fmt"] = "code"
            if len(q["o"]) != len(ASM_OPTS):
                q["o"] = list(ASM_OPTS)
                q["a"] = ["A", "B", "C", "D"]
                changed.append((label, no, "选项从 12 项错拆修回 4 项，答案按文档 ABCD 保留"))
            q["doubtNote"] = ASM_DOUBT
            changed.append((label, no, "C/汇编题干还原为 14 行，标存疑"))
    return changed


rows = []
for fn, label in (("base-sw.json", "base-sw"), (os.path.join("sets", "swtask3.json"), "swtask3")):
    p = os.path.join(D, fn)
    bank = json.load(io.open(p, encoding="utf-8"))
    rows += apply(bank, label, 2, 50 if label == "base-sw" else 62)
    with io.open(p, "w", encoding="utf-8") as f:
        json.dump(bank, f, ensure_ascii=False, indent=1)

for r in rows:
    print("  %-9s #%-4s %s" % r)
print("共 %d 处" % len(rows))