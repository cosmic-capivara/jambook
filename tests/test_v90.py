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
    # first song ever: the add sheet, which says how to copy
    pg = page(); ok('the box says it also adds', pg.get_attribute('#q', 'placeholder') == 'Buscar ou adicionar música')
    pg.fill('#q', 'Tempo Perdido'); pg.wait_for_timeout(400); pg.tap('.sgl button'); pg.wait_for_timeout(300); ok('first time: the add sheet with the hint', pg.is_visible('#sheet .how1') and 'Tempo Perdido' in pg.input_value('#sq') and not pg.pops)
    pg.tap('#srch .sbtn'); closed(pg); paste(pg, cif('Tempo Perdido', 'Legião Urbana', 'tempo')); pg.tap('#bLib'); pg.wait_for_timeout(300)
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
    ok('shortcut: a test version gets its own back', shortcut(P, '#jb-v90')[0].startswith('https://v90.jambook.pages.dev/#add=')); r = shortcut('<h1>Nada</h1>'); ok('shortcut: page without chords says so', r[0].startswith('https://site.example') and 'Nenhuma cifra' in r[1][0])
    # in the middle of a list, with the app reloaded on the way back
    g = page(); g.tap('#bNew'); g.tap('.many'); g.fill('#fqT', 'Lua Cheia\nOne - Metallica'); g.tap('#fqG'); g.wait_for_timeout(200); g.tap('#fqG'); closed(g)
    g.goto('about:blank'); g.errs.clear(); g.goto(BASE + '#add=' + u.split('#add=')[1]); g.wait_for_timeout(1500); ok('list: saved and on to the next one, even after a reload', lib(g) == ['Lua Cheia'] and g.is_visible('#fqG') and 'One' in g.inner_text('#sheet') and '2 de 2' in g.inner_text('#sheet')); ok(f'list: no errors {g.errs}', not g.errs)
    # undo notice and the song menu
    pg.tap('#bLib'); pg.wait_for_timeout(300); more = lambda t: (pg.locator('.it', has_text=t).locator('.more').tap(), pg.wait_for_timeout(300))
    more('Wonderwall'); pg.tap('#sheet [data-a=del]'); pg.wait_for_timeout(200); ok('deleted, with undo', pg.is_visible('#toast button')); more('Yesterday'); ok('the menu is not covered', not pg.is_visible('#toast'))
    pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); ok('closing the menu brings the undo back', pg.is_visible('#toast button') and 'Wonderwall' in pg.inner_text('#toast')); pg.tap('#toast button'); ok('and it works', 'Wonderwall' in lib(pg)); more('Yesterday'); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); ok('used once: it does not come back', not pg.is_visible('#toast'))
    # sort: small, still works
    B = pg.evaluate("(()=>{const w=i=>document.getElementById(i).getBoundingClientRect().width;return[w('q'),w('sort')]})()"); ok(f'the search box has the room {B}', B[0] > 270 and B[1] <= 54); pg.select_option('#sort', 'new'); pg.wait_for_timeout(200); ok('sorting still works', pg.locator('.it b').first.inner_text().lower() == 'yesterday')
    ok('no test button outside the test address', pg.locator('#tVolta').count() == 0); ok('no errors', not pg.errs)
    for th in ('dark', 'light'):
        pg.emulate_media(color_scheme=th); pg.wait_for_timeout(200)
        if os.environ.get('SHOTS'): pg.screenshot(path=os.environ['SHOTS'] + f'/lib_{th}.png')
sys.exit(1 if fails else 0)
