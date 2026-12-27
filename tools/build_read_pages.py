# -*- coding: utf-8 -*-
"""
把知识卷拆成一节一址的静态阅读页（2026-12-22）。

为什么：用户要的颗粒度是"每一章都有自己的地址"，能单独分享、能上一章下一章、
能调字号和夜间。主站是单页应用，靠 hash 分不出这种地址，所以这里预渲染成静态页：

  docs/p/                     两卷总目录
  docs/p/<卷>/                 这一卷的目录（按 part 分组，列全部节）
  docs/p/<卷>/<序号>/          一节一页：正文预渲染 + 本节自测 + 上/下一节

纯静态、无框架、无外部依赖；字号与夜间只写 localStorage。
"""
import html
import io
import json
import os
import re
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "data", "passage")
OUT = os.path.join(ROOT, "docs", "p")
# 应知应会三卷（三级清单 / 史纲 / 毛选选读）原来只在主站的单页阅读器里能翻，
# 没有自己的地址；2026-12-27 起并进同一套一节一址，避免"同一批内容两个入口、两套进度"。
KN = os.path.join(ROOT, "data", "knowledge")

UP3 = "../../../"          # 从 /p/<卷>/<n>/ 回到站点根
UP2 = "../../"             # 到 /p/
UP1 = "../"                # 到 /p/<卷>/

CSS = """
*{box-sizing:border-box}
:root{--bg:#FCFCFA;--fg:#15191C;--dim:#6B7280;--line:#E5E7E8;--card:#fff;--accent:#0E5A46;--mark:#0E5A46}
html[data-theme="dark"]{--bg:#14171A;--fg:#E8EAEC;--dim:#9AA2AA;--line:#2A2F33;--card:#1B1F22;--accent:#7FCDB4;--mark:#7FCDB4}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.9 -apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
     font-size:calc(17px * var(--fs,1));transition:background .2s,color .2s}
a{color:var(--accent);text-decoration:none}
.top{position:sticky;top:0;z-index:9;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(10px);
     border-bottom:1px solid var(--line)}
.top-in{max-width:760px;margin:0 auto;padding:9px 14px;display:flex;align-items:center;gap:8px}
.back{font-size:13px;color:var(--dim);border:1px solid var(--line);border-radius:999px;padding:3px 10px;background:var(--card)}
.vt{font-size:13px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;flex:1}
.vt small{display:block;font-weight:400;font-size:11px;color:var(--dim)}
.tools{display:flex;gap:5px;flex-shrink:0}
.tools button{font:inherit;font-size:12px;line-height:1;padding:6px 8px;border:1px solid var(--line);border-radius:8px;
              background:var(--card);color:var(--fg);cursor:pointer}
.tools button:active{transform:scale(.96)}
main{max-width:760px;margin:0 auto;padding:26px 18px 90px}
h1{font-size:1.55em;line-height:1.45;margin:.2em 0 .1em}
.no{font-size:12px;color:var(--dim);letter-spacing:.06em}
h3{font-size:1.02em;margin:1.8em 0 .5em;padding-left:9px;border-left:3px solid var(--mark)}
p{margin:.75em 0}
code{background:rgba(127,127,127,.12);padding:.1em .35em;border-radius:4px;font-size:.92em;
     font-family:ui-monospace,Consolas,monospace}
table{border-collapse:collapse;width:100%;margin:1em 0;font-size:.92em;display:block;overflow:auto}
th,td{border:1px solid var(--line);padding:6px 9px;text-align:left;vertical-align:top}
th{background:rgba(127,127,127,.07);font-weight:600;white-space:nowrap}
ol.qs{padding-left:1.2em;margin:.6em 0}
ol.qs li{margin:.9em 0}
.opt{display:block;color:var(--dim);font-size:.94em}
.ans{margin-top:.35em}
.ans summary{cursor:pointer;font-size:12px;color:var(--dim);list-style:none}
.ans summary::-webkit-details-marker{display:none}
.ans summary::after{content:" 展开"}
.ans[open] summary::after{content:" 收起"}
.ans p{font-size:.94em;color:var(--fg);margin:.5em 0 0}
.ans b{color:var(--mark)}
/* 条目型（应知应会）：一条一行，点一下记"已背"，进度与主站阅读器共用 tikuHub.vol.v1 */
ol.kn{list-style:none;padding:0;margin:1.1em 0}
ol.kn li{display:flex;gap:11px;padding:13px 2px 13px 0;border-bottom:1px solid var(--line);cursor:pointer;position:relative}
ol.kn li .n{color:var(--dim);font-size:12px;min-width:18px;padding-top:4px;font-variant-numeric:tabular-nums}
ol.kn li .tx{flex:1}
ol.kn li.on .tx{color:var(--dim)}
ol.kn li.on .n::after{content:"✓";display:block;color:var(--accent);font-size:12px;margin-top:2px}
ol.kn li:active{background:rgba(127,127,127,.05)}
.knbar{font-size:12px;color:var(--dim);margin:.2em 0 0;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.knbar b{color:var(--accent);font-variant-numeric:tabular-nums}
.knbar i{font-style:normal;opacity:.8}
.nav{display:flex;align-items:center;gap:10px;justify-content:center;margin:46px 0 0}
.nav a,.nav span{font-size:13px;padding:8px 16px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--fg)}
.nav .mid{border:0;background:transparent;color:var(--dim);font-size:12px}
.nav .off{opacity:.35;pointer-events:none;cursor:default}
.next-big{display:block;text-align:center;margin:22px auto 0;max-width:330px;padding:13px 18px;border:1px solid var(--line);
          border-radius:12px;background:var(--card);font-size:14px}
.toc{max-width:760px;margin:0 auto;padding:0 18px}
.toc h2{font-size:1.25em;margin:1.6em 0 .2em}
.toc .sub{color:var(--dim);font-size:13px;margin:0 0 .8em}
.toc h3{font-size:13px;color:var(--dim);border:0;padding:0;margin:1.6em 0 .4em;letter-spacing:.04em}
.toc ul{list-style:none;padding:0;margin:0}
.toc li{border-bottom:1px solid var(--line)}
.toc li a{display:flex;gap:10px;padding:11px 2px;color:var(--fg);font-size:.98em}
.toc li a:hover{color:var(--accent)}
.toc li i{font-style:normal;color:var(--dim);font-size:12px;min-width:64px}
.toc li em{margin-left:auto;font-style:normal;color:var(--dim);font-size:11px}
footer{max-width:760px;margin:0 auto;padding:36px 18px 60px;color:var(--dim);font-size:12px;border-top:1px solid var(--line)}
@media (max-width:520px){
  main{padding:20px 15px 80px}
  .top-in{padding:8px 10px;gap:6px}
  .vt small{display:none}
}
"""

