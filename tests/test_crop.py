import os
from playwright.sync_api import sync_playwright
# Page-dump cleanup ("select all → copy" on a chord site). The song is invented, so no real lyrics live in the repo.
BASE = os.environ.get('JB_BASE', 'http://localhost:8765/')
HEAD = ["Search", "Café no Fogão Chords by Banda Exemplo", "13,145,342 views, added to favorites 243,518 times", "Rating: ★ 4.9 / 5 (13,226)",
        "Difficulty: Intermediate", "Tuning: E A D G B E", "Key: G", "Capo: no capo", "Last edit: Jan 15, 2024", "Add to favorites",
        "CHORDS", "GUITAR", "G 320003", "PLAY", "STRUMMING", "Suggested Pattern 97 bpm", "1 & 2 & 3 & 4 &", "Print", "Download PDF", ""]
SONG = ["[Intro]", "G  D/F#  Em  C", "", "[Verse 1]",
        "G           D/F#", "Sol na janela, café no fogão", "Em          C", "Corda nova esperando a canção",
        "G           D/F#", "Pé batendo devagar no chão", "Am       C       D", "Tudo cabe nesse refrão", "",
        "[Verse 2]", "G           D/F#", "Chuva fina lá fora a cantar", "Em          C", "Vizinho pedindo pra tocar",
        "G           D/F#", "Mais um tom pra voz alcançar", "Am       C       D", "Segunda estrofe termina aqui", "",
        "[Chorus]", "C       D        G", "Toca de novo, toca outra vez", "C       D        Em", "Que a noite é longa e é nossa",
        "C       D        G", "Refrão termina nessa linha", "", "[Outro]", "G  D/F#  Em  C  G", "Linha final da canção"]
FOOT = ["", "Last update: Jan 15, 2024", "Rating", "Welcome Offer", "Related tabs", "Banda Exemplo - Outra Música Chords",
        "Banda Exemplo - Mais Uma Tab", "Shop guitars", "Free shipping", "Comments", "Sign in to comment"]
AD = ["", "Advertisement", "Remove ads", "Get Pro", "75% Off", "Try now", "", "Learn guitar the fun way", "Start free trial", "", "Sponsored", ""]
base = HEAD + SONG + FOOT
mid = HEAD + SONG[:SONG.index("[Chorus]")] + AD + SONG[SONG.index("[Chorus]"):] + FOOT
extra = ["[Verse 3]"] + ["Verso só com letra número %d" % i for i in range(1, 9)] + [""]
lyr_only = HEAD + SONG[:SONG.index("[Outro]")] + extra + SONG[SONG.index("[Outro]"):] + FOOT
clean = ["[Verse]", "G    C", "Line one of song here", "D    G", "Line two of song here", ""] + ["Lyric only line number %d here" % i for i in range(30)]
cases = {'page': base, 'page_mid_ad': mid, 'page_lyric_only': lyr_only, 'clean_long': clean}
checks = {'page': ['Sol na janela', 'Chuva fina', 'Toca de novo', 'Linha final da canção'],
          'page_mid_ad': ['Sol na janela', 'Segunda estrofe termina aqui', 'Toca de novo', 'Refrão termina'],
          'page_lyric_only': ['Sol na janela', 'Verso só com letra número 1', 'Verso só com letra número 8', 'Linha final da canção'],
          'clean_long': ['song here', 'Lyric only line number 29']}
bad = ['views', 'Rating', 'Strumming', 'Related', 'Download', 'Tuning', 'Welcome', 'Advertisement', 'Shop guitars', 'Start free trial', 'Sign in']
fails = 0
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    c = b.new_context(viewport={'width': 390, 'height': 844}, locale='pt-BR')
    c.add_init_script("try{sessionStorage.setItem('jb.cov','1');localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1');localStorage.getItem('jb.how')||localStorage.setItem('jb.how','c')}catch(e){}")
    pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(BASE); pg.wait_for_timeout(300)
    for name, lines in cases.items():
        T = '\n'.join(lines)
        for mode in ('paste', 'saved'):
            pg.evaluate('closeSheet()')
            if mode == 'paste':   # through the paste box on the "other site" sheet
                pg.click('#bNew');
                pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(200)
                pg.fill('#pbox', T); pg.wait_for_timeout(500)
                if pg.is_visible('#nmT'): pg.fill('#nmT', 'X'); pg.click('#nmf .big'); pg.wait_for_timeout(300)
                if pg.is_visible('#sheet [data-d=both]'): pg.click('#sheet [data-d=both]'); pg.wait_for_timeout(300)   # same name already saved: keep both
            else:                 # saved raw, cleaned at display
                pg.click('#bNew'); pg.click('#moreA'); pg.click('#sheet button[data-a=manual]')
                pg.fill('#fT', 'X'); pg.fill('#fX', T); pg.click('#fSave'); pg.wait_for_timeout(400)
            flat = pg.evaluate("[...document.querySelectorAll('#song .ln')].map(d=>{const c=d.cloneNode(true);c.querySelectorAll('i').forEach(i=>i.remove());return c.textContent}).join(' ')").replace(' ', '').replace('\xa0', '')
            miss = [k for k in checks[name] if k.replace(' ', '') not in flat]
            junk = [w for w in bad if w.replace(' ', '') in flat]
            st = 'OK  ' if not miss and not junk else 'FAIL'
            if st == 'FAIL': fails += 1
            print(f'{st} {name:16} {mode:5} missing={miss} junk={junk}')
            pg.go_back(); pg.wait_for_timeout(300)
    if errs: print('FAIL page errors:', errs); fails += 1
print('crop fails:', fails)
