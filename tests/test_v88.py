# v88: one look for fields/buttons/texts, clearer report form, tab-only sheets (glued halves, "x4", "Com letra"). All text is invented.
import os, json, sys
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/'); SHOTS = os.environ.get('SHOTS'); fails = []
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Mobile/15E148 Safari/604.1'
AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
def ok(n, v):
    print('OK' if v else 'FAIL', n)
    if not v: fails.append(n)
S6 = 'eBGDAE'
wide = lambda f: ''.join(f'{s}|{f(s)}\n' for s in S6)
A = wide(lambda s: ('--2-----0---' if s in 'GD' else '-' * 12) * 3 + '-------')            # 43 characters
REST = wide(lambda s: '-' * 17 + (' x4 ' if s == 'E' else '    '))                       # empty, only the repeat
MORE = wide(lambda s: ('7' if s == 'A' else '-') + '-' * 16 + '  ')                       # has a note
TAB = 'Tom: C\n\nIntro\n' + A + ' \n' + REST + '\n \nVerso 1\n' + A + ' \n' + MORE + '\n \nSolo\n' + A
GOOD = 'Tom: G\n\n[Verso]\n' + ''.join(f'G          C\n   Linha inventada {i}\nD          G\n   Outra linha {i}\n' for i in range(5))
N = lambda t, a, x: f'{t}\n{a}\n\n{x}'
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    def page(ua=IOS, theme='dark', w=390, locale='pt-BR'):
        c = b.new_context(user_agent=ua, viewport={'width': w, 'height': 844}, locale=locale, timezone_id='America/Sao_Paulo' if locale == 'pt-BR' else 'Europe/Berlin', color_scheme=theme, has_touch=True, is_mobile=True, service_workers='block')
        c.route(lambda u: not u.startswith(BASE), lambda r: r.fulfill(body='x', content_type='text/html'))
        st = {'songs': [{'id': 'a', 't': 'Barco de Papel', 'a': 'Trio', 'x': GOOD, 'tr': 0}, {'id': 'r', 't': 'Tablada', 'a': 'Trio', 'x': TAB, 'tr': 0}], 'lists': [], 'vl': 'all', 'v83': 1}
        c.add_init_script("sessionStorage.setItem('jb.cov','1');for(const k of['jb.inst','jb.onb','jb.nfb','jb.nsup'])localStorage.setItem(k,'1');if(!localStorage['cifras.v1'])localStorage['cifras.v1']=" + json.dumps(json.dumps(st)))
        pg = c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.goto(BASE); pg.wait_for_timeout(500); return pg
    # contrast between the border of a field and the sheet behind it, sizes, nothing past the screen
    LOOK = '''()=>{const cv=document.createElement('canvas').getContext('2d',{willReadFrequently:true}),rgb=c=>{cv.clearRect(0,0,1,1);cv.fillStyle=c;cv.fillRect(0,0,1,1);return[...cv.getImageData(0,0,1,1).data].slice(0,3)},
      L=c=>{const v=rgb(c).map(x=>{x/=255;return x<=.03928?x/12.92:((x+.055)/1.055)**2.4});return .2126*v[0]+.7152*v[1]+.0722*v[2]},cr=(a,b)=>{const x=L(a),y=L(b);return(Math.max(x,y)+.05)/(Math.min(x,y)+.05)};
      document.activeElement&&document.activeElement.blur();const sh=document.getElementById('sheet'),R=sh.hidden?document.querySelector('.view.on'):sh,bg=getComputedStyle(sh.hidden?document.body:sh).backgroundColor,F=[],B=[];let over=0;
      for(const e of R.querySelectorAll('input:not([type=checkbox],[type=range],[type=file],[type=hidden]),textarea,select')){if(!e.offsetWidth||e.closest('.kc'))continue;const c=getComputedStyle(e);F.push([e.id,cr(c.borderTopColor,bg),e.offsetHeight,c.borderRadius,c.fontSize])}
      for(const e of R.querySelectorAll('.big,.cancel,.many,.alt4>*,.fq2 button,.sbtn')){if(!e.offsetWidth)continue;const c=getComputedStyle(e);B.push([e.id||e.className,e.offsetHeight,c.borderRadius])}
      for(const e of R.querySelectorAll('button,input,textarea,select,label')){const r=e.getBoundingClientRect();if(r.width&&(r.right>innerWidth+.5||r.left<-.5||e.tagName==='BUTTON'&&!e.matches('.more')&&e.scrollWidth>e.clientWidth+1))over++}
      return{F,B,over}}'''
    def look(pg, n):
        pg.wait_for_timeout(700); r = pg.evaluate(LOOK)
        if SHOTS: pg.screenshot(path=f'{SHOTS}/{n}.png')
        bad = [f for f in r['F'] if f[1] < 2.8 or f[2] < 52 or f[3] != '14px' or (f[4] != '16px' and f[0] != 'fX')] + [x for x in r['B'] if x[1] != 52 or x[2] != '14px']
        ok(f'{n}: fields visible, one size for fields and buttons' + (f' {bad}' if bad else ''), not bad and (r['F'] or r['B'])); ok(f'{n}: fits the screen', not r['over'])
    for theme, w, loc in (('dark', 390, 'pt-BR'), ('light', 360, 'pt-BR'), ('dark', 360, 'de-DE')):
        g = f'{theme}-{w}-{loc[:2]}'; pg = page(theme=theme, w=w, locale=loc)
        look(pg, g + '-library')
        pg.tap('li:has([data-id=a]) .more'); pg.tap('#sheet [data-a=fb]'); look(pg, g + '-report')
        ok(g + ': the report asks what is wrong over the box', pg.evaluate("(()=>{const l=document.querySelector('label[for=fbM]').getBoundingClientRect(),m=document.getElementById('fbM').getBoundingClientRect();return l.height>0&&l.bottom<=m.top+1})()") and pg.is_checked('#fbX'))
        pg.tap('#fbM'); pg.wait_for_timeout(200); ok(g + ': the box in use is marked', pg.evaluate("getComputedStyle(document.getElementById('fbM')).borderColor!==getComputedStyle(document.getElementById('fbC')).borderColor"))
        pg.tap('#sheet .cancel'); pg.tap('#bNew'); look(pg, g + '-new')
        pg.tap('#sheet [data-a=many]'); look(pg, g + '-list'); pg.fill('#fqT', 'Mar Alto\nRio Fundo'); pg.tap('#fqG'); look(pg, g + '-next'); pg.tap('#sheet .cancel')
        pg.tap('#bNew'); pg.tap('#sheet [data-a=manual]'); look(pg, g + '-write'); ok(g + ': no errors', not pg.errs)
    # tab-only sheet: halves glued, "x4" as a mark, no empty tab
    pg = page(); pg.tap('#list [data-id=r]'); pg.wait_for_timeout(600); x = pg.inner_text('#song')
    ok('tab: the empty half is gone and its x4 stays as a mark', pg.locator('#song .tbx').all_inner_texts() == ['x4'] and all(any(c.isdigit() for c in q) for q in pg.locator('#song .tbk:nth-of-type(1) pre').all_inner_texts()))
    ok('tab: three tabs, a second half with notes is kept', pg.locator('#song .tbk').count() == 3 and '7' in x)
    ok('tab: "Com letra" shows, only in this song', pg.is_visible('#pLy')); pg.tap('#bLib'); pg.wait_for_timeout(300); pg.tap('#list [data-id=a]'); pg.wait_for_timeout(300); ok('normal song: no "Com letra"', not pg.is_visible('#pLy') and pg.is_visible('#pTn'))
    if SHOTS: pg.tap('#bLib'); pg.tap('#list [data-id=r]'); pg.wait_for_timeout(700); pg.screenshot(path=f'{SHOTS}/tab.png')
    pg = page(locale='en-US'); pg.tap('#list [data-id=r]'); pg.wait_for_timeout(300)
    ok('outside Brazil: no "Com letra"', not pg.is_visible('#pLy') or pg.evaluate("Intl.DateTimeFormat().resolvedOptions().timeZone") == 'America/Sao_Paulo')
    # the trip: a sheet with chords over the lyrics takes the place, another tab does not (and says so)
    for good in (True, False):
        pg = page(ua=AND); hits = []; pg.context.route('**/simplificada.html', lambda r: (hits.append(r.request.url), r.fulfill(body='x', content_type='text/html')))
        pg.tap('#list [data-id=r]'); pg.wait_for_timeout(300); pg.tap('#pLy'); pg.wait_for_timeout(700); pg.goto(BASE); pg.wait_for_timeout(1300)
        ok('Com letra: goes to the song page, one button on the way back', len(hits) == 1 and '/trio/tablada/' in hits[0] and 'Tablada' in pg.inner_text('#sheet'))
        pg.evaluate('t=>takeText(t)', N('Tablada', 'Trio', GOOD.replace('Outra', 'Certa') if good else TAB.replace('Solo', 'Final'))); pg.wait_for_timeout(500)
        so = pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.filter(s=>s.t==='Tablada')")
        ok('with lyrics: replaced, still one song' if good else 'another tab: keeps the old one and says it', len(so) == 1 and ('Linha inventada' in so[0]['x']) == good and pg.is_visible('#vPlay') and pg.is_visible('#pLy') != good and (good or 'não tem letra' in pg.inner_text('#toast')))
    # in the middle of a song list
    pg = page(ua=AND); pg.context.route('**/simplificada.html', lambda r: r.fulfill(body='x', content_type='text/html'))
    def start(): pg.tap('#bNew'); pg.tap('#sheet [data-a=many]'); pg.wait_for_timeout(200); pg.fill('#fqT', 'Riacho - Trio\nMar Alto - Trio'); pg.tap('#fqG'); pg.wait_for_timeout(200); pg.tap('#fqG'); pg.wait_for_timeout(300); pg.bring_to_front(); pg.evaluate('t=>takeText(t)', N('Riacho', 'Trio', TAB.replace('Solo', 'Riacho solo'))); pg.wait_for_timeout(500)
    start(); ok('list: a tab-only song offers the version with lyrics', pg.is_visible('#simG')); pg.tap('#simX'); pg.wait_for_timeout(300); ok('list: "Abrir assim mesmo" goes on to the next name', 'Mar Alto' in pg.inner_text('#sheet') and pg.is_visible('#fqG'))
    pg = page(ua=AND); pg.context.route('**/simplificada.html', lambda r: r.fulfill(body='x', content_type='text/html')); start(); pg.tap('#simG'); pg.wait_for_timeout(700); pg.goto(BASE); pg.wait_for_timeout(1300)
    pg.evaluate('t=>takeText(t)', N('Riacho', 'Trio', GOOD.replace('Outra', 'Certa'))); pg.wait_for_timeout(500); so = pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.filter(s=>s.t==='Riacho')")
    ok('list: back with the lyrics → replaced and on to the next name', len(so) == 1 and 'Linha inventada' in so[0]['x'] and 'Mar Alto' in pg.inner_text('#sheet') and pg.is_visible('#fqG')); ok('no errors', not pg.errs)
sys.exit(1 if fails else 0)
