# -*- coding: utf-8 -*-
"""生成 Linux / Python 两门课的单页：docs/linux.html、docs/python.html。

一科一页：网络那页管拓扑与命令，这两页各管自己的一门——
  01 口径（考点从哪来、哪部分是自拟）
  02 速查（命令 / 语法，按考试答题顺序排）
  03 考点清单（来自 data/final.json，勾选写回 ld.final.v1，与主站期末冲刺同一份进度）
  04 自测（原 8 题 + 本页补的 6 题，选完即判，也写回 ld.final.v1）
  05 虚练台（Linux 有 8 关假终端；Python 待开，明写）
  06 缺口

数据来源分三档，页面上不混：
  1. 可核：final.json 里的章节与考点、题库统计、虚练台关卡名
  2. 我的推论：考点归到哪一章更该先背、缺口有多大
  3. 待补：学校大纲、真题、Python 虚练关
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def ship_css():
    src = os.path.join(ROOT, "site", "course.css")
    dst = os.path.join(ROOT, "docs", "assets", "course.css")
    data = open(src, "rb").read()
    open(dst, "wb").write(data)
    return len(data)


# ---------------------------------------------------------------- 速查内容
SPEED = {
    "linux": [
        ("文件与目录", [
            ("pwd", "当前在哪个目录"),
            ("ls -l / -a / -h", "详细列表 / 含隐藏文件 / 人类可读大小"),
            ("cd ~ / cd .. / cd -", "回家目录 / 上一级 / 回上一个所在目录"),
            ("cp -r 源 目标", "复制目录要 -r"),
            ("mv 源 目标", "移动；同目录内就是改名"),
            ("rm -rf 目录", "删目录；不带回收站，手别抖"),
            ("mkdir -p a/b/c", "一次建多层"),
            ("ln -s 目标 链接名", "软链接；硬链接用 ln，不能跨分区"),
            ("find / -name '*.conf'", "按名字全盘找"),
        ]),
        ("看内容与搜文本", [
            ("cat / less 文件", "短文件直接 cat，长文件 less 翻页"),
            ("head -n 20 文件 / tail -n 20 文件", "前 / 后 20 行"),
            ("tail -f 日志", "盯日志实时追加（排错最常用）"),
            ("grep -n 关键词 文件", "带行号筛；-i 忽略大小写，-v 反选，-r 递归"),
            ("grep -c 关键词 文件", "只数有多少行命中"),
            ("wc -l 文件", "数行数"),
        ]),
        ("权限", [
            ("ls -l", "七列：类型权限 硬链接 属主 属组 大小 时间 名字"),
            ("chmod 640 文件", "属主 rw-、同组 r--、其他 ---"),
            ("chmod u+x 脚本", "符号法：u/g/o + r/w/x，-=去掉"),
            ("chown 用户:组 文件", "改属主与属组；-R 递归"),
            ("umask", "新建文件的默认权限掩码，常见 022"),
        ]),
        ("用户与组", [
            ("id 用户名", "看 uid / gid / 所属组"),
            ("useradd -m -s /bin/bash 名字", "建用户并给家目录与 shell"),
            ("passwd 名字", "设密码"),
            ("usermod -aG 组 用户", "加进附加组；漏 -a 会把原有组冲掉"),
            ("/etc/passwd", "七段：名字:x:UID:GID:描述:家目录:登录shell"),
            ("su - 用户 / sudo 命令", "切身份 / 借权执行"),
        ]),
        ("进程与服务", [
            ("ps aux | grep 名字", "找进程；看 PID 与 CPU/内存"),
            ("top / htop", "实时看负载"),
            ("kill -9 PID", "强杀；先试 kill -15"),
            ("systemctl status 服务", "看是否 active (running)"),
            ("systemctl start / restart / enable 服务", "起 / 重启 / 开机自启（enable 不等于现在启动）"),
            ("journalctl -u 服务 -n 50", "看这个服务最近 50 行日志"),
            ("ss -lntp", "谁在监听哪个端口，带进程名"),
        ]),
        ("磁盘与挂载", [
            ("df -h", "各分区用了多少（看容量）"),
            ("du -sh 目录", "这个目录占多大（找谁吃满）"),
            ("lsblk", "块设备树：盘和分区"),
            ("mount / umount", "挂上 / 卸下"),
            ("/etc/fstab", "开机自动挂载写这里，写完 mount -a 验"),
        ]),
        ("网络", [
            ("ip addr / ip route", "地址与路由（老命令 ifconfig / route）"),
            ("ping -c 4 目标", "通不通"),
            ("ss -lntp", "本机监听端口"),
            ("nmcli connection show", "看连接配置（CentOS 系）"),
            ("/etc/resolv.conf", "DNS 服务器写在 nameserver 行"),
            ("hostnamectl set-hostname 名字", "改主机名"),
        ]),
        ("打包、定时、日志", [
            ("tar czf lab.tgz 目录", "打包并 gzip 压缩"),
            ("tar xzf lab.tgz", "解开"),
            ("crontab -e / -l", "编辑 / 列出定时任务"),
            ("分 时 日 月 周 命令", "五段：0 3 * * * 是每天 03:00"),
            ("/var/log/", "messages、auth.log、secure 都在这层"),
        ]),
    ],
    "python": [
        ("基础与类型", [
            ("缩进即语法", "同一块缩进必须一致，Tab 与空格别混"),
            ("type(x) / isinstance(x, int)", "看类型 / 判断类型（子类也算）"),
            ("int float bool str None", "bool 是 int 的子类；None 只有一个"),
            ("list 有序可变 / tuple 不可变 / dict 键值 / set 去重", "选容器先问要不要改、要不要顺序、要不要去重"),
            ("input()", "永远返回 str，要数就 int() 转"),
        ]),
        ("运算符与字符串", [
            ("/ 真除 // 整除 % 取余 ** 幂", "7/2=3.5，7//2=3，-7//2=-4（向下取整）"),
            ("== 比内容，is 比是不是同一个对象", "小整数与字符串驻留会骗人，比较值一律用 =="),
            ("in / not in", "成员判断，字符串、列表、字典键都能用"),
            ("f\"{name} {score:.1f}\"", "格式化与小数位"),
            ("split / join / strip / replace / find / startswith", "字符串六件套"),
            ("s[a:b:c]", "切片含头不含尾，负索引从尾部算"),
        ]),
        ("流程控制", [
            ("if / elif / else", "条件里 0、''、[]、{}、None 都为假"),
            ("for x in 可迭代", "range(start, stop, step) 不含 stop"),
            ("while 条件", "记得让条件会变，否则死循环"),
            ("break / continue", "跳出整个循环 / 跳过本轮"),
            ("for ... else", "没被 break 才执行 else"),
        ]),
        ("函数", [
            ("def f(a, b=1, *args, **kwargs)", "位置、默认、可变位置、可变关键字"),
            ("默认参数别用 [] / {}", "默认值只算一次，会在调用间共享"),
            ("return 多值", "实际返回元组，可解包"),
            ("lambda x: x*2", "配合 sorted(key=) / map / filter"),
            ("global", "函数里改全局变量要先声明"),
        ]),
        ("容器进阶", [
            ("[x*2 for x in range(5) if x%2==0]", "列表推导；字典、集合同理"),
            ("sorted(seq, key=len, reverse=True)", "返回新列表；list.sort 才是原地"),
            ("copy.copy / copy.deepcopy", "浅拷贝只复制第一层"),
            ("enumerate / zip", "同时拿下标与值 / 并行遍历"),
            ("dict.get(k, 0) / Counter", "统计频次的两条路"),
        ]),
        ("文件与异常", [
            ("with open(p, encoding='utf-8') as f", "自动关闭；模式 r/w/a/rb"),
            ("read / readline / readlines", "整读 / 一行 / 全部行成列表"),
            ("try / except / else / finally", "else 是没异常时走，finally 一定走"),
            ("except ValueError as e", "捕具体异常，别裸 except"),
            ("raise", "主动抛；自定义异常继承 Exception"),
        ]),
        ("面向对象", [
            ("class A: def __init__(self, x)", "self 必须写在参数首位"),
            ("类属性 vs 实例属性", "类属性共享，改它影响所有实例"),
            ("class B(A): super().__init__()", "继承与父类初始化"),
            ("@classmethod / @staticmethod", "类方法收 cls，静态方法什么都不收"),
            ("__str__ / __len__ / __eq__", "决定打印、长度、比较行为"),
        ]),
        ("模块与标准库", [
            ("import m / from m import f / import m as n", "三种导入"),
            ("if __name__ == '__main__':", "只在直接运行时执行"),
            ("os / sys / json / datetime / random / re", "常用六件"),
            ("json.dumps(obj, ensure_ascii=False)", "中文不转义"),
            ("venv + pip", "虚拟环境隔离依赖"),
        ]),
        ("常见算法", [
            ("冒泡 / 选择排序", "双层循环，O(n²)"),
            ("二分查找", "前提有序，每次砍一半，O(log n)"),
            ("递归", "必须有出口，斐波那契、阶乘是典型"),
            ("频次统计", "dict.get(k,0)+1 或 Counter"),
        ]),
    ],
}

# 每门课一句「这章最该先背什么」——我的建议，不是教材原文
TIP = {
    "linux": {
        "一、文件与目录": "先把 cp -r、mv、ln -s 的差别背死，考试最爱在这里埋坑。",
        "二、权限与用户": "ls -l 七列 + chmod 数字法 + /etc/passwd 七段，这三样撑起权限与账号题。",
        "三、进程与服务": "systemctl 四件套（start / enable / status / restart）要能分清 enable 不等于现在起。",
        "四、磁盘与文件系统": "df 看分区容量、du 看目录占多大，两个别混；fstab 写完先 mount -a 验。",
        "五、网络与远程": "ip addr / ip route / ss -lntp 三条能定位九成网络题；ssh 端口与 root 直登是常考点。",
        "六、文本处理与脚本": "grep / tail -f / crontab 五段，加一个 tar 打包，脚本题基本就这些。",
    },
    "python": {
        "一、基础语法与数据类型": "可变与不可变是后面所有坑的根，先分清 list / tuple / dict / set。",
        "二、运算符与字符串": "// 的向下取整和切片含头不含尾，是选择题高频。",
        "三、控制流": "range 不含尾、for-else 的语义，两处最容易错。",
        "四、函数": "默认参数用可变对象这个坑，几乎年年考。",
        "五、容器进阶": "sorted 与 sort 的区别、深浅拷贝，理解了就不需要背。",
        "六、文件与异常": "with 与 finally 各管什么，写代码题会直接用到。",
        "七、面向对象": "self、super、类属性与实例属性三件事。",
        "八、模块与标准库": "__main__ 判断和常用库的 import 写法。",
        "九、常见算法": "二分的前提是有序，递归要写出口，复杂度会问。",
    },
}

# 虚练台：Linux 8 关（与主站 platform.js 的 LAB_TASKS 同名）
# Python 8 关（与 site/pylab.js 的 TASKS 同名，判输出）
LABS = {
    "linux": [
        ("找出系统里 uid=0 的账号", "grep ':0:' /etc/passwd"),
        ("确认 SSH 还允不允许 root 直登", "grep PermitRootLogin /etc/ssh/sshd_config"),
        ("从 auth.log 找出爆破来源 IP", "grep 'Failed password' /var/log/auth.log"),
        ("看谁占着 8080", "ss -lntp"),
        ("确认 nginx 是不是活着", "systemctl status nginx"),
        ("把 notes.txt 收紧到 640", "chmod 640 /home/student/notes.txt"),
        ("把 lab 目录打成一个包", "tar czf ~/lab.tgz ~/lab"),
        ("查有没有来路不明的定时任务", "crontab -l"),
    ],
    "python": [
        ("print(3/2) 输出什么", "1.5"),
        ('print("lingdu"[1:4]) 输出什么', "ing"),
        ("print(sum(range(1, 5))) 输出什么", "10"),
        ("列表推导输出什么", "[1, 9]"),
        ("字典 get 的默认值", "无"),
        ("默认参数是可变对象", "[1] [1, 2]"),
        ("try / except 走到哪一支", "err"),
        ("类定义了 __str__ 之后", "A"),
    ],
}

# 自测补充题：本页自拟，不是原卷；只用于查漏
EXTRA_QUIZ = {
    "linux": [
        {"q": "chmod 750 之后，同组用户对这个文件的权限是：",
         "o": ["rwx", "r-x", "rw-", "---"], "a": 1,
         "why": "三位分别对应属主、同组、其他：7=rwx、5=r-x、0=---。同组能读能执行，不能写。"},
        {"q": "/etc/passwd 一行里第三个字段是什么？",
         "o": ["用户名", "UID", "GID", "登录 shell"], "a": 1,
         "why": "五段顺序是 名字:x:UID:GID:描述:家目录:shell，第三个字段是 UID，0 就是 root 级别。"},
        {"q": "systemctl enable nginx 的作用是：",
         "o": ["现在启动 nginx", "设置开机自启，不立即启动", "重启 nginx", "查看状态"], "a": 1,
         "why": "enable 只建开机自启的链接；要现在跑起来还得 start（或 enable --now）。"},
        {"q": "要查「哪个目录把磁盘吃满了」，先看哪个命令的结果？",
         "o": ["df -h", "du -sh *", "lsblk", "free -m"], "a": 1,
         "why": "df 告诉你哪个分区满了，du -sh * 才能定位到具体目录；lsblk 看设备树，free 看内存。"},
        {"q": "crontab 里 0 3 * * * 表示：",
         "o": ["每 3 分钟一次", "每天 03:00 一次", "每 3 小时一次", "每月 3 号一次"], "a": 1,
         "why": "五段是 分 时 日 月 周：0 分、3 时、日和周都是 *，即每天 03:00。"},
        {"q": "关于软链接和硬链接，说法正确的是：",
         "o": ["硬链接可以跨分区", "软链接可以指向目录", "两者都复制了文件内容", "删除源文件后硬链接立刻失效"], "a": 1,
         "why": "硬链接共享同一个 inode，不能跨分区、不能指向目录；软链接是一个存路径的小文件，能跨分区、能指目录，删源就断。"},
    ],
    "python": [
        {"q": "len(\"你好\") 的结果是：",
         "o": ["4", "2", "1", "报错"], "a": 1,
         "why": "Python 3 的 str 按字符计，不是字节；两个汉字长度就是 2。"},
        {"q": "d = {\"a\": 1}；执行 d.get(\"b\") 的结果是：",
         "o": ["报 KeyError", "None", "0", "''"], "a": 1,
         "why": "get 取不到返回 None（可给第二个参数当默认值），d[\"b\"] 才会抛 KeyError。"},
        {"q": "[i for i in range(5) if i % 2] 的结果是：",
         "o": ["[0, 2, 4]", "[1, 3]", "[0, 1, 2, 3, 4]", "[1, 3, 5]"], "a": 1,
         "why": "range(5) 是 0–4，i % 2 为真即奇数，得 1、3。"},
        {"q": "def f(a, l=[]) 里把 l 当累加列表，连续调用两次 f(1) 会怎样？",
         "o": ["每次都是空列表，互不影响", "第二次会带上第一次的结果", "报语法错误", "每次都报错"], "a": 1,
         "why": "默认值只在定义时求值一次，[] 被所有调用共享，于是越攒越多；要每次新列表就写 l=None 再判断。"},
        {"q": "sorted(a) 与 a.sort() 的区别是：",
         "o": ["完全一样", "sorted 返回新列表，sort 原地改", "sort 返回新列表", "sorted 只能排数字"], "a": 1,
         "why": "sorted 不改原序列、返回新列表；list.sort 原地排、返回 None，写成 a = a.sort() 会得到 None。"},
        {"q": "try 块里 return 之后，finally 还会执行吗？",
         "o": ["不会", "会，一定执行", "只有没异常才执行", "只有异常时才执行"], "a": 1,
         "why": "finally 无论正常返回、异常还是 break 都会执行，常用来关文件、放锁。"},
    ],
}

GAPS = {
    "linux": [
        ("学校大纲 / 往年卷", "want", "现在考点是按课程通用范围自拟的，拿到大纲或真题我逐条替换，勾选进度不受影响"),
        ("虚练台只有 8 关", "miss", "覆盖账号、日志、端口、服务、权限、打包、cron；没覆盖磁盘挂载、网络配置、软件包"),
        ("题库里没有 Linux 题", "miss", "现有 3060 题全是华为 ICT / 云方向，这门只能靠考点清单 + 自测"),
        ("实操环境", "want", "本机要练真命令得开 WSL 或虚拟机；页面里的假终端只认 8 关那几条命令"),
    ],
    "python": [
        ("学校大纲 / 往年卷", "want", "同上：考点自拟，等真材料替换"),
        ("虚练台只有 8 关判输出", "miss", "覆盖切片、range、推导式、get、默认参数、异常、__str__；没覆盖文件读写、模块与包、递归与排序（这几块要多行代码，判输出容易歧义，打算做成「按用例判」）"),
        ("题库里没有 Python 题", "miss", "同 Linux，3060 题里没有这门"),
        ("编程题没有判分", "miss", "现在只有选择题自测 + 8 关判输出，手写代码题得自己对照答案"),
    ],
}

NAV = [("网络 · 路由与交换", "./net.html", "net"), ("Linux", "./linux.html", "linux"),
       ("Python", "./python.html", "python"), ("3+1", "./ai31.html", "ai31"),
       ("资料台账", "./ledger.html", "ledger")]


def esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def load_subject(key):
    """按 build_site.py 的口径取题：final.json 放考点，final-quiz.json 按科目覆盖自测题。
    顺序必须与主站一致——两边的答题进度共用 ld.final.v1 的下标。"""
    final = json.load(open(os.path.join(ROOT, "data", "final.json"), encoding="utf-8"))
    fq_path = os.path.join(ROOT, "data", "final-quiz.json")
    fq = json.load(open(fq_path, encoding="utf-8")) if os.path.exists(fq_path) else {}
    for s in final["subjects"]:
        qs = fq.get(s.get("key"))
        if qs:
            s["quiz"] = qs
    return [s for s in final["subjects"] if s["key"] == key][0]


def chap_html(sub, key):
    out = []
    for ci, c in enumerate(sub.get("chapters", [])):
        t = c.get("t", "")
        pts = c.get("p", [])
        rows = []
        for pi, p in enumerate(pts):
            k = t + "#" + str(pi)
            rows.append('<div class="pt" data-k="%s"><input type="checkbox" id="p%d_%d" data-k="%s">'
                        '<label for="p%d_%d">%s</label></div>'
                        % (esc(k), ci, pi, esc(k), ci, pi, esc(p)))
        tip = TIP.get(key, {}).get(t, "")
        out.append("""
