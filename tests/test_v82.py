# v82: × in the search boxes, setlist "next song" starts scrolling, rebuilt tuner (lock, chromatic, hold, accuracy).
import os, sys, math, struct, wave, tempfile, subprocess
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/')
IOS = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.0 Mobile/15E148 Safari/604.1'
AND = 'Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Mobile Safari/537.36'
kw = {'executable_path': os.environ['CHROME']} if os.environ.get('CHROME') else {}
fails = []; n = 0
def ok(name, v):
    global n; n += 1; print('OK' if v else 'FAIL', name)
    if not v: fails.append(name)
def page(b, ua=AND):
    c = b.new_context(user_agent=ua, viewport={'width': 390, 'height': 780}, locale='pt-BR', has_touch=True, is_mobile=True, service_workers='block')
    c.route(lambda u: not u.startswith(BASE), lambda r: r.fulfill(body='x', content_type='text/html'))
    pg = c.new_page(); pg.errs = []; pg.on('pageerror', lambda e: pg.errs.append(str(e)))
    pg.add_init_script("localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c');sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1')"); pg.goto(BASE); pg.wait_for_timeout(500); return pg
def pluck(path, f, sec=8, sr=48000, every=2.0, gain=5500, stop=99):
    w = wave.open(path, 'wb'); w.setparams((1, 2, sr, 0, 'NONE', '')); A = [.15, 1, .8, .6, .45, .3, .2]; out = bytearray()
    for i in range(sec * sr):
        t = i / sr; e = math.exp(-1.4 * (t % every)) if t < stop else 0; out += struct.pack('<h', int(gain * e * sum(a * math.sin(2 * math.pi * f * (k + 1) * math.sqrt(1 + .00012 * (k + 1) ** 2) * t) for k, a in enumerate(A))))
    w.writeframes(bytes(out)); w.close()
