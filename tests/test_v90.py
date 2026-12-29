# v90: fewer taps to add a song; the undo notice does not cover a song's menu; a sheet that arrives by address (#add=). All text is invented.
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
    shot = lambda q, n: os.environ.get('SHOTS') and q.screenshot(path=os.environ['SHOTS'] + '/' + n + '.png')
    W = lambda q, ms=250: q.wait_for_timeout(ms); big = lambda q: q.locator('#sheet .big').all_inner_texts(); vb = lambda q: [x.strip() for x in q.locator('#sheet button:visible').all_inner_texts() if x.strip()]
    # first song ever: + Nova with the sentence that says how to copy, then the site
    pg = page(); ok('the box says it also adds', pg.get_attribute('#q', 'placeholder') == 'Buscar ou adicionar'); ok('empty library asks for the first song', 'Buscar uma música' in pg.inner_text('#list li.web'))
    pg.fill('#q', 'Tempo Perdido'); W(pg, 400); pg.tap('.sgl button'); W(pg); ok('first time: + Nova filled in, with how to copy', pg.input_value('#sq') == 'Tempo Perdido · Legião Urbana' and 'COPIAR TODA A CIFRA' in pg.inner_text('.how1') and 'feche no ✕' in pg.inner_text('.how1') and not pg.pops); shot(pg, 'first')
    pg.tap('#srch .sbtn'); ok('one tap opens the chords, nothing in between', len(closed(pg)) == 1); paste(pg, cif('Tempo Perdido', 'Legião Urbana', 'tempo')); ok('saved and open', pg.is_visible('#vPlay')); pg.tap('#bLib'); W(pg); ok('the invitation is gone', pg.locator('#list li.web').count() == 0)
    # from the second on: name -> chords
    pg.fill('#q', 'wonderwall'); pg.wait_for_timeout(400); pg.tap('.sgl button'); u = closed(pg)
    ok('then: one tap on the name opens the chords', len(u) == 1 and u[0].startswith('https://www.cifraclub.com.br/oasis/wonderwall/')); ok('the page opens at the chords', pg.evaluate("leave.toString().length>0&&goSearch.toString().includes(':~:text=Tom')"))
    ok('Colar is waiting, the box is clean', pg.is_visible('#sheet .big[data-a=paste]') and 'Wonderwall' in pg.inner_text('#sheet') and pg.input_value('#q') == '')
    paste(pg, cif('Wonderwall', 'Oasis', 'won')); ok('saved', lib(pg) == ['Tempo Perdido', 'Wonderwall']); pg.tap('#bLib'); pg.wait_for_timeout(300)
    pg.fill('#q', 'nome que nao existe'); pg.wait_for_timeout(300); pg.press('#q', 'Enter'); u = closed(pg); ok('the keyboard search key goes too', len(u) == 1 and 'duckduckgo.com/?q=%5Cnome' in u[0]); pg.tap('#sheet .cancel')
    pg.fill('#q', 'wonder'); pg.wait_for_timeout(300); pg.press('#q', 'Enter'); pg.wait_for_timeout(500); ok('but not when the song is in the library', not pg.pops and pg.locator('.list .it').count() == 1); pg.fill('#q', ''); pg.wait_for_timeout(200)
    # what an old shortcut or link does (#add=): the sheet comes in by itself, as before
    pg.fill('#q', 'yesterday beatles'); W(pg, 300); pg.tap('.sgl button'); closed(pg)
    pg.evaluate("t=>{location.hash='#add='+encodeURIComponent(t)}", 'CNP|Yesterday|The Beatles\n' + cif('', '', 'yes')); W(pg, 900)
    ok('came back by itself: song open, no Colar left', pg.is_visible('#vPlay') and pg.inner_text('#pT') == 'Yesterday' and not pg.is_visible('#sheet') and '#' not in pg.url); vis(pg, True); vis(pg, False); W(pg, 600); ok('and it does not ask again', not pg.is_visible('#sheet'))
    # + Nova: search, one sentence, two equal buttons; the rest behind the second
    h = page(); h.tap('#bNew'); W(h); shot(h, 'nova'); ok(f'+ Nova: search and two equal buttons {vb(h)}', vb(h) == ['Buscar', '📋 Colar cifra', '📄 Foto, PDF e mais', 'Fechar'])
    ok('same size, same look', h.evaluate("(()=>{const[a,b]=[...document.querySelectorAll('#alt2 button')].map(e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return [Math.round(r.width),Math.round(r.height),c.backgroundColor,c.textDecorationLine,c.fontSize].join()});return a===b})()"))
    h.fill('#sq', 'Lua Nova'); h.evaluate("(document.querySelector('#sheet').classList.remove('sug'),document.querySelector('#sgs').hidden=true)"); h.tap('#moreA'); W(h); shot(h, 'mais'); ok(f'the other ways, all four, on their own {vb(h)}', vb(h) == ['📄 PDF ou foto', '✍️ Escrever à mão', '📝 Várias músicas', 'Voltar'] and h.is_visible('#altF label') and not h.is_visible('.how1') and h.evaluate("document.activeElement.id!=='sq'"))
    h.tap('#sheet .cancel'); W(h); ok('Voltar: + Nova again, with the name', h.input_value('#sq') == 'Lua Nova' and h.is_visible('.how1'))
    # the owner's video (29/12/2026): the app opened on a "Nova música" nobody asked for. + Nova left empty is not a search
    h.evaluate('addSheet()'); vis(h, True); ok('leaving with + Nova empty: nothing kept', not h.evaluate("localStorage.getItem('jb.pend')")); vis(h, False); W(h, 500); ok('and it is still + Nova', h.is_visible('#sq')); h.evaluate("(closeSheet(),localStorage.setItem('jb.pend',JSON.stringify([Date.now(),''])))"); restart(h); ok('opens clean', not h.is_visible('#sheet'))
    # nothing to install, no other way to choose, even with the marks the tests left on the owner's phone
    h.evaluate("(localStorage.setItem('jb.at','1'),localStorage.setItem('jb.how','s'),localStorage.setItem('jb.ats',JSON.stringify([2,Date.now(),'x'])))"); restart(h); ok('old marks do nothing', not h.is_visible('#sheet')); h.tap('#bNew'); h.fill('#sq', 'mulher de'); W(h, 400); h.tap('#sgs button >> nth=0'); ok('one tap on the name: the chords', len(closed(h)) == 1); shot(h, 'volta'); ok(f'back: Colar, or search again {big(h)}', big(h) == ['📋 Colar cifra', '↻ Buscar de novo'])
    h.tap('#sheet .cancel'); h.evaluate('addHelp()'); ok('one help: from the site, photo or PDF', h.locator('.seg button').all_inner_texts() == ['Do site', 'Foto ou PDF']); H = h.evaluate('document.documentElement.innerHTML'); ok('no install anywhere', not any(x in H for x in ('Atalho', 'atalho', '.shortcut', 'Já liguei', '2 toques'))); ok(f'no errors {h.errs}', not h.errs)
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