<details class="bk" data-key="%s %s">
  <summary>
    <span class="idx">%02d</span>
    <span class="tt">%s</span>
    <span class="chbar"><i><b style="width:0%%"></b></i><em>0/%d</em></span>
  </summary>
  <div class="tbody">
    <div class="pts">%s</div>
    %s
  </div>
</details>""" % (esc(t), esc(" ".join(pts))[:400], ci + 1, esc(t), len(pts), "".join(rows),
                ('<p class="hint">%s</p>' % esc(tip)) if tip else ""))
    return "".join(out)


def quiz_html(sub, key):
    qs = list(sub.get("quiz", [])) + list(EXTRA_QUIZ.get(key, []))
    out = []
    for qi, q in enumerate(qs):
        opts = []
        for oi, o in enumerate(q.get("o", [])):
            opts.append('<div class="opt" data-i="%d"><span class="k">%s</span><span>%s</span></div>'
                        % (oi, "ABCD"[oi], esc(o)))
        out.append("""
<div class="qz" data-q="%d" data-a="%d">
  <p class="q"><em>%02d</em>%s</p>
  <div class="opts">%s</div>
  <p class="why"><b>答案 %s。</b>%s</p>
</div>""" % (qi, q.get("a", 0), qi + 1, esc(q.get("q", "")), "".join(opts),
            "ABCD"[q.get("a", 0)], esc(q.get("why", ""))))
    return "".join(out), len(qs)


def speed_html(key):
    blocks = []
    for gi, (g, rows) in enumerate(SPEED[key]):
        trs = "".join('<tr><td class="mono" style="white-space:nowrap">%s</td><td>%s</td></tr>'
                      % (esc(a), esc(b)) for a, b in rows)
        blocks.append('<h3>%s</h3><table><thead><tr><th style="width:44%%">命令 / 写法</th>'
                      '<th>说明</th></tr></thead><tbody>%s</tbody></table>' % (esc(g), trs))
    return '<div class="grid2" style="align-items:start">%s</div>' % "".join(blocks)


def lab_html(key):
    labs = LABS.get(key, [])
    if not labs:
        return "<p>还没开。</p>"
    lis = "".join("<li>%s <code>%s</code></li>" % (esc(a), esc(b)) for a, b in labs)
    if key == "linux":
        intro = "8 关，全部在本机假终端里跑，判分看命令输出：不连真机、不发请求。"
        btn = "进虚练台开练（Linux 8 关）"
        hint = "进度存在本机浏览器，和主站期末冲刺用的是同一条记录。"
    else:
        intro = "8 关「读代码 → 写输出」，判分把你写的和标准答案归一化后比对：不做真解释器，考的是语义细节。"
        btn = "进虚练台开练（Python 8 关）"
        hint = "后面那个值是该关的标准输出（也是提示，先自己写再看）。进度存在本机。"
    return """<div class="card">
