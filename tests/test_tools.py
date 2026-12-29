# Tabs, help, tuner (fake microphone), metronome, iPhone haptic labels, photo import, song cleaning (v78)
import os, re, struct, math, wave, tempfile
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/')
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1'
AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36'
INIT = "try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c')}catch(e){}"
RIFFS = 'Tom: G\n\n\u200bAfinação: D A D G B E\n\n\u200b[Intro]\n\n\u200b[Passagem]\n\n   G5 A5 D5\nE|--------------|\nD|-5--7--0------|\nA|-5--7--0------|\nE|-5--7--0------|\n\n\u200b[Riff 1]\n\n[Parte 1 de 2]\n\n   E5    D5 E5\nE|--------------|\nD|-2--2--0--2---|\nA|-2--2--0--2---|\nE|-2--2--0--2---|\n \nE|      \nB|      \nG|      \nD| (2x) \nA|      \nE|      \n\n \n[Parte 2 de 2]\n\n   G5    C5\nE|--------------|\nD|-5--5---------|\nA|-5--5--3--3---|\nE|-5--5--3--3---|\n\n\u200b[Primeira Parte]\n\n\u200b(Riff 1)\n\n\u200bPoeira subindo na estrada de barro\n\u200bRádio no talo e chapéu na cabeça\n\u200bEla me disse: vem comigo agora\n\u200bCaminhão velho roncando na serra\n\n\u200b[Refrão]\n\n\u200b[Riff 2]\n\n   D5       F5\nE|-----------\nD|-0--0--3---\nA|-0--0--3| --\nE|-0--0--3---\n \nE||      \nB||      \nG||      \nD|| (4x) \nA|7-|    \nE||      \n\n\u200bVem com a gente dançar\n\u200bVem correndo pra cá\n\n\u200b[Primeira Parte com Variação na \nLetra]\n\n\u200b(Riff 1)\n\n\u200bBarro no sapato novo\n\u200bSol batendo no varal\n\n\u200b[Solo]\n\n[Parte 1 de 1]\n\n     H.A.  .\nE|-----------\nB|-12--13----\n\n\u200b[Refrão]\n\n\u200b(Riff 2)\n\n\u200bVem com a gente dançar'
def ok(n, c): print(('OK ' if c else 'FAIL ') + n)
def string(path, f, sec=6, sr=48000):
    # plucked-string-like tone: harmonics stronger than the fundamental, decaying, repeated every 2 s
    w = wave.open(path, 'wb'); w.setparams((1, 2, sr, 0, 'NONE', '')); A = [.5, 1, .7, .5, .3, .2]; b = bytearray()
    for i in range(sec * sr):
        t = i / sr; e = math.exp(-1.2 * (t % 2)); b += struct.pack('<h', int(5500 * e * sum(a * math.sin(2 * math.pi * f * (k + 1) * t) for k, a in enumerate(A))))
    w.writeframes(bytes(b)); w.close()
def page(b, ua=IOS, **k):
    c = b.new_context(viewport={'width': 390, 'height': 780}, user_agent=ua, locale=k.pop('locale', 'pt-BR'), has_touch=True, **k); c.add_init_script(INIT)
    pg = c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e))); pg.route(re.compile(r'fonts\.g'), lambda r: r.abort())
    pg.goto(BASE); pg.wait_for_timeout(500); return pg
