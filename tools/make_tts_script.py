# -*- coding: utf-8 -*-
"""从套库 json 生成听背口播稿：一题一条，带 TTS 发音标注。
用法：python tools/make_tts_script.py data/sets/swfinal.json out.json
"""
import json
import re
import sys

TYPE = {"s": "单选题", "m": "多选题", "j": "判断题", "f": "填空题"}

# 读不准的词，先替换成读音
SAY = [
    (r"openEuler", "open欧拉"),
    (r"openGauss", "open高斯"),
    (r"OpenEuler", "open欧拉"),
    (r"OpenGauss", "open高斯"),
    (r"StratoVirt", "Strato VIRT"),
    (r"systemctl", "system control"),
    (r"systemd", "system d"),
    (r"SQL", "S Q L"),
    (r"DQL", "D Q L"),
    (r"DML", "D M L"),
    (r"DDL", "D D L"),
    (r"DCL", "D C L"),
    (r"TCL", "T C L"),
    (r"OSPF", "O S P F"),
    (r"VLAN", "V LAN"),
    (r"GaussDB", "高斯 D B"),
    (r"PostgreSQL", "Postgres Q L"),
    (r"Linux", "Linux"),
]


def clean(s: str) -> str:
    s = s or ""
    s = s.replace("\u3000", " ")
    # 括号里的作答提示不念
    s = re.sub(r"[（(]\s*[)）]", "", s)
    s = re.sub(r"_{2,}", "空格", s)
    s = re.sub(r"[ \t]+", " ", s).strip()
    return s


def speak(s: str) -> str:
    s = clean(s)
    for pat, rep in SAY:
        s = s.replace(pat, rep)
    # 反斜杠命令：\du -> 斜杠 d u
    s = re.sub(r"\\([A-Za-z]+)", lambda m: "斜杠 " + " ".join(m.group(1)), s)
    # 统一标点，避免 TTS 把符号念出来
    s = s.replace(";", "；").replace(",", "，").replace(":", "：")
    s = s.replace("?", "？").replace("!", "！")
    s = s.replace("…", "。").replace("——", "，").replace("--", "，")
    s = re.sub(r"\s*\n+\s*", "。", s)
    # 代码里的括号前后不要留句号，避免念成“括号句号”
    s = s.replace("(。", "(").replace("。)", ")")
    s = s.replace("（。", "（").replace("。）", "）")
    s = re.sub(r"[。，；、]{2,}", "。", s)
    # 代码行之间的句号改成逗号，别念成一串断句
    s = re.sub(r"(?<=[A-Za-z0-9_)）])\。(?=[A-Za-z0-9_(（])", "，", s)
    return s


def utter(q):
    t = q.get("t", "s")
    parts = ["第 %d 题，%s。" % (int(q.get("no") or 0), TYPE.get(t, "单选题"))]
    stem = speak(q.get("q", ""))
    if stem and stem[-1] not in "。？！；":
        stem += "。"
    parts.append(stem)
    opts = q.get("o") or []
    if t == "j":
        # 判断题：选项是 正确 / 错误
        ans = (q.get("a") or [""])[0]
        if ans:
            parts.append("答案是，%s。" % ("正确" if ans.upper().startswith("A") else "错误"))
    else:
        if opts:
            letters = "ABCDEFGH"
            buf = []
            for i, o in enumerate(opts):
                if i >= len(letters):
                    break
                buf.append("%s，%s。" % (letters[i], speak(o)))
            parts.append("".join(buf))
        ans = q.get("a") or []
        if ans:
            if len(ans) == 1:
                parts.append("答案是，%s。" % speak(ans[0]))
            else:
                parts.append("答案是，%s。" % "、".join(speak(a) for a in ans))
    text = "".join(p for p in parts if p)
    return re.sub(r"\s+", " ", text).strip()


def main():
    src = sys.argv[1]
    dst = sys.argv[2]
    data = json.load(open(src, encoding="utf-8"))
    qs = data.get("questions") or []
    out = []
    for q in qs:
        out.append({"no": q.get("no"), "t": q.get("t"), "text": utter(q)})
    json.dump(out, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    chars = sum(len(x["text"]) for x in out)
    print("questions=%d chars=%d avg=%d" % (len(out), chars, chars // max(1, len(out))))
    for x in out[:3]:
        print(x["no"], x["text"])


if __name__ == "__main__":
    main()
