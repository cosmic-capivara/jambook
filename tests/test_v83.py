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
    if seen: pg.add_init_script("localStorage.setItem('jb.onb','1');localStorage.setItem('jb.inst','1')")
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
        ok(u + ': cover on open, with the footer', all(x in t for x in ('Jambook', 'Começar', 'Dúvidas', 'Feedback', 'Apoie o desenvolvedor')))
        ok(u + ': cover covers everything', pg.evaluate("[[10,10],[195,60],[380,770],[60,750]].every(([x,y])=>document.elementFromPoint(x,y).closest('#cover'))"))
        pg.tap('[data-c=fb]'); pg.wait_for_timeout(500); ok(u + ': feedback opens over the cover', pg.is_visible('#fbM') and pg.evaluate("!!document.elementFromPoint(195,600).closest('#sheet')"))
        pg.tap('#sheet .cancel'); pg.wait_for_timeout(300); ok(u + ': back on the cover', pg.is_visible('#cvGo'))
        pg.tap('[data-c=sup]'); pg.wait_for_timeout(400); ok(u + ': support opens', pg.is_visible('.kofi')); pg.tap('#sheet .cancel'); pg.wait_for_timeout(200)
        pg.tap('#cvGo'); pg.wait_for_timeout(500); ok(u + ': Começar opens the library', not pg.query_selector('#cover') and pg.is_visible('#list li.it'))
        pg.reload(); pg.wait_for_timeout(400); ok(u + ': no cover on a reload', not pg.query_selector('#cover')); ok(u + ': no errors', not pg.errs)
    pg = page(b); pg.tap('[data-c=help]'); pg.wait_for_timeout(500); ok('Dúvidas goes to Ajuda', pg.is_visible('#vHelp') and not pg.query_selector('#cover'))
    pg = page(b, init="localStorage.setItem('jb.pend',JSON.stringify([Date.now(),'asa']))"); ok('no cover when coming back from the search', not pg.query_selector('#cover'))
    pg = page(b, url='#add=' + 'G%20%20C%0ALinha%20um%0AD%20%20G%0ALinha%20dois%0A' * 6); ok('no cover with a shared song', not pg.query_selector('#cover'))
    pg = page(b, seen=False); ok('first time: cover first, tour not yet', pg.is_visible('#cvGo') and not pg.query_selector('#onb'))
    pg.tap('#cvGo'); pg.wait_for_timeout(500); ok('first time: tour after Começar', pg.is_visible('#onb'))
    pg = page(b, locale='fr-FR'); t = pg.inner_text('#cover'); ok('cover translated', 'Commencer' in t and 'Começar' not in t and 'Dúvidas' not in t)
    # library end, help
    pg = page(b, IOS, NOCOV, state={'songs': songs(14), 'lists': [{'id': 'L', 'n': 'Show', 'ids': [f's{i}' for i in range(14)]}], 'vl': 'L'})
    t = pg.inner_text('#vLib'); ok('list ends clean', not any(x in t for x in ('Segure uma', 'Backup', 'Sugestões', 'Apoie')))
    pg.tap('#tabs [data-v=vHelp]'); pg.wait_for_timeout(400); t = pg.inner_text('#vHelp')
    ok('help: no version, no "cifra errada" note, has backup', 'v8' not in t and 'saiu errada' not in t and 'Backup das músicas' in t and not pg.is_visible('#bkDl'))
    pg.tap('#bkD summary'); pg.wait_for_timeout(300); ok('backup opens', pg.is_visible('#bkDl') and len(json.loads(pg.input_value('#bk'))['songs']) == 14)
    with pg.expect_download() as d: pg.tap('#bkDl')
    bk = open(d.value.path(), encoding='utf-8').read(); ok('backup downloads', len(json.loads(bk)['songs']) == 14)
    pg.evaluate("localStorage['cifras.v1']=JSON.stringify({songs:[],lists:[],v83:1})"); pg.reload(); pg.wait_for_timeout(400); pg.tap('#tabs [data-v=vHelp]'); pg.tap('#bkD summary')
    pg.set_input_files('#bkFile', {'name': 'b.json', 'mimeType': 'application/json', 'buffer': bk.encode()}); pg.wait_for_timeout(400)
    ok('backup restores', '14' in pg.inner_text('#bkMsg') and pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.length") == 14)
    ok('no auto speed in Ajustes', (pg.tap('#bSet'), pg.wait_for_timeout(300), 'Rolagem' not in pg.inner_text('#sheet') and 'automática' not in pg.inner_text('#sheet'))[2]); ok('library/help: no errors', not pg.errs)
    # scroll speed
    S = songs(4); S[0]['sp'] = 2; S[1]['sp'] = 2; S[1]['sm'] = 1.5; S[2]['sp'] = 9; S[3]['x'] = 'BPM: 200\n' + SONG
    pg = page(b, AND, NOCOV, state={'songs': S, 'lists': []}); sp = []
    for i in range(4): pg.tap(f'#list button[data-id=s{i}]'); pg.wait_for_timeout(300); sp.append(int(pg.inner_text('#spdV'))); pg.evaluate("document.getElementById('bLib').click()"); pg.wait_for_timeout(300)
    st = pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs"); ok(f'speeds: default 5, adjusted one converted, chosen kept, BPM ignored {sp}', sp[0] == 5 and sp[1] > 5 and st[1]['sp'] == sp[1] and 'sm' not in st[1] and sp[2] == 9 and sp[3] == 5)
    pg.tap('#list button[data-id=s0]'); pg.wait_for_timeout(300); pg.tap('#sUp'); pg.tap('#fUp'); pg.tap('#play'); pg.wait_for_timeout(900)
    ok('+ is remembered and font does not change it', pg.inner_text('#spdV') == '6' and pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs[0].sp") == 6 and pg.evaluate('scrollY') > 5)
    pg.reload(); pg.wait_for_timeout(400); pg.tap('#list button[data-id=s0]'); pg.wait_for_timeout(300); ok('speed kept after reopening', pg.inner_text('#spdV') == '6'); ok('speed: no errors', not pg.errs)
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
