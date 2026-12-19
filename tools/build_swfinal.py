# -*- coding: utf-8 -*-
"""
基础软件期末卷（openEuler / openGauss）转录入库。
源材料：两张考场卷子照片（15 选择 + 20 判断），手写标记为卷面作答；
与既有 basesw 145 题重叠的，核定答案沿用既有口径；卷面与核定冲突的，
在 doubtNote 里写明，不冒充核定结果。

字段口径：
  paper：卷面手写标记（学生在卷子上选的）
  a：核定答案（既有题库口径；新题按命令/教材口径推定，已在备注标注）
产物：data/sets/swfinal.json（一套一库，独立于 basesw）
维护：data/sets/index.json 加一条；data/sets/crosscheck.json 挂双版对照。
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SETS = os.path.join(ROOT, "data", "sets")

# no, t, topic, q, options, paper(卷面), answer(核定), note
Q = [
    (1, "s", "数据库连接", "要求只把两个表中所有满足连接条件的数据记录返回，应该使用如下哪种连接( )。",
     ["内连接", "右外连接", "全外连接", "左外连接"], ["A"], ["A"], ""),
    (2, "m", "openEuler 服务管理", "以下哪些选项属于命令 systemctl 的功能?( )",
     ["启动、重启、停止服务", "重启、关闭系统", "设置服务为开机启动", "收集操作系统串口信息"],
     ["A", "B", "C"], ["A", "B", "C"], "与既有题库 32 题一致；D 为串口信息采集，不属于服务管理。"),
    (3, "s", "openGauss 模式", "tpcds 模式中存在表 customer，不能成功删除 tpcds 模式是( )。",
     ["drop schema tpcds", "drop schema tpcds cascade",
      "drop table tpcds.customer; drop schema tpcds", "drop table tpcds.customer;"],
     ["A"], ["A"], "无 CASCADE 且模式内仍有表，DROP SCHEMA 会失败；先删表或带 CASCADE 才成功。"),
    (4, "m", "openEuler 用户与组", "以下关于 chgrp 命令的描述中，哪些选项是正确的?( )",
     ["指定在创建文件时进行权限掩码的预设", "用于修改文件的所有者",
      "用于对文件或目录的所属群组进行更改", "用于配置文件权限"],
     ["A", "C", "D"], ["C"], "卷面选了 A/C/D；按命令口径 chgrp 只改所属群组，A 是 umask、B 是 chown、D 是 chmod，正确项为 C。"),
    (5, "s", "数据库类型", "以下哪个类型用来存储变长大对象二进制数据( )。",
     ["BYTE", "RAW", "CLOB", "BLOB"], ["D"], ["D"], ""),
    (6, "s", "数据库运算符", "数据库的逻辑操作符中，以下哪个操作符运算优先级最低?",
     ["NOT", "OR", "AND", "OP"], ["B"], ["B"], "优先级 NOT > AND > OR，OR 最低。"),
    (7, "m", "openEuler 文件系统", "以下哪些选项是 openEuler 支持的本地文件系统类型?( )",
     ["Btrfs", "ext4", "xfs", "nfs"], ["A", "B", "D"], ["A", "B", "D"], "沿用既有题库 30 题口径；nfs 严格说属网络文件系统，此项待核。"),
    (8, "m", "openGauss 表设计", "关于 openGauss 表设计，以下哪些说法是正确的?( )",
     ["尽量通过聚簇/局部聚簇实现热数据的连续存储，将随机 I/O 转换为连续 I/O",
      "对于频繁更新的 astore 表，需要制定较小的填充因子",
      "规划好表结构设计，避免添加字段、修改字段类型或长度",
      "COMMENT 是注释，需要在设计的时候根据实际情况添加"],
     ["B", "D"], ["B", "D"], "卷面标记 B/D；A、C 两项口径待核，未替卷面改答案。"),
    (9, "s", "openGauss 分区", "商店想根据商品价格对商品信息表进行分区，哪种分区表最符合使用场景?( )",
     ["间隔分区表", "列表分区表", "范围分区表", "逻辑分区表"], ["C"], ["C"], "价格是连续数值区间，用范围分区。"),
    (10, "m", "openEuler 内存管理", "在 openEuler 中，以下哪些是页面置换算法（）",
     ["FCFS", "LFU", "LRU", "FIFO"], ["B", "C", "D"], ["B", "C", "D"], "FCFS 是作业调度算法，不是页面置换算法。"),
    (11, "m", "StratoVirt 虚拟化", "以下选项哪些是 StratoVirt 的核心架构?（）",
     ["BootLoader", "OCI 兼容接口", "KVM Hypervisor", "MicroVM"], ["A", "B", "D"], ["A", "B", "D"], ""),
    (12, "m", "openEuler 服务管理", "以下哪些选项属于命令 systemctl 的功能?( )",
     ["启动服务", "重启服务", "设置服务为开机启动", "关闭系统"], ["A", "B", "C", "D"], ["A", "B", "C"],
     "卷面 D（关闭系统）也打了勾；systemctl poweroff/reboot 属系统管理子命令，是否计入“服务功能”待核，暂按既有口径 ABC。"),
    (13, "m", "openGauss 备份", "以下哪些工具可以实现 openGauss 数据库的逻辑备份?（）",
     ["gs_dumpall", "PITR", "gs_dump", "IVM 快照"], ["A", "C"], ["A", "C"], "PITR 是恢复机制，IVM 快照是物理备份手段。"),
    (14, "s", "openEuler 权限", "openEuler 管理员需将某文件的组外成员的权限设为只读，组内成员的权限设为读写，所有者拥有全部权限，以下哪个选项是对应的权限值?",
     ["777", "764", "674", "647"], ["B"], ["B"], "所有者 7、组 6、其他 4，即 764；字母随本卷选项顺序为 B。"),
    (15, "s", "openEuler 权限", "在 openEuler 中文件权限由四部分组成，以下哪一项是第三部分所表示的权限?",
     ["其他用户的权限", "文件所有者所在组的权限", "文件类型", "文件所有者的权限"], ["B"], ["B"],
     "四部分顺序为：类型 / 所有者 / 所属组 / 其他用户，第三部分是所属组；字母随本卷选项顺序为 B。"),

    (16, "j", "Samba 服务", "Samba 服务器可以充当文件共享服务器。", ["正确", "错误"], ["A"], ["A"], "与既有 140 题（只能充当文件共享服务器）方向相反，口径为可充当。"),
    (17, "j", "进程间通信", "在 openEuler 中全局变量是效率最高的进程间通讯方式。", ["正确", "错误"], ["B"], ["B"], ""),
    (18, "j", "openEuler 安全", "openEuler 22.03 LTS 版本的 SELINUX 默认开启。", ["正确", "错误"], ["A"], ["A"], ""),
    (19, "j", "硬件架构", "华为鲲鹏 920 处理器支持 A64 指令集。", ["正确", "错误"], ["A"], ["A"], "与既有 43 题（只支持 A32 不支持 A64）方向相反。"),
    (20, "j", "openGauss 分区", "哈希分区器根据表的一列，为每个分区指定模数和余数，将要插入表的记录划分到对应的分区中，每个分区所持有的行都需要满足条件: 分区键的值除以为其指定的模数将产生为其指定的余数。", ["正确", "错误"], ["A"], ["A"], ""),
    (21, "j", "openEuler 权限", "对于目录类型的文件而言，x 权限表示指定用户可以执行该文件。", ["正确", "错误"], ["B"], ["B"], "目录的 x 表示可进入/遍历，不是执行文件。"),
    (22, "j", "数据模型", "在数据层次模型中，节点可以有一个以上的双亲。", ["正确", "错误"], ["B"], ["B"], "层次模型每个节点只有一个双亲。"),
    (23, "j", "openEuler 内核", "openEuler 系统支持使用第三方驱动打补丁。", ["正确", "错误"], ["A"], ["B"],
     "卷面打 √；与既有 67 题（内核热补丁不支持给第三方驱动打补丁）方向相反。第三方驱动打补丁的支持边界待核，核定口径为错。"),
    (24, "j", "openEuler 权限", "在 openEuler 中，文件的权限包括文件所有者、文件所有者所属组、其他用户对该文件所拥有的权限。", ["正确", "错误"], ["A"], ["A"], ""),
    (25, "j", "硬件架构", "处理器缓存是动态随机访问存储器。", ["正确", "错误"], ["B"], ["B"], "缓存用 SRAM，不是 DRAM。"),
    (26, "j", "账号管理", "用户若不在有效使用期内，需要重新设定账号的有效期。", ["正确", "错误"], ["B"], ["A"],
     "卷面打 ×，既有核定口径为 √；此处沿用核定，冲突保留在备注里待核。"),
    (27, "j", "数据库函数", "函数 instr(string1,string2,int1,int2)中，第二个 int 表示字符串结束匹配的位置。", ["正确", "错误"], ["B"], ["B"], "第二个 int 是出现次数序号，不是结束位置。"),
    (28, "j", "硬件架构", "哈佛结构是将程序指令和数据分开存储的存储器结构。", ["正确", "错误"], ["B"], ["A"],
     "卷面打 ×，既有核定口径为 √；此处沿用核定，冲突保留在备注里待核。"),
    (29, "j", "内存管理", "在 openEuler 中，虚拟内存管理的无需相应的硬件支持。", ["正确", "错误"], ["B"], ["B"], "虚拟内存管理需要 MMU 等硬件支持；与既有 101 题方向相反。"),
    (30, "j", "openGauss 部署", "openGauss 数据库可以采用分布式架构进行部署。", ["正确", "错误"], ["A"], ["A"], "与既有 106 题（只能采用分布式架构）方向相反。"),
    (31, "j", "openGauss 运维", "在 openGauss 操作与维护阶段，应严禁修改数据目录下文件名和权限。", ["正确", "错误"], ["A"], ["A"], ""),
    (32, "j", "openGauss 表空间", "在删除一个表空间之前，表空间里面不能有任何数据库对象，否则会报错。", ["正确", "错误"], ["A"], ["A"], ""),
    (33, "j", "StratoVirt 虚拟化", "StratoVirt 最大支持 256 个 CPU。", ["正确", "错误"], ["B"], ["B"], "256 vCPU 超出 StratoVirt 规格上限，判定为错；具体上限值待核。"),
    (34, "j", "网络基础", "广播地址是指到达网段上所有主机的地址。", ["正确", "错误"], ["A"], ["A"], ""),
    (35, "j", "软件迁移", "用户可以借助 openEuler Devkit 工具套件完成软件迁移。", ["正确", "错误"], ["A"], ["A"], ""),
]

# 双版对照：套题号 -> (既有库题号, 相似度, 状态)
XCHECK = {
    2:  ("32", "1.00", "一致"),
    4:  ("29", "0.90", "互补"),
    6:  ("116", "0.98", "一致"),
    7:  ("30", "0.96", "一致"),
    9:  ("115", "0.98", "一致"),
    10: ("88", "0.97", "一致"),
    11: ("99", "0.97", "一致"),
    12: ("32", "0.92", "一致"),
    14: ("82", "0.95", "一致"),
    15: ("114", "0.95", "一致"),
    16: ("140", "0.90", "反义"),
    17: ("123", "0.96", "一致"),
    18: ("62", "0.96", "一致"),
    19: ("43", "0.90", "反义"),
    20: ("48", "0.96", "一致"),
    21: ("54", "0.96", "一致"),
    22: ("56", "0.96", "一致"),
    23: ("67", "0.90", "反义"),
    25: ("90", "0.96", "一致"),
    26: ("94", "0.96", "冲突"),
    27: ("98", "0.96", "一致"),
    28: ("100", "0.96", "冲突"),
    29: ("101", "0.90", "反义"),
    30: ("106", "0.90", "反义"),
    32: ("131", "0.96", "一致"),
    34: ("141", "0.96", "一致"),
    35: ("146", "0.96", "一致"),
}


def main():
    questions = []
    for no, t, topic, q, o, paper, a, note in Q:
        item = {
            "no": no, "t": t, "q": q, "o": o, "a": a, "paper": paper,
            "ansRaw": "".join(a) if t != "j" else ("正确" if a == ["A"] else "错误"),
            "sn": no, "topic": topic,
        }
        if note:
            item["doubtNote" if ("待核" in note or "冲突" in note) else "answerNote"] = note
        questions.append(item)

    s = sum(1 for x in questions if x["t"] == "s")
    m = sum(1 for x in questions if x["t"] == "m")
    j = sum(1 for x in questions if x["t"] == "j")
    stats = {"n": len(questions), "s": s, "m": m, "j": j, "f": 0,
             "withAnswer": len(questions), "dropped": 0}

    meta = {
        "key": "swfinal",
        "name": "基础软件期末卷（openEuler / openGauss）",
        "source": "考场卷子照片两张（15 选择 + 20 判断）",
        "uploaded": "2026-12-16",
        "note": "一套一库，独立于 basesw；paper 为卷面手写标记，a 为核定口径，重叠题沿用既有答案。",
    }
    blob = {"schema": "tkc.set/1", "meta": meta, "stats": stats, "questions": questions}
    os.makedirs(SETS, exist_ok=True)
    with open(os.path.join(SETS, "swfinal.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(blob, f, ensure_ascii=False, indent=1)

    # 索引
    idx_p = os.path.join(SETS, "index.json")
    idx = json.load(open(idx_p, encoding="utf-8")) if os.path.exists(idx_p) else {"schema": "tkc.sets/1", "sets": []}
    idx["sets"] = [x for x in idx.get("sets", []) if x["key"] != "swfinal"]
    idx["sets"].append({"key": "swfinal", "name": meta["name"], "source": meta["source"],
                        "case": "C", "uploaded": meta["uploaded"], "stats": stats})
    with open(idx_p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(idx, f, ensure_ascii=False, indent=1)

    # 双版对照
    xc_p = os.path.join(SETS, "crosscheck.json")
    xc = json.load(open(xc_p, encoding="utf-8")) if os.path.exists(xc_p) else {"meta": {}, "q": {}}
    xc.setdefault("meta", {})["set"] = "swfinal"
    xc.setdefault("meta", {})["bank"] = "basesw"
    qmap = xc.setdefault("q", {})
    for k in list(qmap):
        if k.startswith("swfinal:"):
            del qmap[k]
    for no, (bank, r, state) in XCHECK.items():
        qmap["swfinal:%d" % no] = {"bank": "basesw", "no": int(bank), "r": r, "state": state}
    matched = sum(1 for v in qmap.values() if v["bank"] == "basesw")
    xc["meta"]["matched"] = matched
    xc["meta"]["total"] = len(questions)
    xc["meta"]["conflict"] = sum(1 for v in qmap.values() if v["state"] == "冲突")
    with open(xc_p, "w", encoding="utf-8", newline="\n") as f:
        json.dump(xc, f, ensure_ascii=False, indent=1)

    print("swfinal:", len(questions), "题（s %d / m %d / j %d）" % (s, m, j),
          "| 对照", matched, "冲突", xc["meta"]["conflict"])


if __name__ == "__main__":
    main()
