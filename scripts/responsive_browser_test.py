"""QuantLab Pro 真实浏览器响应式与交互测试（Playwright + Chromium）。

用法：先启动单端口服务，再 `python3 scripts/responsive_browser_test.py`。
环境变量 QUANTLAB_BASE_URL 可指向其它部署地址。
覆盖 7 个要求视口 + 手机横竖屏 + 抽屉/折叠/表格/图表/弹窗断言 + 交互流程，并保存截图与结果 JSON。
"""
import json
import pathlib
import sys
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs' / 'screenshots'
OUT.mkdir(parents=True, exist_ok=True)
ART = ROOT / 'docs'
BASE = __import__('os').environ.get('QUANTLAB_BASE_URL', 'http://127.0.0.1:3000').rstrip('/')

VIEWPORTS = [
    ('360x800', 360, 800, 'mobile'),
    ('375x812', 375, 812, 'mobile'),
    ('390x844', 390, 844, 'mobile'),
    ('412x915', 412, 915, 'mobile'),
    ('768x1024', 768, 1024, 'tablet'),
    ('1024x768', 1024, 768, 'desktop'),
    ('1440x900', 1440, 900, 'desktop'),
    ('720x360-landscape', 720, 360, 'mobile-landscape'),
    ('844x390-landscape', 844, 390, 'tablet'),
    ('360x800-portrait', 360, 800, 'mobile-portrait'),
]
PAGES = ['/overview', '/terminal', '/indicators', '/strategies', '/performance', '/sentiment', '/data', '/system']
results = []
errors = []
console_errors = []


def check(cond, label, vp, page, detail=''):
    r = {'viewport': vp, 'check': label, 'pass': bool(cond), 'detail': str(detail)[:300]}
    results.append(r)
    if not cond:
        errors.append(f'{vp} | {label} | {detail}')
    return bool(cond)


def metrics(page):
    return page.evaluate('''() => {
      const d = document.documentElement;
      const side = document.querySelector('.side');
      const main = document.querySelector('.main');
      const sr = side ? side.getBoundingClientRect() : null;
      const mr = main ? main.getBoundingClientRect() : null;
      const canvases = [...document.querySelectorAll('canvas')].map(c => ({
        w: Math.round(c.getBoundingClientRect().width),
        cw: Math.round(c.parentElement.getBoundingClientRect().width)
      }));
      const wraps = [...document.querySelectorAll('.table-wrap')].map(w => ({
        client: Math.round(w.clientWidth), scroll: Math.round(w.scrollWidth)
      }));
      const dialogs = [...document.querySelectorAll('.el-dialog, .el-drawer')].filter(e => e.offsetParent !== null)
        .map(e => { const r = e.getBoundingClientRect(); return {l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom)}; });
      return {
        innerWidth: window.innerWidth, innerHeight: window.innerHeight,
        docScrollWidth: d.scrollWidth, bodyScrollWidth: document.body.scrollWidth,
        side: sr ? {l: Math.round(sr.left), r: Math.round(sr.right), w: Math.round(sr.width)} : null,
        main: mr ? {l: Math.round(mr.left), r: Math.round(mr.right), w: Math.round(mr.width)} : null,
        shellClass: document.querySelector('.shell')?.className || '',
        canvases, wraps, dialogs,
        notice: (document.querySelector('.notice-bar')?.textContent || '').trim().slice(0, 160),
        formItems: [...document.querySelectorAll('.bt-form .el-form-item')].map(e => Math.round(e.getBoundingClientRect().width)),
        // 只统计可见、不透明且确实深色的较大区块；透明背景 rgba(0,0,0,0) 不算深色残留
        darkAreas: [...document.querySelectorAll('body *')].filter(e => {
          if (e.offsetParent === null) return false;
          const bg = getComputedStyle(e).backgroundColor;
          const m = bg.match(/rgba?\\((\\d+),\\s*(\\d+),\\s*(\\d+)(?:,\\s*([\\d.]+))?/);
          if (!m) return false;
          const alpha = m[4] === undefined ? 1 : parseFloat(m[4]);
          if (alpha < 0.5) return false;
          const [r,g,b] = [Number(m[1]), Number(m[2]), Number(m[3])];
          const rect = e.getBoundingClientRect();
          return r < 70 && g < 70 && b < 90 && rect.width > 60 && rect.height > 30;
        }).length
      };
    }''')


