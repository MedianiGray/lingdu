# -*- coding: utf-8 -*-
"""基础软件库 75 道判断题逐题核查：5 处答案修正（另一版同题一并改）

判定原则：判断题只问「这句话是否成立」，按技术事实判，不看哪份转录。
修正记录写 answerNote，原值保留在 from 里，供追溯。
"""
import json, os, re, difflib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")

# seq -> (原答案, 新答案, 判定理由, 解析正文)
FIX = {
 54: ("A", "B", "视图不存数据",
      "错误（B）。普通视图只是一条被保存的查询语句，每次访问时重放定义、从基表现取数据，本身不占存储、不复制一份数据；只有物化视图（MATERIALIZED VIEW）才会把结果落成物理表，且需要手工或定时刷新。题干说「会将数据复制一份到一个表中」，描述的是物化视图，套在普通视图上不成立。考点：视图 = 逻辑表 + 重写查询；物化视图 = 物理副本 + 刷新策略。"),
 94: ("A", "B", "定时任务不在 PGPROC",
      "错误（B）。用户级定时任务写在 /var/spool/cron/<用户名>，由 crond 读取执行；PGPROC 是 PostgreSQL/openGauss 共享内存里的「每连接一个槽位」的进程结构体，记录后端进程的事务状态、锁等待等信息，和定时任务没有任何关系。本题与同库 #70 是同一句话，两处答案必须一致，原先一处记正确、一处记错误，属转录时漏改。考点：定时任务落盘位置 + PGPROC 的真实身份。"),
 96: ("A", "B", "只影响后续对象",
      "错误（B）。修改数据库默认表空间（ALTER DATABASE ... SET TABLESPACE / 改 default_tablespace 参数）只改变「之后创建的对象默认放在哪」，已有表和索引仍留在原表空间，不会自动搬迁，也不会受影响；要让存量对象换位置，必须显式 ALTER TABLE ... SET TABLESPACE 或 ALTER INDEX ... SET TABLESPACE 逐对象迁移。题干说「也会受到影响」，把「默认值」当成了「迁移动作」。考点：默认值的生效范围 = 只对未来对象生效。"),
 129: ("B", "A", "规则本身成立",
      "正确（A）。DROP TABLESPACE 的前提就是该表空间里不能有任何数据库对象（表、索引、物化视图等），只要还有对象就会直接报错，必须先删除或移走对象再删表空间——这条限制是 PostgreSQL/openGauss 的硬规则，题干陈述成立。考点：表空间是「对象的容器」，删容器前必须清空。"),
 139: ("A", "B", "应进阻塞态",
      "错误（B）。进程遇到 I/O 等待，因为要等的事件（磁盘返回数据）还没到，会进入阻塞/睡眠态（TASK_UNINTERRUPTIBLE 或 TASK_INTERRUPTIBLE），被唤醒后才回到就绪队列等 CPU；就绪态的含义是「万事俱备、只等 CPU」，进程因等 I/O 而进就绪态在语义上说不通。考点：三态转换 —— 运行→阻塞（等事件）、阻塞→就绪（事件到）、就绪→运行（被调度）。"),
}


def norm(s):
    return re.sub(r'[\s，,。.？?：:；;（）()、“”\'’\-—_/]', '', s or "")


bs = json.load(open(os.path.join(D, "base-sw.json"), encoding="utf-8"))
sw = json.load(open(os.path.join(D, "sets", "swtask3.json"), encoding="utf-8"))
ex = json.load(open(os.path.join(D, "explain.json"), encoding="utf-8"))

bq = {int(q["seq"]): q for q in bs["questions"]}
swpool = [(q, norm(q["q"])) for q in sw["questions"]]

done = []
for seq, (old, new, why, text) in FIX.items():
    q = bq[seq]
    if (q.get("a") or []) and q["a"][0] != old:
        print("跳过（当前答案已非", old, "）", seq, q.get("a"))
    q["a"] = [new]
    q["answerNote"] = "判断题逐题核查修正：原记 %s（%s），改为 %s。" % (old, why, new)
    ex["basesw:%d" % seq] = {"w": text, "s": "openEuler / PostgreSQL 基础软件考点", "d": "判断题核查"}
    done.append((seq, old, new, q.get("q", "")[:50]))

    # 另一版同题同步修正
    n = norm(q["q"])
    best, br = None, 0
    for s, ns in swpool:
        r = difflib.SequenceMatcher(None, n, ns).ratio()
        if r > br:
            br, best = r, s
    if best and br >= 0.86:
        was = best.get("a") or []
        if was != [new]:
            best["a"] = [new]
            best["answerNote"] = "同题在两版转录中答案不一致，按技术事实判为 %s（原记 %s）。" % (new, "、".join(was) or "空")
            ex["swtask3:%d" % best["no"]] = dict(ex["basesw:%d" % seq])
            done.append((best["no"], "、".join(was), new, "（另一版同步）" + best.get("q", "")[:40]))

json.dump(bs, open(os.path.join(D, "base-sw.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(sw, open(os.path.join(D, "sets", "swtask3.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
mb = ex.setdefault("meta", {}).setdefault("banks", {})
mb["basesw"] = len([k for k in ex if k.startswith("basesw:")])
mb["swtask3"] = len([k for k in ex if k.startswith("swtask3:")])
ex["meta"]["total"] = len([k for k in ex if ":" in k])
json.dump(ex, open(os.path.join(D, "explain.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for row in done:
    print("  #%-4s %s → %s  %s" % row)
print("修正 %d 处（含另一版同步）" % len(done))