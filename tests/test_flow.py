# Add-song flow: error-proofing and fewer steps.
# Pending add survives a reload, Android one-tap paste, duplicates, partial/no-chord pastes,
# "you copied a chord sheet" offer, iOS Safari vs installed app. All song text is invented.
import os, json
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/')
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36'
FULL = 'Noite de Viola\nBanda Exemplo\n\nTom: Em\n\n[Intro] C7M  Am7\n\nC7M            Am7\n   Sol na janela, café no fogão\nBm7     Em\n   Corda nova esperando\n'
OTHER = 'Chuva no Telhado\nOutra Banda\n\nTom: G\n\nG          C\n   Pinga a chuva no telhado\nD          G\n   Canto baixo pro meu lado\n'
PART = 'C7M            Am7\n   Sol na janela, café no fogão\n'
LYR = 'Sol na janela, café no fogão\nCorda nova esperando a canção\nPé batendo devagar no chão\n'
res = []
def ok(n, c): res.append(('OK ' if c else 'FAIL ') + n)
def vis(pg, hidden):
    pg.evaluate("h=>{Object.defineProperty(document,'hidden',{value:h,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}", hidden)
def ctx(b, ua, perms, standalone=False):
    c = b.new_context(viewport={'width': 390, 'height': 844}, user_agent=ua, locale='pt-BR', has_touch=True)
    c.add_init_script("try{localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1')}catch(e){}")
    if standalone: c.add_init_script("Object.defineProperty(navigator,'standalone',{value:true})")
    if perms: c.grant_permissions(perms, origin=BASE.rstrip('/'))
    return c
