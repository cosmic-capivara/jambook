import os
import sys, json
from playwright.sync_api import sync_playwright
BASE = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('JB_BASE','http://localhost:8765/')
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36'
SONG = 'CNP|Noite de Viola|Banda Exemplo\nTom: Em\n[Intro] C7M  Am7  Bm7  Em\n\n[Primeira Parte]\nC7M            Am7\n   Sol na janela, café no fogão\nBm7                Em\n   Corda nova esperando a canção\n'
res = []
def ok(name, cond):
    res.append(('OK ' if cond else 'FAIL ') + name)

def openPaste(pg):
    pg.click('#bNew');

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    for ua, tag in ((IOS, 'ios'), (AND, 'and')):
        c = b.new_context(viewport={'width': 390, 'height': 844}, user_agent=ua, locale='pt-BR', has_touch=True)
        c.add_init_script("try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c')}catch(e){}")
        c.grant_permissions(['clipboard-read', 'clipboard-write'], origin=BASE.rstrip('/'))
        pg = c.new_page(); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        # start with an empty clipboard: a sheet left by an earlier run would be offered on top of the page
        pg.goto(BASE); pg.evaluate("navigator.clipboard.writeText('')"); pg.wait_for_timeout(1300)
        # one way to add: search -> copy all -> back. No other paths, no setup tutorials.
        # one mechanic: one search field + one sentence + paste/manual links. Nothing else.
        pg.click('#bNew'); pg.wait_for_timeout(300)
        t = pg.inner_text('#sheet')
        ok(tag + ' add sheet = search + two buttons, no text', pg.locator('#sheet #sq').count() == 1 and pg.locator('#sheet p:visible').count() == 0 and pg.locator('#alt2 button').count() == 2 and pg.locator('#sheet button[data-a=paste]').count() == 1 and pg.locator('#sheet button[data-a=manual]').count() == 1 and pg.locator('#sheet ol').count() == 0 and 'JAMBOOK' not in t)
        ok(tag + ' no tutorial button, no pill', pg.locator('#inst').count() == 0 and pg.locator('#cpill').count() == 0)
        pg.evaluate('closeSheet()')
        # the library search also finds chords on the internet: no match -> "Buscar cifra de …" -> add sheet prefilled
        pg.fill('#q', 'musica que nao existe'); pg.wait_for_timeout(200)
        ok(tag + ' library search -> web row', pg.locator('.list li.web button').count() == 1 and 'musica que nao existe' in pg.inner_text('.list li.web'))
        # (the iPhone's x-safari address hangs headless Chromium: there only the first-time screen is opened)
        if 'iPhone' in ua: pg.evaluate("localStorage.removeItem('jb.how')")
        pg.click('.list li.web button'); pg.wait_for_timeout(300)
        if 'iPhone' in ua: ok(tag + ' web row, first time -> the two ways', pg.locator('#sheet .opt').count() == 2); pg.evaluate("localStorage.setItem('jb.how','c')")
        else: ok(tag + ' web row -> straight to the search', pg.evaluate("JSON.parse(localStorage['jb.pend'])[1]") == 'musica que nao existe'); [q.close() for q in pg.context.pages if q != pg]; pg.bring_to_front(); pg.wait_for_timeout(400)
        pg.evaluate('closeSheet()'); pg.fill('#q', ''); pg.wait_for_timeout(100)
        pg.evaluate('closeSheet()')
        # + Nova -> sheet
        openPaste(pg); pg.wait_for_timeout(300)
        pg.screenshot(path=f'/tmp/add_{tag}.png')
        ok(tag + ' add sheet', pg.is_visible('#sheet button[data-a=paste]'))
        # empty clipboard
        pg.evaluate("navigator.clipboard.writeText('')")
        pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(400)
        ok(tag + ' empty -> toast, sheet stays', pg.is_visible('#toast') and pg.is_visible('#sheet button[data-a=paste]'))
        pg.screenshot(path=f'/tmp/empty_{tag}.png')
        # link clipboard
        pg.evaluate('closeSheet()'); openPaste(pg); pg.wait_for_timeout(200)
        pg.evaluate("navigator.clipboard.writeText('https://www.cifraclub.com.br/legiao-urbana/tempo-perdido/')")
        pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(400)
        ok(tag + ' link -> toast', 'link' in pg.inner_text('#toast') and 'Copiar toda a cifra' in pg.inner_text('#toast') and 'Club' not in pg.inner_text('#toast'))
        # real paste
        pg.evaluate('closeSheet()'); openPaste(pg); pg.wait_for_timeout(200)
        pg.evaluate('t=>navigator.clipboard.writeText(t)', SONG)
        pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(400)
        ok(tag + ' CNP -> plays directly', pg.is_visible('#vPlay') and 'Noite de Viola' in pg.inner_text('#pT') and 'Banda' in pg.inner_text('#vPlay'))
        ok(tag + ' added toast', 'Salva' in pg.inner_text('#toast'))
        pg.screenshot(path=f'/tmp/play_{tag}.png')
        # manual
        pg.go_back(); pg.wait_for_timeout(300)
        pg.click('#bNew'); pg.click('#moreA'); pg.click('#sheet button[data-a=manual]'); pg.wait_for_timeout(300)
        ok(tag + ' manual editor', pg.is_visible('#vEdit') and pg.input_value('#fX') == '')
        pg.click('#fCancel'); pg.wait_for_timeout(300)
        # delete + undo toast (previously broken)
        pg.click('.list li .more'); pg.wait_for_timeout(200)
        pg.click('#sheet button[data-a=del]'); pg.wait_for_timeout(300)
        ok(tag + ' delete toast', pg.is_visible('#toast') and pg.locator('#toast button').count() == 1)
        n1 = pg.locator('.list li.it').count()
        pg.click('#toast button'); pg.wait_for_timeout(300)
        ok(tag + ' undo restores', pg.locator('.list li.it').count() == n1 + 1)
        CC = 'Noite de Viola\nBanda Exemplo\n\nTom: Em\n\n\u200b[Intro] C7M  Am7  Bm7  Em\n\u200b        C  Am7  Bm7  Em\n\n[Primeira Parte]\n\nC7M            Am7\n   Sol na janela, café no fogão\n'
        pg.evaluate('closeSheet()'); openPaste(pg); pg.wait_for_timeout(200)
        pg.evaluate('t=>navigator.clipboard.writeText(t)', CC)
        pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(300)
        if pg.is_visible('#sheet [data-d=both]'): pg.click('#sheet [data-d=both]'); pg.wait_for_timeout(300)  # same song saved above: keep both
        ok(tag + ' CC format -> plays directly', pg.is_visible('#vPlay') and 'Noite de Viola' in pg.inner_text('#pT'))
        txt = pg.inner_text('#song')
        ok(tag + ' CC render has intro', 'Intro' in txt and 'C7M Am7 Bm7 Em' in txt and 'Sol na jane' in txt)
        pg.go_back(); pg.wait_for_timeout(300)
        # manual paste into textarea also detects CC format
        pg.evaluate('closeSheet()'); pg.click('#bNew'); pg.click('#moreA'); pg.click('#sheet button[data-a=manual]'); pg.wait_for_timeout(200)
        pg.focus('#fX'); pg.keyboard.press('Control+V'); pg.wait_for_timeout(300)
        ok(tag + ' textarea paste parsed', pg.input_value('#fT') == 'Noite de Viola' and pg.input_value('#fX').startswith('Tom: Em'))
        pg.click('#fCancel'); pg.wait_for_timeout(200)
        # typing by hand is not hijacked
        pg.click('#bNew'); pg.click('#moreA'); pg.click('#sheet button[data-a=manual]'); pg.wait_for_timeout(200)
        pg.fill('#fT','Minha'); pg.type('#fX','Linha um\nLinha dois\n\nTom: G\nG C\n')
        ok(tag + ' typing untouched', pg.input_value('#fT') == 'Minha' and pg.input_value('#fX').startswith('Linha um'))
        pg.click('#fCancel'); pg.wait_for_timeout(200)
        # search form builds URL (don't navigate)
        pg.click('#bNew'); pg.fill('#sq', 'tempo perdido')
        url = pg.evaluate("SEARCH('tempo perdido')")
        ok(tag + ' search url ' + url, url.startswith(('x-safari-https:' if tag == 'ios' else 'https:') + '//duckduckgo.com/?q=%5C'))
        n0 = pg.locator(".list li.it").count()
        res.append(tag + ' songs: ' + str(n0))
        res.append(tag + ' errors: ' + json.dumps(errs))
        c.close()
    # readText denied -> inline paste box
    c = b.new_context(viewport={'width': 390, 'height': 844}, user_agent=IOS, locale='pt-BR')
    c.add_init_script("try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c')}catch(e){}")
    c.grant_permissions(['clipboard-write'], origin=BASE.rstrip('/'))
    pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE); pg.wait_for_timeout(300)
    pg.evaluate("t=>navigator.clipboard.writeText(t)", 'Noite de Viola\nBanda Exemplo\n\nTom: Em\n\n[Intro] C7M  Am7\n\nC7M            Am7\n   Sol na janela, café no fogão\n')
    pg.evaluate("()=>{navigator.clipboard.readText=()=>Promise.reject(new Error('NotAllowed'))}")
    openPaste(pg); pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(300)
    ok('denied -> paste box', pg.is_visible('#pbox'))
    pg.screenshot(path='/tmp/pbox.png')
    pg.focus('#pbox'); pg.keyboard.press('Control+V'); pg.wait_for_timeout(400)
    ok('paste box -> plays', pg.is_visible('#vPlay') and 'Noite de Viola' in pg.inner_text('#pT'))
    res.append('denied errors: ' + json.dumps(errs)); c.close()
    # desktop + english
    c = b.new_context(viewport={'width': 1200, 'height': 800}, locale='en-US')
    c.add_init_script("try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c')}catch(e){}")
    pg = c.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE); pg.wait_for_timeout(400)
    pg.click('#bNew'); pg.wait_for_timeout(300)
    pg.evaluate("howSheet('x')"); ok('en desktop, first time: select all -> copy', 'select all' in pg.inner_text('#sheet') and pg.locator('#sheet [data-a=other]').count() == 0)
    pg.evaluate('closeSheet()'); openPaste(pg); pg.wait_for_timeout(300)
    res.append('en add: ' + pg.inner_text('#sheet').replace('\n', ' | '))
    ok('en search UG', 'ultimate-guitar.com' in pg.evaluate("SEARCH('wonderwall')"))
    pg.screenshot(path='/tmp/add_en.png')
    res.append('desk errors: ' + json.dumps(errs))
    b.close()
print('\n'.join(res))
