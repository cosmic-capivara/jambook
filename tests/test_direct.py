# Direct paths into Jambook (no copy/paste): JAMBOOK button "Abrir no Jambook" in the browser,
# #add= links, Android Select all -> Share -> Jambook instructions, and tab sync. Invented song text only.
import os, json, urllib.parse
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/')
OTHER = BASE.replace('localhost', '127.0.0.1')  # another origin = the chord site
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36'
SAMS = 'Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) SamsungBrowser/25.0 Chrome/121.0 Mobile Safari/537.36'
FULL = 'Noite de Viola\nBanda Exemplo\n\nTom: Em\n\n[Intro] C7M  Am7\n\nC7M            Am7\n   Sol na janela, café no fogão\nBm7     Em\n   Corda nova esperando\n'
PRE = 'Tom: G\n\n[Intro] G  C\n\nG          C\n   Pinga a chuva no telhado\nD          G\n   Canto baixo pro meu lado\nEm         C\n   Vento leve na janela\nD          G\n   Acende a luz da vela\n'
STANDALONE = "(()=>{const mm=window.matchMedia.bind(window);window.matchMedia=q=>/standalone/.test(q)?{matches:true,media:q,addListener(){},removeListener(){},addEventListener(){},removeEventListener(){}}:mm(q);try{Object.defineProperty(navigator,'standalone',{value:true})}catch(e){}})()"
res = []
def ok(n, c): res.append(('OK ' if c else 'FAIL ') + n)
def ctx(b, ua, standalone=False, locale='pt-BR'):
    c = b.new_context(viewport={'width': 390, 'height': 844}, user_agent=ua, locale=locale, has_touch=True)
    c.add_init_script("try{localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1')}catch(e){}")
    if standalone: c.add_init_script(STANDALONE)
    c.grant_permissions(['clipboard-read', 'clipboard-write'], origin=BASE.rstrip('/'))
    return c
def songs(pg): return pg.locator('.list li.it').count() if pg.is_visible('.list') else pg.evaluate("JSON.parse(localStorage.getItem('cifras.v1')||'{}').songs?.length||1")
def getBM(pg):
    pg.click('#inst'); pg.wait_for_timeout(300); pg.click('#sheet button[data-a=other]'); pg.click('#sheet button[data-a=jbfirst]'); pg.click('#sheet button[data-a=g]'); pg.click('#sheet button[data-a=bm]'); pg.wait_for_timeout(300)
    bm = pg.evaluate('navigator.clipboard.readText()'); pg.evaluate('closeSheet()'); return bm