with sync_playwright() as p:
    kw = dict(executable_path=os.environ.get('CHROME') or None)
    P = os.environ.get('PART', '')  # three parts that do not depend on each other: PART=1, 2 or 3 runs one
    if P in ('', '1'):
        b = p.chromium.launch(**kw)
        for ua, tag in ((IOS, 'ios'), (AND, 'and')):
            pg = page(b, ua)
            pg.tap('#tabs [data-v=vHelp]'); ok(tag + ' help tab', pg.is_visible('#vHelp') and pg.is_visible('#tabs') and pg.locator('#vHelp a[href*="cosmic-capivara"]').count() == 1)
            for h, sel in (('fb', '#fbM'), ('sup', '#sheet .kofi'), ('inst', '#tut'), ('add', '#sheet .seg')):
                pg.tap(f'[data-h={h}]'); pg.wait_for_timeout(200); ok(f'{tag} help -> {h}', pg.is_visible(sel)); pg.evaluate('closeSheet()')
            pg.tap('[data-h=add]'); n = []
            for w in ('web', 'share', 'file') if tag == 'ios' else ('web', 'file'):
                pg.tap(f'#sheet [data-w={w}]'); k = 1
                while pg.is_enabled('.tnx'): pg.tap('.tnx'); k += 1
                n.append(k); ok(f'{tag} tutorial {w} ends on Pronto', 'Pronto' in pg.inner_text('.tcap') and not re.search('cifraclub|cifra club|ultimate', pg.inner_text('#sheet'), re.I))
            pg.tap('#ahGo'); ok(tag + ' tutorial -> add sheet with camera', pg.locator('#camIn[capture=environment]').count() == 1); pg.evaluate('closeSheet()')
            pg.go_back(); pg.wait_for_timeout(300); ok(tag + ' back -> library', pg.is_visible('#vLib'))
            # metronome in a song: remembers the tempo, keeps running with the sheet closed, stops on the button
            pg.tap('button[data-id=exemplo]'); pg.wait_for_timeout(300); ok(tag + ' no tabs in a song', not pg.is_visible('#tabs'))
            pg.tap('#pMt'); pg.tap('.mbpm [data-d="1"]'); pg.tap('.metro .tbig'); pg.wait_for_timeout(900)
            ok(tag + ' metronome beats', pg.locator('.mdots i.on').count() == 1); pg.evaluate('closeSheet()')
            ok(tag + ' keeps going, shown in the song', '101 BPM' in pg.inner_text('#pMt')); pg.tap('#pMt'); pg.tap('.metro .tbig'); ok(tag + ' stops', 'BPM' not in pg.inner_text('#pMt'))
            ok(tag + ' tempo saved in the song', pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs[0].bpm") == 101); pg.evaluate('closeSheet()')
            if tag == 'ios':
                sw = lambda: pg.evaluate("document.getElementById('hzI').checked"); a = sw(); pg.tap('#tUp'); x = sw(); pg.tap('#tUp')
                ok('ios real tap flips the haptic switch', a != x and sw() == a); ok('ios one action per tap', pg.inner_text('#key') == 'A')
                pg.tap('#bLib'); pg.wait_for_timeout(300); pg.tap('#bNew'); pg.wait_for_timeout(300); pg.tap('#moreA'); a = sw(); pg.tap('#sheet [data-a=pdf]'); ok('ios haptic when the tap redraws the sheet', sw() != a and pg.is_visible('#sheet [data-a=add]'))
                ok('ios every button has its label', pg.evaluate("[...document.querySelectorAll('button:not([type=submit])')].every(b=>b.querySelectorAll(':scope>.hzl').length===1)"))
                pg.evaluate('closeSheet()'); pg.fill('#q', 'caf'); pg.tap('#list .more'); ok('ios ... menu opens once', pg.is_visible('#sheet [data-a=edit]'))
            else: ok('android has no labels', pg.locator('.hzl').count() == 0)
            ok(tag + ' errors: ' + str(pg.errs), not pg.errs)
        # iPhone install guide follows the Safari version
        for v, n, first in (('27.3', 6, '≡'), ('26.4', 5, '•••'), ('18.0', 4, 'Compartilhar')):
            pg = page(b, IOS.replace('Version/18.0', 'Version/' + v)); pg.tap('#tabs [data-v=vHelp]'); pg.tap('[data-h=inst]')
            ok(f'install guide Safari {v}', pg.locator('.tsl').count() == n and first in pg.inner_text('.tcap')); ok(f'errors: {pg.errs}', not pg.errs)
        # tap tempo finds the BPM without starting the sound
        pg = page(b); pg.tap('#tabs [data-v=vMetro]')
        for _ in range(5): pg.evaluate("document.querySelector('.mtap').click()"); pg.wait_for_timeout(500)
        v = int(pg.inner_text('.mv')); ok(f'tap tempo ~120 ({v}), not started', 105 <= v <= 125 and 'Iniciar' in pg.inner_text('.tbig') and 'BPM' in pg.inner_text('.mtap'))
        pg.wait_for_timeout(2400); ok('tap button resets', 'Descobrir' in pg.inner_text('.mtap'))
        # "Problema" in the general form can carry a song
        pg.evaluate("takeText('CNP|Lua de Barro|Banda Exemplo\\nG      D\\nPoeira na estrada\\nEm     C\\nVento no quintal')"); pg.wait_for_timeout(400); sent = []
        pg.route('**/api/feedback', lambda r: (sent.append(r.request.post_data_json), r.fulfill(json={'ok': True}))); pg.evaluate('feedback()')
        ok('feedback: no song picker for ideas', not pg.is_visible('#fbS')); pg.tap('[data-k=bug]'); pg.select_option('#fbS', index=1); pg.fill('#fbM', 'veio lixo'); pg.tap('#fbGo'); pg.wait_for_timeout(400)
        ok('feedback: song text goes along', bool(sent) and sent[0]['k'] == 'cifra' and sent[0]['song']['t'] == 'Lua de Barro' and 'Poeira' in sent[0]['song']['x'])
        # cleaning: riff-heavy sheets (Android UA: Chromium hangs on the iPhone's x-safari-https address)
        pg = page(b, AND)
        pg.route(re.compile('cifraclub|duckduckgo'), lambda r: r.fulfill(status=204))  # the trip to the simplified version is tested below
        X = 'Tom: D\nAfinação: D A D G B E\n\n[Intro] D5  F5  G5\n\n[Riff 1]\n\nD|--0-0-0--3-3-3--|\nA|--0-0-0--3-3-3--|\n   PM - - - - |   PM - - |\n\n[Primeira Parte]\n\nD5              F5\nPoeira subindo na estrada de barro\nG5              D5\nRádio no talo e chapéu na cabeça\n\nRiff 2 (2x)\n\nG:——7——7——5——|\nD:——5——5——3——|\n\n[Refrão] (2x)\n\nN.C.\nVem com a gente\nD5    F5    G5\nVem correndo pra cá\n\nSolo 2 (a outra guitarra repete o tema)\n\nObs: afine a sexta corda em D\n\nVerso 2 (2x):\nD5        F5\nBarro no sapato\nG5        D5\nSol no varal'
        pg.evaluate("x=>takeText('CNP|Estrada de Barro|Banda Exemplo\\n'+x)", X); pg.wait_for_timeout(500); t = pg.inner_text('#song')
        ok('cleaning: no palm-mute rulers, tabs, N.C., notes, empty riffs', not re.search(r'PM|N\.C|Obs|Riff|Solo|——|\|', t))
        ok('cleaning: repeats kept in section names', [x.strip() for x in pg.eval_on_selector_all('#song .sec', 'e=>e.map(x=>x.textContent)')] == ['Intro', 'Primeira Parte', 'Refrão (2x)', 'Verso 2 (2x)'])
        ok('cleaning: lyrics kept', all(x in pg.evaluate("[...document.querySelectorAll('#song .ln')].map(l=>{l=l.cloneNode(true);l.querySelectorAll('i').forEach(i=>i.remove());return l.textContent}).join('\\n')") for x in ('Vem com a gente', 'Vem correndo pra cá', 'Sol no varal', 'Rádio no talo')))
        # a song built on riffs (nested headers, chords only over the tabs, "(Riff 1)" calls)
        pg.evaluate("x=>takeText('CNP|Serra Velha|Banda Exemplo\\n'+x)", RIFFS); pg.wait_for_timeout(500)
        got = pg.evaluate("[...document.querySelectorAll('#song .sec,#song .ln')].map(e=>e.classList.contains('sec')?'['+e.textContent+']':e.textContent)")
        want = ['[Intro]', 'G5 A5 D5', '[Riff 1]', 'E5 D5 E5 (2x)', 'G5 C5', '[Primeira Parte]', 'E5 D5 E5 (2x)', 'G5 C5', 'Poeira subindo na estrada de barro', 'Rádio no talo e chapéu na cabeça', 'Ela me disse: vem comigo agora', 'Caminhão velho roncando na serra',
                '[Refrão]', 'D5 F5 (4x)', 'Vem com a gente dançar', 'Vem correndo pra cá', '[Primeira Parte com Variação na Letra]', 'E5 D5 E5 (2x)', 'G5 C5', 'Barro no sapato novo', 'Sol batendo no varal', '[Refrão]', 'D5 F5 (4x)', 'Vem com a gente dançar']
        ok('riff song: sections, riff chords and lyrics' + ('' if got == want else ' ' + str(got)), got == want); ok('tuning found after a zero-width space', 'D A D G B E' in pg.inner_text('#pA'))
        if pg.is_visible('#simX'): pg.tap('#simX')
        ok('special tuning shown and picked in the tuner', 'D A D G B E' in pg.inner_text('#pA')); pg.tap('#pTn'); pg.wait_for_timeout(200); ok('tuner opens in Drop D', pg.get_attribute('[data-tk=drop]', 'aria-pressed') == 'true')
        # photo of a sheet: read on the device, then the name is confirmed. Grey, uneven paper (a fixed threshold turned it black)
        q = b.new_page(viewport={'width': 720, 'height': 560}); q.set_content('<body style="margin:0;background:linear-gradient(120deg,#c9c5bd,#7f7b75);font:22px/1.45 monospace;padding:40px;white-space:pre;color:#111"><b style="font:700 40px Arial">Lua na Estrada</b>\n\nG               D/F#\nSol na janela, café no fogão\nEm              C\nCorda nova esperando a canção\nG               D/F#\nPé batendo devagar no chão</body>')
        f = tempfile.mkdtemp() + '/IMG_0001.png'; q.screenshot(path=f); pg = page(b); pg.tap('#bNew'); pg.set_input_files('#camIn', f); pg.wait_for_selector('#nmf', timeout=60000)
        ok('photo: name to confirm = ' + pg.input_value('#nmT'), 'Lua' in pg.input_value('#nmT')); pg.tap('#nmf button'); pg.wait_for_timeout(500); t = pg.inner_text('#song')
        ok('photo: chords and lyrics read: ' + t.replace('\n', ' / '), 'D/F#' in t and 'janela' in t and 'Em' in t)
        b.close()
    if P in ('', '2'):
        # riff song -> the simplified version opens by itself; a better sheet replaces it, anything else keeps it
        b = p.chromium.launch(**kw); GOOD = 'Barro Velho\nBanda Exemplo\n\nTom: G\nCapotraste: 3ª casa\n\n\u200b[Primeira Parte]\n\n\u200bG          D\n\u200bPoeira subindo na estrada\n\u200bEm         C\n\u200bRádio no talo e chapéu\n\u200bG          D\n\u200bCaminhão velho na serra\n\u200bEm         C\n\u200bVem comigo agora\n'
        HEAD = 'Barro Velho\nBanda Exemplo\n\n'; ORG = BASE.rstrip('/')
        for ua, tag in ((IOS, 'ios'), (AND, 'and')):
            pg = page(b, ua); u = pg.evaluate("[simpleUrl({t:'Cedo Ou Tarde',a:'NX Zero'}),simpleUrl({t:'Só Mais Uma',a:'Trio Canção'}),simpleUrl({t:'Mar e Sol',a:'Banda'}),simpleUrl({t:'Mar (Ao Vivo)',a:'Banda'}),simpleUrl({t:'Mar',a:''}),simpleUrl({t:'Longe Demais',a:'Trio Barro Jr.'}),simpleUrl({t:'Hard As A Sea',a:'AB/CD'})]")
            pre = 'x-safari-https:' if tag == 'ios' else 'https:'
            ok(tag + ' simplified address', u[0] == pre + '//www.cifraclub.com.br/nx-zero/cedo-ou-tarde/simplificada.html' and u[1].endswith('/trio-cancao/so-mais-uma/simplificada.html') and all(x.startswith(pre + '//duckduckgo.com/?q=%5C') and 'simplificada' in x for x in u[2:5]) and u[5].endswith('/trio-barro-jr/longe-demais/simplificada.html') and u[6].endswith('/ab-cd/hard-as-sea/simplificada.html'))
        def trip(second, perm, first=None):
            first = first or HEAD + RIFFS; pg = page(b, AND); hits = []
            pg.context.route('**/simplificada.html', lambda r: (hits.append(r.request.url), r.fulfill(body='<h1>site</h1>', content_type='text/html')))
            if perm: pg.context.grant_permissions(['clipboard-read', 'clipboard-write'], origin=ORG)
            pg.evaluate("x=>{localStorage.setItem('jb.pend',JSON.stringify([Date.now(),'barro velho']))}", None)
            if perm: pg.evaluate('t=>navigator.clipboard.writeText(t)', first); pg.reload()
            else: pg.reload(); pg.wait_for_timeout(900); pg.tap('#sheet [data-a=paste]') if pg.is_visible('#sheet [data-a=paste]') else None; pg.wait_for_timeout(300); pg.evaluate('x=>takeText(x)', first)
            pg.wait_for_selector('#simG', timeout=8000); pg.tap('#simG'); pg.wait_for_url('**/simplificada.html', timeout=8000); n = len(hits)
            if perm and second: pg2 = pg.context.new_page(); pg2.goto(BASE + 'manifest.webmanifest'); pg2.evaluate('t=>navigator.clipboard.writeText(t)', second); pg2.close()
            pg.goto(BASE); pg.wait_for_timeout(1500); return pg, hits, n
        pg, hits, n = trip(GOOD, True); so = pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.filter(s=>s.id!=='exemplo')")
        ok('riff song opens the simplified one once', n == 1 and hits[0].endswith('/banda-exemplo/barro-velho/simplificada.html'))
        ok('better sheet takes its place, no question asked', len(so) == 1 and 'Caminhão' in so[0]['x'] and 'Riff' not in so[0]['x'] and pg.is_visible('#vPlay') and not pg.is_visible('#sheet') and 'Capo 3' in pg.inner_text('#pA'))
        pg, hits, n = trip('', True); so = pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.filter(s=>s.id!=='exemplo')")
        ok('no simplified version: riff sheet stays and opens, no second trip', len(so) == 1 and 'Riff 1' in so[0]['x'] and pg.is_visible('#vPlay') and not pg.is_visible('#sheet') and len(hits) == 1)
        TAB = 'E|-----------|\nB|-----------|\nG|-----------|\nD|-4--2--4---|\nA|-2--2--2---|\nE|----0------|\n'
        pg, hits, n = trip(GOOD, True, HEAD + '[Intro]\n\n[Guitarra 1]\n\n' + TAB + '\n[Verso]\n\n' + TAB + '\nPoeira na estrada velha\nRádio no talo e chapéu\nCaminhão na serra\nVem comigo agora\n'); so = pg.evaluate("JSON.parse(localStorage['cifras.v1']).songs.filter(s=>s.id!=='exemplo')")
        ok('tab-only sheet (no chord names) also goes for the simplified one', n == 1 and len(so) == 1 and 'Capotraste' in so[0]['x'] and pg.is_visible('#vPlay') and not pg.is_visible('#sheet'))
        pg, hits, n = trip('', False); ok('without clipboard permission: one button + open mine', pg.is_visible('#spO') and 'Colar versão simplificada' in pg.inner_text('#sheet')); pg.tap('#spO'); pg.wait_for_timeout(300)
        ok('open mine -> riff sheet', pg.is_visible('#vPlay') and 'E5' in pg.inner_text('#song') and pg.evaluate("localStorage.getItem('jb.simp')") is None)
        pg = page(b, AND); pg.evaluate("localStorage.setItem('jb.pend',JSON.stringify([Date.now(),'barro velho']))"); pg.reload(); pg.wait_for_timeout(900); pg.evaluate('x=>takeText(x)', GOOD); pg.wait_for_timeout(600)
        ok('normal sheet: no notice', not pg.is_visible('#sheet'))
        ok('normal sheet: no trip', pg.url.startswith(BASE) and pg.is_visible('#vPlay'))
        # the notice asks: nothing opens by itself, "Abrir assim mesmo" keeps the riff sheet, the other button goes
        def notice(ua, txt):
            pg = page(b, ua); hits = []; pg.context.route('**/simplificada.html', lambda r: (hits.append(1), r.fulfill(body='x', content_type='text/html'))); pg.evaluate("localStorage.setItem('jb.pend',JSON.stringify([Date.now(),'barro velho']))"); pg.reload(); pg.wait_for_timeout(900)
            pg.evaluate('x=>takeText(x)', txt); pg.wait_for_timeout(500); return pg, hits
        for act in ('#simX', '#simG'):
            pg, hits = notice(AND, HEAD + RIFFS); pg.wait_for_timeout(5000 if act == '#simX' else 0)
            ok('notice waits for the person', 'quase só riff' in pg.inner_text('#sheet') and 'Abrir versão simplificada' in pg.inner_text('#sheet') and 'Abrir assim mesmo' in pg.inner_text('#sheet') and not hits and not pg.is_visible('#toast')); pg.tap(act); pg.wait_for_timeout(900)
            ok(act + (' keeps the riff sheet, no trip' if act == '#simX' else ' goes at once'), (not hits and pg.is_visible('#vPlay') and not pg.is_visible('#sheet')) if act == '#simX' else len(hits) == 1)
        # mostly-tab songs are never an empty page: the tab is shown, cut to the width of the screen
        row = lambda n, a: n + '|' + (a * 4 + '|') * 5 + '\n'
        LONG = row('E', '----') + row('B', '----') + row('G', '--4-') + row('D', '-12-') + row('A', '2---') + row('E', '---0')
        for nm, txt in (('tab only', '[Intro]\n\n' + LONG + '\n[Tab - Refrão]\n\n   E5        D5\n' + LONG), ('tab + lyrics', '[Intro]\n\n' + LONG + '\n[Verso]\n\n' + LONG + '\nPoeira na estrada velha\nRádio no talo e chapéu\nCaminhão na serra\nVem comigo agora\n')):
            pg, hits = notice(AND, HEAD + txt); pg.tap('#simX'); pg.wait_for_timeout(300)
            m = pg.evaluate("[...document.querySelectorAll('#song .tbk pre')].map(p=>[p.textContent,p.scrollWidth-p.clientWidth])"); J = [x[0].split('\n') for x in m]
            ok(nm + ' shows the tab, nothing cut off', len(m) >= 4 and all(x[1] <= 1 for x in m) and all(l[0] in 'EBGDA ' for x in J for l in x) and pg.evaluate("document.documentElement.scrollWidth<=innerWidth"))
            whole = ''.join(next(l for l in x if l.startswith('D|'))[2:] for x in J[:len(J) // 2]); ok(nm + ' no note lost', whole.count('12') == 20)
            ok(nm + ' sections and lyrics', ('Refrão' in pg.inner_text('#song') and 'D5' in pg.inner_text('#song')) if nm == 'tab only' else 'Caminhão' in pg.inner_text('#song'))
            k = len(m); [pg.tap('#fUp') for _ in range(6)]; ok(nm + ' bigger font still fits', pg.evaluate("[...document.querySelectorAll('#song .tbk pre')].every(p=>p.scrollWidth-p.clientWidth<=1)") and pg.evaluate("document.querySelectorAll('#song .tbk pre').length") >= k)
        b.close()
    if P in ('', '3'):
        # tuner with a fake microphone
        d = tempfile.mkdtemp()
        for f, note, want, uk in ((82.41, 'E', 'Afinada', 0), (107.5, 'A', 'Aperte', 0), (335.0, 'E', 'Afrouxe', 0), (73.42, 'D', 'Afinada', 'drop'), (440.0, 'A', 'Afinada', 'uke')):
            w = f'{d}/s{f}.wav'; string(w, f)
            b = p.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-audio-capture={w}', '--autoplay-policy=no-user-gesture-required'], **kw)
            pg = page(b, AND); pg.context.grant_permissions(['microphone'], origin=BASE.rstrip('/')); pg.tap('#tabs [data-v=vTune]')
            if uk: pg.tap(f'[data-tk={uk}]')
            got = []
            for _ in range(12): pg.wait_for_timeout(250); got.append((pg.inner_text('.tn').strip(), pg.inner_text('.ts').strip()))
            hit = sum(1 for a, s in got if a == note and want in s); ok(f'tuner {f} Hz -> {note} {want} ({hit}/12)', hit >= 7)
            if f == 82.41:
                pg.screenshot(path='/tmp/tuner.png'); pg.tap('#tabs [data-v=vLib]'); pg.wait_for_timeout(300); pg.tap('#tabs [data-v=vMetro]'); ok('metronome tab after tuner', pg.is_visible('.metro'))
            ok(f'tuner errors: {pg.errs}', not pg.errs); b.close()
