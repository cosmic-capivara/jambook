# v90: a searched song is in the library from the first tap and opens on the site (no sheet, lk:1); pasting is optional and fills it;
# the undo notice does not cover a song's menu. All text is invented.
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
    songs = lambda pg: pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.filter(s=>s.id!=='exemplo')")
    lpaste = lambda pg, t: (pg.evaluate("t=>{navigator.clipboard.readText=()=>Promise.resolve(t)}", t), pg.tap('#lkP'), pg.wait_for_timeout(600))
    home = lambda pg: (pg.tap('#bLib'), pg.wait_for_timeout(400))
    def find(pg, q): pg.fill('#q', q); pg.wait_for_timeout(500); pg.tap('.sgl button'); return closed(pg)
    # one tap on the name, even the first time ever: in the library, chords open
    pg = page(); ok('the box says it also adds', pg.get_attribute('#q', 'placeholder') == 'Buscar ou adicionar música')
    u = find(pg, 'wonderwall'); ok('one tap on the name opens the chords', len(u) == 1 and u[0].startswith('https://www.cifraclub.com.br/oasis/wonderwall/')); ok('the page opens at the chords', pg.evaluate("goSearch.toString().includes(':~:text=Tom')"))
    S = songs(pg); ok('already in the library, no pasting', len(S) == 1 and (S[0]['t'], S[0]['a'], S[0]['x']) == ('Wonderwall', 'Oasis', ''))
    ok('window closed: the song screen, nothing on top', pg.is_visible('#lkO') and pg.is_visible('#lkP') and not pg.is_visible('#sheet') and not pg.is_visible('.bar') and not pg.is_visible('.ptl') and pg.inner_text('#pT') == 'Wonderwall')
    if os.environ.get('SHOTS'): pg.screenshot(path=os.environ['SHOTS'] + '/link.png')
    home(pg); ok('the list marks it', '↗' in pg.inner_text('.list .it:has-text("Wonderwall")') and pg.input_value('#q') == ''); pg.tap('.list .it:has-text("Wonderwall") button[data-id]'); u = closed(pg); ok('from the library: one tap, the chords again', len(u) == 1 and '/oasis/wonderwall/' in u[0] and len(songs(pg)) == 1)
    pg.tap('#lkO'); ok('Abrir cifra too', '/oasis/wonderwall/' in closed(pg)[0]); pg.tap('#lkR'); ok('Buscar de novo: the search', 'duckduckgo.com' in closed(pg)[0] and len(songs(pg)) == 1)
    home(pg); u = find(pg, 'tempo perdido'); home(pg); pg.fill('#q', 'nome que nao existe'); pg.wait_for_timeout(300); pg.press('#q', 'Enter'); u = closed(pg); ok('a name typed by hand goes too', len(u) == 1 and 'duckduckgo.com/?q=%5CNome' in u[0].replace('%5Cnome', '%5CNome') and lib(pg)[-1] == 'Nome que nao existe'); home(pg)
    pg.fill('#q', 'wonder'); pg.wait_for_timeout(300); pg.press('#q', 'Enter'); pg.wait_for_timeout(500); ok('but not when the song is in the library', not pg.pops and pg.locator('.list .it').count() == 1); pg.fill('#q', ''); pg.wait_for_timeout(200)
    # a restart right after the search comes back to the song; later or elsewhere it does not
    pg.tap('.list .it:has-text("Tempo") button[data-id]'); closed(pg); restart(pg); ok('restarted with the window open: same song', pg.is_visible('#lkO') and pg.inner_text('#pT') == 'Tempo Perdido' and not pg.is_visible('#sheet'))
    pg.tap('#lkO'); closed(pg); home(pg); restart(pg); ok('left the song: a restart opens the library', pg.is_visible('#vLib') and not pg.is_visible('#sheet'))
    # setlist: Próxima shows the song screen, never jumps to the site by itself, never gets stuck
    pg.evaluate("(()=>{const v=JSON.parse(localStorage['cifras.v1']),I=v.songs.filter(s=>s.id!=='exemplo').map(s=>s.id);v.lists=[{id:'l1',n:'Show',ids:I}];v.vl='l1';localStorage['cifras.v1']=JSON.stringify(v)})()"); pg.reload(); pg.wait_for_timeout(900)
    pg.tap('.list .it button[data-id]'); closed(pg); pg.tap('#pNext'); pg.wait_for_timeout(700); ok('setlist: next', not pg.pops and pg.inner_text('#pT') == 'Tempo Perdido' and pg.is_visible('#lkO')); pg.tap('#pNext'); pg.wait_for_timeout(300); ok('setlist: and next', pg.inner_text('#pT') == 'Nome que nao existe'); pg.tap('#pPrev'); pg.wait_for_timeout(300)
    # pasting is optional and fills the same entry
    I0 = [s['id'] for s in songs(pg)]; lpaste(pg, cif('', '', 'tempo')); S = songs(pg); ok('pasted, no name: same entry, same place in the setlist', [s['id'] for s in S] == I0 and S[1]['t'] == 'Tempo Perdido' and 'Linha tempo numero 1' in S[1]['x'] and 'lk' not in S[1] and pg.evaluate("JSON.parse(localStorage['cifras.v1']).lists[0].ids.length") == 3)
    ok('and it is a normal song now', pg.is_visible('.bar') and pg.is_visible('.ptl') and pg.locator('#lkO').count() == 0 and 'mpo numero 1' in pg.inner_text('#song'))
    pg.tap('#pNext'); pg.wait_for_timeout(300); lpaste(pg, cif('Rio Manso', 'Trio', 'manso')); ok('a typed name takes the title of the sheet', lib(pg) == ['Wonderwall', 'Tempo Perdido', 'Rio Manso'])
    # paste refused by the phone: the box to paste by hand
    pg.tap('#pPrev'); pg.wait_for_timeout(200); pg.tap('#pPrev'); pg.wait_for_timeout(300); pg.evaluate("()=>{navigator.clipboard.readText=()=>Promise.reject(1)}"); pg.tap('#lkP'); pg.wait_for_timeout(300); ok('no permission: a box to paste in', pg.is_visible('#pbox')); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); ok('cancel: back to the song', pg.is_visible('#lkO'))
    # the sheet turns out to be a song already here: one entry stays, with its place
    lpaste(pg, cif('Tempo Perdido', 'Legião Urbana', 'tempo').split('\n\n', 1)[1]); ok('already saved: no double', lib(pg) == ['Tempo Perdido', 'Rio Manso'] and pg.inner_text('#pT') == 'Tempo Perdido' and pg.evaluate("JSON.parse(localStorage['cifras.v1']).lists[0].ids.length") == 2)
    # a new song pasted from + Nova never lands on the song that was on the screen; renaming; backup
    pg.tap('#bLib'); pg.wait_for_timeout(300); pg.tap('#chips [data-vl=all]'); find(pg, 'yesterday beatles'); home(pg); pg.tap('#bNew'); pg.wait_for_timeout(200); paste2 = pg.evaluate("t=>{navigator.clipboard.readText=()=>Promise.resolve(t)}", cif('Lua Rasa', 'Trio', 'rasa')); pg.tap('#sheet [data-a=paste]'); pg.wait_for_timeout(600)
    ok('+ Nova adds a new one', lib(pg) == ['Tempo Perdido', 'Rio Manso', 'Yesterday', 'Lua Rasa']); home(pg); pg.locator('.it', has_text='Yesterday').locator('.more').tap(); pg.wait_for_timeout(200); ok('menu: no "cifra com problema" for it', pg.locator('#sheet [data-a=fb]').count() == 0); pg.tap('#sheet [data-a=edit]'); pg.fill('#fT', 'Yesterday Ao Vivo'); pg.tap('#fSave'); pg.wait_for_timeout(300); ok('it can be renamed', 'Yesterday Ao Vivo' in lib(pg) and pg.is_visible('#lkO'))
    B = pg.evaluate("(()=>{const v=JSON.parse(localStorage['cifras.v1']);return JSON.stringify({v:83,songs:v.songs.filter(s=>s.id!=='exemplo'),lists:v.lists})})()"); h = page(); h.evaluate("t=>{imp(t)}", B); h.wait_for_timeout(300); ok('backup keeps it', lib(h) == lib(pg)); h.locator('.it', has_text='Yesterday').locator('button[data-id]').tap(); ok('and it still opens', len(closed(h)) == 1 and h.is_visible('#lkO')); ok(f'backup: no errors {h.errs}', not h.errs)
    # the same song written by hand in the pasted sheet's name, sheet with its own name: no question asked
    pg.evaluate("(()=>{const v=JSON.parse(localStorage['cifras.v1']);v.songs.find(s=>s.t==='Yesterday Ao Vivo').t='Yesterday';localStorage['cifras.v1']=JSON.stringify(v)})()"); pg.reload(); pg.wait_for_timeout(900)
    pg.evaluate("t=>{location.hash='#add='+encodeURIComponent(t)}", 'CNP|Yesterday|The Beatles\n' + cif('', '', 'yes')); pg.wait_for_timeout(900); ok('#add fills it, no question', lib(pg).count('Yesterday') == 1 and pg.is_visible('.bar') and not pg.is_visible('#sheet') and '#' not in pg.url)
    # Android, clipboard allowed: a copied sheet comes in by itself, as before
    c = b.new_context(viewport={'width': 390, 'height': 844}, locale='pt-BR', timezone_id='America/Sao_Paulo', has_touch=True, is_mobile=True, service_workers='block', permissions=['clipboard-read', 'clipboard-write']); c.route(lambda u: not u.startswith(BASE), lambda r: r.fulfill(body='x', content_type='text/html')); c.add_init_script("sessionStorage.setItem('jb.cov','1');for(const k of['jb.inst','jb.onb'])localStorage.setItem(k,'1')")
    g = c.new_page(); g.errs = []; g.on('pageerror', lambda e: g.errs.append(str(e))); g.pops = []; c.on('page', lambda q: g.pops.append(q)); g.goto(BASE); g.wait_for_timeout(500); g.fill('#q', 'wonderwall'); g.wait_for_timeout(500); g.tap('.sgl button'); g.wait_for_timeout(300); closed(g)
    g.evaluate("t=>navigator.clipboard.writeText(t)", cif('Wonderwall', 'Oasis', 'won')); vis(g, True); vis(g, False); g.wait_for_timeout(900); S = songs(g); ok('Android: copied on the site, already inside', len(S) == 1 and 'Linha won numero 1' in S[0]['x'] and g.is_visible('.bar')); ok(f'Android: no errors {g.errs}', not g.errs)
    from urllib.parse import quote
    u = quote('CNP|Lua Cheia|Trio\n' + cif('', '', 'cheia'))
    # in the middle of a list, with the app reloaded on the way back
    g = page(); g.tap('#bNew'); g.tap('.many'); g.fill('#fqT', 'Lua Cheia\nOne - Metallica'); g.tap('#fqG'); g.wait_for_timeout(200); g.tap('#fqG'); closed(g)
    g.goto('about:blank'); g.errs.clear(); g.goto(BASE + '#add=' + u); g.wait_for_timeout(1500); ok('list: saved and on to the next one, even after a reload', lib(g) == ['Lua Cheia'] and g.is_visible('#fqG') and 'One' in g.inner_text('#sheet') and '2 de 2' in g.inner_text('#sheet')); ok(f'list: no errors {g.errs}', not g.errs)
    # undo notice and the song menu
    home(pg); find(pg, 'wonderwall'); home(pg); more = lambda t: (pg.locator('.it', has_text=t).locator('.more').tap(), pg.wait_for_timeout(300))
    more('Wonderwall'); pg.tap('#sheet [data-a=del]'); pg.wait_for_timeout(200); ok('deleted, with undo', pg.is_visible('#toast button')); more('Yesterday'); ok('the menu is not covered', not pg.is_visible('#toast'))
    pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); ok('closing the menu brings the undo back', pg.is_visible('#toast button') and 'Wonderwall' in pg.inner_text('#toast')); pg.tap('#toast button'); ok('and it works', 'Wonderwall' in lib(pg)); more('Yesterday'); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); ok('used once: it does not come back', not pg.is_visible('#toast'))
    # sort: small, still works
    B = pg.evaluate("(()=>{const w=i=>document.getElementById(i).getBoundingClientRect().width;return[w('q'),w('sort')]})()"); ok(f'the search box has the room {B}', B[0] > 270 and B[1] <= 54); pg.select_option('#sort', 'new'); pg.wait_for_timeout(200); ok('sorting still works', pg.locator('.it b').first.inner_text().lower() == 'wonderwall')
    ok(f'no errors {pg.errs}', not pg.errs)
    for th in ('dark', 'light'):
        pg.emulate_media(color_scheme=th); pg.wait_for_timeout(200)
        if os.environ.get('SHOTS'): pg.screenshot(path=os.environ['SHOTS'] + f'/lib_{th}.png')
sys.exit(1 if fails else 0)
