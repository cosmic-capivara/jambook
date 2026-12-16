import os
import json
from playwright.sync_api import sync_playwright
JUNK = [
 'Tom: G', 'Key: Am', 'Capo: 2nd fret', 'Capotraste na 2ª casa', 'Sem capotraste', 'Afinação: Padrão', 'Tuning: E A D G B E',
 'Difficulty: intermediate', 'Dificuldade: fácil', 'Author: guitarguy99', 'Tabbed by John', 'BPM: 120', 'Tempo: 96',
 'Last update: Jan 3, 2024', 'Views: 1,234,567', '4.8 (12,345)', 'Rating 4.7', 'Comentários', 'Ver mais', 'Mais tocadas',
 'Imprimir', 'Baixar cifra', 'Compartilhar', 'Print', 'Download PDF', 'Related tabs', 'See more', 'Video aula',
 'Em7     0-2-2-0-3-3', 'G       3-x-0-0-3-3', 'C x32010', 'D: xx0232', 'D DU UDU', '↓ ↓ ↑ ↑ ↓ ↑', 'd d u u d u',
 'Composição: Fulano de Tal', 'Colaboração e revisão: Fulano', 'www.cifraclub.com.br', 'https://example.com/x',
 '© 2024 Studio Sol', 'All rights reserved', '(Repeat the intro riff twice before the verse)',
 'This is my first tab so please rate it and leave a comment if you find mistakes because I worked hard on this one ok',
 'Parte 1 de 3', '1 2 3 4 5 6 7 8', 'Strumming: D D U U D U',
]
KEEP_LYR = ['Sol na janela, café no fogão', 'Sing it softly', 'Pro meu violão tocar', 'Noite longa sem pressa',
            'Morning light on my guitar', 'Share the coffee', 'Comments on the porch', 'Pé batendo no compasso', 'Bis']
song = ['Minha Música', 'Artista', '', 'Tom: G', '', '[Intro] G  C  D', '']
for j in JUNK: song.append(j)
song += ['', '[Verso]', '']
for i, l in enumerate(KEEP_LYR):
    song += ['G          C', '   ' + l]
song += ['', '[Refrão]', 'D        G', '   Lá lá lá', '', 'Verso sem acordes aqui', 'Mais uma linha sem acordes']
TEXT = '\n'.join(song)
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME') or None)
    c = b.new_context(viewport={'width': 390, 'height': 844}, locale='pt-BR')
    c.add_init_script("try{localStorage.setItem('jb.inst','1');localStorage.setItem('jb.onb','1')}catch(e){}")
    c.grant_permissions(['clipboard-read', 'clipboard-write'], origin=os.environ.get('JB_BASE','http://localhost:8765/').rstrip('/'))
    pg = c.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(os.environ.get('JB_BASE','http://localhost:8765/')); pg.wait_for_timeout(300)
    pg.evaluate('t=>navigator.clipboard.writeText(t)', TEXT)
    pg.click('#bNew'); pg.click('#sheet button[data-a=other]'); pg.wait_for_timeout(150)
    if pg.locator('#sheet button[data-a=jbuse]').count(): pg.click('#sheet button[data-a=jbuse]')
    pg.click('#sheet button[data-a=paste]'); pg.wait_for_timeout(600)
    out = pg.inner_text('#song'); flat = ' '.join(out.split())
    leaked = [j for j in JUNK if ' '.join(j.split()) in flat or (':' in j and len(j.split(':')[0])>2 and j.split(':')[0] in out.split('\n'))]
    nochord=''.join(x for x in out.split('\n') if x.strip() not in ('G','C','D','G C')).replace(' ','').replace('\n','')
    lost = [k for k in KEEP_LYR if k.replace(' ','') not in nochord]
    print('title:', pg.inner_text('#pT'), '| sub:', pg.inner_text('#pA'), '| key:', pg.inner_text('#key'))
    print('leaked junk:', leaked)
    print('lost lyrics:', lost)
    print('intro kept:', 'G C D' in flat, '| sections:', [s for s in ('Intro', 'Verso', 'Refrão') if s in out])
    print('lyric-only verse kept:', 'Verso sem acordes' in flat)
    print('errors:', errs)
    b.close()