JS = """
(function(){
  var root=document.documentElement;
  var fs=parseFloat(localStorage.getItem('ld.read.fs')||'1');
  var th=localStorage.getItem('ld.read.theme')||'';
  if(th) root.setAttribute('data-theme',th);
  root.style.setProperty('--fs',fs);
  function setFs(v){fs=Math.min(1.5,Math.max(.8,Math.round(v*100)/100));root.style.setProperty('--fs',fs);localStorage.setItem('ld.read.fs',fs);}
  document.addEventListener('click',function(e){
    var t=e.target.closest('[data-fs]'); if(t){setFs(fs+(t.dataset.fs==='+'?0.06:-0.06));return;}
    if(e.target.closest('[data-theme-toggle]')){
      var now=root.getAttribute('data-theme')==='dark'?'':'dark';
      if(now) root.setAttribute('data-theme',now); else root.removeAttribute('data-theme');
      localStorage.setItem('ld.read.theme',now);
    }
  });
  document.addEventListener('keydown',function(e){
    if(e.key==='ArrowRight'){var n=document.querySelector('a[rel=next]');if(n)n.click();}
    if(e.key==='ArrowLeft'){var p=document.querySelector('a[rel=prev]');if(p)p.click();}
  });
  /* 条目勾选：与主站阅读器同一个 store（tikuHub.vol.v1，key 为 卷:条目id，值 {b:背过次数,next:下次复习}）*/
  var VK='tikuHub.vol.v1';
  function vstore(){try{return JSON.parse(localStorage.getItem(VK)||'{}')||{}}catch(e){return {}}}
  function vsave(o){try{localStorage.setItem(VK,JSON.stringify(o))}catch(e){}}
  function knPaint(){
    var ol=document.querySelector('ol.kn'); if(!ol) return;
    var vol=ol.getAttribute('data-vol'), o=vstore(), d=0, n=ol.children.length;
    for(var i=0;i<n;i++){var li=ol.children[i];if(o[vol+':'+li.getAttribute('data-id')]){li.className='on';d++;}}
    var b=document.querySelector('.knbar b'); if(b) b.textContent=d;
  }
  document.addEventListener('click',function(e){
    var li=e.target.closest?e.target.closest('ol.kn li'):null; if(!li) return;
    var ol=li.parentNode, vol=ol.getAttribute('data-vol'), id=li.getAttribute('data-id');
    if(!vol||!id) return;
    var o=vstore(), k=vol+':'+id;
    if(li.className==='on'){delete o[k];li.className='';}
    else{var r=o[k]||{};r.b=Math.min(9,(r.b||0)+1);r.next=Date.now()+86400000*Math.min(3,r.b);o[k]=r;li.className='on';}
    vsave(o); knPaint();
  });
  knPaint();
})();
"""


