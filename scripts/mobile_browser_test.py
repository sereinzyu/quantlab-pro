"""QuantLab Pro 第三阶段：手机证券终端真实浏览器测试（Playwright + Chromium）。

覆盖 360×800 / 390×844 / 430×932 三个重点视口与横屏，逐页检查横向溢出、
导航遮挡、元素重叠、图表自适应、表单单列、红涨绿跌与交互流程，并保存指定截图。
用法：先启动单端口服务，再 python3 scripts/mobile_browser_test.py。
环境变量 QUANTLAB_BASE_URL 可指向线上地址。
"""
from __future__ import annotations
import json
import os
import pathlib
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

BASE = os.environ.get("QUANTLAB_BASE_URL", "http://127.0.0.1:3000").rstrip("/")
# 公网复验：发布平台通过 __wb_rsc cookie 放行，未注入时首访会返回 404。
RSC_COOKIE = os.environ.get("QUANTLAB_RSC_COOKIE", "").strip()
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)
RESULTS = ROOT / "docs" / "mobile-test-results.json"

VIEWPORTS = [
    ("360x800", 360, 800), ("390x844", 390, 844), ("430x932", 430, 932),
    ("844x390-landscape", 844, 390), ("1440x900-desktop", 1440, 900),
]
TABS = [("/#/quotes", "行情"), ("/#/watchlist", "自选"), ("/#/market", "市场"),
        ("/#/research", "研究"), ("/#/profile", "我的")]
results: list[dict] = []
errors: list[str] = []
console_errors: list[str] = []


def check(cond, label, vp, page, detail=""):
    results.append({"viewport": vp, "check": label, "pass": bool(cond), "detail": str(detail)[:220]})
    if not cond:
        errors.append(f"{vp} | {label} | {str(detail)[:220]}")


METRICS_JS = """() => {
  const de = document.documentElement, w = window.innerWidth;
  const shell = document.querySelector('#phone-shell');
  const tabbar = document.querySelector('.tabbar');
  const tb = tabbar ? tabbar.getBoundingClientRect() : null;
  const canvases = [...document.querySelectorAll('canvas')].map(c => ({
    w: Math.round(c.getBoundingClientRect().width),
    parent: Math.round((c.parentElement?.getBoundingClientRect().width) || 0)}));
  const forms = [...document.querySelectorAll('.form .fld')].map(f =>
    Math.round(f.getBoundingClientRect().width));
  const shellW = shell ? Math.round(shell.getBoundingClientRect().width) : w;
  return {sw: de.scrollWidth, iw: w, shellW,
    bg: shell ? getComputedStyle(shell).backgroundColor : '',
    tabCount: document.querySelectorAll('.tabbar .tab').length,
    tabTop: tb ? Math.round(tb.top) : null, tabBottom: tb ? Math.round(tb.bottom) : null,
    up: document.querySelectorAll('.up').length,
    down: document.querySelectorAll('.down').length,
    canvases, forms,
    lastTip: (() => { const t=[...document.querySelectorAll('.tip, .chart-note, .detail-row')];
      return t.length ? Math.round(t[t.length-1].getBoundingClientRect().bottom) : null; })()};
}"""


def attach(page, vp):
    page.on("console", lambda m: console_errors.append(f"{vp}: {m.text}")
            if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(f"{vp} pageerror: {e}"))
    page.on("response", lambda r: console_errors.append(f"{vp} HTTP {r.status} {r.url}")
            if r.status >= 400 else None)


def apply_cookies(ctx):
    """公网地址需要注入发布平台的 __wb_rsc cookie，否则首访被网关拦为 404。"""
    if RSC_COOKIE:
        host = urlparse(BASE).hostname or ""
        ctx.add_cookies([{"name": "__wb_rsc", "value": RSC_COOKIE,
                          "domain": host, "path": "/"}])


