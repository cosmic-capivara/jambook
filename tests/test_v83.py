# v83: cover, end of the library list, backup in Ajuda, plain scroll speed, metronome sounds/volume, tap button,
# pressed look while scrolling, tuner following string after string. Also runs tuner_flow.js (node).
import os, sys, math, struct, wave, tempfile, subprocess, json
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/')
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Mobile/15E148 Safari/604.1'
AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
kw = {'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {}
fails = []; n = 0
def ok(name, v):
    global n; n += 1; print('OK' if v else 'FAIL', name)
    if not v: fails.append(name)
SONG = "G  C\nLinha um aqui\nD  G\nLinha dois aqui\n" * 30
def page(b, ua=AND, init='', url='', state=None, seen=True, locale='pt-BR'):
    c = b.new_context(user_agent=ua, viewport={'width': 390, 'height': 780}, locale=locale, has_touch=True, is_mobile=True, service_workers='block')
    c.route(lambda u: not u.startswith(BASE), lambda r: r.fulfill(body='x', content_type='text/html'))
    pg = c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    if seen: pg.add_init_script("localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c');localStorage.setItem('jb.inst','1')")
    if state: pg.add_init_script("if(!localStorage['cifras.v1'])localStorage['cifras.v1']=" + json.dumps(json.dumps(state)))
    if init: pg.add_init_script(init)
    pg.goto(BASE + url); pg.wait_for_timeout(500); return pg
NOCOV = "sessionStorage.setItem('jb.cov','1')"
def songs(k, **x): return [{'id': f's{i}', 't': f'Asa {i}', 'a': 'Banda Exemplo', 'x': SONG, 'tr': 0, **x} for i in range(k)]
ok('tuner follows six strings with no silence (tuner_flow.js)', subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tuner_flow.js'), '--check']).returncode == 0)
with sync_playwright() as p:
    b = p.chromium.launch(**kw)
    # cover
    for ua, u in ((IOS, 'iPhone'), (AND, 'Android')):
        pg = page(b, ua, state={'songs': songs(3), 'lists': []})
        t = pg.inner_text('#cover') if pg.query_selector('#cover') else ''
        ok(u + ': cover on open, with the footer', all(x in t for x in ('Jambook', 'Começar', 'Dúvidas', 'Feedback', 'Apoiar')) and pg.evaluate("[...document.querySelectorAll('.cvf button')].every(b=>b.offsetHeight>=64&&b.offsetWidth>=90)"))
        ok(u + ': cover covers everything', pg.evaluate("[[10,10],[195,60],[380,770],[60,750]].every(([x,y])=>document.elementFromPoint(x,y).closest('#cover'))"))
        pg.tap('[data-c=fb]'); pg.wait_for_timeout(500); ok(u + ': feedback opens over the cover', pg.is_visible('#fbM') and pg.evaluate("!!document.elementFromPoint(195,600).closest('#sheet')"))
        pg.tap('#sheet .cancel'); pg.wait_for_timeout(300); ok(u + ': back on the cover', pg.is_visible('#cvGo'))
        pg.tap('[data-c=sup]'); pg.wait_for_timeout(400); ok(u + ': support opens', pg.is_visible('.kofi')); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200)
        pg.tap('#cvGo'); pg.wait_for_timeout(500); ok(u + ': Começar opens the library', not pg.query_selector('#cover') and pg.is_visible('#list li.it'))
        pg.reload(); pg.wait_for_timeout(400); ok(u + ': no cover on a reload', not pg.query_selector('#cover')); ok(u + ': no errors', not pg.errs)
    pg = page(b); pg.tap('[data-c=help]'); pg.wait_for_timeout(400); ok('Dúvidas opens over the cover', pg.locator('[data-dv]').count() == 3 and pg.is_visible('#cvGo'))
    pg.tap('[data-dv=tour]'); pg.wait_for_timeout(300); pg.tap('.onbskip'); pg.wait_for_timeout(200); ok('tour from Dúvidas returns to the cover', not pg.query_selector('#onb') and pg.is_visible('#cvGo') and not pg.is_visible('#sheet'))
    pg.tap('[data-c=help]'); pg.wait_for_timeout(300); pg.tap('[data-dv=add]'); pg.wait_for_timeout(400); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); ok('tutorial closes back to the cover', pg.is_visible('#cvGo'))
    pg.tap('[data-c=help]'); pg.wait_for_timeout(300); pg.tap('[data-dv=add]'); pg.wait_for_timeout(400); pg.tap('#ahGo'); pg.wait_for_timeout(500); ok('"Adicionar uma música" leaves the cover', not pg.query_selector('#cover') and pg.is_visible('#sq')); ok('cover help: no errors', not pg.errs)
    pg = page(b, init="localStorage.setItem('jb.pend',JSON.stringify([Date.now(),'asa']))"); ok('no cover when coming back from the search', not pg.query_selector('#cover'))
    pg = page(b, url='#add=' + 'G%20%20C%0ALinha%20um%0AD%20%20G%0ALinha%20dois%0A' * 6); ok('no cover with a shared song', not pg.query_selector('#cover'))
    pg = page(b, seen=False); ok('first time: cover first, tour not yet', pg.is_visible('#cvGo') and not pg.query_selector('#onb'))
    pg.tap('#cvGo'); pg.wait_for_timeout(500); ok('first time: Começar opens the library, no tour', not pg.query_selector('#onb') and pg.is_visible('#list li.it'))
    pg = page(b, locale='fr-FR'); t = pg.inner_text('#cover'); ok('cover translated', 'Commencer' in t and 'Começar' not in t and 'Dúvidas' not in t)
    # library end, help
    pg = page(b, IOS, NOCOV, state={'songs': songs(14), 'lists': [{'id': 'L', 'n': 'Show', 'ids': [f's{i}' for i in range(14)]}], 'vl': 'L'})
    t = pg.inner_text('#vLib'); ok('list ends clean', not any(x in t for x in ('Segure uma', 'Backup', 'Sugestões', 'Apoie')))
    pg.tap('#tabs [data-v=vHelp]'); pg.wait_for_timeout(400); t = pg.inner_text('#vHelp')
    ok('one tab for Ajuda + Ajustes, no gear in the header', all(x in t for x in ('Ajustes', 'Como adicionar cifras', 'Salvar backup', 'Restaurar backup', 'Aparência', 'Idioma', 'Sugestões e feedback')) and not pg.query_selector('#bSet') and pg.inner_text('#tabs [data-v=vHelp]').strip() == 'Ajustes')
    ok('no version, no "cifra errada" note, no counters, no code', 'v8' not in t and 'saiu errada' not in t and 'Músicas:' not in t and '{' not in t and 'Rolagem' not in t)
    pg.tap('[data-h=lang]'); pg.wait_for_timeout(500); d = pg.evaluate("[...document.querySelectorAll('#sheet [data-o]')].map(b=>{const r=document.createRange();r.selectNodeContents(b.firstChild);const a=r.getBoundingClientRect(),c=b.getBoundingClientRect();return Math.abs(a.top+a.bottom-c.top-c.bottom)/2})"); ok(f'language rows: text in the middle {max(d):.1f}', len(d) == 9 and max(d) <= 2); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200)
    pick = lambda h, o: (pg.tap(f'[data-h={h}]'), pg.wait_for_timeout(500), pg.tap(f'#sheet [data-o={o}]'), pg.wait_for_timeout(300))
    pick('theme', 'dark'); a = pg.evaluate("[document.documentElement.dataset.theme,document.getElementById('thV').textContent]"); pick('theme', 'auto'); ok('theme sheet', a == ['dark', 'Escuro'] and not pg.evaluate("document.documentElement.dataset.theme") and not pg.is_visible('#sheet'))
    H = lambda: pg.evaluate("[document.documentElement.scrollHeight,scrollY,document.getElementById('bkDl').getBoundingClientRect().top]"); T = lambda: pg.inner_text('#toast') if pg.is_visible('#toast') else ''
    pg.evaluate("scrollTo(0,9999)"); pg.wait_for_timeout(200); h0 = H()
    pg.evaluate("navigator.canShare=undefined")
    with pg.expect_download() as d: pg.tap('#bkDl')
    bk = open(d.value.path(), encoding='utf-8').read(); ok('backup downloads', len(json.loads(bk)['songs']) == 14 and 'Backup salvo' in T()); ok('the page does not move when saving', H() == h0)
    pg.evaluate("window.__f=null;navigator.canShare=()=>true;navigator.share=async o=>{window.__f=[o.files[0].name,await o.files[0].text()]};0"); pg.tap('#bkDl'); pg.wait_for_timeout(300); f = pg.evaluate('__f')
    ok('iPhone: share sheet gets the file', f and f[0].startswith('jambook-backup-') and f[1] == bk)
    pg.evaluate("navigator.share=()=>Promise.reject(new DOMException('x','AbortError'));0"); pg.evaluate("document.getElementById('toast').hidden=true"); pg.tap('#bkDl'); pg.wait_for_timeout(300); ok('share cancelled: says nothing', T() == '' and H() == h0)
    up = lambda b_: (pg.set_input_files('#bkFile', {'name': 'b.json', 'mimeType': 'application/json', 'buffer': b_}), pg.wait_for_timeout(400), T())[2]
    ok('same backup again: clear message', 'já tem tudo' in up(bk.encode())); ok('wrong file: clear message', 'não é um backup' in up(b'hello'))
    pg.evaluate("localStorage['cifras.v1']=JSON.stringify({songs:[],lists:[],v83:1})"); pg.reload(); pg.wait_for_timeout(400); pg.tap('#tabs [data-v=vHelp]')
    pg.tap('#bkDl'); pg.wait_for_timeout(200); ok('nothing to save yet', 'ainda não tem' in T())
    t = up(bk.encode()); ok(f'backup restores ({t})', '14 músicas · 1 setlist' in t and pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.length") == 14)
    r = pg.evaluate("(()=>{const E=document.getElementById('toast').getBoundingClientRect();return E.left>=0&&E.right<=innerWidth})()"); ok('message fits the screen', r)
    full = {'id': 'z9', 't': 'Tudo', 'a': 'Eu', 'x': 'C\noi', 'tr': 2, 'sp': 3, 'op': 5, 'fs': 22, 'hc': 1, 'bt': 3, 'nc': True, 'k': 'Am', 'cp': 2, 'bpm': 88}
    up(json.dumps({'v': 83, 'songs': [full], 'lists': []}).encode()); ok('every adjustment of a song comes back from the backup', pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.find(s=>s.id==='z9')") == full)
    pg.evaluate("window.__same=1;scrollTo(0,9999)"); y0 = pg.evaluate('scrollY'); V = lambda: pg.evaluate("document.getElementById('vHelp').textContent"); al = lambda: pg.evaluate("[...document.querySelectorAll('body *')].filter(e=>!e.closest('#list,#song,#sheet,script,style')).flatMap(e=>[...e.childNodes].filter(n=>n.nodeType===3&&n.nodeValue.trim()).map(n=>n.nodeValue.trim()).concat(['placeholder','aria-label'].map(a=>e.getAttribute(a)).filter(Boolean)))")
    pt0 = al(); pick('lang', 'en'); t = V(); ok('language changes on the spot, same tab, no reload', 'Restore backup' in t and 'Nothing is deleted' in t and 'Appearance' in t and pg.inner_text('#lgV') == 'English' and pg.evaluate('window.__same') == 1 and pg.is_visible('#vHelp') and abs(pg.evaluate('scrollY') - y0) < 60)
    ok('header, tabs and library too', pg.inner_text('#bNew') == '+ New' and 'Tuner' in pg.inner_text('#tabs') and pg.evaluate("document.getElementById('q').placeholder") == 'Search or add a song' and 'Install the app' in pg.evaluate("document.querySelector('.instapp').textContent") and pg.evaluate("document.documentElement.lang") == 'en')
    for l in ('ja', 'de', 'es', 'zh'): pick('lang', l)
    ok('through other languages', '备份' in V()); pg.tap('#tabs [data-v=vMetro]'); pg.wait_for_timeout(300); zh = pg.inner_text('#metroBox'); pg.tap('#tabs [data-v=vHelp]'); pg.wait_for_timeout(300); pick('lang', 'pt'); pt1 = al()
    pg.tap('#tabs [data-v=vMetro]'); pg.wait_for_timeout(300); ok('tools follow the language', 'Iniciar' in pg.inner_text('#metroBox') and 'Iniciar' not in zh); pg.tap('#tabs [data-v=vHelp]'); pg.wait_for_timeout(300)
    ok(f'back to Portuguese: every text as before {[x for x in pt1 if x not in pt0][:8]}', not [x for x in pt0 if x not in pt1])
    pick('lang', 'en'); pg.reload(); pg.wait_for_timeout(600); ok('language is remembered', pg.inner_text('#bNew') == '+ New')
    ok('library/help: no errors', not pg.errs)
    # scroll speed
    S = songs(4); S[0]['sp'] = 2; S[1]['sp'] = 2; S[1]['sm'] = 1.5; S[2]['sp'] = 9; S[3]['x'] = 'BPM: 200\n' + SONG
    pg = page(b, AND, NOCOV, state={'songs': S, 'lists': []}); sp = []
    for i in range(4): pg.tap(f'#list button[data-id=s{i}]'); pg.wait_for_timeout(300); sp.append(int(pg.inner_text('#spdV'))); pg.evaluate("document.getElementById('bLib').click()"); pg.wait_for_timeout(300)
    st = pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs"); ok(f'speeds: default 5, adjusted one converted, chosen kept, BPM ignored {sp}', sp[0] == 5 and sp[1] > 5 and st[1]['sp'] == sp[1] and 'sm' not in st[1] and sp[2] == 9 and sp[3] == 5)
    pg.tap('#list button[data-id=s0]'); pg.wait_for_timeout(300); pg.tap('#sUp'); pg.tap('#fUp'); pg.tap('#play'); pg.wait_for_timeout(900)
    ok('+ is remembered and font does not change it', pg.inner_text('#spdV') == '6' and pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs[0].sp") == 6 and pg.evaluate('scrollY') > 5)
    pg.reload(); pg.wait_for_timeout(400); pg.tap('#list button[data-id=s0]'); pg.wait_for_timeout(300); ok('speed kept after reopening', pg.inner_text('#spdV') == '6'); ok('speed: no errors', not pg.errs)
    # everything adjusted in a song stays with that song
    pg = page(b, AND, NOCOV, state={'songs': songs(2), 'lists': []}); G = lambda: pg.evaluate("[document.getElementById('song').style.fontSize,document.getElementById('song').classList.contains('nochords'),document.getElementById('spdV').textContent,document.getElementById('key').textContent]")
    op = lambda i: (pg.tap(f'#list button[data-id=s{i}]'), pg.wait_for_timeout(300)); out = lambda: (pg.evaluate("document.getElementById('bLib').click()"), pg.wait_for_timeout(300))
    op(0); [pg.tap('#fUp') for _ in range(3)]; [pg.tap('#sDn') for _ in range(3)]; pg.tap('#tUp'); pg.tap('#chT'); pg.tap('#pMt'); pg.wait_for_timeout(300); pg.tap('#sheet [data-bt="3"]'); pg.tap('#sheet [data-d="1"]'); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); a = G(); out()
    op(1); z = G(); [pg.tap('#fDn') for _ in range(5)]; b1 = G(); pg.tap('#pMt'); pg.wait_for_timeout(300); m1 = pg.get_attribute('#sheet [data-bt="4"]', 'aria-pressed'); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); out(); pg.reload(); pg.wait_for_timeout(400)
    op(0); a2 = G(); pg.tap('#pMt'); pg.wait_for_timeout(300); m0 = (pg.get_attribute('#sheet [data-bt="3"]', 'aria-pressed'), pg.inner_text('#sheet .mv')); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); out(); op(1); b2 = G()
    ok(f'speed, size, key, chords stay with each song {a} {b1}', a == a2 and b1 == b2 and a[2] == '2' and a[1] and not z[1] and z[2] == '5' and a[0] != b1[0]); ok(f'BPM and time signature stay with the song {m0} {m1}', m0 == ('true', '101') and m1 == 'true'); ok('per song: no errors', not pg.errs)
    pg = page(b, AND, NOCOV, state={'songs': songs(1), 'lists': [{'id': 'L', 'n': 'Show', 'ids': []}], 'vl': 'L'}); ok('empty setlist names the right button', 'Editar setlist”' in pg.inner_text('#list'))
    # pressed look: real touches through CDP
    for ua, u in ((IOS, 'iPhone'), (AND, 'Android')):
        pg = page(b, ua, NOCOV); pg.tap('#tabs [data-v=vHelp]'); pg.wait_for_timeout(500); cd = pg.context.new_cdp_session(pg)
        r = pg.evaluate("(()=>{const r=document.querySelector('[data-h=add]').getBoundingClientRect();return [r.x+80,r.y+r.height/2]})()")
        T = lambda k, x, y: cd.send('Input.dispatchTouchEvent', {'type': k, 'touchPoints': [] if k == 'touchEnd' else [{'x': x, 'y': y}]})
        look = lambda: pg.evaluate("(()=>{const e=document.querySelector('[data-h=add]');return e.classList.contains('pressed')||getComputedStyle(e).transform!=='none'})()")
        T('touchStart', *r); seen = []
        for i in range(1, 9): T('touchMove', r[0], r[1] - i * 9); pg.wait_for_timeout(30); seen.append(look())
        T('touchEnd', 0, 0); ok(u + ': sliding over a button does not press it', not any(seen))
        pg.wait_for_timeout(400); r = pg.evaluate("(()=>{const r=document.querySelector('[data-h=add]').getBoundingClientRect();return [r.x+80,r.y+r.height/2]})()")
        T('touchStart', *r); pg.wait_for_timeout(180); h = look(); T('touchEnd', 0, 0); pg.wait_for_timeout(400); ok(u + ': holding still presses it, and the tap works', h and pg.is_visible('#sheet'))
        ok(u + ': press, no errors', not pg.errs)
    # metronome: sounds, volume, tap button
    SPY = NOCOV + """;window.__g=[];window.__src=0;const _c=AudioContext.prototype.createGain;AudioContext.prototype.createGain=function(){const g=_c.call(this);window.__g.push(g);return g};const _b=AudioContext.prototype.createBufferSource;AudioContext.prototype.createBufferSource=function(){window.__src++;return _b.call(this)}"""
    pg = page(b, IOS, SPY); pg.tap('#tabs [data-v=vMetro]'); pg.wait_for_timeout(400)
    ok('three sounds and a volume bar', pg.locator('.msnd button').all_inner_texts() == ['Clique', 'Madeira', 'Baqueta'] and pg.is_visible('.mvr') and pg.get_attribute('[data-sn="0"]', 'aria-pressed') == 'true')
    b0 = pg.inner_text('.mtap'); vals = []
    for _ in range(5): pg.tap('.mtap'); pg.wait_for_timeout(400); vals.append(pg.inner_text('.mtap'))
    ok(f'tap button never changes, number on top does ({pg.inner_text(".mv")})', all(v == b0 for v in vals) and 'Toque no ritmo' in b0 and 120 <= int(pg.inner_text('.mv')) <= 165)
    pg.tap('[data-sn="2"]'); pg.wait_for_timeout(200); ok('picking a sound plays it once, does not start', pg.evaluate('__src') == 1 and 'Iniciar' in pg.inner_text('.tbig'))
    pg.tap('.tbig'); pg.wait_for_timeout(1200); ok('stick sound while running', pg.evaluate('__src') >= 3 and 'Parar' in pg.inner_text('.tbig'))
    pg.evaluate("(()=>{const r=document.querySelector('.mvr');r.value=50;r.dispatchEvent(new Event('input',{bubbles:true}));r.dispatchEvent(new Event('change',{bubbles:true}))})()")
    ok('volume acts at once', pg.evaluate("__g.some(g=>Math.abs(g.gain.value-.25)<.001)")); bpm = pg.inner_text('.mv')
    pg.tap('[data-sn="1"]'); pg.tap('.tbig'); pg.reload(); pg.wait_for_timeout(400); pg.tap('#tabs [data-v=vMetro]'); pg.wait_for_timeout(300)
    ok('sound, volume and BPM remembered', pg.get_attribute('[data-sn="1"]', 'aria-pressed') == 'true' and pg.input_value('.mvr') == '50' and pg.inner_text('.mv') == bpm); ok('metronome: no errors', not pg.errs)
    # layout
    for w in (320, 375, 390, 430):
        pg = page(b, IOS, NOCOV); pg.set_viewport_size({'width': w, 'height': 700}); pg.tap('#tabs [data-v=vTune]'); pg.wait_for_timeout(300)
        rows = pg.evaluate("Object.values([...document.querySelectorAll('.tuner .tchips button')].reduce((a,b)=>{const y=Math.round(b.getBoundingClientRect().top);a[y]=(a[y]||0)+1;return a},{}))"); ok(f'{w}px: tuning chips {rows}, no overflow', min(rows) >= 2 and pg.evaluate('document.documentElement.scrollWidth<=innerWidth'))
    # v84: from scratch -> Todas; reload or coming back with a song -> same setlist
    st = {'songs': songs(3), 'lists': [{'id': 'L', 'n': 'Show', 'ids': ['s0']}], 'vl': 'L'}; on = lambda g: g.evaluate("[document.querySelector('[data-vl][aria-pressed=true],[data-vl].on')?.dataset.vl,document.querySelectorAll('#list li.it').length,JSON.parse(localStorage['cifras.v1']).lists.length]")
    pg = page(b, IOS, state=st); pg.tap('#cvGo'); pg.wait_for_timeout(500); ok(f'opened from scratch: Todas {on(pg)}', on(pg) == ['all', 3, 1])
    pg.tap('[data-vl=L]'); pg.wait_for_timeout(200); pg.reload(); pg.wait_for_timeout(500); ok(f'reload keeps the setlist {on(pg)}', on(pg) == ['L', 1, 1])
    pg = page(b, IOS, "localStorage.setItem('jb.pend',JSON.stringify([Date.now(),'asa']))", state=st); ok(f'back from the search keeps the setlist {on(pg)}', on(pg) == ['L', 1, 1])
    # seen live: a Brazilian, Android in English. Brazilian site, straight to the song page; abroad nothing changes
    def trip(ua, loc, tz, lib=True, langs=None):
        c = b.new_context(user_agent=ua, viewport={'width': 390, 'height': 800}, locale=loc, timezone_id=tz, has_touch=True, is_mobile=True, service_workers='block'); seen = []
        c.route(lambda u: not u.startswith(BASE), lambda r: ('fonts.g' in r.request.url or seen.append(r.request.url), r.fulfill(body='x', content_type='text/html'))[1])
        g = c.new_page(); g.errs = []; g.on('pageerror', lambda e: g.errs.append(str(e))); g.add_init_script("localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c');localStorage.setItem('jb.inst','1');sessionStorage.setItem('jb.cov','1')" + (f";Object.defineProperty(navigator,'languages',{{get:()=>{json.dumps(langs)}}})" if langs else '')); g.goto(BASE); g.wait_for_timeout(400); return g, seen
    CCU = 'https://www.cifraclub.com.br/'
    g, seen = trip(AND, 'en-US', 'America/Sao_Paulo'); g.evaluate("localStorage.removeItem('jb.how')"); g.tap('#q'); g.fill('#q', 'lovesong'); g.wait_for_timeout(300); g.tap('#list li.sgl button >> nth=0'); g.wait_for_timeout(500)
    ok('chosen song: no keyboard over the instructions', g.evaluate("document.activeElement.id") not in ('sq', 'q') and 'COPIAR TODA A CIFRA' in g.inner_text('#sheet .sub') and 'hold your finger' in g.inner_text('#sheet .sub'))
    g.tap('#sheet .big[data-k=c]'); g.wait_for_timeout(700); ok(f'Android in English, in Brazil: straight to the song {seen}', seen[:1] == [CCU + 'the-cure/lovesong/'])
    [x.close() for x in g.context.pages if x != g]; seen.clear(); g.evaluate("lastQ='Lovesong · The Cure';quickPaste()"); g.wait_for_timeout(200); g.tap('#qpR'); g.wait_for_timeout(700)
    ok('search again goes through the search, Brazilian site', 'duckduckgo' in seen[0] and 'cifraclub' in seen[0]); ok('trip: no errors', not g.errs)
    D = lambda q: g.evaluate('q=>directUrl(q)', q)
    ok('addresses like the site', [D(x) for x in ("Friday I'm in Love · The Cure", "Livin' on a Prayer · Bon Jovi", 'Help! · The Beatles', 'Sorri, Sou Rei · Natiruts', "Estranged · Guns N' Roses", 'Com Que Roupa? · Noel Rosa', 'lovesong the cure')] == [CCU + x for x in ('the-cure/friday-im-in-love/', 'bon-jovi/livin-on-prayer/', 'the-beatles/help/', 'natiruts/sorri-sou-rei/', 'guns-n-roses/estranged/', 'noel-rosa-musicas/com-que-roupa/', 'the-cure/lovesong/')])
    ok('names that cannot be guessed use the search', not any(D(x) for x in ('Recaídas · Henrique & Juliano', 'Pais e Filhos · Legião Urbana', 'lovesong', 'I Will (Live) · Banda')))
    g, seen = trip(IOS, 'pt-BR', 'America/Sao_Paulo'); ok('iPhone keeps the search', g.evaluate("directUrl('Lovesong · The Cure')") == '' and g.evaluate("SEARCH('x')").startswith('x-safari-https://duckduckgo.com'))
    g, seen = trip(AND, 'en-US', 'Europe/London'); ok('abroad: English site', 'ultimate-guitar' in g.evaluate("SEARCH('x')") and g.evaluate("directUrl('Lovesong · The Cure')") == '')
    g, seen = trip(AND, 'en-US', 'Europe/London', langs=['en-US', 'pt-BR']); ok('Portuguese among the phone languages: Brazilian site', 'cifraclub' in g.evaluate("SEARCH('x')"))

    b.close()
    # tuner in the browser: low E rings on, A is plucked over it, then D
    f = tempfile.mkdtemp() + '/eadg.wav'; sr = 48000; A = [.15, 1, .8, .6, .45, .3, .2]; out = bytearray(); N = [(82.41, .2), (110, 3.2), (146.83, 6.2)]
    for i in range(int(9.5 * sr)):
        t = i / sr; v = 0
        for fr, t0 in N:
            if t >= t0: v += math.exp(-.9 * (t - t0)) * sum(a * math.sin(2 * math.pi * fr * (k + 1) * (t - t0)) for k, a in enumerate(A))
        out += struct.pack('<h', int(max(-32000, min(32000, 3600 * v))))
    w = wave.open(f, 'wb'); w.setparams((1, 2, sr, 0, 'NONE', '')); w.writeframes(bytes(out)); w.close()
    b = p.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-audio-capture={f}', '--autoplay-policy=no-user-gesture-required'], **kw)
    pg = page(b, AND, NOCOV); pg.context.grant_permissions(['microphone'], origin=BASE.rstrip('/')); pg.tap('#tabs [data-v=vTune]'); s = ''; y = set()
    for _ in range(100):
        pg.wait_for_timeout(100); c = pg.inner_text('.tn').strip(); y.add(pg.evaluate("Math.round(document.querySelector('.strs').getBoundingClientRect().top)"))
        if c != s[-1:]: s += c
    ok(f'E → A → D with the strings still ringing, no idle in between ({s})', 'EAD' in s); ok(f'strings row does not jump {y}', len(y) == 1); ok('tuner: no errors', not pg.errs); b.close()
print(f'{n - len(fails)}/{n}'); sys.exit(1 if fails else 0)
