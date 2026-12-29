# Song suggestions while typing: ranking, tap to search, library box, offline, keyboard, list file format.
import os, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/')
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Mobile/15E148 Safari/604.1'
AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
fails = []; n = 0
def ok(name, v):
    global n; n += 1
    print('OK' if v else 'FAIL', name)
    if not v: fails.append(name)
kw = {'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {}
SONGS = "JSON.parse(localStorage['cifras.v1']||'{\"songs\":[]}').songs"
def page(b, ua, lang='pt-BR'):
    c = b.new_context(user_agent=ua, viewport={'width': 390, 'height': 800}, locale=lang, has_touch=True, is_mobile=True, service_workers='block')
    c.route(lambda u: not u.startswith(BASE), lambda r: r.fulfill(body='x', content_type='text/html'))
    pg = c.new_page(); pg.add_init_script("localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c');sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1')"); pg.goto(BASE); pg.wait_for_timeout(500); return pg
L = [l.rstrip('\n') for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'songs.txt'), encoding='utf-8')]
A = [l for l in L if not l.startswith('# ')]
ok('list file: one artist per line, no empty or repeated song', [l for l in L if l.startswith('#')] == ['# br', '# int'] and all(l.count('|') == 1 and all(x and x == x.strip() for x in l.split('|')[1].split(';')) and len(set(l.split('|')[1].split(';'))) == len(l.split('|')[1].split(';')) for l in A) and len({l.split('|')[0] for l in A}) == len(A))
with sync_playwright() as p:
    b = p.chromium.launch(**kw)
    pg = page(b, AND); pg.click('#bNew'); pg.wait_for_timeout(300)
    ok('nothing before typing', not pg.is_visible('#sgs') and pg.is_visible('#moreA'))
    first = lambda q: (pg.fill('#sq', q), pg.wait_for_timeout(120), pg.locator('#sgs button').all_inner_texts())[2]
    J = lambda q: [x.replace('\n', ' · ') for x in first(q)]
    ok('hard as -> Hard as a Rock first', J('Hard as')[0] == 'Hard as a Rock · AC/DC')
    ok('at most 4 (v88: fits above the keyboard)', len(J('a')) == 0 and len(J('amor')) == 4 and not pg.is_visible('#moreA'))
    ok('no accents needed', J('sera')[0].startswith('Será · ') and J('nao olhe')[0].startswith('Não Olhe pra Trás'))
    ok('artist name lists its songs', all(x.endswith('AC/DC') for x in J('acdc')) and J('ac/dc')[0] == 'Back in Black · AC/DC' and J('paralamas')[0].endswith('Os Paralamas do Sucesso'))
    ok('song + artist together', J('stand by me oasis')[0] == 'Stand by Me · Oasis')
    ok('middle of the title', J('ver o oco')[0].startswith('Eu Quero Ver o Oco'))
    ok('unknown song: no list, options back', J('zzqx') == [] and not pg.is_visible('#sgs') and pg.is_visible('#moreA'))
    first('hard as'); 
    np = len(pg.context.pages); pg.tap('#sgs button >> nth=0'); pg.wait_for_timeout(500)
    ok('tap searches title + artist', len(pg.context.pages) == np + 1 and 'Hard%20as%20a%20Rock%20AC%2FDC%20cifra' in pg.evaluate("SEARCH('Hard as a Rock · AC/DC')") and 'Hard as a Rock · AC/DC' in pg.evaluate("localStorage.getItem('jb.pend')"))
    [x.close() for x in pg.context.pages if x != pg]; pg.bring_to_front(); pg.wait_for_timeout(600)  # the new tab was in front, which freezes animations here
    pg.evaluate("closeSheet();takeText('G        D\\nPoeira na estrada velha\\nEm       C\\nRadio no talo e chapeu\\nG        D\\nCaminhao na serra\\nEm       C\\nVem comigo agora\\nG        D\\nFim da linha aqui')"); pg.wait_for_timeout(400)
    ok('name question comes filled in', pg.is_visible('#nmT') and pg.input_value('#nmT') == 'Hard as a Rock' and pg.input_value('#nmA') == 'AC/DC')
    pg.click('#nmf button[type=submit]'); pg.wait_for_timeout(500); pg.evaluate("closeSheet()")
    # library box
    pg.click('#bLib'); pg.wait_for_timeout(300); pg.click('#q'); pg.fill('#q', 'hard'); pg.wait_for_timeout(300)
    t = pg.locator('#list li.sgl').all_inner_texts(); ok('library: suggestions without the saved one', 0 < len(t) <= 4 and not any('Hard as a Rock' in x for x in t) and pg.locator('#list li.web').count() == 1)
    pg.fill('#q', 'tempo per'); pg.wait_for_timeout(200); pg.tap('#list li.sgl button >> nth=0'); pg.wait_for_timeout(300)
    pg.wait_for_timeout(500); ok('library suggestion goes straight to the chords (v90)', len(pg.context.pages) > 1 and not pg.is_visible('#sheet') and pg.evaluate("JSON.parse(localStorage['jb.pend'])[1]") == 'Tempo Perdido · Legião Urbana')
    pg.bring_to_front(); pg.evaluate("addSheet('Tempo Perdido · Legião Urbana')"); ok('the add sheet can open filled in', pg.input_value('#sq') == 'Tempo Perdido · Legião Urbana')
    # sheet stays above the keyboard
    pg.wait_for_timeout(700)  # opening animation
    pg.evaluate("Object.defineProperty(visualViewport,'height',{value:430,configurable:true});visualViewport.dispatchEvent(new Event('resize'))"); pg.wait_for_timeout(100)
    B = pg.evaluate("(()=>{const r=document.getElementById('sheet').getBoundingClientRect();return[r.top,r.bottom]})()"); ok(f'sheet above the keyboard {B}', abs(B[1] - 430) <= 1 and B[0] >= 0)
    pg.evaluate("Object.defineProperty(visualViewport,'height',{value:800,configurable:true});visualViewport.dispatchEvent(new Event('resize'))"); ok('and back down', abs(pg.evaluate("document.getElementById('sheet').getBoundingClientRect().bottom") - 800) <= 1)
    # list unavailable: the search works as before
    pg = page(b, AND); pg.route('**/songs.txt', lambda r: r.abort()); pg.click('#bNew'); pg.fill('#sq', 'hard as'); pg.wait_for_timeout(300)
    ok('no list -> plain search', not pg.is_visible('#sgs') and pg.is_visible('#srch .sbtn'))
    # English: international songs first
    pg = page(b, AND, 'en-US'); pg.click('#bNew'); pg.fill('#sq', 'stand by'); pg.wait_for_timeout(300); ok('english works', 'Stand by Me' in pg.inner_text('#sgs'))
    b.close()
print(f'{n - len(fails)}/{n}'); sys.exit(1 if fails else 0)