def main():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
        for name, w, h in VIEWPORTS:
            ctx = browser.new_context(viewport={"width": w, "height": h},
                                      is_mobile=w < 600, has_touch=w < 600)
            apply_cookies(ctx)
            page = ctx.new_page()
            attach(page, name)
            for path, label in TABS:
                try:
                    page.goto(BASE + path, wait_until="domcontentloaded")
                    page.wait_for_timeout(1400)
                    m = page.evaluate(METRICS_JS)
                    check(m["sw"] <= m["iw"] + 1, f"无横向溢出 {label}", name, m)
                    check(m["bg"] in ("rgb(255, 255, 255)", "rgba(0, 0, 0, 0)"),
                          f"白色页面背景 {label}", name, m["bg"])
                    check(m["tabCount"] == 5, f"五个底部导航 {label}", name, m["tabCount"])
                    check(m["tabTop"] is not None and m["tabBottom"] <= h + 1,
                          f"底部导航固定在底部 {label}", name, m["tabTop"])
                    for c in m["canvases"]:
                        check(c["w"] <= m["shellW"] + 2 and c["w"] > 0,
                              f"图表不超容器 {label}", name, c)
                    for fw in m["forms"]:
                        check(fw <= m["shellW"] + 2, f"表单单列不超宽 {label}", name, fw)
                    # 滚动到底后，内容不得被底部导航遮挡
                    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
                    page.wait_for_timeout(350)
                    bottom = page.evaluate("""() => {
                      const tab = document.querySelector('.tabbar').getBoundingClientRect();
                      const items=[...document.querySelectorAll('.page .tip, .page .row, .page .detail-row, .page .form, .page .chart-note')];
                      const last = items.length ? items[items.length-1].getBoundingClientRect() : null;
                      return {tabTop: Math.round(tab.top), lastBottom: last ? Math.round(last.bottom) : null,
                              scrolled: window.scrollY};}""")
                    check(bottom["lastBottom"] is None or bottom["lastBottom"] <= bottom["tabTop"] + 1,
                          f"导航不遮挡内容 {label}", name, bottom)
                    if label == "行情":
                        check(m["up"] > 0 and m["down"] > 0, "红涨绿跌配色", name,
                              {"up": m["up"], "down": m["down"]})
                    if name == "360x800" and label == "行情":
                        page.screenshot(path=str(OUT / "mobile-360x800-quotes.png"))
                except Exception as e:  # noqa: BLE001
                    check(False, f"页面加载异常 {label}", name, str(e)[:200])
            ctx.close()

        # ---------- 交互流程（390×844） ----------
        ctx = browser.new_context(viewport={"width": 390, "height": 844},
                                  is_mobile=True, has_touch=True)
        apply_cookies(ctx)
        page = ctx.new_page()
        attach(page, "flow")
        vp = "flow"
        try:
            page.goto(BASE + "/#/quotes", wait_until="domcontentloaded")
            page.wait_for_timeout(1800)
            page.screenshot(path=str(OUT / "mobile-quotes-home.png"))

            # 搜索
            page.fill(".search-box input", "600519")
            page.wait_for_timeout(700)
            check(page.locator(".search-results .row").count() > 0, "搜索返回标的", vp, "600519")
            page.locator(".search-results .row").first.click()
            page.wait_for_timeout(2500)
            check("/stock/600519" in page.url, "搜索结果进入个股详情", vp, page.url)
            body = page.locator("body").inner_text()
            check("最新价" in body or "贵州茅" in body or "XD贵州茅" in body,
                  "详情页显示名称与报价", vp, body[:160].replace("\n", " | "))
            for word in ("今开", "昨收", "最高", "最低", "成交量", "成交额", "换手率"):
                check(word in body, f"详情字段 {word}", vp, "")
            page.screenshot(path=str(OUT / "mobile-stock-detail.png"))

            # 周期切换与图表
            for label in ("分时", "五日", "日K", "周K", "月K"):
                page.locator(".seg button", has_text=label).first.click()
                page.wait_for_timeout(900)
                m = page.evaluate(METRICS_JS)
                check(len(m["canvases"]) > 0, f"图表渲染 {label}", vp, m["canvases"][:2])
                check(m["sw"] <= m["iw"] + 1, f"图表切换无溢出 {label}", vp, m["sw"])
                if label == "日K":
                    page.screenshot(path=str(OUT / "mobile-stock-kline.png"))
            # 技术指标切换
            for label in ("KDJ", "RSI", "MACD"):
                page.locator(".indicator-pane .seg button", has_text=label).first.click()
                page.wait_for_timeout(400)
                check(label in page.locator("body").inner_text(), f"指标切换 {label}", vp, "")
            # 添加自选
            watch_btn = page.locator(".nav-back .r")
            before = watch_btn.inner_text()
            watch_btn.click()
            page.wait_for_timeout(300)
            check(watch_btn.inner_text() != before, "添加/取消自选可用", vp,
                  before + " -> " + watch_btn.inner_text())
            if "加自选" in watch_btn.inner_text():
                watch_btn.click(); page.wait_for_timeout(200)

            # 自选页
            page.goto(BASE + "/#/watchlist", wait_until="domcontentloaded")
            page.wait_for_timeout(1600)
            wbody = page.locator("body").inner_text()
            check("自选行情" in wbody and page.locator(".thead").count() > 0,
                  "自选股列表可用", vp, wbody[:120].replace("\n", " | "))
            page.screenshot(path=str(OUT / "mobile-watchlist.png"))

            # 研究页回测
            page.goto(BASE + "/#/research", wait_until="domcontentloaded")
            page.wait_for_timeout(1200)
            btn = page.get_by_role("button", name="运行量化回测")
            check(btn.count() > 0, "回测按钮存在", vp, "")
            btn.click()
            page.wait_for_timeout(5000)
            rbody = page.locator("body").inner_text()
            for word in ("总收益", "最大回撤", "夏普比率", "收益曲线", "交易明细"):
                check(word in rbody, f"回测结果 {word}", vp, rbody[:200].replace("\n", " | "))
            check(page.locator("canvas").count() > 0, "回测收益曲线渲染", vp, "")
            page.screenshot(path=str(OUT / "mobile-backtest.png"))
            # 展开交易明细
            try:
                page.locator(".detail-row.expandable", has_text="交易明细").first.click()
                page.wait_for_timeout(400)
                check(page.locator(".expand-body").count() > 0, "交易明细可展开", vp, "")
            except Exception as e:  # noqa: BLE001
                check(False, "交易明细可展开", vp, str(e)[:120])
        except Exception as e:  # noqa: BLE001
            check(False, "交互流程异常", vp, str(e)[:220])
        ctx.close()
        browser.close()

    summary = {"base": BASE, "total": len(results), "passed": sum(1 for r in results if r["pass"]),
               "failed": len(errors), "console_errors": console_errors[:40],
               "failures": errors, "results": results}
    RESULTS.write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    print(f"TOTAL={summary['total']} PASSED={summary['passed']} FAILED={summary['failed']} "
          f"CONSOLE_ERRORS={len(console_errors)}")
    for e in errors[:25]:
        print(" FAIL:", e)
    for e in console_errors[:15]:
        print(" CE:", e)


if __name__ == "__main__":
    main()
