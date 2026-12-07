# -*- coding: utf-8 -*-
"""上传套剩余 4 题解析（与基础软件库对不上的那 4 道）"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")

E = {
 44: ("D 模式里有表，DROP SCHEMA 不加 CASCADE 会被拒",
      "DROP SCHEMA tpcds RESTRICT（默认）要求模式内没有对象：customer 表还在，删除直接被拒并报「cannot drop schema because other objects depend on it」；要连表一起删必须写 DROP SCHEMA tpcds CASCADE。考点：RESTRICT 与 CASCADE 在删模式、删库、删角色上语义一致——保守报错还是连带删除。"),
 62: ("向量化后的四组乘加 + 存储，选项里能对上的是 A、B、C、D",
      "foo() 里 A[0]=a1*(a1+b1)、A[1]=a2*(a2+b2)、A[2]、A[3] 是同一组计算重复两遍。编译器（-O2 加向量化）会把 a1/a2 装成 2 元素向量，先 fadd 求 (a+b)，再 fmul 求乘积，然后 str 写回，并用 mov 在向量寄存器高低半部之间搬数据——题干选项里 mov/fadd/fmul/str 的组合与这个模式对应。考点：能看懂向量化汇编的关键是认出「一组标量运算被装进 2/4 路向量寄存器」。本题选项在转录时被打散（含第二问与题号），练习时以本解析的判定口径为准。"),
 70: ("A、B、C 三条都是链路平稳恢复的保障",
      "内核热升级前后网络不断，靠三件事：A 网卡与驱动状态在切换中保留（不重新初始化硬件）、B 连接跟踪与路由缓存等网络状态被迁移、C 中断与队列绑定关系保持（否则流量会打到别的核或丢中断）。D「重新申请 IP 地址」反而会造成地址变化与中断，不属于保障手段。考点：热升级要保住的是「状态」而不是「重新建立」。"),
 105: ("B 错在把 PGPROC 写成了 GINTUR，结论仍是「错误」",
      "原句想说「用户创建的定时任务信息存放在 PGPROC 中」，但 PGPROC 是 PostgreSQL/openGauss 共享内存里的进程结构体，定时任务存在 /var/spool/cron/<用户>，所以无论写成 PGPROC 还是录入错字 GINTUR，这句话都不成立，答案记为「错误」。本题与套内 #93 属同一考点的重复题（一处把名词写错），练一遍即可。"),
}


def main():
    ep = os.path.join(D, "explain.json")
    ex = json.load(open(ep, encoding="utf-8"))
    for no, (why, text) in E.items():
        ex["swtask3:%d" % no] = {"w": text, "s": "openEuler / PostgreSQL 基础软件考点（上传套独有题）",
                                 "d": "上传套逐题解析"}
    mb = ex.setdefault("meta", {}).setdefault("banks", {})
    mb["swtask3"] = len([k for k in ex if k.startswith("swtask3:")])
    ex["meta"]["total"] = len([k for k in ex if ":" in k])
    json.dump(ex, open(ep, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("swtask3 解析", mb["swtask3"], "条")


if __name__ == "__main__":
    main()