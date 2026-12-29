# v89: installed on the iPhone, the site opens in a window over the app (no Safari tab left behind). All text is invented.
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
        c.add_init_script("sessionStorage.setItem('jb.cov','1');for(const k of['jb.inst','jb.onb'])localStorage.setItem(k,'1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c');navigator.permissions.query=()=>Promise.reject(new Error('no'))" + (";Object.defineProperty(navigator,'standalone',{value:true})" if app else ''))
        pg = c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.pops = []; c.on('page', lambda q: pg.pops.append(q)); pg.goto(BASE); pg.wait_for_timeout(500); return pg
    def closed(pg):  # the person closes the window; the app is told nothing
        pg.wait_for_timeout(900); u = [q.url for q in pg.pops]; [q.close() for q in pg.pops]; pg.pops.clear(); pg.bring_to_front(); pg.wait_for_timeout(200); return u
    vis = lambda pg, h: pg.evaluate("h=>{Object.defineProperty(document,'hidden',{value:h,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}", h)
    restart = lambda pg: (pg.evaluate('delete document.hidden'), pg.reload(), pg.wait_for_timeout(1300))  # without the fake 'visible', which a real page does not have while it unloads
    paste = lambda pg, t: (pg.evaluate("t=>{navigator.clipboard.readText=()=>Promise.resolve(t)}", t), pg.tap('#sheet .big[data-a=paste]'), pg.wait_for_timeout(600))
    pg = page(); pg.tap('#bNew'); pg.fill('#sq', 'Lua Nova · Trio'); pg.tap('#srch .sbtn'); u = closed(pg)
    ok('search opens the page of the song in one window and the app stays', len(u) == 1 and u[0].split('#')[0].endswith('cifraclub.com.br/trio/lua-nova/') and pg.url.startswith(BASE))
    ok('Colar is already there, with the name', pg.is_visible('#sheet .big[data-a=paste]') and 'Lua Nova' in pg.inner_text('#sheet'))
    paste(pg, cif('', '', 'nova')); ok('pasted: opens with the searched name', pg.is_visible('#vPlay') and pg.inner_text('#pT') == 'Lua Nova' and not pg.is_visible('#sheet'))
    vis(pg, True); vis(pg, False); pg.wait_for_timeout(700); ok('leaving the app later does not bring Colar back', not pg.is_visible('#sheet'))
    pg.tap('#bLib'); pg.wait_for_timeout(300); pg.tap('#bNew'); pg.fill('#sq', 'Mar Alto · Trio'); pg.tap('#srch .sbtn'); closed(pg)
    ok('window closed: Buscar de novo is offered', pg.is_visible('#qpR'))
    pg.tap('#sheet .cancel'); vis(pg, True); vis(pg, False); pg.wait_for_timeout(700); ok('Cancelar ends it', not pg.is_visible('#sheet'))
    # iOS tells the app, or restarts it
    pg.tap('#bNew'); pg.fill('#sq', 'Mar Alto · Trio'); pg.tap('#srch .sbtn'); vis(pg, True); closed(pg); vis(pg, False); pg.wait_for_timeout(600); ok('when the app is told: same button', pg.is_visible('#sheet .big[data-a=paste]') and 'Mar Alto' in pg.inner_text('#sheet')); restart(pg); ok('told and then restarted: still there', pg.is_visible('#sheet .big[data-a=paste]') and 'Mar Alto' in pg.inner_text('#sheet'))
    pg.tap('#sheet .cancel'); pg.tap('#bNew'); pg.fill('#sq', 'Mar Alto · Trio'); pg.tap('#srch .sbtn'); closed(pg); restart(pg); ok('when iOS restarts the app: same button', pg.is_visible('#sheet .big[data-a=paste]') and 'Mar Alto' in pg.inner_text('#sheet')); pg.tap('#sheet .cancel'); restart(pg); ok('cancelled: a restart does not bring it back', not pg.is_visible('#sheet')); ok('no errors', not pg.errs)
    # list of songs, one of them only tab
    pg = page(); pg.tap('#bNew'); pg.tap('#moreA'); pg.tap('#sheet [data-a=many]'); pg.fill('#fqT', 'Tempo Perdido\nWonderwall - Oasis\nOne - Metallica'); pg.tap('#fqG'); pg.wait_for_timeout(200); n = 0
    pg.tap('#fqG'); u = closed(pg); n += len(u); ok('list: the song itself, by its address', len(u) == 1 and u[0].split('#')[0].endswith('/legiao-urbana/tempo-perdido/')); paste(pg, cif('Serra', 'Trio', 'serra')); ok('list: next name after pasting', 'Wonderwall' in pg.inner_text('#sheet') and pg.is_visible('#fqG')); ok('list: nothing pending between songs', pg.evaluate("localStorage.getItem('jb.pend')") is None)
    pg.tap('#fqG'); n += len(closed(pg)); paste(pg, TAB); ok('list: tab only asks', pg.is_visible('#simG')); pg.tap('#simG'); u = closed(pg); n += len(u)
    ok('list: simplified version in a window too', len(u) == 1 and u[0].endswith('/trio/riacho/simplificada.html') and 'Colar versão simplificada' in pg.inner_text('#sheet'))
    paste(pg, cif('Riacho', 'Trio', 'riacho')); ok('list: replaced and on to the last one', 'One' in pg.inner_text('#sheet') and pg.is_visible('#fqG'))
    pg.tap('#fqG'); n += len(closed(pg)); paste(pg, cif('Mar Alto', 'Trio', 'mar')); ok('list: complete', 'Lista completa' in pg.inner_text('#sheet') and n == 4 and len(pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.filter(s=>s.id!=='exemplo')")) == 3); ok('list: no errors', not pg.errs)
    # everything else goes through the search, in the window too, without saying where it comes from (with a referrer the search engine stops on its list)
    pg = page(); pg.tap('#bNew'); pg.evaluate("howSheet('')"); ok('the choice says how to come back', 'Feche no ✕ e cole' in pg.inner_text('.opt[data-k=c]')); pg.tap('#hwX'); pg.fill('#sq', 'One mettalica'); pg.tap('#srch .sbtn'); u = closed(pg)
    ok('misspelled name: the search, in the window, then Colar', len(u) == 1 and u[0].startswith('https://duckduckgo.com/?q=%5C') and pg.is_visible('#sheet .big[data-a=paste]'))
    pg.tap('#qpR'); u = closed(pg); ok('Buscar de novo: the search, in the window', len(u) == 1 and u[0].startswith('https://duckduckgo.com/'))
    R = [r for r in pg.context.refs if 'duckduckgo.com/?q' in r[0]]; ok('the search engine is not told where the person comes from', len(R) == 2 and not any(r[1] for r in R)); ok('no errors here', not pg.errs)
    s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'index.html'), encoding='utf-8').read(); D = json.JSONDecoder().raw_decode(s[s.index('const DICT=') + 11:])[0]
    ok('the hint exists in the 8 other languages', len(D) == 8 and all(any(k == 'Feche no ✕ e cole.' and '✕' in v and v != k for k, v in D[l].items()) for l in D))
    pg = page(app=False); pg.tap('#bNew'); pg.evaluate("howSheet('')"); H = pg.inner_text('.opt[data-k=c]'); pg.tap('#hwX'); pg.fill('#sq', 'Mar Alto · Trio'); pg.tap('#srch .sbtn'); pg.wait_for_timeout(500); ok('in Safari nothing changes', 'Volte e cole' in H and len(pg.pops) == 0 and pg.evaluate("SEARCH('x')").startswith('x-safari-https:'))
sys.exit(1 if fails else 0)
