"""Runs One Long Take in a simulated phone: python tests/phone_test.py"""
import functools, http.server, pathlib, sys, threading
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f'http://localhost:{srv.server_port}/index.html'
bad = 0

def ok(name, passed, got=''):
    global bad
    bad += not passed
    print('PASS' if passed else 'FAIL', name, got)

with sync_playwright() as p:
    exe = sys.argv[1] if len(sys.argv) > 1 else None
    b = p.chromium.launch(executable_path=exe, args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'])
    c = b.new_context(viewport={'width': 375, 'height': 640}, has_touch=True, is_mobile=True, permissions=['microphone'])
    g = c.new_page(); errs = []; g.on('pageerror', lambda e: errs.append(str(e)))
    tot = lambda: g.inner_text('#tot')
    secs = lambda: (lambda m, s: int(m) * 60 + float(s))(*g.inner_text('#now').split(':'))
    g.goto(URL); g.wait_for_timeout(500)

    g.tap('#rec'); g.wait_for_timeout(2500); g.tap('#bPause'); t = g.inner_text('#clock'); g.wait_for_timeout(1200)
    ok('pause holds the clock', t == g.inner_text('#clock'), t)
    g.tap('#bPause'); g.wait_for_timeout(1200); g.tap('#bDone'); g.wait_for_selector('#tape:not([hidden])')
    ok('take lands in the strip', tot() in ('of 0:03', 'of 0:04'), tot())
    was = tot(); g.wait_for_timeout(500); g.reload(); g.wait_for_timeout(900)
    ok('work survives a reload', tot() == was, tot())

    g.tap('#new'); g.tap('#demo'); g.wait_for_timeout(300)
    box = g.eval_on_selector('#rows', 'e => { const r = e.getBoundingClientRect(); return [r.left, r.top, r.width] }')
    x = lambda f: box[0] + 46 + f * (box[2] - 58); y = box[1] + 60
    cdp = c.new_cdp_session(g); touch = lambda kind, pts: cdp.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': pts})
    def swipe(x0, y0, x1):
        touch('touchStart', [{'x': x0, 'y': y0}])
        for i in range(1, 11): touch('touchMove', [{'x': x0 + (x1 - x0) * i / 10, 'y': y0}]); g.wait_for_timeout(15)
        touch('touchEnd', []); g.wait_for_timeout(150)
    g.touchscreen.tap(x(.2), y); g.wait_for_timeout(450); g.tap('#bSel')
    ok('Select grabs a piece', tot() == 'selected', g.inner_text('#now'))
    h = g.eval_on_selector('#gb', 'e => { const r = e.getBoundingClientRect(); return [r.left + 28, r.bottom - 4] }')
    s = secs(); swipe(h[0], h[1], h[0] - 32); ok('dot moves without jumping', .8 < s - secs() < 1.3, round(s - secs(), 1))
    g.tap('#bCut'); short = tot(); g.touchscreen.tap(x(.8), y); g.tap('#bPaste')
    ok('cut then paste keeps the length', short == 'of 0:14' and tot() == 'of 0:19', f'{short} > {tot()}')
    g.tap('#bUndo'); ok('undo', tot() == short, tot())

    g.tap('#save'); g.wait_for_function("() => !document.querySelector('#sGo').disabled", timeout=60000)
    g.evaluate("() => { navigator.canShare = () => true; navigator.share = async d => { window.sent = [d.files[0].type, d.files[0].size] } }")
    g.tap('#sGo'); g.wait_for_timeout(200); sent = g.evaluate('window.sent')
    ok('MP3 goes to the share menu', bool(sent) and sent[0] == 'audio/mpeg' and sent[1] > 100000, sent)
    ok('nothing runs off the side', g.evaluate('document.documentElement.scrollWidth') == 375)
    ok('no script errors', not errs, errs)
    b.close()
sys.exit(1 if bad else 0)
