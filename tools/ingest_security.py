# 网安板块数据：把「网盾安全大师课 V7.0」大纲（2494 节点）与用户给的一批平台入口
# 整理成站点能直接吃的 JSON。大纲原始数据是课程页 assets/data.js 里的 window.COURSE_DATA。
import io, json, os, re

ROOT = r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\tiku-hub"
SRC = r"I:\UserData\35342\Doubao\chats\2026-11-27\new-chat-3\dagang.json"
OUT = os.path.join(ROOT, "data", "security")

# 原文里两个模块名被排版空格拆开（"J S 逆向" / "A I 安全"），其余标题不动
FIX = {"J S": "JS", "A I": "AI"}


def fix(t):
    for a, b in FIX.items():
        t = t.replace(a, b)
    return t.strip()


def build_outline():
    d = json.load(io.open(SRC, encoding="utf-8"))
    nodes = d["nodes"]
    by_id = {n["id"]: n for n in nodes}
    kids = {}
    for n in nodes:
        kids.setdefault(n.get("parent"), []).append(n["id"])

    # 一级模块归属的阶段，往下继承
    def phase_of(n):
        cur, guard = n, 0
        while cur is not None and guard < 20:
            if cur.get("phase"):
                return cur["phase"]
            cur = by_id.get(cur.get("parent"))
            guard += 1
        return ""

    # 某节点下的叶子/知识点数（level>=3 的节点算知识点）
    def count_topics(nid):
        c, stack = 0, list(kids.get(nid, []))
        while stack:
            k = stack.pop()
            kn = by_id[k]
            if kn["level"] >= 3:
                c += 1
            stack.extend(kids.get(k, []))
        return c

    phases = []
    for p in d["phases"]:
        mods = []
        for n in nodes:
            if n["level"] != 1 or (n.get("phase") or "") != p["code"]:
                continue
            mods.append({"id": n["id"], "title": fix(n["title"]), "count": count_topics(n["id"])})
        phases.append({"code": p["code"], "name": p["name"], "modules": mods,
                       "count": sum(m["count"] for m in mods)})

    # 扁平节点表：[id, parent, level, title, phase]
    flat = []
    for n in nodes:
        flat.append([n["id"], n.get("parent"), n["level"], fix(n["title"]), phase_of(n)])

    topics = sum(1 for n in nodes if n["level"] >= 3)
    ai = sum(1 for n in nodes if "AI" in fix(n["title"]) or "[AI]" in n["title"])
    vol = {
        "schema": "ld.sec.outline/1",
        "meta": {
            "title": "网盾安全大师课", "version": d["meta"].get("version"),
            "author": d["meta"].get("author"), "owner": "武汉网盾科技",
            "source": "http://111.170.148.174:12345/dagang.html",
            "note": "课程页原始数据解析重建，标题只做空格清洗，未改内容",
        },
        "stats": {"nodes": len(nodes), "modules": sum(len(p["modules"]) for p in phases),
                  "phases": len(phases), "topics": topics, "ai": ai},
        "phases": phases,
        "nodes": flat,
    }
    return vol


PLATFORMS = {
    "schema": "ld.sec.plat/1",
    "updated": "2026-12-21",
    "groups": [
        {
            "key": "bugbounty", "name": "第三方众测", "hint": "新手友好，注册就能看公开项目；先从低危、重复率低的项目练手感。",
            "items": [
                {"name": "补天平台", "org": "奇安信", "url": "https://www.butian.net/", "tag": "新手多"},
                {"name": "漏洞盒子", "org": "斗象", "url": "https://www.vulbox.com/", "tag": "老牌"},
                {"name": "火线安全", "org": "火线", "url": "https://www.huoxian.cn/", "tag": "企业众测"},
                {"name": "漏洞银行", "org": "漏洞银行", "url": "https://www.bugbank.cn/", "tag": "赏金"},
                {"name": "360 众测", "org": "360", "url": "https://zhongce.360.cn/", "tag": "大厂"},
                {"name": "春秋云测", "org": "永信至诚", "url": "https://zhongce.ichunqiu.com/", "tag": "靶场起家"},
                {"name": "雷神众测", "org": "安恒", "url": "https://www.bountyteam.com/", "tag": "认证加成"},
            ],
        },
        {
            "key": "src", "name": "企业官方 SRC", "hint": "响应快、奖励正规；先读各家公告范围，越界测试要担责。",
            "items": [
                {"name": "腾讯 SRC", "org": "腾讯", "url": "https://security.tencent.com/", "tag": "积分兑换"},
                {"name": "阿里 SRC · 先知", "org": "阿里巴巴", "url": "https://security.alibaba.com/", "tag": "社区活跃"},
                {"name": "百度 SRC", "org": "百度", "url": "https://sec.baidu.com/", "tag": "长期开放"},
                {"name": "字节跳动 SRC", "org": "字节", "url": "https://security.bytedance.com/", "tag": "奖励高"},
                {"name": "美团 SRC", "org": "美团", "url": "https://security.meituan.com/", "tag": "审核快"},
                {"name": "京东 SRC", "org": "京东", "url": "https://security.jd.com/", "tag": "电商场景"},
                {"name": "华为 SRC", "org": "华为", "url": "https://bugbounty.huawei.com/", "tag": "设备类"},
            ],
        },
        {
            "key": "cve", "name": "官方权威漏洞库", "hint": "查历史漏洞与编号用这两家；写报告、做合规引用都以它们为准。",
            "items": [
                {"name": "CNVD 国家信息安全漏洞共享平台", "org": "CNCERT", "url": "https://www.cnvd.org.cn/", "tag": "公告/补丁"},
                {"name": "CNNVD 国家信息安全漏洞库", "org": "中国信息安全测评中心", "url": "https://www.cnnvd.org.cn/", "tag": "编号权威"},
            ],
        },
        {
            "key": "study", "name": "课程与资料入口", "hint": "课程与资料在对方平台，登录/权限各自独立；本站只做导航，不转载内容。",
            "items": [
                {"name": "全栈 AI 渗透班 · 课程大纲 V7.0", "org": "网盾（内网）", "url": "http://111.170.148.174:12345/dagang.html", "tag": "内网地址"},
                {"name": "网盾学习平台", "org": "网盾", "url": "https://study.wangdun.cn/", "tag": "需登录"},
                {"name": "武汉网盾科技官网", "org": "网盾", "url": "https://www.wangdun.cn/", "tag": "公司"},
                {"name": "360 智榜样安全学习资料", "org": "飞书 wiki", "url": "https://mcnkkrhvs0cz.feishu.cn/wiki/QFZIw2MxfifrbXkhfmNcXJNxnSf", "tag": "需飞书账号"},
            ],
        },
    ],
}


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    vol = build_outline()
    io.open(os.path.join(OUT, "outline.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(vol, ensure_ascii=False, separators=(",", ":")))
    io.open(os.path.join(OUT, "platforms.json"), "w", encoding="utf-8", newline="\n").write(
        json.dumps(PLATFORMS, ensure_ascii=False, indent=1))
    st = vol["stats"]
    print("outline:", st)
    for p in vol["phases"]:
        print("  ", p["code"], p["name"], len(p["modules"]), "模块", p["count"], "知识点",
              " / ".join(m["title"] for m in p["modules"]))
    print("bytes", os.path.getsize(os.path.join(OUT, "outline.json")))