def chordPage(pg):
    pg.goto(OTHER + 'tests/'); pg.evaluate("t=>{document.title='Chuva no Telhado - Outra Banda';document.body.innerHTML='<h1>Chuva no Telhado</h1><pre></pre>';document.querySelector('pre').textContent=t}", PRE)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)

    # iPhone in Safari: the JAMBOOK button opens Jambook with the song (no copy, no paste)
    c = ctx(b, IOS); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE); pg.wait_for_timeout(300)
    bm = getBM(pg)
    ok('browser bookmarklet knows the app url', bm.startswith('javascript:') and urllib.parse.quote(BASE, safe='') not in bm and BASE in urllib.parse.unquote(bm))
    n = songs(pg)
    chordPage(pg)
    pg.evaluate(urllib.parse.unquote(bm[len('javascript:'):])); pg.wait_for_timeout(200)
    ok('overlay has Abrir + Copiar', pg.get_by_text('Abrir no Jambook').count() == 1 and pg.get_by_text('Copiar cifra').count() == 1)
    pg.screenshot(path='/tmp/d_overlay.png')
    pg.get_by_text('Abrir no Jambook').click(); pg.wait_for_url(BASE + '*'); pg.wait_for_timeout(1000)
    ok('opens Jambook with the song', pg.is_visible('#vPlay') and 'Chuva no Telhado' in pg.inner_text('#pT'))
    ok('hash removed', '#' not in pg.url)
    ok('song text kept', 'chuva no telhado' in pg.inner_text('#song'))
    pg.go_back(); pg.wait_for_timeout(300)
    ok('one song added', songs(pg) == n + 1)
    res.append('ios errors: ' + json.dumps(errs)); c.close()

    # #add= link (Apple Shortcut / bookmarklet) in any browser
    c = ctx(b, AND); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '#add=' + urllib.parse.quote(FULL)); pg.wait_for_timeout(1000)
    ok('#add -> plays', pg.is_visible('#vPlay') and 'Noite de Viola' in pg.inner_text('#pT'))
    n = songs(pg)
    # a JAMBOOK-button import (CNP header via #add) must not switch the shortcut sheet to its "already installed" view
    pg.evaluate("localStorage.setItem('jb.scI','1')")
    pg.goto(BASE + '#add=' + urllib.parse.quote('CNP|Outra Moda|Banda Exemplo\n' + PRE)); pg.wait_for_timeout(1000)
    ok('#add CNP -> jb.sc not set', pg.evaluate("!localStorage.getItem('jb.sc')") and songs(pg) == n + 1)
    n = songs(pg)
    pg.goto(BASE); pg.wait_for_timeout(300)
    pg.goto(BASE + '#add=' + urllib.parse.quote(FULL)); pg.wait_for_timeout(1000)
    ok('#add twice (same tab, hash only) -> opens, no duplicate', pg.is_visible('#vPlay') and songs(pg) == n and '#' not in pg.url)
    pg.goto(BASE + '#add=%E0%A4%A'); pg.wait_for_timeout(800)
    ok('#add broken -> no crash ' + json.dumps(errs), errs == [] and '#' not in pg.url)
    # tab sync: a song saved in another tab is not lost when this tab saves
    pg.goto(BASE); pg.wait_for_timeout(400)
    p2 = c.new_page(); p2.goto(BASE + '#add=' + urllib.parse.quote('Terceira\nBanda\n\nTom: D\n\nD         G\n   Linha inventada um\nA         D\n   Linha inventada dois\n')); p2.wait_for_timeout(1000)
    pg.wait_for_timeout(300)
    pg.click('#bNew'); pg.evaluate('closeSheet()')
    ok('other tab sees new song', 'TERCEIRA' in pg.inner_text('.list').upper())
    p2.close()
    res.append('add errors: ' + json.dumps(errs)); c.close()

    # iPhone installed app: bookmarklet keeps copy mode (app storage is separate from Safari)
    c = ctx(b, IOS, standalone=True); pg = c.new_page()
    pg.goto(BASE); pg.wait_for_timeout(300)
    bm = getBM(pg)
    chordPage(pg); pg.evaluate(urllib.parse.unquote(bm[len('javascript:'):])); pg.wait_for_timeout(200)
    ok('installed app bookmarklet = copy only', pg.get_by_text('Abrir no Jambook').count() == 0 and pg.get_by_text('Copiar cifra').count() == 1)
    c.close()

    # Android installed app: Select all -> Share -> Jambook
    for ua, sa, tag, want in ((AND, True, 'and app', True), (AND, False, 'and browser', False), (SAMS, True, 'samsung app', False)):
        c = ctx(b, ua, standalone=sa, locale='en-US'); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE); pg.wait_for_timeout(300)
        pg.click('#bNew'); pg.wait_for_timeout(200); t1 = pg.inner_text('#sheet')
        pg.click('#sheet button[data-a=other]'); pg.wait_for_timeout(200); t2 = pg.inner_text('#sheet')
        ok(tag + (' -> share' if want else ' -> copy'), (('Share' in t1 and 'Share' in t2 and 'Copy' in t2) if want else ('Share' not in t1 and 'Share' not in t2)))
        if want: pg.screenshot(path='/tmp/d_share.png')
        res.append(tag + ' errors: ' + json.dumps(errs)); c.close()
    c = ctx(b, AND, standalone=True); pg = c.new_page(); pg.goto(BASE); pg.wait_for_timeout(300)
    pg.click('#bNew'); ok('pt android app keeps the site copy-all step', 'COPIAR TODA A CIFRA' in pg.inner_text('#sheet'))
    # a long shared page dump still fits in the share URL and is cropped
    dump = '\n'.join(['Menu', 'Login', 'Top tabs', 'CHUVA NO TELHADO CHORDS by Outra Banda'] + ['Ad %d' % i for i in range(30)] + [PRE] * 4 + ['Related tabs', 'Privacy Policy', 'Terms'] + ['Footer link %d' % i for i in range(30)])
    pg.goto(BASE + '?sx=' + urllib.parse.quote(dump)); pg.wait_for_timeout(1000)
    ok('shared page dump -> plays, cropped', pg.is_visible('#vPlay') and 'Privacy Policy' not in pg.inner_text('#song') and 'chuva no telhado' in pg.inner_text('#song'))
    c.close()
    # Apple Shortcut recipe: its code is the current extractor and returns the chords
    src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html')).read()
    i = src.find('const EX=String.raw`') + 20; EXC = src[i:src.find('`;', i)]
    doc = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'atalho-iphone.md')).read()
    code = doc.split('```js\n')[1].split('\n```')[0]
    ok('shortcut doc code = current extractor', code == '(()=>{' + EXC + 'completion(s)})();')
    c = ctx(b, IOS); pg = c.new_page(); chordPage(pg)
    pg.add_script_tag(content='let t=1,a=2,x=3,k=4,c=5;')  # the site's own globals
    run = "c=>new Promise((r,j)=>{window.completion=r;try{(0,eval)(c)}catch(e){j(e)}})"
    out = pg.evaluate(run, code); out2 = pg.evaluate(run, code)
    ok('shortcut code extracts chords (page has its own t/a/x, run twice)', out == out2 and out.startswith('CNP|Chuva no Telhado|Outra Banda\n') and 'Pinga a chuva' in out)
    # the helper page copies the same code
    pg.goto(BASE + 'atalho.html'); pg.wait_for_timeout(500); pg.click('#c'); pg.wait_for_timeout(300)
    ok('atalho.html copies the doc code', pg.evaluate('navigator.clipboard.readText()') == code)
    c.close()
    b.close()
print('\n'.join(res))
