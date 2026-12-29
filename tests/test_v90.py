# v90: fewer taps to add a song; the undo notice does not cover a song's menu; a sheet that comes back by itself (#add=). All text is invented.
import os, json, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/'); fails = []
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Mobile/15E148 Safari/604.1'
def ok(n, v):
    print('OK' if v else 'FAIL', n)
    if not v: fails.append(n)
def cif(t, a, k): return (f'{t}\n{a}\n\n' if t else '') + 'Tom: G\n\n[Verso]\n' + ''.join(f'G          C\n   Linha {k} numero {i}\nD          G\n   Outra linha {k} {i}\n' for i in range(6))
TAB = 'Riacho\nTrio\n\nTom: C\n\n[Intro]\n' + (''.join(f'{s}|--0--2--3--0--2--|\n' for s in 'EBGDAE') + '\n') * 3
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    def page(app=True):
        c = b.new_context(user_agent=IOS, viewport={'width': 390, 'height': 844}, locale='pt-BR', timezone_id='America/Sao_Paulo', has_touch=True, is_mobile=True, service_workers='block')
        c.refs = []; c.route(lambda u: not u.startswith(BASE), lambda r: (c.refs.append((r.request.url, r.request.headers.get('referer'))), r.fulfill(body='x', content_type='text/html')))
        c.add_init_script("sessionStorage.setItem('jb.cov','1');for(const k of['jb.inst','jb.onb'])localStorage.setItem(k,'1');navigator.permissions.query=()=>Promise.reject(new Error('no'))" + (";Object.defineProperty(navigator,'standalone',{value:true})" if app else ''))
        pg = c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.pops = []; c.on('page', lambda q: pg.pops.append(q)); pg.goto(BASE); pg.wait_for_timeout(500); return pg
    def closed(pg):  # the person closes the window; the app is told nothing
        pg.wait_for_timeout(900); u = [q.url for q in pg.pops]; [q.close() for q in pg.pops]; pg.pops.clear(); pg.bring_to_front(); pg.wait_for_timeout(200); return u
    vis = lambda pg, h: pg.evaluate("h=>{Object.defineProperty(document,'hidden',{value:h,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}", h)
    restart = lambda pg: (pg.evaluate('delete document.hidden'), pg.reload(), pg.wait_for_timeout(1300))  # without the fake 'visible', which a real page does not have while it unloads
    paste = lambda pg, t: (pg.evaluate("t=>{navigator.clipboard.readText=()=>Promise.resolve(t)}", t), pg.tap('#sheet .big[data-a=paste]'), pg.wait_for_timeout(600))
    lib = lambda pg: pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.filter(s=>s.id!=='exemplo').map(s=>s.t)")
    # first song ever: the two ways to bring the sheet, once, then the site
    pg = page(); ok('the box says it also adds', pg.get_attribute('#q', 'placeholder') == 'Buscar ou adicionar música')
    pg.fill('#q', 'Tempo Perdido'); pg.wait_for_timeout(400); pg.tap('.sgl button'); pg.wait_for_timeout(300); ok('first time: the two ways, before the site', pg.locator('#sheet .opt').count() == 2 and not pg.pops)
    pg.tap('.opt[data-k=c]'); closed(pg); paste(pg, cif('Tempo Perdido', 'Legião Urbana', 'tempo')); pg.tap('#bLib'); pg.wait_for_timeout(300)
    # from the second on: name -> chords
    pg.fill('#q', 'wonderwall'); pg.wait_for_timeout(400); pg.tap('.sgl button'); u = closed(pg)
    ok('then: one tap on the name opens the chords', len(u) == 1 and u[0].startswith('https://www.cifraclub.com.br/oasis/wonderwall/')); ok('the page opens at the chords', pg.evaluate("leave.toString().length>0&&goSearch.toString().includes(':~:text=Tom')"))
    ok('Colar is waiting, the box is clean', pg.is_visible('#sheet .big[data-a=paste]') and 'Wonderwall' in pg.inner_text('#sheet') and pg.input_value('#q') == '')
    paste(pg, cif('Wonderwall', 'Oasis', 'won')); ok('saved', lib(pg) == ['Tempo Perdido', 'Wonderwall']); pg.tap('#bLib'); pg.wait_for_timeout(300)
    pg.fill('#q', 'nome que nao existe'); pg.wait_for_timeout(300); pg.press('#q', 'Enter'); u = closed(pg); ok('the keyboard search key goes too', len(u) == 1 and 'duckduckgo.com/?q=%5Cnome' in u[0]); pg.tap('#sheet .cancel')
    pg.fill('#q', 'wonder'); pg.wait_for_timeout(300); pg.press('#q', 'Enter'); pg.wait_for_timeout(500); ok('but not when the song is in the library', not pg.pops and pg.locator('.list .it').count() == 1); pg.fill('#q', ''); pg.wait_for_timeout(200)
    # a sheet that comes back by itself, with Colar on the screen
    pg.fill('#q', 'yesterday beatles'); pg.wait_for_timeout(300); pg.tap('.sgl button'); closed(pg)
    pg.evaluate("t=>{location.hash='#add='+encodeURIComponent(t)}", 'CNP|Yesterday|The Beatles\n' + cif('', '', 'yes')); pg.wait_for_timeout(900)
    ok('came back by itself: song open, no Colar left', pg.is_visible('#vPlay') and pg.inner_text('#pT') == 'Yesterday' and not pg.is_visible('#sheet') and '#' not in pg.url); vis(pg, True); vis(pg, False); pg.wait_for_timeout(600); ok('and it does not ask again', not pg.is_visible('#sheet'))
    # the iPhone shortcut: reads the open page and goes back to the app with the sheet
    code = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'docs', 'atalho-iphone.md'), encoding='utf-8').read().split('```js\n')[1].split('\n```')[0]
    def shortcut(body, frag=''):
        c = b.new_context(user_agent=IOS, service_workers='block'); q = c.new_page(); c.route('**/*', lambda r: r.fulfill(body=body, content_type='text/html; charset=utf-8')); q.goto('https://site.example/x/' + frag)
        q.on('dialog', lambda d: (q.said.append(d.message), d.dismiss())); q.said = []; q.evaluate("c=>{window.t=1;window.completion=v=>{window.__c=v};const s=document.createElement('script');s.textContent=c;document.body.append(s)}", code); q.wait_for_timeout(500); u = q.url, q.said; c.close(); return u
    P = '<title>Lua Cheia - Trio - Site</title><h1>Lua Cheia</h1><pre>x</pre><pre>' + cif('', '', 'cheia').strip() + '</pre>'
    from urllib.parse import unquote
    u, _ = shortcut(P); ok('shortcut: back to the app with title, artist and sheet', u.startswith('https://jambook.pages.dev/#add=') and unquote(u.split('#add=')[1]).startswith('CNP|Lua Cheia|Trio\nTom: G') and 'Outra linha cheia 5' in unquote(u))
    r = shortcut('<h1>Nada</h1>'); ok('shortcut: page without chords says so', r[0].startswith('https://site.example') and 'Nenhuma cifra' in r[1][0])
    # in the middle of a list, with the app reloaded on the way back
    g = page(); g.tap('#bNew'); g.tap('#moreA'); g.tap('#sheet [data-a=many]'); g.fill('#fqT', 'Lua Cheia\nOne - Metallica'); g.tap('#fqG'); g.wait_for_timeout(200); g.tap('#fqG'); g.tap('.opt[data-k=c]'); closed(g)
    g.goto('about:blank'); g.errs.clear(); g.goto(BASE + '#add=' + u.split('#add=')[1]); g.wait_for_timeout(1500); ok('list: saved and on to the next one, even after a reload', lib(g) == ['Lua Cheia'] and g.is_visible('#fqG') and 'One' in g.inner_text('#sheet') and '2 de 2' in g.inner_text('#sheet')); ok(f'list: no errors {g.errs}', not g.errs)
    # the offer: where the person would paste, and in Ajustes; it goes away by itself once a sheet came in that way
    shot = lambda q, n: os.environ.get('SHOTS') and q.screenshot(path=os.environ['SHOTS'] + '/' + n + '.png')
    T = lambda q: q.inner_text('#sheet'); how = lambda q: q.evaluate("localStorage['jb.how']||''"); W = lambda q, ms=250: q.wait_for_timeout(ms); big = lambda q: q.locator('#sheet .big').all_inner_texts()
    h = page(); ok('empty library asks for the first song', 'Buscar uma música' in h.inner_text('#list li.web')); h.tap('#bNew'); W(h); vb = lambda q: [x.strip() for x in q.locator('#sheet button:visible').all_inner_texts() if x.strip()]
    ok(f'+ Nova: search and two equal buttons {vb(h)}', vb(h) == ['Buscar', '📋 Colar cifra', '📄 Foto, PDF e mais', 'Fechar'])
    h.tap('#moreA'); ok('same size, same look', h.evaluate("(addSheet(),(()=>{const[a,b]=[...document.querySelectorAll('#alt2 button')].map(e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return [Math.round(r.width),Math.round(r.height),c.backgroundColor,c.textDecorationLine,c.fontSize].join()});return a===b})())")); h.tap('#moreA'); ok(f'the other ways, all four, on their own {vb(h)} {h.is_visible("#altF label")} {h.evaluate("document.activeElement.id")}', vb(h) == ['📄 PDF ou foto', '✍️ Escrever à mão', '📝 Várias músicas', 'Voltar'] and h.is_visible('#altF label') and h.evaluate("document.activeElement.id!=='sq'")); h.tap('#sheet .cancel'); ok('Voltar: + Nova again', h.is_visible('#sq'))
    h.fill('#sq', 'Lua Nova · Trio'); h.tap('#srch .sbtn'); W(h); ok('first search: both ways, side by side, nothing chosen', h.locator('.opt b:first-child').all_inner_texts()[:1] == ['Copiar e colar'] and 'Compartilhar' in T(h) and 'Precisa preparar uma vez' in T(h) and h.locator('.opt[aria-pressed=true]').count() == 0 and not h.pops)
    h.tap('#hwX'); W(h); ok('Voltar: the name is still there', h.input_value('#sq') == 'Lua Nova · Trio' and how(h) == ''); h.tap('#srch .sbtn'); W(h)
    # leaving for Safari can't be followed by headless Chromium: the address is checked, the click is not made
    h.tap('.opt[data-k=s]'); W(h); ok('prepare 1: install, and nothing decided yet', '1 de 3' in T(h) and big(h) == ['Instalar'] and how(h) == '' and h.evaluate("atSheet.toString().includes('leave(ATF())')")); shot(h, 'at1')
    h.tap('#atX'); W(h); ok('back to the two ways', h.locator('.opt').count() == 2)
    two = "s=>localStorage.setItem('jb.ats',JSON.stringify([2,Date.now()-s*1000,'Lua Nova · Trio']))"
    h.evaluate(two, 5); h.tap('.opt[data-k=s]'); W(h); ok('prepare 2: goes on from where it stopped', '2 de 3' in T(h) and h.locator('#sheet .atp li').all_inner_texts() == ['Ajustes', 'Apps', 'Atalhos', 'Avançado', 'Permitir Executar Scripts'] and big(h) == ['Já liguei', 'Instalar de novo']); shot(h, 'at2')
    vis(h, True); vis(h, False); W(h, 500); ok('back from iPhone Settings: same screen', '2 de 3' in T(h))
    restart(h); ok('iOS closed the app meanwhile: opens on the same screen', '2 de 3' in T(h) and h.is_visible('#sheet'))
    h.tap('#atO'); W(h); ok('prepare 3: ready, with the song that was being looked for', '3 de 3' in T(h) and big(h) == ['Abrir a cifra', 'Instalar de novo'] and how(h) == 's'); shot(h, 'at3'); h.tap('#atR'); W(h); ok('install again', '1 de 3' in T(h)); h.evaluate("atSheet(null,3,'Lua Nova · Trio')")
    h.tap('#atT'); u = closed(h); ok(f'straight to the chords {u}', len(u) == 1 and 'lua-nova' in u[0]); ok('closed without the song: what to do, Colar, and a way out', 'role até o fim e toque em Jambook' in T(h) and big(h) == ['📋 Colar cifra', '↻ Buscar de novo', 'Não achei o Jambook'])
    h.tap('#qpA'); W(h); ok('not there: the two ways again, with install', h.locator('.opt[aria-pressed=true]').get_attribute('data-k') == 's' and big(h) == ['Instalar de novo'] and 'Precisa preparar' not in T(h)); shot(h, 'mudar'); h.tap('#hwR'); W(h); ok('install again from there', '1 de 3' in T(h)); h.tap('#atX'); W(h); h.tap('#hwX'); W(h); ok('Voltar: Colar is still there', 'Lua Nova' in T(h) and h.is_visible('#sheet .big[data-a=paste]'))
    h.evaluate("u=>{location.hash='#add='+u}", u and __import__('urllib.parse').parse.quote(cif('Lua Nova', 'Trio', 'lua'))); W(h, 900); ok('first sheet in: saved, nothing on top', lib(h) == ['Lua Nova'] and not h.is_visible('#sheet') and h.is_visible('#vPlay')); h.tap('#bLib'); W(h)
    ok('the invitation is gone', h.locator('#list li.web').count() == 0); h.tap('#bNew'); W(h); shot(h, 'nova'); h.fill('#sq', 'Mar Alto · Trio'); h.tap('#srch .sbtn'); ok('from then on, straight', len(closed(h)) == 1); h.tap('#qpA'); W(h); h.tap('.opt[data-k=c]'); ok('changed: opens the chords the other way', len(closed(h)) == 1 and how(h) == 'c' and 'COPIAR TODA A CIFRA' in T(h) and big(h)[-1] == 'Mudar de jeito'); h.tap('#sheet .cancel')
    h.evaluate('addHelp()'); ok('one help, with the ways in order', h.locator('.seg button').all_inner_texts() == ['Copiar', 'Compartilhar', 'Foto ou PDF']); h.tap('[data-w=share]'); W(h); ok('the help also prepares', big(h) == ['Preparar agora']); h.tap('#ahGo'); W(h); ok('from the help', '1 de 3' in T(h)); h.tap('#atX'); W(h); ok('and back to it', h.is_visible('.seg')); h.evaluate('closeSheet()')
    ok('no special name anywhere', h.evaluate("!/2 toques/.test(document.documentElement.innerHTML)")); h.evaluate(two, 3600); restart(h); ok('an old, unfinished preparation does not come back', not h.is_visible('#sheet')); ok(f'two ways: no errors {h.errs}', not h.errs)
    # the owner's video (29/12): a mark left by an old test made the app think the button was installed, and it skipped the preparation
    h = page(); h.evaluate("localStorage.setItem('jb.at','1')"); h.reload(); W(h, 500); h.tap('#bNew'); h.fill('#sq', 'mulher de'); W(h, 400); h.tap('#sgs button >> nth=0'); W(h); ok('old mark: the choice still comes first', h.locator('.opt').count() == 2 and 'Precisa preparar uma vez' in T(h) and not h.pops and h.is_visible('#hwX'))
    # and the app opened on a "Nova música" nobody asked for: + Nova left empty is not a search
    h.tap('#hwX'); W(h); h.evaluate("addSheet()"); vis(h, True); ok('leaving with + Nova empty: nothing kept', not h.evaluate("localStorage.getItem('jb.pend')")); vis(h, False); W(h, 500); ok('and it is still + Nova', h.is_visible('#sq')); h.evaluate("(closeSheet(),localStorage.setItem('jb.pend',JSON.stringify([Date.now(),''])))"); restart(h); ok('opens clean', not h.is_visible('#sheet')); ok(f'video: no errors {h.errs}', not h.errs)
    # who already has songs: iPhone sees the choice once, others never
    h = page(); h.evaluate('x=>takeText(x)', cif('Asa', 'Trio', 'asa')); W(h, 400); h.tap('#bLib'); W(h); h.fill('#q', 'wonderwall'); W(h, 400); h.tap('.sgl button'); W(h); ok('iPhone with songs: asked once', h.locator('.opt').count() == 2); h.tap('.opt[data-k=c]'); ok('one tap and it is open', len(closed(h)) == 1); h.tap('#sheet .cancel'); h.fill('#q', 'wonderwall'); W(h, 400); h.tap('.sgl button'); ok('then straight', len(closed(h)) == 1)
    c = b.new_context(viewport={'width': 390, 'height': 844}, locale='pt-BR', service_workers='block'); g = c.new_page(); g.add_init_script("sessionStorage.setItem('jb.cov','1');for(const k of['jb.inst','jb.onb'])localStorage.setItem(k,'1')"); g.goto(BASE); g.wait_for_timeout(300); g.evaluate("goSearch('Lua Nova · Trio')"); g.wait_for_timeout(300); X = g.inner_text('#sheet'); ok('computers and Android: one way, shown once before the site', g.locator('.opt').count() == 0 and 'COPIAR TODA A CIFRA' in X and 'Compartilhar' not in X and g.locator('#sheet .big').all_inner_texts() == ['Abrir a cifra']); g.evaluate("addHelp()"); ok('and no Compartilhar in the help', g.locator('.seg button').all_inner_texts() == ['Copiar', 'Foto ou PDF']); g.evaluate('x=>takeText(x)', cif('Asa', 'Trio', 'asa')); g.wait_for_timeout(300); g.evaluate("(leave.toString(),addSheet())"); g.fill('#sq', 'Mar Alto · Trio'); ok('who has songs is not asked', g.is_visible('#sq') and g.evaluate("(quickPaste(),!document.querySelector('#qpA'))")); c.close()
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'); ok('signed file in place', open(os.path.join(root, 'api/Jambook.shortcut'), 'rb').read(4) == b'AEA1')
    # undo notice and the song menu
    pg.tap('#bLib'); pg.wait_for_timeout(300); more = lambda t: (pg.locator('.it', has_text=t).locator('.more').tap(), pg.wait_for_timeout(300))
    more('Wonderwall'); pg.tap('#sheet [data-a=del]'); pg.wait_for_timeout(200); ok('deleted, with undo', pg.is_visible('#toast button')); more('Yesterday'); ok('the menu is not covered', not pg.is_visible('#toast'))
    pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); ok('closing the menu brings the undo back', pg.is_visible('#toast button') and 'Wonderwall' in pg.inner_text('#toast')); pg.tap('#toast button'); ok('and it works', 'Wonderwall' in lib(pg)); more('Yesterday'); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); ok('used once: it does not come back', not pg.is_visible('#toast'))
    # sort: small, still works
    B = pg.evaluate("(()=>{const w=i=>document.getElementById(i).getBoundingClientRect().width;return[w('q'),w('sort')]})()"); ok(f'the search box has the room {B}', B[0] > 270 and B[1] <= 54); pg.select_option('#sort', 'new'); pg.wait_for_timeout(200); ok('sorting still works', pg.locator('.it b').first.inner_text().lower() == 'yesterday')
    ok('no errors', not pg.errs)
    for th in ('dark', 'light'):
        pg.emulate_media(color_scheme=th); pg.wait_for_timeout(200)
        if os.environ.get('SHOTS'): pg.screenshot(path=os.environ['SHOTS'] + f'/lib_{th}.png')
sys.exit(1 if fails else 0)