def songs(pg): return pg.evaluate("JSON.parse(localStorage.getItem('cifras.v1')||'{}').songs?.length||0")
def clip(pg, t): pg.evaluate("t=>navigator.clipboard.writeText(t)", t)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)

    # ANDROID, clipboard permission not decided yet ("prompt")
    c = ctx(b, AND, ['clipboard-write']); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script("navigator.permissions.query=()=>Promise.resolve({state:'prompt'})")
    pg.goto(BASE); pg.wait_for_timeout(300)
    pg.click('#bNew'); pg.fill('#sq', 'noite de viola'); pg.click('#srch .sbtn'); pg.wait_for_timeout(500)
    ok('and pend saved', pg.evaluate("!!localStorage.getItem('jb.pend')"))
    # the app gets reloaded while the user is in the browser -> still asks for the paste
    pg.reload(); pg.wait_for_timeout(1200)
    ok('and reload -> return prompt', pg.is_visible('#sheet') and 'Voltou' in pg.inner_text('#sheet h4'))
    ok('and prompt -> one-tap paste button + Permitir hint', pg.is_visible('#sheet button[data-a=paste]') and 'Permitir' in pg.inner_text('#sheet') and pg.is_hidden('#pst'))
    ok('and pend cleared', not pg.evaluate("!!localStorage.getItem('jb.pend')"))
    pg.screenshot(path='/tmp/f_and_prompt.png')
    pg.evaluate("t=>{navigator.clipboard.readText=()=>Promise.resolve(t)}", FULL)
    pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(500)
    ok('and paste button -> plays', pg.is_visible('#vPlay') and 'Noite de Viola' in pg.inner_text('#pT'))
    n = songs(pg)
    # same chords again -> opens the saved one, no duplicate
    pg.go_back(); pg.wait_for_timeout(300)
    pg.evaluate("t=>takeText(t)", FULL); pg.wait_for_timeout(400)
    ok('dup -> no new song', songs(pg) == n and pg.is_visible('#vPlay') and 'já estava' in pg.inner_text('#toast'))
    # readText refused -> paste box appears
    pg.go_back(); pg.wait_for_timeout(300)
    pg.evaluate("()=>{navigator.clipboard.readText=()=>Promise.reject(new Error('NotAllowed'))}")
    pg.evaluate("quickPaste(true)"); pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(300)
    ok('and refused -> paste box', pg.is_visible('#pbox'))
    pg.evaluate('closeSheet()')
    # partial copy (a few lines, no title) -> check sheet; Tentar de novo
    pg.evaluate("t=>takeText(t)", PART); pg.wait_for_timeout(300)
    ok('partial -> check sheet', pg.is_visible('#ckR') and 'pedaço' in pg.inner_text('#sheet h4') and songs(pg) == n)
    pg.screenshot(path='/tmp/f_partial.png')
    # the last search already became a saved song, so "Tentar de novo" must not repeat it: it opens the add sheet
    np0 = len(c.pages); pg.click('#ckR'); pg.wait_for_timeout(300)
    ok('retry after a saved song -> add sheet, no stale search', pg.is_visible('#sq') and len(c.pages) == np0)
    pg.evaluate('clrPend();closeSheet()')
    # lyrics only -> check sheet; save anyway -> asks name -> saved
    pg.evaluate("t=>takeText(t)", LYR); pg.wait_for_timeout(300)
    ok('no chords -> check sheet', pg.is_visible('#ckS') and 'acordes' in pg.inner_text('#sheet h4'))
    pg.click('#ckS'); pg.wait_for_timeout(300)
    ok('save anyway -> asks name', pg.is_visible('#nmT'))
    pg.fill('#nmT', 'Só a letra'); pg.click('#nmf .big'); pg.wait_for_timeout(300)
    ok('save anyway -> saved', songs(pg) == n + 1)
    # pasting the shortcut/bookmarklet code itself -> refused, nothing saved
    n2 = songs(pg)
    for code in ("(()=>{let t='',a='';const Q=s=>document.querySelector(s);completion(s)})();\nG #b 1\nA- C D\nE F G", "javascript:(()=>{const s=1})()"):
        pg.evaluate("t=>takeText(t)", code); pg.wait_for_timeout(300)
        ok('code paste refused', songs(pg) == n2 and 'código' in pg.inner_text('#toast'))
    res.append('and prompt errors: ' + json.dumps(errs)); c.close()

    # ANDROID, permission granted: copied chords are offered when the app comes back (no search started)
    c = ctx(b, AND, ['clipboard-read', 'clipboard-write']); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE); pg.wait_for_timeout(1200)
    ok('granted, empty clipboard -> nothing on open', pg.is_hidden('#sheet'))
    vis(pg, True); clip(pg, OTHER); vis(pg, False); pg.wait_for_timeout(700)
    ok('copied chords -> offer sheet', pg.is_visible('#ocY') and 'Chuva no Telhado' in pg.inner_text('#sheet'))
    pg.screenshot(path='/tmp/f_offer.png')
    pg.click('#ocY'); pg.wait_for_timeout(400)
    ok('offer -> plays', pg.is_visible('#vPlay') and 'Chuva no Telhado' in pg.inner_text('#pT'))
    pg.go_back(); pg.wait_for_timeout(300)
    vis(pg, True); vis(pg, False); pg.wait_for_timeout(700)
    ok('saved chords not offered again', pg.is_hidden('#sheet'))
    # dismissed offer does not come back
    vis(pg, True); clip(pg, FULL); vis(pg, False); pg.wait_for_timeout(700)
    ok('second song offered', pg.is_visible('#ocY'))
    pg.click('#sheet .cancel'); pg.wait_for_timeout(200)
    vis(pg, True); vis(pg, False); pg.wait_for_timeout(700)
    ok('dismissed -> not offered again', pg.is_hidden('#sheet'))
    # offer also on a cold start
    clip(pg, 'Terceira\nBanda\n\nTom: D\n\nD         G\n   Linha inventada um\nA         D\n   Linha inventada dois\n')
    pg.reload(); pg.wait_for_timeout(1400)
    ok('cold start -> offer', pg.is_visible('#ocY'))
    res.append('and granted errors: ' + json.dumps(errs)); c.close()

    # iOS in Safari (not installed): search opens a new tab, app stays
    c = ctx(b, IOS, ['clipboard-write']); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script("navigator.permissions.query=()=>Promise.reject(new Error('no'))")
    pg.goto(BASE); pg.wait_for_timeout(300)
    with c.expect_page() as np: pg.click('#bNew'); pg.fill('#sq', 'noite de viola'); pg.click('#srch .sbtn')
    ok('ios safari -> new tab, app stays', pg.url.startswith(BASE) and not np.value.url.startswith('x-safari'))
    np.value.close()
    pg.reload(); pg.wait_for_timeout(1200)
    ok('ios reload -> paste box', pg.is_visible('#pbox'))
    pg.fill('#pbox', FULL); pg.wait_for_timeout(500)
    ok('ios short full song with title -> plays (not flagged partial)', pg.is_visible('#vPlay'))
    res.append('ios errors: ' + json.dumps(errs)); c.close()

    # iPhone: back in the app after copying elsewhere (e.g. the "Copiar cifra" shortcut) -> paste pill
    c = ctx(b, IOS, ['clipboard-write']); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.add_init_script("navigator.permissions.query=()=>Promise.reject(new Error('no'))")
    pg.goto(BASE); pg.wait_for_timeout(1300)
    ok('ios open -> paste pill', pg.is_visible('#cpill') and pg.is_hidden('#sheet'))
    pg.screenshot(path='/tmp/f_pill.png')
    pg.click('#cpill .cpx'); pg.wait_for_timeout(200)
    ok('pill closes', pg.locator('#cpill').count() == 0)
    vis(pg, True); vis(pg, False); pg.wait_for_timeout(600)
    ok('quick app switch -> no pill', pg.locator('#cpill').count() == 0)
    vis(pg, True); pg.wait_for_timeout(3100); vis(pg, False); pg.wait_for_timeout(600)
    ok('return after a while -> pill', pg.is_visible('#cpill'))
    pg.evaluate("t=>{navigator.clipboard.readText=()=>Promise.resolve(t)}", OTHER)
    pg.click('#cpill .cpb'); pg.wait_for_timeout(500)
    ok('pill tap -> song opens', pg.is_visible('#vPlay') and 'Chuva no Telhado' in pg.inner_text('#pT') and pg.locator('#cpill').count() == 0)
    pg.go_back(); pg.wait_for_timeout(300)
    vis(pg, True); pg.wait_for_timeout(3100); vis(pg, False); pg.wait_for_timeout(600)
    pg.evaluate("()=>{navigator.clipboard.readText=()=>Promise.reject(new Error('NotAllowed'))}")
    pg.click('#cpill .cpb'); pg.wait_for_timeout(400)
    ok('pill, paste refused -> paste box', pg.is_visible('#pbox'))
    res.append('ios pill errors: ' + json.dumps(errs)); c.close()
    # Android with permission granted: automatic offer, no pill
    c = ctx(b, AND, ['clipboard-read', 'clipboard-write']); pg = c.new_page()
    pg.goto(BASE); pg.wait_for_timeout(1300)
    ok('android granted -> no pill', pg.locator('#cpill').count() == 0)
    c.close()

    # iPhone: Copiar Cifra shortcut sheet = checklist (install, Settings, use); survives trips to Settings
    for sa in (False, True):
        c = ctx(b, IOS, ['clipboard-write'], standalone=sa); pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.add_init_script("navigator.permissions.query=()=>Promise.reject(new Error('no'))")
        pg.goto(BASE); pg.wait_for_timeout(1200)
        if pg.locator('#cpill').count(): pg.click('#cpill .cpx')
        tag = 'ios app' if sa else 'ios safari'
        pg.click('#bNew'); pg.wait_for_timeout(200)
        ok(tag + ' + Nova: site copy-all step + paste button', 'COPIAR TODA A CIFRA' in pg.inner_text('#sheet') and pg.locator('#sheet button[data-a=paste]').count() == 1)
        pg.click('#sheet button[data-a=other]'); pg.wait_for_timeout(200)
        t = pg.inner_text('#sheet'); a = pg.locator('#scI'); href = a.get_attribute('href'); tgt = a.get_attribute('target')
        ok(tag + ' checklist: install first, then Settings, then use', pg.locator('#sheet ol.sc li').count() == 3 and t.index('Instalar atalho') < t.index('Permitir Executar Scripts') < t.index('Copiar Cifra') and 'Próximo' not in t)
        ok(tag + ' install link', 'icloud.com/shortcuts/' in href and (href.startswith('x-safari-https:') if sa else (href.startswith('https:') and tgt == '_blank')))
        pg.evaluate("document.getElementById('scI').addEventListener('click',e=>e.preventDefault())")
        pg.click('#scI')
        # trip to Settings and back (twice): the checklist stays, install is ticked, no paste box replaces it
        for _ in range(2):
            vis(pg, True); pg.wait_for_timeout(3100); vis(pg, False); pg.wait_for_timeout(600)
        ok(tag + ' back from Settings -> checklist still there, install ticked', pg.locator('#sheet ol.sc').count() == 1 and pg.locator('#pbox').count() == 0 and pg.inner_text('#scI').startswith('✓') and pg.locator('#cpill').count() == 0)
        if not sa: pg.screenshot(path='/tmp/f_sc_sheet.png')
        # first successful copy -> from then on, only the one-line "how to use"
        pg.evaluate("t=>takeText(t)", 'CNP|Chuva no Telhado|Outra Banda\nTom: G\n\nG          C\n   Pinga a chuva no telhado\nD          G\n   Canto baixo pro meu lado\n'); pg.wait_for_timeout(400)
        ok(tag + ' shortcut copy -> plays', pg.is_visible('#vPlay'))
        pg.go_back(); pg.wait_for_timeout(300)
        pg.click('#bNew'); pg.click('#sheet button[data-a=other]'); pg.wait_for_timeout(200)
        ok(tag + ' after it worked -> one line, no checklist', pg.locator('#sheet ol.sc').count() == 0 and 'Copiar Cifra' in pg.inner_text('#sheet .sc1') and pg.locator('#sheet button[data-a=scfull]').count() == 1)
        pg.click('#sheet button[data-a=scfull]'); pg.wait_for_timeout(200)
        ok(tag + ' reinstall link -> checklist', pg.locator('#sheet ol.sc').count() == 1)
        pg.click('#sheet button[data-a=jbfirst]'); pg.click('#sheet button[data-a=g]'); pg.wait_for_timeout(200)
        ok(tag + ' JAMBOOK guide intact', '1 / 6' in pg.inner_text('#sheet') and pg.locator('#sheet button[data-a=bm]').count() == 1)
        res.append(tag + ' shortcut errors: ' + json.dumps(errs)); c.close()
    # English iPhone: add sheet step 2 = Share -> Copiar Cifra, its link opens the same sheet
    c = b.new_context(viewport={'width': 390, 'height': 844}, user_agent=IOS, locale='en-US', has_touch=True)
    c.add_init_script("try{localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1')}catch(e){}")
    pg = c.new_page(); pg.goto(BASE); pg.wait_for_timeout(300); pg.click('#bNew'); pg.wait_for_timeout(200)
    ok('ios en add sheet -> Share -> Copiar Cifra', 'Copiar Cifra' in pg.inner_text('#sheet') and 'JAMBOOK' not in pg.inner_text('#sheet'))
    pg.click('#sheet button[data-a=guide]'); pg.wait_for_timeout(200)
    ok('ios en install link -> shortcut sheet', pg.locator('#sheet ol.sc li').count() == 3 and 'Allow Running Scripts' in pg.inner_text('#sheet'))
    c.close()

    # iOS installed app: still jumps to Safari
    c = ctx(b, IOS, [], standalone=True); pg = c.new_page()
    pg.goto(BASE); pg.wait_for_timeout(300)
    ok('ios app -> x-safari url', pg.evaluate("SEARCH('x')").startswith('x-safari-https://'))
    c.close()
    b.close()
print('\n'.join(res))
