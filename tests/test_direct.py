# Silent ways in (no UI of their own): #add= links (old JAMBOOK button / shortcut), the Android share target,
# CNP headers; one add path per platform; tab sync. Invented song text only.
import os, json, urllib.parse
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/')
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
    c.add_init_script("try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c')}catch(e){}")
    if standalone: c.add_init_script(STANDALONE)
    c.grant_permissions(['clipboard-read', 'clipboard-write'], origin=BASE.rstrip('/'))
    return c
def songs(pg): return pg.locator('.list li.it').count() if pg.is_visible('.list') else pg.evaluate("JSON.parse(localStorage.getItem('cifras.v1')||'{}').songs?.length||1")
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)

    # #add= link (Apple Shortcut / bookmarklet) in any browser
    c = ctx(b, AND); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE + '#add=' + urllib.parse.quote(FULL)); pg.wait_for_timeout(1000)
    ok('#add -> plays', pg.is_visible('#vPlay') and 'Noite de Viola' in pg.inner_text('#pT'))
    n = songs(pg)
    # a CNP header (old JAMBOOK button / shortcut) still imports with its title
    pg.goto(BASE + '#add=' + urllib.parse.quote('CNP|Outra Moda|Banda Exemplo\n' + PRE)); pg.wait_for_timeout(1000)
    ok('#add CNP -> imported with title', songs(pg) == n + 1 and 'Outra Moda' in pg.inner_text('#pT'))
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

    # one add path everywhere: no Share instructions, no "other site" sheet, in any app/browser
    for ua, sa, tag in ((AND, True, 'and app'), (AND, False, 'and browser'), (SAMS, True, 'samsung app'), (IOS, True, 'ios app')):
        c = ctx(b, ua, standalone=sa, locale='en-US'); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto(BASE); pg.wait_for_timeout(300)
        pg.click('#bNew'); pg.wait_for_timeout(200); t1 = pg.inner_text('#sheet')
        pg.evaluate("howSheet('x')"); t1 = pg.inner_text('#sheet')  # said in the choice, on the first search (v90); Share only exists on iPhone
        ok(tag + ' -> select all + copy, nothing else', 'select all' in t1 and ('Share' in t1) == ('ios' in tag) and pg.locator('#sheet [data-a=other]').count() == 0)
        res.append(tag + ' errors: ' + json.dumps(errs)); c.close()
    c = ctx(b, AND, standalone=True); pg = c.new_page(); pg.goto(BASE); pg.wait_for_timeout(300)
    pg.evaluate("howSheet('x')"); ok('pt android app keeps the site copy-all step', 'COPIAR TODA A CIFRA' in pg.inner_text('#sheet'))
    # a long shared page dump still fits in the share URL and is cropped
    dump = '\n'.join(['Menu', 'Login', 'Top tabs', 'CHUVA NO TELHADO CHORDS by Outra Banda'] + ['Ad %d' % i for i in range(30)] + [PRE] * 4 + ['Related tabs', 'Privacy Policy', 'Terms'] + ['Footer link %d' % i for i in range(30)])
    pg.goto(BASE + '?sx=' + urllib.parse.quote(dump)); pg.wait_for_timeout(1000)
    ok('shared page dump -> plays, cropped', pg.is_visible('#vPlay') and 'Privacy Policy' not in pg.inner_text('#song') and 'chuva no telhado' in pg.inner_text('#song'))
    c.close()
    b.close()
print('\n'.join(res))
