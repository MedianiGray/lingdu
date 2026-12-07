import json
from playwright.sync_api import sync_playwright

URL = "file:///C:/Users/35342/Doubao/chats/2026-11-27/new-chat-3/tiku-hub/docs/index.html"
out = {}
errs = []

with sync_playwright() as p:
    b = p.chromium.launch(channel="msedge", headless=True)
    pg = b.new_page(viewport={"width": 1440, "height": 1000})
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:300]))
    pg.on("console", lambda m: errs.append(m.text[:160]) if m.type == "error" else None)
    pg.goto(URL, wait_until="load")
    pg.wait_for_timeout(1500)

    out["home_svg"] = pg.eval_on_selector_all("#homeDash svg", "e => e.length")
    out["home_kpi"] = pg.eval_on_selector_all("#homeDash .kpi,#homeDash .cc-kpi,#homeDash b", "e => e.length")

    cases = pg.query_selector_all("[data-case]")
    out["cases"] = len(cases)
    cases[0].click()
    pg.wait_for_timeout(800)

    # 自动判对错
    o = pg.query_selector_all("#opts .opt")
    out["opts"] = len(o)
    if o:
        o[0].click()
        pg.wait_for_timeout(200)
        pg.click("#judgeBtn")
        pg.wait_for_timeout(400)
        out["judge"] = (pg.inner_text("#judgeBox") or "")[:200]

    # 脑图（做题页签下才可见）
    pg.click("#mindBtn")
    pg.wait_for_timeout(1000)
    out["mind_nodes"] = pg.eval_on_selector_all("#mindCanvas svg rect,#mindCanvas svg circle", "e => e.length")
    pg.click("#mindBack")
    pg.wait_for_timeout(300)

    # 统计页签
    pg.click('[data-ctab="stat"]')
    pg.wait_for_timeout(700)
    out["stat_charts"] = pg.eval_on_selector_all(".cc-chart", "e => e.length")

    # 搜索：先触发一次建选项，再选范围
    pg.eval_on_selector("#searchOv", "e => e.hidden = false")
    pg.evaluate("""() => {
      const i = document.getElementById('sInput');
      i.value = 'VXLAN';
      i.dispatchEvent(new Event('input', {bubbles:true}));
    }""")
    pg.wait_for_timeout(700)
    opts = pg.eval_on_selector_all("#sScope option", "els => els.map(e => [e.value, e.textContent])")
    out["scope_opts"] = opts
    pg.evaluate("""() => {
      const s = document.getElementById('sScope');
      s.value = 'bank:netbank';
      const i = document.getElementById('sInput');
      i.dispatchEvent(new Event('input', {bubbles:true}));
    }""")
    pg.wait_for_timeout(700)
    out["search_meta"] = pg.inner_text("#sMeta")
    out["search_rows"] = pg.eval_on_selector_all("#sList .srow", "e => e.length")
    # 答案不可空
    out["first_row"] = (pg.inner_text("#sList .srow") or "")[:160]

    b.close()

out["errors"] = errs[:6]
print(json.dumps(out, ensure_ascii=False, indent=1))