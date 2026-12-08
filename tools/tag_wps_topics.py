#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""给 data/wps/library.json 的条目加一层“我们自己的主题口径”。

原目录树是按人的摆放习惯长的（专业软件 / Explosive-level project / 按日期收集…），
主题层是按“拿来干什么”重排：同一件事的资料，不管散在哪一层，都归到同一个主题。
幂等：只覆盖 topic 字段，不动其余字段。stats.topics 一并刷新。
"""
import json, os, re
from collections import Counter, OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "data", "wps", "library.json")

# 顺序即展示顺序：先日常最常找的，再往专门里排
TOPICS = [
    ("华为与ICT", [r"华为", r"HCIA", r"HCIP", r"HCIE", r"ict", r"eNSP", r"数通", r"路由", r"交换"]),
    ("网络与安全", [r"网安", r"网络", r"安全", r"渗透", r"攻防", r"ctf", r"防火墙", r"漏扫", r"靶场"]),
    ("AI与大模型", [r"\bAI\b", r"人工智能", r"智能体", r"agent", r"大模型", r"deepseek", r"机器学习", r"python.*ai"]),
    ("Linux与运维", [r"linux", r"openEuler", r"centos", r"ubuntu", r"shell", r"运维", r"docker", r"k8s", r"kubernetes", r"pve", r"esxi", r"服务器"]),
    ("虚拟机与系统镜像", [r"VMware", r"VirtualBox", r"虚拟机", r"镜像", r"iso", r"win(dows)?\s*(10|11|server)", r"kali", r"pe\b"]),
    ("编程与开发环境", [r"python", r"pycharm", r"idea", r"jetbrains", r"vscode", r"git", r"java", r"nodejs", r"编程", r"开发工具", r"codearts"]),
    ("办公与文档工具", [r"office", r"wps", r"pdf", r"word", r"excel", r"ppt", r"adobe", r"acrobat", r"xmind", r"typora", r"markdown"]),
    ("比赛与赛项资料", [r"比赛", r"大赛", r"赛项", r"样题", r"初赛", r"决赛", r"技能", r"金砖", r"无人机", r"农工"]),
    ("课件与教材", [r"课件", r"教材", r"讲义", r"大纲", r"知识库", r"笔记", r"教程", r"课程"]),
    ("题库与真题", [r"题库", r"真题", r"试卷", r"答案", r"习题", r"刷题"]),
    ("认证与授权", [r"认证", r"授权", r"license", r"注册机", r"破解"]),
    ("系统与装机", [r"windows", r"server", r"iso", r"dvd", r"\bpe\b", r"量产", r"驱动", r"godmode", r"装机", r"u盘", r"启动盘"]),
    ("项目与自研", [r"自给自足", r"自研", r"siliconmeta", r"daometa", r"project", r"大道元灵", r"元时代", r"supabase", r"产品产出", r"开发"]),
    ("软件仓库", [r"专业软件", r"军火库", r"浏览器", r"软件", r"工具", r"安装包", r"\.exe", r"\.msi", r"\.rar", r"\.zip", r"\.7z"]),
    ("资源导航", [r"网站", r"网盘", r"ftp", r"vpn", r"公众号", r"导航", r"资源"]),
    ("其他资料", []),
]


def pick(name, path):
    hay = (name + " " + path).lower()
    for topic, pats in TOPICS:
        for p in pats:
            if re.search(p, hay, re.I):
                return topic
    return "其他资料"


def main():
    d = json.load(open(P, encoding="utf-8"))
    cnt = Counter()
    for it in d["items"]:
        t = pick(it.get("n", ""), it.get("p", ""))
        it["topic"] = t
        cnt[t] += 1
    order = [t for t, _ in TOPICS]
    tops = OrderedDict((k, cnt[k]) for k in order if cnt.get(k))
    d.setdefault("stats", {})["topics"] = tops
    json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("topics:", " / ".join("%s %d" % (k, v) for k, v in tops.items()))


if __name__ == "__main__":
    main()