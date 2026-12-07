# -*- coding: utf-8 -*-
"""《任务三：习题集》双版冲突 16 题：逐题判定 + 依据，写入 data/explain.json

口径：同一道题在《任务三：习题集》与站内「基础软件」库各有一份转录，答案不一致时，
以可复算的技术事实判定，而不是以某一份转录为准；判不了的标存疑并写清缺什么证据。
"""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, "data", "explain.json")

E = {
 7: dict(
  w="正确项 C（iotop）。wa 是 CPU 时间里的 I/O 等待占比，wa 高说明进程在等磁盘，要定位就得看「谁在读写盘、读了多少」，iotop 按进程列实时 I/O 速率，正好对应；sar 看的是历史统计趋势，ps aux 只看进程 CPU/内存瞬时值，free 看内存，三者都不回答「哪个进程在压盘」。考点是性能排查工具的分工：CPU→top/pidstat，磁盘 I/O→iotop，历史采样→sar。双版差异：本套记 C，站内「基础软件」库记 A（ps aux），A 无法解释 wa，判定本套为对。",
  s="openEuler 系统性能调优：磁盘 I/O 排查工具（iotop / sar / ps）"),
 9: dict(
  w="正确项 D（/sys/firmware/efi）。系统走 UEFI 还是 Legacy BIOS，取决于固件是否以 UEFI 方式启动，内核把这个事实暴露成 /sys/firmware/efi 目录：目录在即 UEFI 引导，不在即 Legacy。A（/boot/efi/EFI/openEuler/）只是 UEFI 下的引导文件落点，不等于「决定引导方式」；B（/etc/default/grub）、C（/etc/grub2）是 grub 配置，管的是引导菜单与内核参数，不改引导方式。考点：引导链的三层区分——固件方式、引导器配置、内核与 initramfs。双版差异：本套记 D，库记 A，判定本套为对。",
  s="openEuler 系统启动流程与 GRUB2 / UEFI 引导"),
 13: dict(
  w="正确项 C（rsync）。题干问「不属于 SSH 客户端工具」：sftp、scp、ssh 都是 OpenSSH 套件自带的客户端程序，共用 SSH 协议与 22 端口、共用 ~/.ssh 配置；rsync 是独立的文件同步工具，只是可以借 -e ssh 走 SSH 通道，本身不属于 SSH 套件。考点是「能借 SSH 通道」与「属于 SSH 套件」的区别。双版差异：本套记 C，库记 D（ssh），但 ssh 恰恰是 SSH 客户端本体，D 逻辑上自相矛盾，判定本套为对。",
  s="OpenSSH 套件组成：ssh / scp / sftp 与 rsync 的定位差别"),
 15: dict(
  w="正确项 A（传输、存储、计算全程密文，服务端无法解密）。openGauss 全密态等值查询的关键是密钥在客户端（客户端持密钥、客户端加解密、客户端算密文查询），数据库只对密文做等值匹配，因此服务端任何阶段都拿不到明文；B（计算时由应用提供动态密钥解密）描述的是「半密态/落盘加密 + 应用解密」，密文在服务端已被解开，不属于全密态；C、D 同理，都是「存储加密、计算解密」的降级形态。考点：全密态 / 半密态 / 落盘加密三档的分界就在「计算阶段是否解密」。双版差异：本套记 A，库记 B，判定本套为对。",
  s="openGauss 全密态数据库：密钥在客户端、密文计算"),
 23: dict(
  w="正确项 C（数据库管理、数据安全、审计日志查看与管理三权分给不同角色）。三权分立指 sysadmin（系统管理）、independent audit（独立审计）、安全管理员（policy）三类职责互不兼任，核心是「审计独立于管理」；A（读写操作与管理操作分离）描述的是权限分离/最小权限，不是三权；B（实例、数据库、表空间职责分离）说的是对象层级，与角色权力无关；D（三类人拥有同样权限）与三权分立正好相反。考点：三权 = 管理权、安全权、审计权的互斥。双版差异：本套记 C，库记 A，判定本套为对。",
  s="openGauss 三权分立与审计独立性"),
 26: dict(
  w="正确项 A、B（aarch64、x86）。StratoVirt 面向 openEuler 支持的服务器架构，官方支持 x86_64 与 aarch64 两类；sw_64（申威）、riscv 不在其支持列表。本题在卷面被标成单选，但答案给了两项，属于源卷题型标注问题——按多选处理、两项都选才得分。考点：StratoVirt 的平台支持范围。双版差异：本套记 A、B，库只记 A，判定本套更完整（B 漏记）。",
  s="StratoVirt 支持的硬件架构：x86_64 / aarch64"),
 27: dict(
  w="正确项 D（\\l）。psql 元命令里 \\l 列数据库（\\l+ 连描述、表空间、访问权限一起列），\\d 列当前库的表/视图等对象，\\s 看历史命令，\\I（\\i 的大写形）是执行脚本文件。题干问「数据库和描述信息」，只有 \\l+ 这一路能同时给出描述字段。考点：psql 元命令按对象分类——库级 \\l、模式级 \\dn、表级 \\d、权限 \\dp。双版差异：本套记 D，库记 B（\\d），\\d 列的是表不是库，判定本套为对；库里该题选项还漏了 D。",
  s="PostgreSQL / openGauss psql 元命令速查"),
 30: dict(
  w="正确项 D（INPUT）。iptables 的「表」只有四个：filter（过滤）、nat（地址转换）、mangle（改包）、raw（连接跟踪前处理）；INPUT 是 filter 表里的一条内置「链」，链属于表、不等同于表，因此不属于表的是 INPUT。考点：表（做什么）与链（在哪一步做）是两层概念，常被混为一谈。双版差异：本套记 D，库记 A（filter 被输入成 flter），filter 本身就是表，A 错在一眼可辨的拼写与概念双重问题，判定本套为对。",
  s="iptables 四表五链：filter / nat / mangle / raw 与内置链"),
 32: dict(
  w="正确项 C（764）。权限位按「所有者 / 组 / 其他」三位一组、每组 rwx 记 4-2-1：所有者全部权限 = 7；组内读写 = 4+2 = 6；组外只读 = 4；拼起来是 764。A（467）把三段顺序倒过来读（其他人 4、组 6、所有者 7），B、D 是数字乱序的干扰项。考点：三位八进制的位序固定为 ugo，先分段再换算。双版差异：本套记 C，库记 A，A 是典型的「位序颠倒」，判定本套为对。",
  s="Linux 文件权限与八进制权限位（chmod ugo）"),
 55: dict(
  w="正确项 A、C、D。Pagewriter 把脏页刷到双写文件再落盘（防断页）→ A 对；Walwriter 把已提交事务的 WAL 记录写入预写日志 → C 对；Checkpointer 周期性做检查点、把脏页刷盘并推进 redo 点 → D 对。B 错在把两件事混了：AutoVacuum 负责回收死元组、防事务 ID 回卷，统计信息由 AutoAnalyze / pg_stat 收集，不是 AutoVacuum 的职责，也不是写进 pgstat.stat 这一句能概括的。考点：openGauss/PG 后台线程分工，最易错的是 AutoVacuum 与统计收集的边界。双版差异：本套记 A、C、D，库记 A、B，B 为误项，判定本套为对。",
  s="openGauss 辅助线程：Pagewriter / Walwriter / Checkpointer / AutoVacuum"),
 60: dict(
  w="正确项 A、C、D（问的是「描述错误」的项）。/etc/fstab 是文件系统挂载配置表：A「保存硬件信息」错，硬件信息在 /etc/mtab、lsblk、/sys 里，fstab 只管「谁挂到哪、什么参数」；B「用于管理文件系统信息」是对的描述，不选；C「系统启动后由系统自动产生」错，fstab 由安装器生成、之后由管理员维护，开机时是被读取而不是被生成；D「可以用 TAB 来命名一个文件」错，TAB 是字段分隔符，不是命名手段（D 的正确表述应是「字段之间用 TAB 或空格分隔」）。考点：fstab 的六字段语义与「读它的人是谁」。双版差异：本套记 A、C、D，库记 A、D 且把 D 的文案改成「用于设置命名规则，是否使用可以用 TAB 来命名一个文件」，漏了 C，判定本套更完整。",
  s="openEuler /etc/fstab 字段语义与开机挂载流程"),
 69: dict(
  w="正确项 A、B、D。StratoVirt 自身架构由 BootLoader（极简引导）、MicroVM（运行时主体）、OCI 兼容接口（stratovirt-shim，让容器引擎按 OCI 规则拉起轻量虚拟机）构成；KVM Hypervisor 是宿主内核提供的虚拟化能力，StratoVirt 通过它做硬件加速，但并不属于 StratoVirt 自身的架构分层，所以不选 C。考点：「使用某组件」与「架构包含某组件」要分开。双版差异：本套记 A、B、D，库记 B、C、D，两版各排除一项，判定本套为对（C 属外部依赖）；若教材架构图把 KVM 画进分层，则应以 ABCD 计，此点标存疑，考前按官方架构图复核。",
  s="StratoVirt 架构分层：BootLoader / MicroVM / OCI 兼容接口（与 KVM 的关系）"),
 79: dict(
  w="正确项 B（错误）。目录的 x 权限含义是「可以进入该目录、可以访问目录内的条目」，不是「执行该目录」——目录本身不可执行；要执行目录里的某个文件，需要的是那个文件的 x 权限加路径上各级目录的 x 权限。考点：rwx 作用在文件与目录上是两套语义，目录 r=列目录项、w=增删改名、x=进入/穿越。双版差异：本套记 B（错误），库记 A（正确），按文件系统语义判定本套为对。",
  s="Linux 文件与目录权限：目录 x 权限的通行含义"),
 93: dict(
  w="正确项 B（错误）。用户级定时任务写在 /var/spool/cron/<用户名>（Debian 系为 /var/spool/cron/crontabs/），由 crond 读取；PGPROC 是 PostgreSQL 共享内存里的进程结构体（每连接一个槽位），与定时任务无关。题干把两者硬拼在一起，属于典型的名词张冠李戴。考点：定时任务的落盘位置 + PGPROC 的真实身份。双版差异：本套记 B，库记 A，判定本套为对；本套另有一题把同一句里的 PGPROC 写成 GINTUR（录入错字），属同一考点的重复题。",
  s="crontab 存储位置与 PostgreSQL PGPROC 结构"),
 113: dict(
  w="正确项 B（错误）。内核热升级（如 openEuler 的 kexec / 热补丁机制）修的是内核自身的缺陷——内核态 CVE、内核模块 BUG，升级过程不重启业务；用户态软件的 CVE/BUG 属于用户态进程（库、服务、运行时），要靠包升级或进程重启解决，内核热升级覆盖不到。考点：「热升级的作用域 = 内核态」，常被误扩大成「整个系统不用重启」。双版差异：本套记 B，库记 A，判定本套为对。",
  s="openEuler 内核热升级的作用范围（内核态 vs 用户态）"),
 130: dict(
  w="正确项 B（错误）。pg_hba.conf 的匹配规则是「自上而下、首条命中即生效」，因此越靠前的记录参数应当越严格（更强的认证方法、更窄的地址范围），把宽松规则留给后面；题干说「靠前记录用比较弱的认证方法」，正好把安全默认反过来了，属于危险配置。考点：首条命中 + 从严到宽排序。双版差异：本套记 B，库记 A，判定本套为对。",
  s="PostgreSQL / openGauss pg_hba.conf 匹配顺序与认证强度"),
}

def main():
    ex = json.load(open(P, encoding="utf-8"))
    n = 0
    for no, item in E.items():
        ex["swtask3:%d" % no] = {"w": item["w"], "s": item["s"], "d": "本套判定解析"}
        n += 1
    meta = ex.setdefault("meta", {})
    banks = meta.setdefault("banks", {})
    banks["swtask3"] = n
    meta["total"] = len([k for k in ex if ":" in k])
    json.dump(ex, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("写入 swtask3 解析", n, "条；解析库总条数", meta["total"])

if __name__ == "__main__":
    main()