# -*- coding: utf-8 -*-
"""把 eNSP 的 .topo 工程解析成结构化数据。

为什么要这个：网络课的作业是一堆 .topo 工程文件，只有 eNSP 能打开。
把设备、型号、连线、拓扑上的地址标注抽出来，站内就能不装 eNSP 也看清
每份作业的物理连线和地址规划，配置命令再另配文本。

.topo 是 XML，但设备接口只给 sztype/interfacename/count，连线只给
srcIndex/tarIndex（接口序号），所以要按 slot 里的接口声明累加还原接口名。
"""
import html
import json
import os
import re
import sys


def iface_names(model, ifaces):
    """ifaces: [(sztype, interfacename, count)] → 按 index 排好的接口名列表

    AR1220 主控只有 2 个 GE，第 3 个起是子卡：GE1/0/0、GE2/0/0。
    .topo 把所有接口声明都塞在 slot17 里、按顺序给 index，所以按「第几个 GE」判槽位。
    """
    out = []
    ge = 0
    eth = 0
    for _sz, name, count in ifaces:
        for _ in range(count):
            if name == "GE":
                if ge < 2:
                    out.append("GigabitEthernet0/0/%d" % ge)
                else:
                    out.append("GigabitEthernet%d/0/0" % (ge - 1))
                ge += 1
            elif name == "Ethernet":
                out.append("Ethernet0/0/%d" % eth)
                eth += 1
            else:
                out.append("%s0/0/%d" % (name, len(out)))
    return out


def read_text(path):
    """eNSP 存的是 ANSI/GBK，中文标注直接按 utf-8 读会成乱码。"""
    raw = open(path, "rb").read()
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("gb18030", "ignore")


def parse(path):
    d = read_text(path)
    devices = {}
    for m in re.finditer(r"<dev\b([^>]*)>(.*?)</dev>", d, re.S):
        head, body = m.group(1), m.group(2)
        g = lambda k: (re.search(r'%s="([^"]*)"' % k, head) or [None, ""])[1]
        did = g("id")
        ifaces = [(i[0], i[1], int(i[2])) for i in re.findall(
            r'<interface\s+sztype="([^"]*)"\s+interfacename="([^"]*)"\s+count="(\d+)"', body)]
        model = g("model")
        devices[did] = {
            "name": g("name"),
            "model": model,
            "x": round(float(g("cx") or 0), 1),
            "y": round(float(g("cy") or 0), 1),
            "ifaces": iface_names(model, ifaces),
        }
    links = []
    for m in re.finditer(r"<line\b[^>]*srcDeviceID=\"([^\"]+)\"[^>]*destDeviceID=\"([^\"]+)\"[^>]*>(.*?)</line>", d, re.S):
        a, b, body = m.group(1), m.group(2), m.group(3)
        pm = re.search(r'<interfacePair\s+lineName="([^"]*)"[^>]*srcIndex="(\d+)"[^>]*tarIndex="(\d+)"', body)
        if not pm or a not in devices or b not in devices:
            continue
        kind, ai, bi = pm.group(1), int(pm.group(2)), int(pm.group(3))
        da, db = devices[a], devices[b]
        an = da["ifaces"][ai] if ai < len(da["ifaces"]) else "?%d" % ai
        bn = db["ifaces"][bi] if bi < len(db["ifaces"]) else "?%d" % bi
        links.append({"a": da["name"], "ai": an, "b": db["name"], "bi": bn, "kind": kind})
    notes = [html.unescape(t).strip() for t in re.findall(r'<txttip\b[^>]*content="([^"]*)"', d)]
    return {
        "file": os.path.basename(path),
        "devices": [{"name": v["name"], "model": v["model"], "x": v["x"], "y": v["y"]}
                    for v in sorted(devices.values(), key=lambda v: v["name"])],
        "links": links,
        "notes": [n for n in notes if n],
    }


def main():
    src, dst = sys.argv[1], sys.argv[2]
    rows = []
    for fn in sorted(os.listdir(src)):
        if not fn.lower().endswith(".topo") or "网络" not in fn:
            continue
        try:
            rows.append(parse(os.path.join(src, fn)))
        except Exception as e:  # 坏文件不拖垮整批
            print("skip", fn, e)
    # 文件名形如 099_作业记录_网络_第七次作业_VRRP和DHCP综合实验.topo
    for r in rows:
        m = re.match(r"(\d+)_作业记录_网络_(.+?)\.topo$", r["file"])
        if m:
            r["no"] = int(m.group(1))
            r["title"] = m.group(2)
    rows.sort(key=lambda r: (r.get("no", 999), r["file"]))
    out = {"count": len(rows), "items": rows}
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    tot_d = sum(len(r["devices"]) for r in rows)
    tot_l = sum(len(r["links"]) for r in rows)
    print("topo %d 份 | 设备 %d 台 | 链路 %d 条 | -> %s" % (len(rows), tot_d, tot_l, dst))


if __name__ == "__main__":
    main()
