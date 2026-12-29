import os
import json, urllib.parse
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE','http://localhost:8765/')
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36'
CC_PAGE = '''Cifra Club
O que você quer tocar?
Seja PRO
Listas
Academy
Mais
Entrar
Todos Rock Sertanejo Gospel/Religioso MPB
Noite de Viola (Cifra verificada)
Banda Exemplo
Imprimir
Salvar em uma lista
Baixar cifra
Rolagem
Diagramas Violão e guitarra
Tom
Em
Capotraste Sem capotraste
Cifragem C D E F G A B
Afinador
Tom: Em
​[Intro] C7M  Am7  Bm7  Em
​        C  Am7  Bm7  Em

[Primeira Parte]

C7M            Am7
   Sol na janela, café no fogão
Bm7                Em
   Corda nova esperando a canção
C7M            Am7
   Pé batendo devagar no chão
Bm7               Em
   Tudo cabe nesse refrão

[Refrão]

C        D
   Toca de novo, toca outra vez
Em       C
   Que a noite é longa e é nossa

Composição: Fulano de Tal
Colaboração e revisão: Fulano
Comentários
Faça login para comentar
Mais tocadas de Banda Exemplo
1 Noite de Viola
2 Outra Música
3 Mais Uma
4 Última
Mais acessadas
Ver mais
Site © Empresa
Termos de uso
Política de privacidade
Fale conosco
'''
UG_PAGE = '''Ultimate Guitar
Search
Tabs Courses Forums
NOITE DE VIOLA CHORDS by Banda Exemplo
Difficulty: novice
Tuning: E A D G B E
Key: F#m
Capo: 2nd fret
Author someone
Em7     0-2-2-0-3-3
G       3-x-0-0-3-3
Dsus4   x-x-0-2-3-3
A7sus4  x-0-2-2-3-3

[Intro]
Em7   G   Dsus4   A7sus4

[Verse 1]
Em7            G
Morning light upon the porch
Dsus4                    A7sus4
Coffee steaming by the open door
Em7            G
Strings are tuned and ready now
Dsus4                    A7sus4
Play it once and then a little more

[Chorus]
Cadd9    Dsus4     Em7
And all the songs we used to sing are coming back

Last update: 2024
Rating 4.8
Comments
Related tabs
Outra Música
Champagne Supernova
Pro version
Privacy Policy
Terms of Service
DMCA
'''
res = []
def ok(n, c): res.append(('OK ' if c else 'FAIL ') + n)
def vis(pg, hidden):
    pg.evaluate("h=>{Object.defineProperty(document,'hidden',{value:h,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}", hidden)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    # ANDROID: clipboard permission granted -> auto import on return
    c = b.new_context(viewport={'width': 390, 'height': 844}, user_agent=AND, locale='pt-BR', has_touch=True)
    c.add_init_script("try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c')}catch(e){}")
    c.grant_permissions(['clipboard-read', 'clipboard-write'], origin=BASE.rstrip('/'))
    pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    popups = []; c.on('page', lambda np: popups.append(np.url))
    pg.goto(BASE); pg.wait_for_timeout(300)
    pg.click('#bNew'); pg.fill('#sq', 'tempo perdido'); pg.click('#srch .sbtn'); pg.wait_for_timeout(800)
    ok('and search opens new tab (app stays)', pg.url.startswith(BASE) and len(popups) == 1)
    vis(pg, True)
    pg.evaluate("t=>navigator.clipboard.writeText(t)", 'Noite de Viola\nBanda Exemplo\n\nTom: Em\n\n[Intro] C7M  Am7\n\nC7M            Am7\n   Sol na janela, café no fogão\n')
    vis(pg, False); pg.wait_for_timeout(700)
    ok('and auto-import on return', pg.is_visible('#vPlay') and 'Noite de Viola' in pg.inner_text('#pT'))
    # same clipboard again on next return -> not imported twice
    pg.go_back(); pg.wait_for_timeout(300)
    n = pg.locator('.list li.it').count()
    pg.click('#bNew'); vis(pg, True); vis(pg, False); pg.wait_for_timeout(600)
    ok('and no duplicate import', pg.locator('.list li.it').count() == n and pg.is_visible('#sheet button.big[data-a=paste]'))
    pg.evaluate('closeSheet()')
    # select-all page dump of another site
    pg.click('#bNew'); pg.wait_for_timeout(200)
    pg.evaluate("t=>navigator.clipboard.writeText(t)", UG_PAGE)
    pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(500)
    if pg.is_visible('#sheet [data-d=both]'): pg.click('#sheet [data-d=both]'); pg.wait_for_timeout(400)   # same name already saved: keep both
    ok('and UG page -> title guessed, plays', pg.is_visible('#vPlay') and 'NOITE DE VIOLA' in pg.inner_text('#pT').upper())
    t = pg.inner_text('#song')
    ok('and UG page trimmed', 'Morning light' in t and 'Privacy Policy' not in t and 'Related tabs' not in t and 'Search' not in t)
    res.append('UG head: ' + repr(t[:80]))
    pg.go_back(); pg.wait_for_timeout(300)
    # CC select-all dump (no title line pattern) -> asks name
    pg.click('#bNew')
    pg.evaluate("t=>navigator.clipboard.writeText(t)", CC_PAGE)
    pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(400)
    if pg.is_visible('#sheet [data-d=both]'): pg.click('#sheet [data-d=both]'); pg.wait_for_timeout(400)   # same name already saved: keep both
    ok('and CC dump -> asks name', pg.is_visible('#nmT'))
    pg.screenshot(path='/tmp/n_name.png')
    pg.fill('#nmT', 'Noite de Viola'); pg.fill('#nmA', 'Banda Exemplo'); pg.click('#nmf .big'); pg.wait_for_timeout(400)
    if pg.is_visible('#sheet [data-d=both]'): pg.click('#sheet [data-d=both]'); pg.wait_for_timeout(400)   # same name already saved: keep both
    t = pg.inner_text('#song')
    ok('and CC dump trimmed', 'Sol na jane' in t and 'Refrão' in t and 'noite é longa' in t and 'Termos de uso' not in t and 'Cifragem' not in t and 'Mais tocadas' not in t)
    ok('and CC dump intro kept', 'C7M Am7 Bm7 Em' in t)
    res.append('CC head: ' + repr(t[:90]) + ' key=' + pg.inner_text('#key'))
    # share target
    pg.goto(BASE + '?sx=' + urllib.parse.quote('Asa Branca\nLuiz Gonzaga\n\nTom: G\n\nG          C\nQuando oiei a terra ardendo\nD7         G\nQual fogueira de São João\n')); pg.wait_for_timeout(900)
    ok('and share text -> plays', pg.is_visible('#vPlay') and 'Asa Branca' in pg.inner_text('#pT') and '?' not in pg.url)
    pg.goto(BASE + '?su=' + urllib.parse.quote('https://example.com/x')); pg.wait_for_timeout(900)
    ok('and share link -> add sheet + toast', pg.is_visible('#sq') and 'link' in pg.inner_text('#toast'))
    res.append('and errors: ' + json.dumps(errs)); c.close()

    # iOS: no auto read -> quick paste sheet on return
    c = b.new_context(viewport={'width': 390, 'height': 844}, user_agent=IOS, locale='pt-BR', has_touch=True)
    c.add_init_script("try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c')}catch(e){}")
    c.grant_permissions(['clipboard-read', 'clipboard-write'], origin=BASE.rstrip('/'))
    pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script("navigator.permissions.query=()=>Promise.reject(new Error('no'))")
    pg.goto(BASE); pg.wait_for_timeout(300)
    pg.click('#bNew'); pg.fill('#sq', 'noite de viola'); pg.wait_for_timeout(200)
    vis(pg, True); vis(pg, False); pg.wait_for_timeout(500)
    ok('ios return -> one big Colar button', pg.is_visible('#sheet button.big[data-a=paste]') and '🎸' in pg.inner_text('#sheet h4') and 'Permitir' not in pg.inner_text('#sheet'))
    pg.screenshot(path='/tmp/n_quick.png')
    pg.evaluate("t=>navigator.clipboard.writeText(t)", 'Noite de Viola\nBanda Exemplo\n\nTom: Em\n\nC7M            Am7\n   Sol na janela, café no fogão\nBm7     Em\n   Corda nova esperando\n')
    pg.click('#sheet button.big[data-a=paste]'); pg.wait_for_timeout(500)
    ok('ios quick paste -> plays', pg.is_visible('#vPlay'))
    pg.go_back(); pg.wait_for_timeout(300)
    # without opening add sheet, return does nothing
    vis(pg, True); vis(pg, False); pg.wait_for_timeout(400)
    ok('ios plain return -> nothing', pg.is_hidden('#sheet'))
    res.append('ios errors: ' + json.dumps(errs)); c.close()
    b.close()
print('\n'.join(res))