<p>%s</p>
<ol class="levels">%s</ol>
<p style="margin-top:14px"><a class="bk-go" href="./index.html?lab=%s#lab">%s</a></p>
<p class="hint">%s</p>
</div>""" % (intro, lis, "linux" if key == "linux" else "py", btn, hint)


def build_one(key):
    sub = load_subject(key)
    name = sub["name"]
    pts_total = sum(len(c.get("p", [])) for c in sub.get("chapters", []))
    ch_total = len(sub.get("chapters", []))
    quiz_body, quiz_n = quiz_html(sub, key)
    speed_n = sum(len(rows) for _, rows in SPEED[key])
    lab_n = len(LABS.get(key, []))

    nav = "".join('<a href="%s"%s>%s</a>' % (href, ' class="on"' if k == key else "", esc(t))
                  for t, href, k in NAV)

    gap_rows = "".join('<div class="gap"><span class="tag %s">%s</span>'
                       '<span><b>%s</b>　%s</span>'
                       '<span class="who">%s</span></div>'
                       % (st, "已有" if st == "have" else ("待补" if st == "miss" else "等材料"),
                          esc(t), esc(d), "") for t, st, d in GAPS[key])

    if key == "linux":
        h1 = "Linux：这台期末要考的机器，命令得能默出来"
        lead = ("这门课考的是「给你一台机器，出了问题你怎么查」。这一页按答题顺序排：先速查命令，"
                "再逐章勾考点，最后 8 关假终端里把查账号、翻日志、改权限、打包、定时任务真敲一遍。")
        speed_lead = "按答题顺序排：文件 → 权限 → 用户 → 进程 → 磁盘 → 网络 → 打包/定时。不会的命令直接在这张表里找。"
        lab_title = "05 虚练台：Linux 8 关"
    else:
        h1 = "Python：笔试题靠语义清楚，编程题靠手不生"
        lead = ("这门课考两样：选择题抠语义细节（可变不可变、range 边界、作用域），编程题要能从头写完整。"
                "这一页把语法速查、九章考点、自测摆在一起，编程题暂时只能自己对答案——虚练关在计划里。")
        speed_lead = "按写代码的顺序排：类型 → 运算 → 流程 → 函数 → 容器 → 文件/异常 → 类 → 模块 → 算法。"
        lab_title = "05 虚练台：Python 8 关"

    tpl = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__NAME__｜灵度工坊</title>
<meta name="description" content="__NAME__ 期末单页：命令/语法速查、__CH__ 章 __PT__ 条考点（可勾，与主站同一份进度）、__QZ__ 道自测、虚练台入口与缺口清单。">
<meta name="theme-color" content="#0E5A46">
<link rel="icon" href='data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="%230E5A46"/><path d="M8 22h16M11 16h10M14 10h4" stroke="%23fff" stroke-width="2.4" stroke-linecap="round"/></svg>'>
<link rel="stylesheet" href="./assets/course.css">
</head>
<body>
<div class="wrap">

  <div class="top">
    <span class="brand">灵度工坊</span>
    <a href="./">← 回主站</a>
    <a href="./#bank">题库</a>
    <a href="./#lab">虚练台</a>
    __NAV__
    <span>__NAME__ · 单页</span>
  </div>

  <h1>__H1__</h1>
  <p class="lead">__LEAD__</p>

  <div class="count">
    <div class="pill"><b>__PT__</b>条考点<i>__CH__ 章，逐条可勾</i></div>
    <div class="pill"><b>__CH__</b>章<i>按章节走，不按页数</i></div>
    <div class="pill"><b>__QZ__</b>道自测<i>__QZBASE__ 道与主站共用 + __QZEXTRA__ 道本页补</i></div>
    <div class="pill"><b>__SP__</b>条速查<i>命令 / 写法 + 说明</i></div>
    <div class="pill"><b>__LABN__</b>关虚练<i>__LABTXT__</i></div>
  </div>

  <h2>01 这些考点从哪来 <small>先说清楚，哪些能核、哪些是我拟的</small></h2>
  <div class="card">
    <table class="fix">
      <thead><tr><th style="width:96px">档</th><th>内容</th></tr></thead>
      <tbody>
        <tr><td class="ok">可核</td><td>章名与每条考点的原文（存在站点数据里，勾选进度也在）、速查表里的命令与语义、题库统计数字、Linux 8 关的关卡名与判分条件</td></tr>
        <tr><td>我的建议</td><td>每章后面那句「先背什么」、把考点排成这个顺序练——标了建议，不是教材原文</td></tr>
        <tr><td>待补</td><td>学校发的考试大纲、往年真题。现在这套是按课程通用范围拟的，你发我大纲或真题，我逐条替换，勾到哪儿不受影响</td></tr>
      </tbody>
    </table>
    <div class="tip">这门课的考点和主站「期末冲刺」是同一份数据：这里勾，主站那边进度跟着变；主站勾了，这边也同步。刷新不丢。</div>
  </div>

  <h2>02 速查 <small>__SPLEAD__</small></h2>
  __SPEED__

  <h2>03 考点清单 <small>__CH__ 章 __PT__ 条；点一行就勾上，写进本机记录</small></h2>
  <div class="prog">
    <span>已掌握 <b id="pgDone">0</b>/__PT__</span>
    <span class="bar"><i id="pgBar" style="width:0%"></i></span>
    <button id="pgOpen">全展开</button>
    <button id="pgShut">全收起</button>
    <button id="pgReset">清空本科</button>
  </div>
  <div class="find"><input id="q" placeholder="搜考点：__SEARCHHINT__"></div>
  __CHAPS__

  <h2>04 自测 __QZ__ 题 <small>选完立刻判，答案带理由；前 __QZBASE__ 题与主站同一份题、同一份记录，后 __QZEXTRA__ 题只在这页</small></h2>
  <div class="prog"><span>答对 <b id="qzOk">0</b>/__QZ__</span><button id="qzReset">重做自测</button></div>
  __QUIZ__

  <h2>__LAB_TITLE__ <small>__LABSUB__</small></h2>
  __LAB__

  <h2>06 还缺什么 <small>写清楚，不冒充有</small></h2>
  <div class="card">__GAPS__</div>

  <div class="foot">
    <p>灵度工坊 · __NAME__ 单页｜样式与网络页共用一份 <code>assets/course.css</code>｜数据 <code>data/final.json</code></p>
    <p><a href="./">回主站</a> · <a href="./net.html">网络</a> · <a href="./linux.html">Linux</a> · <a href="./python.html">Python</a> · <a href="./ai31.html">3+1</a> · <a href="./ledger.html">资料台账</a></p>
  </div>
</div>

<script>
(function () {
  var KEY = "ld.final.v1", SUB = "__KEY__";
  function all() { try { return JSON.parse(localStorage.getItem(KEY) || "{}") || {}; } catch (e) { return {}; } }
  function st() {
    var a = all(), o = a[SUB];
    if (!o || typeof o !== "object") o = {};
    if (!o.p || typeof o.p !== "object") o.p = {};
    if (!o.q || typeof o.q !== "object") o.q = {};
    return o;
  }
  function put(o) { var a = all(); a[SUB] = o; try { localStorage.setItem(KEY, JSON.stringify(a)); } catch (e) {} }

  var pts = [].slice.call(document.querySelectorAll(".pt"));
  function paint() {
    var s = st(), done = 0;
    pts.forEach(function (p) {
      var on = !!s.p[p.getAttribute("data-k")];
      p.classList.toggle("on", on);
      var cb = p.querySelector("input");
      if (cb) cb.checked = on;
      if (on) done++;
    });
    document.getElementById("pgDone").textContent = done;
    document.getElementById("pgBar").style.width = (pts.length ? done / pts.length * 100 : 0) + "%";
    [].slice.call(document.querySelectorAll("details.bk")).forEach(function (d) {
      var all2 = [].slice.call(d.querySelectorAll(".pt")), on2 = all2.filter(function (p) { return p.classList.contains("on"); }).length;
      var bar = d.querySelector(".chbar b"), em = d.querySelector(".chbar em");
      if (bar) bar.style.width = (all2.length ? on2 / all2.length * 100 : 0) + "%";
      if (em) em.textContent = on2 + "/" + all2.length;
    });
  }
  document.addEventListener("change", function (e) {
    var cb = e.target;
    if (!cb || cb.type !== "checkbox") return;
    var s = st(), k = cb.getAttribute("data-k");
    if (cb.checked) s.p[k] = true; else delete s.p[k];
    put(s); paint();
  });
  paint();

  /* 自测 */
  var qzs = [].slice.call(document.querySelectorAll(".qz"));
  function paintQ() {
    var s = st(), ok = 0;
    qzs.forEach(function (q, i) {
      var v = s.q[i], a = parseInt(q.getAttribute("data-a"), 10);
      [].slice.call(q.querySelectorAll(".opt")).forEach(function (o) {
        var oi = parseInt(o.getAttribute("data-i"), 10);
        o.classList.toggle("ok", typeof v === "number" && oi === a);
        o.classList.toggle("no", typeof v === "number" && oi === v && v !== a);
      });
      if (typeof v === "number") {
        q.classList.add("answered");
        if (v === a) ok++;
      } else q.classList.remove("answered");
      /* 进度角标 */
      var k = q.querySelector(".q em");
      if (k) k.textContent = (i + 1) + (v === a ? " ✓" : "");
    });
    document.getElementById("qzOk").textContent = ok;
  }
  qzs.forEach(function (q, i) {
    q.addEventListener("click", function (e) {
      var o = e.target.closest ? e.target.closest(".opt") : null;
      if (!o) return;
      var s = st();
      s.q[i] = parseInt(o.getAttribute("data-i"), 10);
      put(s); paintQ();
    });
  });
  paintQ();

  document.getElementById("pgReset").addEventListener("click", function () {
    var s = st(); s.p = {}; put(s); paint();
  });
  document.getElementById("qzReset").addEventListener("click", function () {
    var s = st(); s.q = {}; put(s); paintQ();
  });
  document.getElementById("pgOpen").addEventListener("click", function () {
    [].slice.call(document.querySelectorAll("details.bk")).forEach(function (d) { d.open = true; });
  });
  document.getElementById("pgShut").addEventListener("click", function () {
    [].slice.call(document.querySelectorAll("details.bk")).forEach(function (d) { d.open = false; });
  });

  /* 搜索 */
  var q = document.getElementById("q");
  var cards = [].slice.call(document.querySelectorAll("details.bk"));
  q.addEventListener("input", function () {
    var v = q.value.trim().toLowerCase();
    cards.forEach(function (c) {
      var k = (c.getAttribute("data-key") || "").toLowerCase();
      var hit = !v || k.indexOf(v) >= 0;
      c.style.display = hit ? "" : "none";
      if (hit && v) c.open = true;
    });
  });
})();
</script>
</body>
</html>
"""
    html = (tpl.replace("__NAME__", esc(name)).replace("__H1__", esc(h1)).replace("__LEAD__", esc(lead))
            .replace("__NAV__", nav).replace("__PT__", str(pts_total)).replace("__CH__", str(ch_total))
            .replace("__QZ__", str(quiz_n)).replace("__SP__", str(speed_n))
            .replace("__QZBASE__", str(len(sub.get("quiz", []))))
            .replace("__QZEXTRA__", str(len(EXTRA_QUIZ.get(key, []))))
            .replace("__LABN__", str(lab_n) if lab_n else "0")
            .replace("__LABTXT__", "假终端，按输出判分" if lab_n else "还没开，计划 8 关")
            .replace("__SPLEAD__", speed_lead).replace("__SPEED__", speed_html(key))
            .replace("__SEARCHHINT__", "权限 / cron / 日志 / 打包" if key == "linux" else "切片 / 异常 / range / 继承")
            .replace("__CHAPS__", chap_html(sub, key))
            .replace("__QUIZ__", quiz_body)
            .replace("__LAB_TITLE__", lab_title)
            .replace("__LABSUB__", "本机跑，不连真机" if lab_n else "还没开")
            .replace("__LAB__", lab_html(key)).replace("__GAPS__", gap_rows)
            .replace("__KEY__", key))
    out = os.path.join(ROOT, "docs", key + ".html")
    open(out, "w", encoding="utf-8").write(html)
    return len(html.encode("utf-8")), pts_total, ch_total, quiz_n


if __name__ == "__main__":
    css_n = ship_css()
    for k in ("linux", "python"):
        n, pt, ch, qz = build_one(k)
        print("%s.html: %d 字节 | %d 章 %d 考点 | 自测 %d 题 | course.css %d 字节"
              % (k, n, ch, pt, qz, css_n))