ok('pitch bench (synthetic plucks)', subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tuner_bench.js'), '--check']).returncode == 0)
SONG = "G  C\nLinha um aqui\nD  G\nLinha dois aqui\n" * 40
with sync_playwright() as p:
    b = p.chromium.launch(**kw)
    for ua in (IOS, AND):
        pg = page(b, ua); u = 'iPhone' if ua == IOS else 'Android'
        ok(u + ': no × while empty', not pg.is_visible('.qx[data-for=q]'))
        pg.fill('#q', 'tempo'); ok(u + ': × shows with text', pg.is_visible('.qx[data-for=q]'))
        pg.tap('.qx[data-for=q]'); pg.wait_for_timeout(150)
        ok(u + ': × clears the library box and the list', pg.input_value('#q') == '' and not pg.is_visible('.qx[data-for=q]') and pg.locator('#list li.sgl').count() == 0)
        r = pg.evaluate("(()=>{const i=document.getElementById('q').getBoundingClientRect(),x=document.querySelector('.qx[data-for=q]');x.hidden=false;const q=x.getBoundingClientRect();x.hidden=true;return [i.right-q.right,q.height,i.top<=q.top&&q.bottom<=i.bottom+1]})()")
        ok(u + f': × inside the box, 44px {r}', 0 <= r[0] <= 6 and r[1] >= 44 or r[2] and r[1] >= 40)
        pg.click('#bNew'); pg.wait_for_timeout(500); pg.fill('#sq', 'hard as'); pg.wait_for_timeout(200)
        ok(u + ': × in Nova música', pg.is_visible('.qx[data-for=sq]') and pg.is_visible('#sgs'))
        pg.tap('.qx[data-for=sq]'); pg.wait_for_timeout(200)
        ok(u + ': × clears the add box and the suggestions, sheet stays', pg.input_value('#sq') == '' and not pg.is_visible('#sgs') and pg.is_visible('#sheet') and pg.is_visible('#moreA'))
        ok(u + ': no errors', not pg.errs)
    # setlist: every song opens stopped, whether or not the previous one was scrolling (v85)
    pg = page(b)
    pg.evaluate("""x=>{const K='cifras.v1',S=JSON.parse(localStorage[K]||'{"songs":[],"lists":[]}');S.songs=S.songs||[];S.lists=S.lists||[];const ids=[];for(const t of ['Asa Um','Asa Dois','Asa Tres']){const id='s'+t.length+t.slice(-2);ids.push(id);S.songs.push({id,t,a:'Banda Exemplo',x})}S.lists.push({id:'L1',n:'Show',ids});S.vl='L1';localStorage[K]=JSON.stringify(S)}""", SONG)
    pg.reload(); pg.wait_for_timeout(600); pg.locator('#list button[data-id]', has_text='Asa Um').first.click(); pg.wait_for_timeout(500)
    ok('first song opens stopped', 'Rolar' in pg.inner_text('#play'))
    stopped = lambda t: pg.inner_text('#pT') == t and 'Rolar' in pg.inner_text('#play') and pg.evaluate('scrollY') == 0
    def roll():
        pg.tap('#play'); pg.wait_for_timeout(700); return 'Pausar' in pg.inner_text('#play') and pg.evaluate('scrollY') > 0
    pg.tap('#pNext'); pg.wait_for_timeout(1500); ok('Próxima › while stopped: next song opens stopped', stopped('Asa Dois'))
    ok('the play button starts it', roll())
    pg.evaluate("document.getElementById('nextEnd').click()"); pg.wait_for_timeout(1500); ok('"Próxima música" while scrolling: opens stopped at the top', stopped('Asa Tres'))
    ok('scrolling again', roll()); pg.evaluate("document.getElementById('pPrev').click()"); pg.wait_for_timeout(1500); ok('going back while scrolling: opens stopped', stopped('Asa Dois'))
    ok('scrolling once more', roll()); pg.evaluate("document.getElementById('pNext').click()"); pg.wait_for_timeout(1500); ok('Próxima › while scrolling: opens stopped', stopped('Asa Tres'))
    pg.tap('#pPrev'); pg.wait_for_timeout(500); pg.evaluate("window.scrollTo(0,document.body.scrollHeight)"); pg.wait_for_timeout(400); pg.tap('#nextEnd'); pg.wait_for_timeout(1500); ok('"Próxima música" at the end while stopped: opens stopped at the top', stopped('Asa Tres'))
    ok('setlist: no errors', not pg.errs)
    b.close()
    # tuner, fake microphone
    d = tempfile.mkdtemp()
    def tuner(f, setup='', every=2.0, gain=5500, sec=8, stop=99):
        w = f'{d}/t{f}-{every}-{gain}-{stop}.wav'; pluck(w, f, sec=sec, every=every, gain=gain, stop=stop)
        bb = p.chromium.launch(args=['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-audio-capture={w}', '--autoplay-policy=no-user-gesture-required'], **kw)
        pg = page(bb); pg.context.grant_permissions(['microphone'], origin=BASE.rstrip('/'))
        if setup: pg.evaluate(setup)
        pg.tap('#tabs [data-v=vTune]'); return bb, pg
    def read(pg, k=16, ms=200):
        out = []
        for _ in range(k): pg.wait_for_timeout(ms); out.append((pg.inner_text('.tn').strip(), pg.inner_text('.ts').strip(), pg.inner_text('.tc').strip(), pg.inner_text('.thz').strip()))
        return out
    bb, pg = tuner(82.41)
    R = read(pg); good = [x for x in R if x[0] == 'E' and 'Afinada' in x[1]]
    ok(f'low E in tune, steady ({len(good)}/16)', len(good) >= 12)
    cs = [int(x[2]) for x in R if x[2] not in ('', )]; ok(f'cents steady {cs}', cs and max(cs) - min(cs) <= 4)
    ok('Hz shown', any(x[3].startswith('82,') for x in R))
    ok('tuner: no errors', not pg.errs); bb.close()
    bb, pg = tuner(110 * 2 ** (-22 / 1200))
    R = read(pg); c = [int(x[2]) for x in R if x[0] == 'A' and x[2]]; ok(f'A 22 cents flat reads -22±4 {c[:6]}', len(c) >= 10 and all(abs(v + 22) <= 4 for v in c) and all('Aperte' in x[1] for x in R if x[0] == 'A'))
    bb.close()
    bb, pg = tuner(82.41, every=1.0, sec=12, stop=3)  # three plucks, then silence: reading held, then idle
    R = read(pg, 30, 200); idle = [i for i, x in enumerate(R) if x[0] == '–']
    seen = [i for i, x in enumerate(R) if x[0] == 'E']; held = [i for i, x in enumerate(R) if x[0] == 'E' and not x[3]]
    ok(f'held after the string stops, then idle {[x[0] for x in R]}', seen and any(i > min(seen) for i in idle) and R[-1][0] == '–' and any(R[i + 1][0] == 'E' for i in range(len(R) - 1) if R[i][0] == 'E') ); bb.close()
    bb, pg = tuner(98.0 * 2 ** (40 / 1200))  # G2 + 40 cents: nearest string is A (110)?  no: closest string to 99 Hz is A2 → lock on D3 instead
    pg.wait_for_timeout(600); pg.tap('.strs button[data-i="2"]'); R = read(pg, 16)
    ok(f'locked string D: reads D, way flat {R[-1]}', all(x[0] == 'D' for x in R) and R[-1][3].startswith('100,') and 'Aperte a corda' in R[-1][1] and pg.get_attribute('.strs button[data-i="2"]', 'aria-pressed') == 'true')
    pg.tap('.strs button[data-i="2"]'); pg.wait_for_timeout(300); ok('tap again unlocks', pg.get_attribute('.strs button[data-i="2"]', 'aria-pressed') == 'false')
    pg.tap('[data-tk=chr]'); R = read(pg, 12); ok(f'chromatic: nearest note G, +40 {R[-1]}', R[-1][0] == 'G' and R[-1][2] in ('+38', '+39', '+40', '+41', '+42') and not pg.is_visible('.strs'))
    ok('tuner lock/chromatic: no errors', not pg.errs); bb.close()
    bb, pg = tuner(146.83, gain=400)  # quiet string (far from the phone)
    R = read(pg); ok(f'quiet D3 still read ({sum(1 for x in R if x[0]=="D")}/16)', sum(1 for x in R if x[0] == 'D') >= 10); bb.close()
print(f'{n - len(fails)}/{n}'); sys.exit(1 if fails else 0)
