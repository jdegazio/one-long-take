"""Runs Wayne and Grant's in a simulated phone: python tests/phone_test.py"""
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
    def finger(*stops, hold=0):                      # one finger down, an optional wait, then through each stop
        touch('touchStart', [dict(x=stops[0][0], y=stops[0][1])]); g.wait_for_timeout(hold)
        for (x0, y0), (x1, y1) in zip(stops, stops[1:]):
            for i in range(1, 11): touch('touchMove', [dict(x=x0 + (x1 - x0) * i / 10, y=y0 + (y1 - y0) * i / 10)]); g.wait_for_timeout(15)
        touch('touchEnd', []); g.wait_for_timeout(500)
    top = lambda: g.evaluate("document.querySelector('#tape').scrollTop")
    near = lambda want: abs(secs() - want) < .25
    ok('name', g.title() == "Wayne and Grant's" == g.text_content('#brand'), g.title())
    finger((x(.2), y), (x(.7), y))
    ok('one finger slides the pin', near(7) and tot() == 'of 0:19' and not g.is_visible('#bCut'), g.inner_text('#now'))
    finger((x(.3), y), hold=350); ok('hold brings the pin to the finger', near(3), g.inner_text('#now'))
    finger((x(.3), y), (x(.5), y + 78), hold=350)
    ok('held pin goes to another line', near(15) and tot() == 'of 0:19', g.inner_text('#now'))
    finger((x(.8), y + 78), (x(.4), y + 230), hold=350)
    ok('slipping below the strip keeps the pin on its line', near(14), g.inner_text('#now'))
    two = lambda a, b: [dict(x=a[0], y=a[1], id=0), dict(x=b[0], y=b[1], id=1)]
    def pair(a, b, a2, b2):                          # two fingers down, then each moves to its new place
        touch('touchStart', two(a, b)[:1]); g.wait_for_timeout(40); touch('touchStart', two(a, b)); g.wait_for_timeout(40)
        for i in range(1, 11): touch('touchMove', two(*[(p[0] + (q[0] - p[0]) * i / 10, p[1] + (q[1] - p[1]) * i / 10) for p, q in ((a, a2), (b, b2))])); g.wait_for_timeout(15)
        touch('touchEnd', []); g.wait_for_timeout(200)
    pair((x(.4), y), (x(.6), y), (x(.2), y), (x(.8), y))
    ok('two fingers pick a part', tot() == 'selected' and near(6) and g.is_visible('#bCut'), g.inner_text('#now'))
    pair((x(.4), y), (x(.6), y + 78), (x(.5), y), (x(.5), y + 78))
    ok('two fingers pick across lines', tot() == 'selected' and near(10), g.inner_text('#now'))
    finger((x(.2), y), (x(.4), y)); ok('one finger works again after two', near(4) and tot() == 'of 0:19', g.inner_text('#now'))
    g.tap('#bPlay'); g.wait_for_timeout(400); finger((x(.2), y), (x(.7), y))
    ok('moving the pin while playing carries on from there', 7 < secs() < 9 and g.inner_text('#bPlay') == 'Pause', g.inner_text('#now')); g.tap('#bPlay')
    g.tap('#zi'); g.tap('#zi'); g.evaluate("document.querySelector('#tape').scrollTop = 0"); g.wait_for_timeout(200)
    was = secs(); finger((x(.5), y + 160), (x(.52), y + 20)); a = top()
    ok('quick swipe scrolls and leaves the pin alone', a > 60 and secs() == was and tot() == 'of 0:19', a)
    g.evaluate("document.querySelector('#tape').scrollTop = 60"); g.wait_for_timeout(200)
    finger((x(.5), y + 40), (x(.5), y + 120), hold=350); ok('held pin does not scroll the page', top() == 60 and secs() != was, top())
    g.tap('#zo'); g.tap('#zo'); g.evaluate("document.querySelector('#tape').scrollTop = 0"); g.wait_for_timeout(450)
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
