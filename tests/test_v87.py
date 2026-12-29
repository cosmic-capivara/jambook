# v87: example first, install invite, Pix first, song list (fila), text/ChordPro files, name taken from the search. All text is invented.
import os, json, sys, tempfile
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/')
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Mobile/15E148 Safari/604.1'
AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
SHOTS = os.environ.get('SHOTS'); fails = []
def ok(n, v):
    print('OK' if v else 'FAIL', n)
    if not v: fails.append(n)
def cif(t, a, k): return f'{t}\n{a}\n\nTom: G\n\n[Verso]\n' + ''.join(f'G          C\n   Linha {k} numero {i}\nD          G\n   Outra linha {k} {i}\n' for i in range(6))
BODY = '[Verso]\n' + ''.join(f'G          C\n   Linha sem nome {i}\nD          G\n   Outra linha {i}\n' for i in range(6))
CHO = '''{title: Barco de Papel}
{artist: Trio Inventado}
{key: Em}
{capo: 2}
# a note for the author
{start_of_verse}
[Em]Barco de pa[G]pel
[D]Desce o [Am]ribeirão
{end_of_verse}
{soc}
[C]Vai, [G]vai, [D]vai
{eoc}
{start_of_tab}
e|--0--1--|
B|--1--3--|
{end_of_tab}
'''
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    def page(ua=AND, songs=None, perms=('clipboard-read', 'clipboard-write'), new=False, w=390, locale='pt-BR', tz='America/Sao_Paulo', init=''):
        c = b.new_context(user_agent=ua, viewport={'width': w, 'height': 780}, locale=locale, timezone_id=tz, has_touch=True, is_mobile=True, service_workers='block')
        c.grant_permissions(list(perms), origin=BASE.rstrip('/'))
        c.route(lambda u: not u.startswith(BASE), lambda r: r.fulfill(body='x', content_type='text/html'))
        if not new: c.add_init_script("try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c')}catch(e){}")
        if songs is not None: c.add_init_script("if(!localStorage['cifras.v1'])localStorage['cifras.v1']=" + json.dumps(json.dumps({'songs': songs, 'lists': [], 'vl': 'all', 'v83': 1})))
        if init: c.add_init_script(init)
        pg = c.new_page(); pg.errs = []; pg.pops = []; pg.on('pageerror', lambda e: pg.errs.append(str(e))); c.on('page', lambda q: pg.pops.append(q))
        pg.goto(BASE); pg.wait_for_timeout(600); return pg
    def shot(pg, n):
        if SHOTS: pg.screenshot(path=f'{SHOTS}/{n}.png')
    def lib(pg): return pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.filter(s=>s.id!=='exemplo').map(s=>[s.t,s.a])")
    def hide(pg, h): pg.evaluate("h=>{Object.defineProperty(document,'hidden',{value:h,configurable:true});document.dispatchEvent(new Event('visibilitychange'))}", h)
    def sheet(pg):  # text of the sheet only when it is really on screen (inner_text also reads hidden ones)
        return pg.inner_text('#sheet') if pg.evaluate("(()=>{const r=document.getElementById('sheet').getBoundingClientRect(),e=document.elementFromPoint(innerWidth/2,innerHeight-60);return r.top<innerHeight-100&&r.bottom<=innerHeight+1&&!!e.closest('#sheet')})()") else '(sheet not on screen)'
    def trip(pg, text):  # away to the site, copy, back
        hide(pg, True); [q.close() for q in pg.pops]; pg.pops.clear(); pg.bring_to_front(); pg.evaluate("t=>navigator.clipboard.writeText(t)", text); hide(pg, False); pg.wait_for_timeout(900)

    # first time
    for ua, u in ((AND, 'Android'), (IOS, 'iPhone')):
        pg = page(ua, new=True); pg.tap('#cvGo'); pg.wait_for_timeout(1800); shot(pg, u + '-first')
        ok(u + ': Começar opens the library, with the example in it and nothing on top', pg.is_visible('#list button[data-id=exemplo]') and not pg.is_visible('#play') and not pg.query_selector('#onb') and not pg.is_visible('#sheet'))
        pg.tap('#list button[data-id=exemplo]'); pg.wait_for_timeout(500)
        pg.tap('#play'); pg.wait_for_timeout(900); ok(u + ': the example scrolls', pg.evaluate('scrollY') > 0); pg.tap('#play')
        pg.locator('#exAdd').scroll_into_view_if_needed(); pg.wait_for_timeout(300); shot(pg, u + '-exend'); pg.tap('#exAdd'); pg.wait_for_timeout(400); ok(u + ': the example leads to adding a song', pg.is_visible('#sq')); shot(pg, u + '-add')
        pg.evaluate("t=>takeText(t)", cif('Primeira', 'Trio', 'um')); pg.wait_for_timeout(500); ok(u + ': no install sheet over the new song', pg.inner_text('#pT') == 'Primeira' and not pg.is_visible('#sheet') and not pg.query_selector('#exAdd'))
        pg.tap('#bLib'); pg.wait_for_timeout(500); shot(pg, u + '-invite'); ok(u + ': library invites to install', 'tela de início' in pg.inner_text('#nudge'))
        pg.tap('#nudge [data-n=go]'); pg.wait_for_timeout(300); ok(u + ': Instalar opens the guide', pg.is_visible('#tut')); pg.tap('#sheet .cancel'); pg.reload(); pg.wait_for_timeout(500); ok(u + ': invited only once', not pg.is_visible('#nudge') and pg.is_visible('.instapp')); ok(u + ': no errors', not pg.errs)
    pg = page(new=True, songs=[{'id': 'a', 't': 'Minha', 'a': '', 'x': BODY, 'tr': 0}]); pg.tap('#cvGo'); pg.wait_for_timeout(600); ok('with songs: Começar goes to the library', pg.is_visible('#list') and not pg.is_visible('#play'))
    pg = page(new=True, init="Object.defineProperty(navigator,'standalone',{value:true})", ua=IOS); pg.tap('#cvGo'); pg.wait_for_timeout(500); pg.evaluate("t=>takeText(t)", cif('Primeira', 'Trio', 'um')); pg.wait_for_timeout(400); pg.tap('#bLib'); pg.wait_for_timeout(400); ok('installed app: no invite', not pg.is_visible('#nudge'))
    pg = page(new=True, ua=IOS + ' Instagram 300.0'); pg.tap('#cvGo'); pg.wait_for_timeout(1800); ok('inside Instagram: told to open the browser', pg.is_visible('#cpL'))

    # support
    pg = page(); pg.evaluate('support()'); pg.wait_for_timeout(300); shot(pg, 'pix'); pg.emulate_media(color_scheme='dark'); pg.wait_for_timeout(300); shot(pg, 'pix-dark')
    ok('Ko-fi looks like a button in the dark theme too', pg.evaluate("getComputedStyle(document.querySelector('.kofi')).backgroundColor!==getComputedStyle(document.getElementById('sheet')).backgroundColor"))
    y = pg.evaluate("[document.querySelector('[data-a=pix]'),document.querySelector('.pixqr'),document.querySelector('.kofi')].map(e=>e.getBoundingClientRect().top)")
    ok('Brazil: Pix first, Ko-fi last', y == sorted(y)); pg.tap('[data-a=pix]'); pg.wait_for_timeout(200); ok('Pix code copied', pg.evaluate('navigator.clipboard.readText()').startswith('000201') and 'Copiado' in pg.inner_text('[data-a=pix]'))
    pg = page(locale='en-US'); pg.evaluate('support()'); ok('Brazilian with the phone in English: Pix too', pg.is_visible('[data-a=pix]') and 'Copy Pix' in pg.inner_text('#sheet'))
    pg = page(locale='en-US', tz='America/New_York'); pg.evaluate('support()'); ok('abroad: Ko-fi only', pg.is_visible('.kofi') and not pg.query_selector('[data-a=pix]'))

    # song list, clipboard allowed (Android)
    pg = page(songs=[{'id': 'a', 't': 'Já Tenho', 'a': 'Trio', 'x': BODY, 'tr': 0}]); pg.tap('#bNew'); pg.wait_for_timeout(300); pg.tap('#moreA'); pg.tap('#sheet [data-a=many]'); pg.wait_for_timeout(300); shot(pg, 'fila-edit')
    pg.fill('#fqT', '1. Asa Um - Trio Inventado\n2) Asa Dois\n\n- Asa Tres\nAsa Dois\nJá tenho\n• 99 Balões'); pg.tap('#fqG'); pg.wait_for_timeout(300); t = sheet(pg); shot(pg, 'fila-1')
    ok('list cleaned: numbers, repeats and saved songs out', 'Asa Um - Trio Inventado' in t and '1 de 4' in t and 'Já tenho' in t)
    pg.tap('#fqG'); pg.wait_for_timeout(400); ok('Buscar opens the search', len(pg.pops) == 1)
    trip(pg, cif('Asa Um', 'Trio Inventado', 'um')); t = sheet(pg); shot(pg, 'fila-2'); ok('back: saved by itself, next one offered', lib(pg)[-1] == ['Asa Um', 'Trio Inventado'] and '✓ Asa Um' in t and 'Asa Dois' in t and '2 de 4' in t)
    pg.tap('#fqG'); pg.wait_for_timeout(300); trip(pg, BODY.replace('sem nome', 'dois')); ok('untitled sheet takes the name from the list', lib(pg)[-1][0] == 'Asa Dois' and 'Asa Tres' in sheet(pg))
    pg.reload(); pg.wait_for_timeout(500); pg.tap('#bNew'); pg.wait_for_timeout(300); ok('the list survives closing the app', '3 de 4' in pg.inner_text('.many')); shot(pg, 'fila-cont')
    pg.evaluate("t=>takeText(t)", cif('Avulsa', 'Trio', 'av')); pg.wait_for_timeout(400); ok('a song added on the side opens and leaves the list alone', pg.inner_text('#pT') == 'Avulsa' and not pg.is_visible('#sheet'))
    pg.tap('#bNew'); pg.wait_for_timeout(200); pg.tap('#moreA'); pg.tap('#sheet [data-a=many]'); pg.wait_for_timeout(200); ok('resumes at the same song', 'Asa Tres' in sheet(pg)); pg.tap('#fqS'); pg.wait_for_timeout(200); ok('Pular', '99 Balões' in sheet(pg))
    pg.tap('#fqG'); pg.wait_for_timeout(300); trip(pg, cif('99 Balões', 'Trio', 'bal')); ok('end of the list: only that, no song name', 'Lista completa' in sheet(pg) and '99' not in sheet(pg)); shot(pg, 'fila-fim'); pg.tap('#fqE'); pg.wait_for_timeout(300)
    ok('library with everything', pg.is_visible('#list') and len(lib(pg)) == 5); pg.tap('#bNew'); pg.wait_for_timeout(200); pg.tap('#moreA'); ok('list gone', pg.inner_text('#sheet [data-a=many]') == '📝 Várias músicas'); ok('list: no errors', not pg.errs)
    # emptying the list ends it
    pg.tap('#sheet [data-a=many]'); pg.fill('#fqT', 'Outra A\nOutra B'); pg.tap('#fqG'); pg.wait_for_timeout(200); pg.tap('#fqL'); pg.wait_for_timeout(200); ok('Editar lista keeps the names', pg.input_value('#fqT') == 'Outra A\nOutra B'); pg.fill('#fqT', ''); pg.tap('#fqG'); pg.wait_for_timeout(200); ok('emptied: list closed', not pg.is_visible('#sheet') and pg.evaluate("localStorage['jb.fila']===undefined"))
    # iPhone: one big Colar, cancel goes back to the list
    pg = page(IOS, songs=[], perms=('clipboard-write',)); pg.tap('#bNew'); pg.tap('#moreA'); pg.tap('#sheet [data-a=many]'); pg.fill('#fqT', 'Asa Um\nAsa Dois'); pg.tap('#fqG'); pg.wait_for_timeout(200)
    pg.evaluate("localStorage.setItem('jb.pend',JSON.stringify([Date.now(),'Asa Um']))"); pg.reload(); pg.wait_for_timeout(1300); shot(pg, 'fila-iphone'); ok('iPhone back after a reload: Colar for that song', 'Asa Um' in sheet(pg) and pg.is_visible('[data-a=paste]'))
    pg.tap('#sheet .cancel'); pg.wait_for_timeout(200); ok('Cancelar returns to the list', pg.is_visible('#fqS') and '1 de 2' in sheet(pg))
    pg.evaluate("localStorage.setItem('jb.pend',JSON.stringify([Date.now(),'Asa Um']))"); pg.reload(); pg.wait_for_timeout(1300); pg.evaluate("t=>takeText(t)", cif('Asa Um', 'Trio', 'um')); pg.wait_for_timeout(300); ok('iPhone: next one after pasting', 'Asa Dois' in sheet(pg) and '2 de 2' in sheet(pg)); ok('iPhone: no errors', not pg.errs)
    # riff sheet inside the list: saved, no question in between
    RF = 'Serra Velha\nTrio Inventado\n\nTom: G\n\n[Riff 1]\n\n   G5 A5 D5\n' + '\n'.join(s + '|-5--7--0------------|' for s in 'EBGDAE') + '\n\n[Verso]\n\n[Riff 1]\n\nPoeira na estrada velha\nRadio no talo e chapeu\nCaminhao na serra\nVem comigo agora\n'
    pg = page(songs=[]); pg.tap('#bNew'); pg.tap('#moreA'); pg.tap('#sheet [data-a=many]'); pg.fill('#fqT', 'Serra Velha\nAsa Dois'); pg.tap('#fqG'); pg.wait_for_timeout(200); pg.tap('#fqG'); pg.wait_for_timeout(300); trip(pg, RF); pg.tap('#simX'); pg.wait_for_timeout(800); ok('riff sheet in the list: offers the simplified one (v88), then goes on to the next', lib(pg) == [['Serra Velha', 'Trio Inventado']] and 'Asa Dois' in sheet(pg))
    pg.tap('#fqG'); pg.wait_for_timeout(300); trip(pg, 'so um recado, sem acorde nenhum por aqui'); ok('no chords copied: Colar again, still on the same song', 'Asa Dois' in sheet(pg) and pg.is_visible('[data-a=paste]') and len(lib(pg)) == 1)
    # one search picked from the suggestions: untitled sheet needs no name
    pg = page(songs=[]); pg.evaluate("goSearch('Asa Um · Trio Inventado')"); pg.wait_for_timeout(300); trip(pg, BODY); ok('picked song + untitled sheet: opens with the name', pg.is_visible('#play') and lib(pg) == [['Asa Um', 'Trio Inventado']])
    pg = page(songs=[]); pg.evaluate("goSearch('asa um')"); pg.wait_for_timeout(300); trip(pg, BODY); ok('typed freely: still asks, prefilled', pg.input_value('#nmT') == 'asa um')

    # text files
    d = tempfile.mkdtemp()
    def f(n, x, enc='utf-8'):
        q = os.path.join(d, n); open(q, 'wb').write(x.encode(enc)); return q
    F = [f('barco.cho', CHO), f('Trio Inventado - Canção Só.txt', BODY.replace('Linha', 'Canção'), 'windows-1252'), f('duas.chopro', '{t:Uma}\n[G]la la [C]la\n[D]le le [G]le\n{t:Duas}\n[Am]li li [E]li\n[Am]lo lo [E]lo\n'), f('leia-me.txt', 'isto nao e uma cifra\nso um recado qualquer\n')]
    pg = page(songs=[]); pg.tap('#bNew'); pg.tap('#moreA'); pg.tap('[data-a=pdf]'); pg.wait_for_timeout(200); shot(pg, 'arquivos'); pg.set_input_files('#pdfIn', F); pg.wait_for_timeout(1200); L = lib(pg); T = pg.inner_text('#toast'); shot(pg, 'arquivos-fim')
    ok(f'text files: four songs {L}', L == [['Barco de Papel', 'Trio Inventado'], ['Canção Só', 'Trio Inventado'], ['Uma', ''], ['Duas', '']]); ok(f'told what came in: {T}', '4 músicas' in T and '1 arquivo' in T)
    pg.locator('#list button[data-id]', has_text='Barco de Papel').first.tap(); pg.wait_for_timeout(500); shot(pg, 'chordpro'); t = pg.inner_text('#song'); sb = pg.inner_text('#pA')
    ok('ChordPro on screen: chords, sections, no braces', '{' not in t and '[' not in t and 'Verso' in t and 'Refrão' in t and 'author' not in t and pg.locator('#song i').count() >= 7 and 'Capo 2' in sb)
    x = pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs[0].x"); ok('chord right over its syllable', 'Em         G\nBarco de papel' in x)
    pg = page(songs=[]); pg.tap('#bNew'); pg.tap('#moreA'); pg.tap('[data-a=pdf]'); pg.set_input_files('#pdfIn', F[0]); pg.wait_for_timeout(600); ok('a single file opens', pg.inner_text('#pT') == 'Barco de Papel')
    pg = page(songs=[]); pg.evaluate("t=>takeText(t)", CHO); pg.wait_for_timeout(400); ok('ChordPro pasted: name from the text', lib(pg) == [['Barco de Papel', 'Trio Inventado']]); ok('files: no errors', not pg.errs)
    if SHOTS:
        for ua, u in ((IOS, 'i'), (AND, 'a')):
            pg = page(ua, songs=[], w=320); pg.tap('#bNew'); pg.wait_for_timeout(400); shot(pg, u + '320-add'); pg.tap('#moreA'); pg.tap('#sheet [data-a=many]'); pg.fill('#fqT', 'Uma Música de Nome Bem Comprido Para Testar · Banda Com Nome Comprido\nB'); pg.tap('#fqG'); pg.wait_for_timeout(300); shot(pg, u + '320-fila'); pg.tap('#sheet .cancel'); pg.evaluate('support()'); pg.wait_for_timeout(300); shot(pg, u + '320-pix'); print('overflow', pg.evaluate('document.documentElement.scrollWidth>innerWidth'))
    b.close()
sys.exit(1 if fails else 0)
