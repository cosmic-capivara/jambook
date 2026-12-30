# v91: one reminder for both (suggestion or support), that comes back from time to time. All text is invented.
import os, json, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/'); fails = []
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Mobile/15E148 Safari/604.1'
def ok(n, v):
    print('OK' if v else 'FAIL', n)
    if not v: fails.append(n)
X = 'Tom: G\n\n[Verso]\n' + ''.join(f'G          C\n   Linha numero {i}\nD          G\n   Outra linha {i}\n' for i in range(4))
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    def page(n, flags=(), loc='pt-BR', w=390, q=''):
        c = b.new_context(user_agent=IOS, viewport={'width': w, 'height': 844}, locale=loc, timezone_id='America/Sao_Paulo' if loc == 'pt-BR' else 'Europe/Berlin', has_touch=True, is_mobile=True, service_workers='block')
        c.route(lambda u: not u.startswith(BASE), lambda r: r.fulfill(body='x', content_type='text/html')); c.sent = []
        c.route('**/api/feedback', lambda r: (c.sent.append(r.request.post_data), r.fulfill(body='{"ok":true}', content_type='application/json')))
        st = {'songs': [{'id': f's{i}', 't': f'Canção {i}', 'a': 'Trio', 'x': X, 'tr': 0} for i in range(n)], 'lists': [{'id': 'l', 'n': 'Ensaio', 'ids': ['s0']}], 'vl': 'all', 'v83': 1}
        c.add_init_script("sessionStorage.setItem('jb.cov','1');Object.defineProperty(navigator,'standalone',{value:true});if(!localStorage['cifras.v1']){for(const k of" + json.dumps(['jb.inst', 'jb.onb', *flags]) + ")localStorage.setItem(k,'1');localStorage['cifras.v1']=" + json.dumps(json.dumps(st)) + '}')
        pg = c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.goto(BASE + q); pg.wait_for_timeout(500); return pg
    on = lambda pg: pg.is_visible('#nudge')
    days = lambda pg: round((float(pg.evaluate("localStorage['jb.nud']||0")) - pg.evaluate('Date.now()')) / 864e5)
    def later(pg, d): pg.evaluate("d=>localStorage.setItem('jb.nud',String(+localStorage['jb.nud']-d*864e5))", d); pg.reload(); pg.wait_for_timeout(500)
    ok('4 songs: nothing', not on(page(4)))
    pg = page(5); T = pg.inner_text('#nudge'); ok('5 songs: one card with both', on(pg) and 'gratuito' in T and pg.locator('#nudge button').all_inner_texts() == ['Dar sugestão', 'Apoiar', 'Agora não'])
    ok('the two are the same size and look', pg.evaluate("(()=>{const[a,b]=[...document.querySelectorAll('#nudge .two button')].map(e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return[Math.round(r.width),Math.round(r.height),c.backgroundColor].join()});return a===b})()"))
    pg.fill('#q', 'Can'); pg.wait_for_timeout(200); ok('not while searching', not on(pg)); pg.fill('#q', ''); pg.wait_for_timeout(200); ok('back in the library', on(pg))
    pg.tap('.it >> nth=0'); pg.wait_for_timeout(400); ok('never while playing', pg.is_visible('#vPlay') and not on(pg)); pg.go_back(); pg.wait_for_timeout(300)
    pg.tap('#nudge [data-n=x]'); ok('Agora não: gone, 60 days', not on(pg) and days(pg) == 60); later(pg, 59); ok('59 days later: not yet', not on(pg)); later(pg, 2); ok('61 days later: again', on(pg))
    pg.tap('#nudge [data-n=sup]'); pg.wait_for_timeout(200); ok('Apoiar opens the support sheet, 180 days', pg.is_visible('#sheet .kofi') and days(pg) == 180); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); ok('and the card is gone', not on(pg)); later(pg, 181); ok('half a year later: again', on(pg))
    pg.tap('#nudge [data-n=fb]'); pg.wait_for_timeout(200); ok('Dar sugestão opens the form', pg.is_visible('#fbM') and days(pg) == 60); pg.fill('#fbM', 'Muito bom'); pg.tap('#fbGo'); pg.wait_for_timeout(500); ok('sent: 180 days', len(pg.context.sent) == 1 and not pg.is_visible('#sheet') and not on(pg) and days(pg) == 180); ok(f'no errors {pg.errs}', not pg.errs)
    for f in (('jb.nfb',), ('jb.nfb', 'jb.nsup')):
        pg = page(20, f); ok(f'answered the old cards {f}: waits 60 days', not on(pg) and days(pg) == 60); later(pg, 61); ok('then the new one', on(pg))
    pg = page(6); pg.evaluate('support()'); pg.tap('#sheet .cancel'); pg.evaluate('lib()'); ok('support opened in Ajustes counts too', not on(pg) and days(pg) == 180)
    pg = page(6); ok('in the library', on(pg)); pg.locator('button', has_text='Ensaio').first.tap(); pg.wait_for_timeout(300); ok('not inside a setlist', not on(pg) and pg.locator('.it').count() == 1); ok(f'setlist: no errors {pg.errs}', not pg.errs)
    pg = page(0, q='?lembrete'); ok('?lembrete shows it, even with no songs', on(pg)); pg.tap('#nudge [data-n=x]'); pg.evaluate('lib()'); ok('and closes', not on(pg))
    for loc in ('en-US', 'es-ES', 'fr-FR', 'it-IT', 'de-DE', 'ja-JP', 'ko-KR', 'zh-CN'):
        pg = page(5, loc=loc, w=320); H = pg.evaluate("[...document.querySelectorAll('#nudge button')].map(e=>e.offsetHeight)"); ok(f'{loc}: translated, one line each {H}', 'Curtindo' not in pg.inner_text('#nudge') and 'Agora' not in pg.inner_text('#nudge') and 'Dar sug' not in pg.inner_text('#nudge') and max(H) <= 44)
sys.exit(1 if fails else 0)