def esc(s):
    return html.escape(str(s), quote=False)


def inline(s):
    s = esc(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    return s


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def render_blocks(blocks):
    out = []
    for b in blocks or []:
        h = b.get("h")
        if h:
            out.append("<h3>%s</h3>" % esc(h))
        lines = b.get("t") or []
        i = 0
        while i < len(lines):
            ln = str(lines[i]).strip()
            # 表格：第一行以 | 开头，第二行是 ---|--- 分隔
            if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|?$", str(lines[i + 1]).strip()):
                head = cells(ln)
                i += 2
                rows = []
                while i < len(lines) and str(lines[i]).strip().startswith("|"):
                    rows.append(cells(str(lines[i])))
                    i += 1
                t = ["<table><thead><tr>"] + ["<th>%s</th>" % inline(c) for c in head] + ["</tr></thead><tbody>"]
                for r in rows:
                    t.append("<tr>" + "".join("<td>%s</td>" % inline(c) for c in r) + "</tr>")
                t.append("</tbody></table>")
                out.append("".join(t))
                continue
            if ln:
                out.append("<p>%s</p>" % inline(ln))
            i += 1
    return "\n".join(out)


def render_questions(qs):
    if not qs:
        return ""
    tag = {"j": "判断", "s": "单选", "m": "多选"}
    li = []
    for k, q in enumerate(qs, 1):
        kind = q.get("t", "")
        body = [esc(q.get("q", ""))]
        opts = q.get("o") or []
        if opts:
            letters = "ABCDEFGH"
            body.append('<span class="opt">' + " / ".join(
                "%s. %s" % (letters[i], inline(o)) for i, o in enumerate(opts)) + "</span>")
        a = q.get("a") or []
        if kind == "j":
            ans = "正确" if a and a[0] == "J" else "错误"
        else:
            ans = "".join(a)
        li.append('<li>%s <span class="no">[%s]</span><details class="ans"><summary>看答案</summary>'
                  "<p><b>答案 %s</b> · %s</p></details></li>"
                  % ("".join(body), tag.get(kind, ""), esc(ans), inline(q.get("exp", ""))))
    return ('<h3>本节自测 %d 题</h3><ol class="qs">%s</ol>' % (len(qs), "".join(li)))


def render_items(items, vid):
    """条目型：一条一行，行首序号取数据里的 n，点行即记已背。"""
    li = []
    for it in items or []:
        li.append('<li data-id="%s"><span class="n">%s</span><span class="tx">%s</span></li>'
                  % (esc(it.get("id", "")), esc(str(it.get("n", ""))), inline(it.get("text", ""))))
    return '<ol class="kn" data-vol="%s">%s</ol>' % (esc(vid), "".join(li))


def render_paras(paras):
    """长文型：短于 24 字且以「一、」这类中文序号开头的段落当小标题。"""
    out = []
    for p in paras or []:
        t = str(p).strip()
        if not t:
            continue
        if len(t) <= 24 and re.match(r"^[（(]?[一二三四五六七八九十]+[、)）]", t):
            out.append("<h3>%s</h3>" % esc(t))
        else:
            out.append("<p>%s</p>" % inline(t))
    return "\n".join(out)


def load_knowledge():
    """读 data/knowledge：points 型按 section 切，corpus 型按 article 切。"""
    p = os.path.join(KN, "index.json")
    if not os.path.exists(p):
        return []
    idx = json.load(open(p, encoding="utf-8"))
    out = []
    for v in idx.get("volumes") or []:
        vid = v.get("id")
        fp = os.path.join(KN, str(vid) + ".json")
        if not vid or not os.path.exists(fp):
            continue
        d = json.load(open(fp, encoding="utf-8"))
        kind = d.get("kind") or v.get("kind") or "points"
        if kind == "corpus":
            units = [{"no": a.get("when") or "", "title": a.get("title") or "",
                      "paras": a.get("paras") or [], "id": a.get("id") or ""}
                     for a in (d.get("articles") or [])]
        else:
            units = []
            for i, sec in enumerate(d.get("sections") or []):
                _t = (sec.get("title") or "").strip()
                # 卷里原文自带「第一章」这类序号时，行首再写「第 N 章」会跟它打架，留空
                _no = "" if re.match(r"^第[一二三四五六七八九十百]+章", _t) else ("第 %d 章" % (i + 1))
                units.append({"no": _no, "title": _t, "items": sec.get("items") or [], "id": sec.get("id") or ""})
        out.append({"id": vid, "title": d.get("title") or v.get("title") or vid,
                    "sub": d.get("kindLabel") or v.get("kindLabel") or "", "kind": kind,
                    "stats": d.get("stats") or v.get("stats") or {}, "units": units})
    return out


def page(title, inner, extra_head=""):
    return """<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>%s</title>
<link rel="icon" href='data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="%%230E5A46"/><text x="16" y="23" font-size="19" text-anchor="middle" fill="%%23FFFFFF">%s</text></svg>'>
<style>%s</style>%s</head><body>%s
<script>%s</script></body></html>""" % (esc(title), "灵", CSS, extra_head, inner, JS)


def write(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def top_bar(back_href, back_txt, vol_title, pos_txt):
    return ('<div class="top"><div class="top-in">'
            '<a class="back" href="%s">%s</a>'
            '<div class="vt">%s<small>%s</small></div>'
            '<div class="tools"><button data-fs="-">A-</button><button data-fs="+">A+</button>'
            '<button data-theme-toggle>夜间</button></div></div></div>'
            % (back_href, back_txt, esc(vol_title), esc(pos_txt)))


_CN = "零一二三四五六七八九十"


def _cno(no, title, i):
    """目录左侧编号统一成中文「第X章」；卷首「导言」直接写导言。"""
    t = (title or "").replace(" ", "").replace("\u3000", "")
    if "导言" in t or t.startswith("序"):
        return "导言"
    m = re.search(r"第\s*([0-9]+|[一二三四五六七八九十]+)\s*章", (no or "") + " " + (title or ""))
    if not m:
        return "第 %d 节" % i
    x = m.group(1)
    if x.isdigit():
        n = int(x)
        return "第%s章" % (_CN[n] if n <= 10 else ("十" + _CN[n - 10] if n < 20 else str(n)))
    return "第%s章" % x


def main():
    idx = json.load(open(os.path.join(SRC, "index.json"), encoding="utf-8"))
    vols = idx["vols"]

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT)

    total_pages = 0
    all_vols = []

    for v in vols:
        vd = json.load(open(os.path.join(SRC, v["file"]), encoding="utf-8"))
        lessons = vd["lessons"]
        vid, vtitle, vsub = v["id"], vd.get("title") or v["title"], vd.get("sub") or v.get("sub", "")
        all_vols.append({"id": vid, "title": vtitle, "sub": vsub, "n": len(lessons)})

        # 卷目录：按 part 分组
        groups = []
        for L in lessons:
            p = L.get("part") or "未分组"
            if not groups or groups[-1][0] != p:
                groups.append((p, []))
            groups[-1][1].append(L)

        lis = []
        for p, arr in groups:
            lis.append("<h3>%s · %d 节</h3><ul>" % (esc(p), len(arr)))
            for L in arr:
                n = lessons.index(L) + 1
                lis.append('<li><a href="%d/"><i>%s</i>%s<em>%d 题</em></a></li>'
                           % (n, esc(L.get("no", "")), esc(L.get("title", "")), len(L.get("questions") or [])))
            lis.append("</ul>")

        vol_page = page(
            "%s · 目录 · 灵度工坊" % vtitle,
            top_bar("../", "总目录", vtitle, "%d 节" % len(lessons)) +
            '<main class="toc"><h1>%s</h1><p class="sub">%s · 共 %d 节，每节一个独立地址</p>%s</main>'
            % (esc(vtitle), esc(vsub), len(lessons), "".join(lis)) +
            '<footer>内容来自备赛知识库，按节切分；点任意一节进去读，地址可以直接分享。</footer>',
        )
        write(os.path.join(OUT, vid, "index.html"), vol_page)

        for i, L in enumerate(lessons):
            n = i + 1
            prev_a = ('<a rel="prev" href="../%d/">← 上一节</a>' % (n - 1)) if n > 1 else '<span class="off" aria-disabled="true">← 上一节</span>'
            next_a = ('<a rel="next" href="../%d/">下一节 →</a>' % (n + 1)) if n < len(lessons) else '<span class="off" aria-disabled="true">下一节 →</span>'
            next_big = ('<a class="next-big" rel="next" href="../%d/">读完这节 · 下一节 →</a>' % (n + 1)) if n < len(lessons) else ""
            body = (
                top_bar("../", "目录", vtitle, "%s · %d / %d" % (L.get("part", ""), n, len(lessons))) +
                '<main><div class="no">%s / %s</div><h1>%s</h1>%s%s'
                '<div class="nav">%s<span class="mid">%d / %d</span>%s</div>%s</main>'
                % (esc(vtitle), esc(L.get("no", "")), esc(L.get("title", "")),
                   render_blocks(L.get("blocks")), render_questions(L.get("questions")),
                   prev_a, n, len(lessons), next_a, next_big) +
                '<footer><a href="../../">← 回卷目录</a> · <a href="%s">回灵度工坊</a></footer>'
                % UP3
            )
            write(os.path.join(OUT, vid, str(n), "index.html"),
                  page("%s · %s · 灵度工坊" % (L.get("title", ""), vtitle), body))
            total_pages += 1

    # ---- 应知应会三卷：三级清单 / 史纲 / 毛选选读（2026-12-27 并进同一套一节一址）----
    kn_all = load_knowledge()
    kn_pages = 0
    for vd in kn_all:
        vid, vtitle, kind = vd["id"], vd["title"], vd["kind"]
        units = vd["units"]
        lis = []
        # 有的卷首单元是「导言」，正文第 N 章就落在地址 N+1；明说不让人误认第二章
        intro_note = ""
        import re as _re
        _t0 = _re.sub(r"\s+", "", units[0].get("title") or "") if units else ""
        if kind != "corpus" and ("导言" in _t0 or _t0.startswith("序")):
            intro_note = '第一个地址是<b>导言</b>，正文第 N 章对应地址 <code>/%s/(N+1)/</code>。' % esc(vid)
        for i, u in enumerate(units, 1):
            cnt = ("%d 段" % len(u.get("paras") or [])) if kind == "corpus" else ("%d 条" % len(u.get("items") or []))
            # 左列写真实地址号，右列只有原文没自带章号时才补「第X章」，免得撞两次
            no = "/%d/" % i
            raw = (u.get("no") or "").strip()
            t_show = esc(u.get("title", ""))
            if kind == "corpus":
                if raw:
                    # 毛选卷 units[].no 存的是写作/发表时间，挂在标题后
                    t_show += '　<i style="font-style:normal;color:#8a8f98;font-size:12px">%s</i>' % esc(raw)
            elif raw and "导言" not in re.sub(r"[\s　]+", "", u.get("title") or ""):
                pre = _cno(raw, "", i)
                if not re.sub(r"\s+", "", u.get("title") or "").startswith(re.sub(r"[\s　]+", "", pre)):
                    t_show = esc(pre + "　") + t_show
            lis.append('<li><a href="%d/"><i>%s</i>%s<em>%s</em></a></li>'
                       % (i, esc(no), t_show, cnt))
        vol_page = page(
            "%s · 目录 · 灵度工坊" % vtitle,
            top_bar("../", "总目录", vtitle, "%d 章 · %s" % (len(units), vd["sub"])) +
            '<main class="toc"><h1>%s</h1><p class="sub">%s · 共 %d 章，每章一个独立地址；'
            '条目点一下记「已背」，进度与站内阅读器共用。%s</p><ul>%s</ul></main>'
            % (esc(vtitle), esc(vd["sub"]), len(units), intro_note, "".join(lis)) +
            '<footer>内容来自 <code>data/knowledge/%s.json</code>，按章切分；地址可直接分享。</footer>' % esc(vid),
        )
        write(os.path.join(OUT, vid, "index.html"), vol_page)

        for i, u in enumerate(units):
            n = i + 1
            prev_a = ('<a rel="prev" href="../%d/">← 上一章</a>' % (n - 1)) if n > 1 else '<span class="off" aria-disabled="true">← 上一章</span>'
            next_a = ('<a rel="next" href="../%d/">下一章 →</a>' % (n + 1)) if n < len(units) else '<span class="off" aria-disabled="true">下一章 →</span>'
            next_big = ('<a class="next-big" rel="next" href="../%d/">读完这章 · 下一章 →</a>' % (n + 1)) if n < len(units) else ""
            if kind == "corpus":
                inner_body = render_paras(u.get("paras"))
                bar = '<div class="knbar"><i>共 %d 段</i></div>' % len(u.get("paras") or [])
            else:
                inner_body = render_items(u.get("items"), vid)
                bar = '<div class="knbar"><b>0</b> / %d 已背<i>点一条记「已背」，再点取消</i></div>' % len(u.get("items") or [])
            body = (
                top_bar("../", "目录", vtitle, "%d / %d" % (n, len(units))) +
                '<main><div class="no">%s</div><h1>%s</h1>%s%s'
                '<div class="nav">%s<span class="mid">%d / %d</span>%s</div>%s</main>'
                % (esc(vtitle) + (" / " + esc(u["no"]) if u.get("no") else ""), esc(u.get("title", "")), bar, inner_body,
                   prev_a, n, len(units), next_a, next_big) +
                '<footer><a href="../../">← 回卷目录</a> · <a href="%s">回灵度工坊</a></footer>'
                % UP3
            )
            write(os.path.join(OUT, vid, str(n), "index.html"),
                  page("%s · %s · 灵度工坊" % (u.get("title", ""), vtitle), body))
            kn_pages += 1

    # /p/ 总目录：两组分开（备赛知识卷 / 应知应会），不混成一个长列表
    cards = "".join(
        '<li><a href="%s/"><i>%d 节</i>%s<em>%s</em></a></li>' % (x["id"], x["n"], esc(x["title"]), esc(x["sub"]))
        for x in all_vols)
    kn_cards = "".join(
        '<li><a href="%s/"><i>%d 章</i>%s<em>%s</em></a></li>'
        % (v["id"], len(v["units"]), esc(v["title"]), esc(v["sub"])) for v in kn_all)
    pidx = page("知识卷 · 一节一址 · 灵度工坊",
                top_bar(UP1, "主站", "知识卷", "%d 卷" % (len(all_vols) + len(kn_all))) +
                '<main class="toc"><h1>知识卷</h1><p class="sub">按节切开的备赛知识库：每节一个地址，能单独分享，'
                '也能从上一节顺到下一节。字号和夜间模式会记住。</p>'
                '<h2>备赛知识卷</h2><p class="sub">读完就地自测，题在原卷里。</p><ul>%s</ul>'
                '<h2>应知应会 · 逐条背</h2><p class="sub">条目型点一下记「已背」；长文型按段读，'
                '进度与站内阅读器共用（同一份 localStorage）。</p><ul>%s</ul></main>'
                % (cards, kn_cards) +
                '<footer>共 %d 个篇目：备赛 %d 节 + 应知应会 %d 章。备赛卷内容与站内「篇式练习」同源。</footer>'
                % (total_pages + kn_pages, total_pages, kn_pages))
    write(os.path.join(OUT, "index.html"), pidx)

    print("read pages: %d 卷 · %d 节；应知应会 %d 卷 · %d 章，一址一节 -> docs/p/"
          % (len(all_vols), total_pages, len(kn_all), kn_pages))


if __name__ == "__main__":
    main()
