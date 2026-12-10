#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把 data/wps/files/ 里的文档抽成纯文本，输出 data/wps/text/<id>.json 与 data/wps/text-index.json。

抽法按格式走：docx 段落+表格、pptx 每页形状、xlsx 每表逐行、pdf 逐页、纯文本直接读。
抽不出字的（扫描版 PDF、加密文档）留 ok=false 与原因，不假装读过。
"""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = os.path.join(ROOT, "data", "wps", "files")
TODO = os.path.join(ROOT, "data", "wps", "todo.json")
OUT = os.path.join(ROOT, "data", "wps", "text")
IDX = os.path.join(ROOT, "data", "wps", "text-index.json")

RAW_EXT = {"txt", "md", "csv", "json", "html", "htm", "py", "js", "sql", "log",
           "bat", "sh", "c", "cpp", "java", "xml", "yml", "yaml", "ini", "conf"}


def clean(s):
    s = s.replace("\r", "\n")
    s = re.sub(r"[ \t]+\n", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def read_raw(p):
    for enc in ("utf-8-sig", "utf-8", "gb18030", "utf-16"):
        try:
            return open(p, encoding=enc).read()
        except Exception:
            continue
    return open(p, encoding="utf-8", errors="replace").read()


def _ppt_atoms(raw):
    """老版 .ppt：PowerPoint Document 流里的 TextCharsAtom(0x0FA0) / TextBytesAtom(0x0FA8) 顺序摸出来。"""
    out, i = [], 0
    while True:
        j = raw.find(b"\xa0\x0f", i)
        if j < 0:
            break
        ln = int.from_bytes(raw[j + 2:j + 6], "little")
        if 2 <= ln <= 300000 and j + 6 + ln <= len(raw):
            seg = raw[j + 6:j + 6 + ln].decode("utf-16-le", errors="ignore")
            if len(seg.strip()) >= 2:
                out.append(seg.strip())
            i = j + 6 + ln
        else:
            i = j + 2
    return out


def _ole_streams(raw):
    """不看 olefile 也能摸到 CFB 里的流内容：只用于 .ppt 的流拼接判断，取不到就全文件扫。"""
    return raw


def do_ppt_bin(p):
    raw = open(p, "rb").read()
    atoms = _ppt_atoms(raw)
    # 去掉母版与占位提示，只保留真正的正文
    junk = ("单击此处编辑母版", "第二级", "第三级", "第四级", "第五级", "Click to edit")
    keep = [a for a in atoms if not any(k in a for k in junk)]
    text = clean("\n".join(keep) if keep else "\n".join(atoms))
    return text, {"note": "老版 .ppt 二进制，直接读文本原子，图形与动画丢失"}


def sniff(p, ext):
    """按文件头判真实格式：云库里不少文件扩展名与内容不符（.doc 实为 docx / 纯文本）。"""
    with open(p, "rb") as f:
        head = f.read(8)
    if head[:2] == b"PK":
        try:
            import zipfile
            names = zipfile.ZipFile(p).namelist()
        except Exception:
            return ext
        if any(n.startswith("word/") for n in names):
            return "docx"
        if any(n.startswith("ppt/") for n in names):
            return "pptx"
        if any(n.startswith("xl/") for n in names):
            return "xlsx"
        return ext
    if head == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return "ppt" if ext in ("ppt", "pps", "pot") else ("doc" if ext in ("doc", "dot") else "xls")
    if ext in ("doc", "ppt", "xls"):
        size = os.path.getsize(p)
        raw = open(p, "rb").read() if size <= 2 * 1024 * 1024 else open(p, "rb").read(4000)
        for enc in ("utf-8", "gb18030"):
            try:
                s = raw.decode(enc)
            except Exception:
                continue
            if "\x00" not in s and legible(s) > 1.0:
                return "txt"
        return ext
    return ext


def legible(s):
    """按常用字命中率判断这段解码结果像不像人话。"""
    if not s:
        return 0.0
    hit = sum(1 for ch in s if ch in COMMON)
    han = sum(1 for ch in s if "\u4e00" <= ch <= "\u9fa5")
    if han == 0:
        return 0.0
    return (hit * 1.0 + han * 0.02) / max(1, len(s) ** 0.5)


COMMON = set("的一是不了在人有我他这为中也上大来以就时要对下可生能而过子得着自之年动起看天分还进好小部其些主样理心她本前开但因只从想实日者意无力它与长把机十民第公此已工使情明性知全三又关点正业外将两高间由问很最重并物手应战向头文体政美相见被利什二等产或新己制身果加西斯月话合回特代内信表化老给世位次度门任常先海通教儿原东声提立及比员解水名真论处走义各入几口认条平系气题活尔更别打女变四神总何电数安少报才结反受目太量再感建务做接必场件计管期市直德资命山金指克许统区保至队形社便空决治展马科司五基眼书非则听白却界达光放强即像难且权思王象完设式色路记南品住告类求据程北边死张该交规万取拉格望觉术领共确传师观清今切院让识候带导争运笑飞风步改收根干造言联持组每济车亲极林服快办议往元英士证近失转夫令准布始怎呢存未远叫台单影具罗字爱击流备兵连调深商算质团集百需价花党华城石级整府离况亚请技际约示复病息究线似官火断精满支视消越器容照须九增研写称企八功吗包片史委乎查轻易早曾除农找装广显吧阿李标谈吃图念六引历首医局突专费号尽另周较注语仅考落青随选列武红响虽推势参希古众构房半节土投某案黑维革划敌致陈律足态护七兴派孩验责营星够章音跟志底站严巴例防族供效续施留讲型料终答紧黄绝奇察母京段依批群项故按河米围江织害斗双境客纪采举杀攻父苏密低朝友诉止细愿千值仍男钱破网热助倒育属坐帝限船脸职速刻乐否刚威毛状率甚独球般普怕弹校苦创假久错承印晚兰试股拿脑预谁益阳若哪微尼继送急血惊伤素药适波夜省初喜卫源食险待述陆习置居劳财环排福纳欢雷警获模充负云停木游龙树疑层冷洲冲射略范竟句室异激汉村哈策演简卡罪判担州静退既衣您宗积余痛检差富灵协角占配征修皮挥胜降阶审沉坚善妈刘读啊超免压银买皇养伊怀执副乱抗犯追帮宣佛岁航优怪香著田铁控税左右份穿艺背阵草脚概恶块顿敢守酒岛托央户烈洋哥索胡款靠评版宝座释景顾弟登货互付伯慢欧换闻危忙核暗姐介坏讨丽良序升监临亮露永呼味野架域沙掉括舰鱼杂误湾吉减编楚肯测败屋跑梦散温困剑渐封救贵枪缺楼县尚毫移娘朋画班智亦耳恩短掌恐遗固席松秘谢鲁遇康虑幸均销钟诗藏赶剧票损忽巨炮旧端探湖录叶春乡附吸予礼港雨呀板庭妇归睛饭额含顺输摇招婚脱补谓督毒油疗旅泽材灭逐莫笔亡鲜词圣择寻厂睡博勒烟授诺伦岸奥唐卖俄炸载洛健堂旁宫喝借君禁阴园谋宋避抓荣姑孙逃牙束跳顶玉镇雪午练迫爷篇肉嘴馆遍凡础洞卷坦牛宁纸诸训私庄祖丝翻暴森塔默握戏隐熟骨访弱蒙歌店鬼软典欲萨伙遭盘爸扩盖弄雄稳忘亿刺拥徒姆杨齐赛趣曲刀床迎冰虚玩析窗醒妻透购替塞努休虎扬途侵刑绿兄迅套贸毕唯谷轮库迹尤竞街促延震弃甲伟麻川申缓潜闪售灯针哲络抵朱埃抱鼓植纯夏忍页杰筑折郑贝尊吴秀混臣雅振染盛怒舞圆搞狂措姓残秋培迷诚宽宇猛摆梅毁伸摩盟末乃悲拍丁赵项")  # noqa: E501


def do_legacy(p):
    """老版 .doc/.ppt/.xls：本机 Office 未注册 COM，改用二进制里多次解码比对人话度粗取正文。"""
    raw = open(p, "rb").read()
    if raw[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return do_ppt_bin(p)
    best, best_score = "", 0.0
    for enc in ("utf-16-le", "gb18030", "utf-8", "cp936"):
        try:
            s = raw.decode(enc, errors="ignore")
        except Exception:
            continue
        runs = re.findall(r"[^\x00-\x08\x0b\x0c\x0e-\x1f]{0,4}[\u4e00-\u9fa5][\u4e00-\u9fa5A-Za-z0-9，。、；：（）《》“”？！\-\.\%/＋+=\s]{5,}", s)
        cand = "\n".join(r.strip() for r in runs if len(r.strip()) >= 6)
        sc = legible(cand)
        if sc > best_score:
            best, best_score = cand, sc
    best = clean(best)
    if legible(best) < 1.0:
        return "", {"note": "老版 Office 二进制（本机 COM 未注册），二进制也解不出可读正文"}
    return best, {"note": "老版 Office 二进制格式（本机 COM 未注册），按二进制解码粗取，排版会丢"}


def do_docx(p):
    import docx
    d = docx.Document(p)
    parts = [x.text for x in d.paragraphs]
    for t in d.tables:
        for row in t.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            if any(cells):
                parts.append(" | ".join(cells))
    return "\n".join(parts), {"paras": len(d.paragraphs), "tables": len(d.tables)}


def do_pdf(p):
    from pypdf import PdfReader
    r = PdfReader(p)
    pages = []
    for pg in r.pages:
        try:
            pages.append(pg.extract_text() or "")
        except Exception:
            pages.append("")
    return "\n".join(pages), {"pages": len(r.pages)}


_OCR = None


def ocr_image(data):
    """RapidOCR 单图识别，输入 bytes 或路径；返回识别出的文字。"""
    global _OCR
    if _OCR is None:
        from rapidocr_onnxruntime import RapidOCR
        _OCR = RapidOCR()
    import numpy as np
    from PIL import Image
    import io
    if isinstance(data, (bytes, bytearray)):
        im = Image.open(io.BytesIO(data)).convert("RGB")
    else:
        im = Image.open(data).convert("RGB")
    if max(im.size) < 1000:
        im = im.resize((im.size[0] * 2, im.size[1] * 2))
    res, _ = _OCR(np.array(im))
    if not res:
        return ""
    return "\n".join(x[1] for x in res)


def ocr_pdf(p, dpi=150, max_pages=400):
    import pymupdf
    doc = pymupdf.open(p)
    out = []
    for i, page in enumerate(doc):
        if i >= max_pages:
            break
        pix = page.get_pixmap(dpi=dpi)
        t = ocr_image(pix.tobytes("png"))
        out.append("【第 %d 页】\n%s" % (i + 1, t))
        print("   ocr page %d/%d  %d 字" % (i + 1, min(len(doc), max_pages), len(t)), flush=True)
    return "\n".join(out), {"pages": len(doc), "ocr": True}


def do_pptx_xml(p):
    """potx/ppsx 这类模板放映稿 python-pptx 不认，直接读 slide XML 里的文字。"""
    import re as _re
    import zipfile
    parts = []
    with zipfile.ZipFile(p) as z:
        names = [n for n in z.namelist() if _re.match(r"ppt/slides/slide\d+\.xml$", n)]
        names.sort(key=lambda n: int(_re.search(r"(\d+)", n.split("/")[-1]).group(1)))
        for i, n in enumerate(names, 1):
            xml = z.read(n).decode("utf-8", "ignore")
            texts = [x for x in _re.findall(r"<a:t>(.*?)</a:t>", xml, _re.S) if x.strip()]
            if texts:
                parts.append("【第 %d 页】\n%s" % (i, "\n".join(_unesc(t) for t in texts)))
            if not texts and names:
                pass
        # 模板文件常常只有版式，没有幻灯片正文，退回读 slideLayouts / notes
        if not parts:
            for n in z.namelist():
                if _re.match(r"ppt/slideLayouts/slideLayout\d+\.xml$", n):
                    xml = z.read(n).decode("utf-8", "ignore")
                    texts = [x for x in _re.findall(r"<a:t>(.*?)</a:t>", xml, _re.S) if x.strip()]
                    if texts:
                        parts.append("\n".join(_unesc(t) for t in texts))
    return "\n".join(parts), {"slides": len(names), "xml": True}


def _unesc(s):
    return (s.replace("&lt;", "<").replace("&gt;", ">").replace("&quot;", '"')
             .replace("&apos;", "'").replace("&amp;", "&"))


def do_pptx(p):
    import shutil
    import tempfile
    from pptx import Presentation
    src = p
    tmp = None
    if not p.lower().endswith(".pptx"):
        tmp = tempfile.mktemp(suffix=".pptx")
        shutil.copyfile(p, tmp)
        src = tmp
    try:
        pr = Presentation(src)
        parts = []
        for i, s in enumerate(pr.slides, 1):
            parts.append("【第 %d 页】" % i)
            for sh in s.shapes:
                if sh.has_text_frame:
                    t = sh.text_frame.text.strip()
                    if t:
                        parts.append(t)
                if getattr(sh, "has_table", False) and sh.has_table:
                    for row in sh.table.rows:
                        parts.append(" | ".join(c.text.strip() for c in row.cells))
    except Exception:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)
        return do_pptx_xml(p)
    finally:
        if tmp and os.path.exists(tmp):
            os.remove(tmp)
    return "\n".join(parts), {"slides": len(pr.slides)}


def do_xlsx(p):
    import openpyxl
    wb = openpyxl.load_workbook(p, data_only=True, read_only=True)
    parts = []
    for ws in wb.worksheets:
        parts.append("【工作表：%s】" % ws.title)
        for row in ws.iter_rows(values_only=True):
            cells = ["" if v is None else str(v) for v in row]
            if any(c.strip() for c in cells):
                parts.append(" | ".join(cells).rstrip(" |"))
    return "\n".join(parts), {"sheets": len(wb.worksheets)}


def ocr_office_media(p, max_images=200):
    """docx/pptx 里没有文字层时，把内嵌图片逐张 OCR 出来。"""
    import zipfile
    out, n, skipped = [], 0, 0
    with zipfile.ZipFile(p) as z:
        media = [x for x in z.namelist()
                 if x.startswith(("word/media/", "ppt/media/")) and x.lower().endswith((".png", ".jpg", ".jpeg", ".bmp"))]
        if len(media) > max_images:
            # 图片太多的图文文档交给专用的逐图 OCR 任务，抽取阶段不在这里堵着
            return "", {"media": 0, "media_skipped": len(media)}
        for m in media:
            try:
                t = ocr_image(z.read(m))
            except Exception:
                t = ""
            n += 1
            if t.strip():
                out.append("【图 %d：%s】\n%s" % (n, m.split("/")[-1], t.strip()))
    return "\n".join(out), {"media": n, "media_skipped": skipped, "ocr": True}


def main():
    todo = {it["id"]: it for it in json.load(open(TODO, encoding="utf-8"))["items"]}
    os.makedirs(OUT, exist_ok=True)
    index = []
    for fn in sorted(os.listdir(FILES)):
        m = re.match(r"(\d+)\.([A-Za-z0-9]+)$", fn)
        if not m:
            continue
        fid, ext = m.group(1), m.group(2).lower()
        meta = todo.get(fid, {"n": fn, "p": "", "e": ext, "topic": ""})
        p = os.path.join(FILES, fn)
        rec = {"id": fid, "n": meta["n"], "p": meta.get("p", ""), "e": ext,
               "topic": meta.get("topic", ""), "bytes": os.path.getsize(p)}
        try:
            real = sniff(p, ext)
            if real != ext:
                rec["note"] = "扩展名写的是 %s，实际是 %s，按实际格式抽" % (ext, real)
            if real == "docx":
                text, extra = do_docx(p)
            elif real == "pdf":
                text, extra = do_pdf(p)
            elif real in ("pptx", "potx", "ppsx"):
                text, extra = do_pptx(p)
            elif real == "xlsx":
                text, extra = do_xlsx(p)
            elif real in RAW_EXT:
                text, extra = read_raw(p), {}
            elif real in ("doc", "ppt", "xls"):
                text, extra = do_legacy(p)
            elif real == "rtf":
                raw = read_raw(p)
                text = re.sub(r"\\'([0-9a-f]{2})", "?", raw)
                text = re.sub(r"\\[a-z]+-?\d* ?", "", text)
                text = text.replace("{", "").replace("}", "")
                extra = {}
            else:
                text, extra = "", {"note": "未支持的格式"}
            text = clean(text)
            if len(text) < 20 and real in ("pdf", "docx", "pptx", "potx", "ppsx"):
                try:
                    if real == "pdf":
                        t2, e2 = ocr_pdf(p)
                    else:
                        t2, e2 = ocr_office_media(p, max_images=25)
                    if len(clean(t2)) >= 20:
                        text = clean(t2)
                        extra.update(e2)
                        extra["note"] = "没有文字层，逐页/逐图 OCR 取字（可能有识别误差）"
                        if extra.get("media_skipped"):
                            extra["note"] += "；还有 %d 张图待 OCR" % extra["media_skipped"]
                        print("   OCR -> %d 字" % len(text), flush=True)
                except Exception as e:
                    extra["note"] = "OCR 失败：" + type(e).__name__
            rec.update(extra)
            rec["chars"] = len(text)
            rec["ok"] = len(text) >= 20
            if not rec["ok"] and ext == "pdf":
                rec["note"] = "PDF 抽不出文字，可能是扫描件"
            rec["head"] = text[:120].replace("\n", " ")
            json.dump({"id": fid, "n": meta["n"], "p": meta.get("p", ""), "e": ext,
                       "chars": rec["chars"], "text": text},
                      open(os.path.join(OUT, fid + ".json"), "w", encoding="utf-8"),
                      ensure_ascii=False)
        except Exception as e:
            rec["ok"] = False
            rec["chars"] = 0
            rec["note"] = type(e).__name__ + ": " + str(e)[:80]
            rec["head"] = ""
        index.append(rec)
        print("%-5s %7d  %s" % ("OK" if rec.get("ok") else "EMPTY", rec["chars"], meta["n"][:52]))

    index.sort(key=lambda r: -r["chars"])
    total_chars = sum(r["chars"] for r in index)
    json.dump({"schema": "ld.wps.text/1",
               "note": "云库文本层：每个文件的正文抽成纯文本，站点按需加载；抽不出字的保留原因",
               "updated": "2026-12-10",
               "stats": {"files": len(index), "ok": sum(1 for r in index if r.get("ok")),
                         "chars": total_chars},
               "items": index},
              open(IDX, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("合计 %d 个文件 / %d 字 / 抽出 %d" % (len(index), total_chars,
                                          sum(1 for r in index if r.get("ok"))))


if __name__ == "__main__":
    main()