# Old sheets with no chord line: lyrics + author's notes + a tab broken by the phone's screen. All text is invented.
import os, json
from playwright.sync_api import sync_playwright
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/')
Z = '\u200b'
V1 = ['When the kettle sings at seven in the kitchen,', 'the baker counts his buttons and his bread,', 'a sparrow on the gutter', 'is asking for the butter,',
      'and nobody has gotten out of bed.', 'One, two, three, four!']
V2 = ['The postman lost his slippers in the river,', 'he paddled with a letter for an oar,', 'the ducks were all applauding,', 'the bridge was busy nodding,',
      'and somebody was knocking on the door.', 'One, two, three, four!']
def wrap(l):  # how the site breaks a long line on a phone
    if len(l) <= 34: return [Z + l]
    k = l.rfind(' ', 0, 34); return [Z + l[:k + 1], l[k + 1:]]
A = ['-' * 45, '-' * 45, '--2-5-2-0---------------------------0-2-5-2--', '------------3-0-3-0-----0-0---0-3------------', '--------------------0------------------------', '-' * 45]
B = ['-|' + x + '| ' for x in ['-' * 20, '-' * 20, '0' + '-' * 19, '----3-0---3-2-------', '-' * 20, '-' * 20]]
C = ['(2-2)---2-2---2-0-------------------------0-2', '-1st----------------3-0-------0-0---0-3------', '-verse--------------------0------------------', '-' * 45]
D = ['  -7-2-0-------------|'] + ['-|' + '-' * 20 + '| '] * 3
NOTES = ['Finger picking pattern:', "(one '-' between numbers, play fast)"]
TAIL = ['...or something like that!', '', 'Play INTRO first, then MAIN 5 times...', '', 'It is good to listen to the song a few times to get the idea of the rhythm.', '', 'Greetings to all the kettles of the world!']
T = ['Tom: C', '', Z + ' *', Z + 'Date: Mon, 01 Jan 94 10:00:00 MET', Z + 'Mailer: Pigeon [revision: 1.0]', '', Z + 'This is a song a neighbour gave me,', Z + 'I suspect he breathes through his ears', '',
     '-' * 45, '', Z + 'KETTLE AT SEVEN', '', Z + '# To be played over Dm and C chords, ', 'but I prefer', Z + '# the pattern at the bottom...', '']
for v in (V1, V2):
    for l in v: T += wrap(l)
    T.append('')
T += [Z + '>From here the kettle whistles on', '', Z + '########## I learned all of this !?!', ''] + [Z + n for n in NOTES] + ['', 'INTRO'] + A + [' '] + B + ['', ' ', 'MAIN', '-' * 45, '-' * 45, '', ' '] + C + [' '] + D + [Z + TAIL[0]] + [Z + t if t else '' for t in TAIL[1:]]
OLD = '\n'.join(T)
LYR = '\n'.join(['first plain line of the morning', 'second plain line of the morning', 'third plain line of the morning', 'fourth plain line of the morning', '', '[Refrão]', 'la la la kettle', 'la la la bread'])
CHD = '\n'.join(['Tom: G', '', 'Tab by a neighbour', '', '[Verso]', 'G        C', 'Morning kettle', 'D        G', 'evening bread', 'G   C', 'and a very long day', 'D   G', 'for the baker'])
def ok(n, c): print(('OK   ' if c else 'FAIL ') + n)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    for w in (320, 390, 1000):
        c = b.new_context(viewport={'width': w, 'height': 844}, locale='pt-BR', timezone_id='America/Sao_Paulo')
        S = {'songs': [{'id': 's1', 't': 'Kettle At Seven', 'a': 'Neighbour', 'x': OLD}, {'id': 's2', 't': 'Plain', 'a': '', 'x': LYR}, {'id': 's3', 't': 'Chords', 'a': '', 'x': CHD}], 'lists': [], 'vl': 'all', 'v83': 1}
        c.add_init_script("try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c');localStorage.setItem('cifras.v1',%s)}catch(e){}" % json.dumps(json.dumps(S)))
        pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
        def song(i):
            pg.goto(BASE); pg.wait_for_timeout(250); pg.click('#list button[data-id=%s]' % i); pg.wait_for_timeout(500)
            return pg.evaluate("[...document.querySelectorAll('#song>*')].map(e=>[e.className,e.textContent])")
        R = song('s1'); lines = [t.strip() for k, t in R if k.startswith('ln') and 'tbk' not in k and 'co' not in k.split()]; tabs = [t for k, t in R if 'tbk' in k]; allt = ' '.join(t for k, t in R)
        ok(f'{w}: every lyric line whole and on its own row', lines == V1 + V2 + ['From here the kettle whistles on'])
        ok(f'{w}: notes, mail header and title gone', not any(x in allt for x in ['Mailer', 'Date:', 'neighbour', 'KETTLE', 'learned', 'picking', 'Play INTRO', 'listen', 'Greetings', 'or something']))
        ok(f'{w}: chords named in the notes on top', R[0][1] == 'Acordes' and R[1][1].split() == ['Dm', 'C'])
        ok(f'{w}: sections of the tab kept', [t for k, t in R if k.startswith('sec')] == ['Acordes', 'INTRO', 'MAIN'])
        ok(f'{w}: two whole tabs, no lone ruler', len(tabs) == 2 and '(2-2)' in tabs[1])
        ok(f'{w}: no sideways overflow', pg.evaluate('document.documentElement.scrollWidth') <= w)
        if w == 1000: ok('halves of the tab glued', '0-2-5-2---|0---' in tabs[0] and '0-2---7-2-0' in tabs[1])
        R = song('s2'); ok(f'{w}: plain lyrics before [Refrão] kept', all(x in ' '.join(t for k, t in R) for x in ['first plain', 'fourth plain', 'la la la bread']))
        R = song('s3'); a = ' '.join(t for k, t in R); ok(f'{w}: sheet with chords as before', 'neighbour' not in a and 'Acordes' not in a and 'Verso' in a and 'baker' in a)
        print('errors:', errs); c.close()
    b.close()