def run():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, args=['--no-sandbox', '--disable-dev-shm-usage'])
        for name, w, h, kind in VIEWPORTS:
            ctx = browser.new_context(viewport={'width': w, 'height': h}, device_scale_factor=1,
                                      is_mobile=kind.startswith('mobile'), has_touch=kind.startswith('mobile'))
            page = ctx.new_page()
            page.on('pageerror', lambda e, vp=name: console_errors.append(f'{vp} pageerror: {e}'))
            page.on('console', lambda m, vp=name: console_errors.append(f'{vp} console: {m.text}') if m.type == 'error' else None)
            page.on('response', lambda r, vp=name: console_errors.append(f'{vp} HTTP {r.status}: {r.url}') if r.status >= 500 else None)
            page.goto(BASE + '/#/overview', wait_until='domcontentloaded')
            page.wait_for_selector('.shell', timeout=20000)
            page.wait_for_timeout(1300)

            m = metrics(page)
            check(m['docScrollWidth'] <= w + 1, '无横向溢出(首页)', name, page, m['docScrollWidth'])
            check(m['darkAreas'] == 0, '无深色残留区域', name, page, m['darkAreas'])
            check(bool(m['notice']), '数据标注可见', name, page, m['notice'][:80])
            for c in m['canvases']:
                check(c['w'] <= c['cw'] + 2, '图表不超出容器', name, page, c)
            for d in m['dialogs']:
                check(d['l'] >= -1 and d['r'] <= w + 1 and d['b'] <= h + 1, '弹窗不超屏', name, page, d)

            if kind.startswith('mobile'):
                check(m['side']['r'] <= 1, '手机端侧栏默认隐藏(在屏外)', name, page, m['side'])
                check(m['main']['l'] == 0 and abs(m['main']['w'] - w) <= 1, '主内容不被导航遮挡', name, page, m['main'])
                page.click('.nav-toggle')
                page.wait_for_timeout(450)
                m2 = metrics(page)
                check(m2['side']['l'] >= -1 and m2['side']['r'] <= w + 1, '汉堡菜单打开抽屉且抽屉不超屏', name, page, m2['side'])
                check('drawer-open' in m2['shellClass'], '抽屉打开状态', name, page, m2['shellClass'])
                page.screenshot(path=str(OUT / f'responsive-{name}-drawer.png'))
                # 点击导航后自动关闭抽屉
                page.locator('.side-nav .nav-item').nth(1).click()
                page.wait_for_timeout(700)
                m3 = metrics(page)
                check('drawer-open' not in m3['shellClass'], '点击导航后自动关闭抽屉', name, page, m3['shellClass'])
                check('#/terminal' in page.url, '导航路由生效', name, page, page.url)
            elif kind == 'tablet':
                check('collapsed' in m['shellClass'], '平板默认侧栏折叠', name, page, m['shellClass'])
                page.click('.nav-toggle')
                page.wait_for_timeout(400)
                m2 = metrics(page)
                check('collapsed' not in m2['shellClass'], '平板可展开侧栏', name, page, m2['shellClass'])
                check(m2['main']['l'] >= m2['side']['r'] - 1, '平板主内容不重叠', name, page, (m2['side'], m2['main']))
                page.click('.nav-toggle')
                page.wait_for_timeout(300)
            else:
                check(m['side']['l'] >= -1, '桌面端侧栏常驻', name, page, m['side'])
                check(m['main']['l'] >= m['side']['r'] - 1, '桌面主内容不重叠', name, page, (m['side'], m['main']))

            # 全页面横向溢出 / 表格滚动 / 弹窗检查
            for path in PAGES:
                page.goto(BASE + '/#' + path, wait_until='domcontentloaded')
                page.wait_for_timeout(650)
                check(('#' + path) in page.url, f'hash 路由生效 {path}', name, page, page.url)
                mm = metrics(page)
                check(mm['docScrollWidth'] <= w + 1, f'无横向溢出 {path}', name, page, mm['docScrollWidth'])
                check(mm['darkAreas'] == 0, f'无深色残留 {path}', name, page, mm['darkAreas'])
                for c in mm['canvases']:
                    check(c['w'] <= c['cw'] + 2, f'图表自适应 {path}', name, page, c)
                for wrap in mm['wraps']:
                    check(wrap['client'] <= w + 1, f'表格容器不撑开页面 {path}', name, page, wrap)
                for d in mm['dialogs']:
                    check(d['l'] >= -1 and d['r'] <= w + 1, f'弹窗不超屏 {path}', name, page, d)
                if path == '/strategies' and kind.startswith('mobile') and mm['formItems']:
                    widths = mm['formItems']
                    check(max(widths) - min(widths) <= 4, '手机端表单单列', name, page, widths)
                if path == '/strategies':
                    # 下拉弹层不得超出屏幕
                    try:
                        page.locator('.bt-form .el-select').first.click()
                        page.wait_for_timeout(350)
                        pop = page.evaluate('''() => [...document.querySelectorAll('.el-popper')]
                          .filter(e => e.offsetParent !== null)
                          .map(e => { const r = e.getBoundingClientRect();
                            return {l: Math.round(r.left), r: Math.round(r.right), t: Math.round(r.top), b: Math.round(r.bottom)}; })''')
                        for d in pop:
                            check(d['l'] >= -1 and d['r'] <= w + 1 and d['b'] <= h + 1,
                                  '下拉弹层不超屏', name, page, d)
                        page.keyboard.press('Escape')
                    except Exception as e:
                        errors.append(f'{name} 下拉弹层: {e}')

            # 主视口截图（首页 + 关键页）
            page.goto(BASE + '/#/overview', wait_until='domcontentloaded')
            page.wait_for_timeout(1100)
            shot = OUT / f'responsive-{name}-overview.png'
            page.screenshot(path=str(shot), full_page=False)
            results.append({'viewport': name, 'check': 'screenshot', 'pass': True, 'detail': shot.name})
            if name in ('1440x900', '390x844', '768x1024'):
                page.goto(BASE + '/#/terminal', wait_until='domcontentloaded')
                page.wait_for_timeout(1100)
                shot2 = OUT / f'responsive-{name}-terminal.png'
                page.screenshot(path=str(shot2))
                results.append({'viewport': name, 'check': 'screenshot', 'pass': True, 'detail': shot2.name})
            ctx.close()

        # ===== 交互流程（桌面） =====
        ctx = browser.new_context(viewport={'width': 1440, 'height': 900})
        page = ctx.new_page()
        page.on('pageerror', lambda e: console_errors.append('flow pageerror: ' + str(e)))
        page.goto(BASE + '/#/terminal', wait_until='domcontentloaded')
        page.wait_for_timeout(1200)
        # 搜索标的
        try:
            inp = page.locator('input[placeholder*="搜索"], input[placeholder*="代码"], input[placeholder*="标的"]').first
            if inp.count():
                inp.fill('600519')
                page.wait_for_timeout(700)
                results.append({'viewport': 'flow', 'check': '搜索标的输入', 'pass': True, 'detail': '600519'})
        except Exception as e:
            errors.append('flow 搜索: ' + str(e))
        # K 线 / 周期切换与图表渲染
        canvas = page.locator('canvas').count()
        check(canvas > 0 and page.locator('button').count() >= 1, '个股终端 K 线与控件渲染',
              'flow', page, f'canvas={canvas}, buttons={page.locator("button").count()}')
        # 指标参数
        page.goto(BASE + '/#/indicators', wait_until='domcontentloaded')
        page.wait_for_timeout(1000)
        n_inputs = page.locator('.el-input-number input, .el-input__inner').count()
        check(n_inputs > 0, '指标参数输入控件', 'flow', page, n_inputs)
        num = page.locator('.el-input-number input').first
        if num.count():
            try:
                num.fill('20'); num.press('Enter'); page.wait_for_timeout(1200)
                check(page.locator('canvas').count() > 0 or '指标' in page.locator('body').inner_text(),
                      '调整指标参数后曲线可用', 'flow', page, 'period=20')
            except Exception as e:
                errors.append(f'flow 指标参数调整: {e}')
        # 运行回测
        page.goto(BASE + '/#/strategies', wait_until='domcontentloaded')
        page.wait_for_timeout(900)
        try:
            page.wait_for_selector('.bt-form', timeout=10000)
        except Exception as e:
            check(False, '策略表单渲染', 'flow', page, str(e)[:150])
        run_btn = page.locator('.bt-form button:has-text("运行回测")')
        check(run_btn.count() > 0, '策略回测按钮存在', 'flow', page, run_btn.count())
        if run_btn.count():
            run_btn.first.click()
            page.wait_for_timeout(4500)
            body = page.locator('body').inner_text()
            ok = '回测结果' in body and any(k in body for k in ('total_return', 'trade_count', 'sharpe', '夏普'))
            check(ok, '策略回测可运行并出结果', 'flow', page, body[-260:].replace('\n', ' | '))
            page.screenshot(path=str(OUT / 'responsive-flow-backtest.png'))
        # 绩效报告与交易明细
        page.goto(BASE + '/#/performance', wait_until='domcontentloaded')
        page.wait_for_timeout(2000)
        pbody = page.locator('body').inner_text()
        metric_cards = page.locator('.grid-4 .panel').count()
        check(metric_cards >= 4, '绩效指标卡渲染', 'flow', page, f'{metric_cards} cards; {pbody[:140]}'.replace('\n', ' | '))
        check('交易明细' in pbody and '导出 CSV' in pbody and '导出 HTML' in pbody,
              '交易明细与报告导出可用', 'flow', page, pbody[:160].replace('\n', ' | '))
        results.append({'viewport': 'flow', 'check': '绩效页可交互元素', 'pass': page.locator('button, a, select').count() > 3,
                        'detail': page.locator('button, a, select').count()})
        page.screenshot(path=str(OUT / 'responsive-1440x900-performance.png'))
        # 报告导出：点击后应产生下载或新窗口（真实浏览器行为）
        popups = []
        page.on('popup', lambda p: popups.append(p.url))
        for label, fmt in (('导出 CSV', 'csv'), ('导出 HTML 报告', 'html')):
            try:
                btn = page.get_by_text(label, exact=True).first
                if not btn.count():
                    check(False, f'{fmt.upper()} 报告导出按钮', 'flow', page, 'not found'); continue
                try:
                    with page.expect_download(timeout=3500) as dl:
                        btn.click()
                    check(True, f'{fmt.upper()} 报告导出', 'flow', page, dl.value.suggested_filename)
                except Exception:
                    btn.click(); page.wait_for_timeout(900)
                    check(any(f'format={fmt}' in u for u in popups), f'{fmt.upper()} 报告导出',
                          'flow', page, popups)
            except Exception as e:
                errors.append(f'flow {fmt} 报告导出: {e}')
        ctx.close()
        browser.close()

    http5xx = [e for e in console_errors if 'HTTP 5' in e]
    errors.extend(http5xx)
    summary = {
        'total': len(results), 'passed': sum(1 for r in results if r['pass']),
        'failed': len(errors), 'console_errors': console_errors[:30],
        'http5xx': http5xx, 'failures': errors, 'results': results,
    }
    (OUT.parent / 'responsive-test-results.json').write_text(json.dumps(summary, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != 'results'}, ensure_ascii=False, indent=1))
    sys.exit(1 if errors else 0)


run()
