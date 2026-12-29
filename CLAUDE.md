# Jambook — project manual

Jambook is a free, ad-free chord-sheet organizer for guitar players: people save chord sheets from their favorite chord site, keep only lyrics + chords, and play them (auto-scroll, transpose, font size, setlists). Made by **Cosmic Capivara** (Rodrigo). The owner writes in Portuguese; the UI defaults to pt-BR and the first audience is Brazil.

- Live: https://jambook.pages.dev (Cloudflare Pages, auto-deploys every push to `main`)
- Repo: `cosmic-capivara/jambook`
- Instagram: @jambook.app (marketing is handled outside this repo)

## Files

| Path | What it is |
|---|---|
| `index.html` | The whole app: HTML, CSS and one block-scoped `<script>`. |
| `songs.txt` | The app's own list for the search suggestions: `Artist\|Song;Song`, most played first, `# br` and `# int` sections. Titles and artists only. |
| `sw.js` | Service worker. Cache name `jambook-vNN` **must be bumped on every release**. Skips `/api/`. |
| `manifest.webmanifest` | PWA manifest, incl. `share_target` (GET: `st`, `sx`, `su`). |
| `_headers` | Cloudflare cache rules (no-cache for `/`, `index.html`, `sw.js`). |
| `img/t/*.webp` | Real iPhone screenshots for the install walkthrough (status bar cropped, personal info blurred). Referenced through `TIMG(n)`, which adds `?v=N`; bump it when an image changes. |
| `functions/api/feedback.js` | Cloudflare Pages Function for the in-app feedback channel. KV binding `FB`; env var `NTFY_TOPIC` sends a push via ntfy.sh. GET/DELETE need the admin key (only its SHA-256 is in the code). |
| `caixa.html` | Private inbox page for the feedback (key comes from the URL hash and stays in localStorage). |
| `tests/` | Playwright browser tests. See Testing. (`CHROME` may point at any Chromium binary.) |

## How `index.html` is organized

- **Block-scoped script** `{ … }`: `const`s are not on `window` (tests can't read them), but `function` declarations are.
- **The app defines `function open(s)`**, which shadows `window.open`. Open new tabs with a temporary `<a target=_blank>` click (see `goSearch` / `openUrl`), never `window.open`.
- **State** lives in `localStorage['cifras.v1']` (`S.songs`, `S.lists`, `S.vl`, …) via `save()`. Small flags use their own keys: `jb.onb` (tour seen), `jb.inst` (install guide seen), `jb.nfb` / `jb.nsup` (nudges), `jb.fbc` (feedback contact), `jb.pend` (pending add), `jb.clipno` (clipboard already offered).
- **i18n**: `T('pt string')` looks up `DICT[lang]`, falls back to English, then Portuguese. Every new UI string needs at least `en` and `es` entries (insert into the `"en": {` and `"es": {` objects). Static HTML text is translated by `i18nDom`.
- **Platform**: `IOS`, `AND` and `STD` (installed app). They only change step 3 of the add sheet (iPhone: "Volte aqui e toque em Colar"; others: "A música entra sozinha") and how the search opens.
- **Adding a song** (the core flow):
  - (**v90 changed this: see the v90 section.** Copying and, on iPhone, Compartilhar are the main ways; the rest is under one line.) **Three ways to add a song (v78–v89):** copy from a site (main one), PDF/photo from the phone, photo taken on the spot. `addSheet(q)` = one search field + one sentence + four equal options (Colar cifra, Tirar foto, PDF ou foto, Escrever à mão). The three ways are explained only in Ajuda → "Como adicionar cifras" (`addHelp()`); no other tutorials, pills or share instructions.
  - `addSheet()`: step 1 search box → `goSearch()` → `SEARCH(q)`. pt: DuckDuckGo "\" lucky search on the chord site, so it lands on the song page. Samsung Internet: Google `btnI`. The site follows `BRS` (Portuguese app, Portuguese among the phone languages, or a Brazilian time zone), **not** the app language; everyone else gets the English chord site.
  - `directUrl(q)` (Android/desktop and the installed iPhone app, `BRS`): a song from `songs.txt` opens straight on its page through `songUrl(t,a)`; names whose address cannot be guessed ("&", " e ", parentheses) use the search. "Buscar de novo" always uses the search. `ART` holds artists with an odd address. Safari on the iPhone keeps the search.
  - Non-pt sentence: select all → Copy → come back. The library search box (`#q`) shows a "🔎 Buscar cifra de “q”" row (`li.web`) when typing; it opens `addSheet(q)` prefilled. With no songs it shows "Buscar uma música".
  - Leaving the app with the add sheet (`#sq`) open counts as a pending add (the typed text becomes `lastQ`).
  - `setPend()` stores the pending add in `localStorage['jb.pend']` (time + `lastQ`), so it survives iOS reloading the app while the user is in Safari. On return (or on load within 20 min), `onBack()` reads the clipboard if permission is granted; otherwise `quickPaste()`: one big "Colar" button (iPhone shows its own Colar bubble; Android adds a "Permitir" hint, after which imports are automatic); if reading is refused, the paste box.
  - `offerClip()`: with permission granted, a new chord sheet in the clipboard is offered ("Você copiou uma cifra") when the app opens or comes back, even without a search. Shown once per clipboard content (`jb.clipno`).
  - `onReturn()`: back in the app or on open with no pending search: only when clipboard permission is granted → `offerClip()`. Otherwise nothing (no pill).
  - `quickPaste()` = the back sheet: "🎸 <lastQ>", big "📋 Colar cifra" (iPhone shows its own Colar bubble; refused → paste box), Android "Permitir" hint, "↻ Buscar de novo" (`#qpR`), Cancelar. A `pageshow` (bfcache) handler resumes `jb.pend` too, since iPhone returns with Back.
  - `takeText` refuses pasted code (`javascript:`, `querySelector`, `=>{`, `completion(`) with a toast.
  - On iPhone the search always navigates the same tab through `x-safari-https:` (Safari and installed app). Opening a new tab from Safari left users stuck on the DuckDuckGo page; do not change this without testing on an iPhone. Android/desktop open a new tab.
  - Silent ways in, with no UI of their own (kept so old tools keep working): `rcvHash()` imports `#add=<encoded text>` (old JAMBOOK button links), the Android `share_target` (`?sx/st/su`), and `CNP|title|artist` headers (the owner's old Apple Shortcut).
  - A `storage` listener reloads `S` when another tab saves, so an old tab never overwrites a song added elsewhere.
- **Import**:
  - `takeText(v)` stores the **raw** pasted text (`x`); cleaning happens at display, so cleanup fixes also apply to songs saved earlier.
  - `parseClip` handles the `CNP|title|artist` header and the chord site's own "copy all" format.
  - A pasted bare link shows a short toast asking the user to copy the chords instead.
  - If there is no title, `askName()` asks for one, prefilled with the search query (`lastQ`).
  - `dupOf()`: the same text already saved → open that song instead of adding a copy.
  - `checkSheet()`: no chords, or a short headerless paste (<4 chord lines, <10 lines) → "Tentar de novo" (repeats the search) / "Salvar mesmo assim". Pastes with a title header (CNP, the site's copy-all) are never flagged as partial.
  - `onBack`/`offerClip` are `async function`s: block-scoped, not on `window`.
- **Render pipeline** (`render()`):
  - `trimPage()` crops "select all" page dumps to the song. It clusters chord+lyric pairs, merges nearby clusters, and only crops when real page junk exists.
  - Line filters run next: `[Tab …]` sections (they end when content resumes), "Parte X de Y", credits, and `junk()` / `isLeg()`. `junk()` covers URLs, chord diagrams, UI words, metadata, strumming, digit-heavy lines, long prose, © and long parenthetical notes.
  - Then chord/lyric pairing. The key comes from the "Tom:/Key:" line, and the capo shows as a badge.
  - Per-song `nc` flag = show the original text (no menu item anymore, but the code path stays).
- **Library**: coming back from a song scrolls to that song's row (`show()` tracks `VIEW`/`libY`). Leaving the edit screen through Biblioteca/back keeps the edits (only Cancelar discards). With the setlist picker open, the top search box filters the picker (`pkFilter`, `pkClose`).
- **Library rows** show artist · `Tom: X` (the key as last transposed in the player, from the Tom/Key line or the first chord) · `Capo: N` via `songMeta()` / `metaHtml()` (cached per song in `MC`).
- **Player**:
  - The header (Biblioteca, + Nova) is `position:fixed` in a song (`body:has(#vPlay.on)`, space reserved by `--hh`): it hides on scroll down / auto-scroll (`.hid`) and comes back on scroll up. `sticky` does not work here because of `body{overflow-x:hidden}`.
  - The bottom bar fits itself to the screen (`--bs` scale var, ResizeObserver).
  - Auto-scroll, transpose (±½), A−/A+, chords on/off. Auto-scroll stops by itself when the last lyric line is above the bottom bar (`songEnd()`; the bar is `position:fixed`, so check `getClientRects()`, not `offsetParent`) or when scrolling stops moving.
  - Inside a setlist there is a prev/next strip and a big "Próxima música" at the end.
- **Other sheets**:
  - `onboarding()`: the 4-card tour (since v87 it no longer opens by itself); open with Ajustes → "Apresentação do app" or `/?tour`.
  - `instSheet()`: install guide per platform, step by step with `steps()`; Android shows "Instalar agora" when the browser offers it.
  - `outSheet()`: "open in browser" for Instagram/Facebook in-app browsers.
  - `feedback()`: feedback form → `/api/feedback`.
  - Nudges at 5 songs (feedback) and 12 songs (support).
  - Setlist delete = confirm sheet + undo toast.

## Gotchas

- `#sheet button` has global styles (full width, background). Small buttons inside sheets need explicit `width`, `min-height`, `padding`, `background` with higher specificity (see `.vnav`, `.vpp`).
- Inputs must be ≥16px (iOS zoom). `maximum-scale=1` is set. Nothing may cause horizontal overflow (`html,body{overflow-x:hidden}`).
- A later `<style>` block can override earlier rules; add CSS at the end of the last style block.
- Never fetch chord sites from a server or route around their bot protection: they block it on purpose (403) and their terms forbid scraping. The user's own browser copies the page; the app only receives what they copied.

## Product rules from the owner

- **Never show chord-site names in the UI** (search, instructions, tutorials).
- **Minimal text**: numbered steps, one short sentence each. The three ways to add a song live in one tutorial (Ajustes); the add sheet itself stays minimal.
- The iPhone install tutorial uses **real iPhone screenshots** (the add-a-song and Android ones use small HTML drawings of the app's screens, which follow language and theme): crop the status bar, blur anything personal (contacts, other apps, browsing history), and blur the background when it distracts from the tap target. Red pulsing ring marks the tap.
- Never delete the user's saved songs. Pix uses only the random key (never a personal email).
- Releases should be tested on iPhone and Android before announcing.

## Testing

Run `tests/run_tests.sh` before every push. It serves the repo on :8765 and runs all tests. Needs `pip install playwright` and `python3 -m playwright install chromium`, or set `CHROME=/path/to/chrome`.

- `test_add.py`: one-path add sheet, library web-search row, add flows on iOS, Android, desktop, clipboard denied (CNP, copy-all format, paste box, delete/undo, guide).
- `test_new.py`: return-to-app import, page dumps, share target, iOS quick paste.
- `test_sl.py`: setlist reorder and navigation.
- `test_junk.py`: junk lines removed, lyrics kept.
- `test_crop.py`: page-dump crop (ads in the middle, lyric-only verses, long clean songs).
- `test_direct.py`: silent ways in (`#add=` incl. same-tab hash change, CNP header, shared page dump), one add path per platform, tab sync.
- `test_tools.py` (the slowest; `PART=1`, `2` or `3` runs one independent part, so they can go in parallel): tabs, help, tutorials, tuner with a fake microphone, metronome, iPhone haptic labels, photo import, riff-heavy sheets.
- `test_flow.py`: pending add survives reload, Android one-tap paste, duplicates, partial/no-chord check, code paste refused, copied-chords offer, paste pill on return, iOS Safari vs installed app.
- `test_v82.py`: × das buscas, setlist que abre a próxima música parada, afinador com microfone falso (estável, desafinado, corda fixada, cromático, som baixo, segura a leitura). Roda também `tuner_bench.js` (node, sem navegador: precisão do `pitch()` em cordas sintéticas).
- `test_v83.py`: capa, fim da lista, backup nos Ajustes, velocidade fixa, sons/volume do metrônomo, toque ao rolar, afinador corda após corda. Roda também `tuner_flow.js` (node: seis cordas seguidas sem abafar, tarraxa girando, fala).
- `test_v88.py`: padrão visual (borda, altura, canto, sobra na tela) em claro/escuro/alemão, formulário de problema, tablatura partida, "Com letra".
- `test_v86.py`: cifra antiga sem acordes (letra + recados + tablatura quebrada pela tela do celular), letra pura com seção no meio.
- Rode com `TZ=UTC` se a máquina estiver em fuso brasileiro: `BRS` olha o fuso, e os testes em inglês falham.
- `test_v87.py`: exemplo na primeira vez, convite para instalar, Pix, lista de músicas, arquivos .txt/ChordPro. `SHOTS=pasta` salva as telas.
- `test_sug.py`: song suggestions (ranking, tap, library box, keyboard, list unavailable) and the format of `songs.txt`.

All song text in the tests is invented. Keep it that way: no real lyrics in this public repo.

Also run `node --check` on the extracted `<script>` after editing `index.html`. For UI changes, take Playwright screenshots at 320 px and 390 px wide (iPhone UA and Android UA) and look at them.

## Publishing (Cloudflare)
- Publish only by pushing to GitHub: `main` is production, any other branch gets a preview.
- Do not use the Cloudflare connector (`mcp__Cloudflare__*`) or Wrangler to publish. The connector is fine for read-only checks, such as deploy status.
- Deleting anything on Cloudflare, or changing DNS, always needs the owner's explicit confirmation first.

## Release checklist

1. `tests/run_tests.sh` passes.
2. Bump `jambook-vNN` in `sw.js` and `VERS` in `index.html` (never shown in the app since v83; it goes with the feedback) (and `TIMG`'s `?v=` if screenshots changed).
3. Commit and push to `main`. Cloudflare deploys in ~1 minute; users get it on the next app open.
4. If the release adds a Pages Function binding or env var, set it in the Cloudflare dashboard (Workers & Pages → jambook → Settings) and redeploy.

## Tom/Capo anotados e arrastar no setlist (v64)
- Editar cifra tem campos **Tom** (`s.k`, anotação livre; não mexe nos acordes) e **Capo** (`s.cp`, número; vazio = 0 = sem capo). `songMeta(s)` usa `s.k||autoMeta.key` e `s.cp` se definido, senão o capo detectado no texto. Placeholder do Tom mostra o tom padrão. Autosave ao sair para a Biblioteca inclui os dois.
- Setlist: segurar ~320 ms numa música levanta o item (escala + sombra) e dá para arrastar; os vizinhos deslizam (transform .22s); rola sozinho perto das bordas; soltar reordena `sl.ids`. Toque e mouse. As setas ▲▼ continuam.
- (v65) Música aberta fora de um setlist (ou num setlist que não a contém): botão `#pSl` "+ Setlist" / "✓ Setlist" no cabeçalho, ao lado de Editar. Abre uma folha com os setlists (marcar/desmarcar) e "Nova setlist" com campo próprio dentro da folha (o `#newSl` só existe na Biblioteca). Não muda `S.vl`. `plBtn()` atualiza o botão.
- (v71) **Colunas** (split screen): botão `#colT` na barra, só em telas ≥700px de largura (tablet, PC, celular deitado); `S.cols` guarda a escolha. `colsFit()` mede a linha mais larga e cria quantas colunas couberem; altura = até a barra; páginas com ‹ › (`#cPrev/#cNext`), swipe e teclado (setas, PageUp/PageDown, espaço — pedais de virar página). Rolagem automática some nesse modo. Tela baixa (<560px): esconde o header e mostra `#pBack`.
- (v77) Campo Tom: `autocapitalize="sentences"` (primeira letra maiúscula, depois minúscula: "Em"). Rolagem automática num setlist: `songEnd()` só para quando o botão "Próxima música" (`#nextEnd`) aparece inteiro acima da barra.
- (v76) Lista: deslizar para a esquerda mostra botão vermelho (estilo iOS): "Apagar" em Todas (usa `delSong`, com Desfazer), "Remover" num setlist (tira só do setlist, com Desfazer); deslize longo age direto; uma linha aberta por vez. Efeito de "pressionado" na linha só aparece depois de ~90 ms com o dedo parado (`.pressed`), para não piscar ao rolar a lista.
- (v75) Música repetida (mesmo nome, e mesmo artista quando os dois têm; o texto não precisa ser igual) ao importar PDF/foto ou colar: pergunta Substituir (troca só a cifra no item antigo: mantém id, setlists, k/cp anotados; zera `tr`) / Manter as duas (nova vira "Nome (2)") / Pular. Em lote, "Fazer o mesmo para as próximas". Toque fora da folha = Pular. `sameSong()`, `askDup()`, `nextName()`, `replaceSong()`.
- (v74) Importar: o link abre um painel próprio ("Escolher arquivos" = input file de verdade cobrindo o botão). Motivo: com o teclado aberto, o iPhone abria o menu Fototeca/Foto/Arquivos onde o link estava antes do teclado fechar (meio da tela).
- (v72) **OCR**: PDF sem texto (escaneado, Word com print colado) e fotos de cifra são lidos no aparelho com tesseract.js 5.1.1 (`vendor/tesseract/`, por+eng best_int, Apache-2.0), carregado só quando precisa. A página é ampliada 2x e vira preto-e-branco (acorde colorido lê mal); detecta página em 2 colunas pela faixa vazia no meio; agrupa palavras em linhas pela altura e recoloca cada uma na posição x; `CH_FIX` conserta erros comuns em linhas de acorde (c→C, Ca→Cm, 8→B, 6→G, "GBCCm"→"G B C Cm"); título "X Chords by Y" vira título/artista. Link no addSheet: "📄 Importar PDF ou foto".
- (v72) Importar PDF: cabeçalho/rodapé repetido só é removido se estiver nas 2 primeiras/últimas linhas da página, e nunca linhas de tablatura ("E|---"). Antes as linhas de tab repetidas sumiam.
- (v71) **Importar PDF**: link "📄 Importar PDF" no addSheet, ao lado de Colar/Escrever (caminho secundário; o principal continua sendo a busca). pdf.js 4.10.38 legacy em `vendor/pdfjs/` (Apache-2.0), carregado só ao usar. `pdfLines()` remonta as linhas pela posição x (mantém o acorde sobre a sílaba); título/artista = linhas maiores do topo, senão nome do arquivo "Artista - Título"; remove URLs, nº de página e linhas repetidas em todas as páginas. Vários arquivos de uma vez; PDF só imagem é avisado. Testado com PDFs inventados.
- (v70, **removida na v83**) Velocidade automática (Ajustes → Rolagem, ligada por padrão; `S.as===false` desliga). `autoBase()` estima a duração: BPM escrito na cifra (senão 100), linha de letra = 8 tempos, linha só de acordes = 4, "2x" repete; espalha a altura visível da música (menos meia tela) por essa duração → acompanha fonte e acordes on/off. −/+ guardam um fator por música (`s.sm`). Rótulo "AUTO" sob o número. Sem botão de bater o tempo (decisão do dono).
- (v69) Tutorial de boas-vindas: o desenho do setlist mostra a música levantada com o dedo e setas de arrastar (sem ▲▼).
- (v68) "Feito por Cosmic Capivara" (folha Apoie) é link para https://cosmic-capivara.pages.dev/ (nova aba).
- (v67) Ao arrastar, o vizinho troca de lugar quando o item levantado cobre metade dele (como no iOS).
- (v66; a dica saiu na v83) Setlist: as setas ▲▼ e "Subir/Descer na setlist" do menu foram removidas; a única forma de reordenar é segurar e arrastar. Uma dica (`li.hint`) no fim da lista explica o gesto. Strings novas traduzidas nas 8 línguas do DICT (en, es, fr, it, de, ja, ko, zh).

## Abas, ajuda, afinador, metrônomo (v78)
- **Abas** embaixo (`#tabs`: Músicas, Afinador, Metrônomo, Ajustes) nas telas `TABV`; somem na música e na edição (`body.tabbed`). `goTab(v)`. Na música, `#pTn`/`#pMt` abrem as mesmas ferramentas numa folha (`toolSheet`).
- **Ajustes** (`#vHelp`): uma aba só para ajuda, backup, aparência, idioma, feedback e apoio (v83; antes eram Ajuda + engrenagem no topo, e confundia). Tema e idioma abrem `pickSheet()` (folha do app; o menu nativo do iPhone saía torto) e `setLang()` troca o idioma na hora, sem recarregar nem sair da aba. Por isso `LG` e `BRS` são `let`: nada pode guardar texto traduzido numa constante ao abrir. Sem número de versão (regra do dono).
- **Tutoriais** `steps([[html, legenda], …])` → `[html, start]`: uma frase por passo, 8 s cada (`STEP_MS`), para no último; usar ‹ › ou deslizar desliga o avanço automático; segurar pausa.
- **Metrônomo** (`M`): agenda no relógio do WebAudio; continua com a folha fechada; para ao sair do app ou abrir outra música. BPM por música em `s.bpm` (senão o BPM escrito na cifra); fora de música em `S.mt`.
- **Afinador** (`U`, `TUN`, `pitch()`): só escuta, nada é gravado nem enviado; o microfone é solto quando a tela some. Refeito na v82 (ver abaixo). `songTuning(s)` mostra afinação fora do padrão ao lado do capo e escolhe Drop D / ½ tom no afinador.
- **Vibração no iPhone**: desde o iOS 26.5 o `.click()` por código no switch não vibra mais; só o toque real. Por isso cada botão ganha um `<label class="hzl">` transparente ligado ao switch escondido `#hzI` (só iOS; MutationObserver). Não usar em `type=submit`. Código que lê `button.lastChild` deve contar com esse label.
- **Foto tirada na hora** (`#camIn`, `capture`): `bwCanvas()` endireita (`skew`), usa limiar local e apaga a mesa em volta; print escuro é invertido. Uma imagem só → `askName()` confirma o nome.
- **Limpeza**: `secLine()` ("[Refrão] (2x)", "Riff 2 (2x)", "Solo 2 (…)" viram seção; seção vazia some), réguas de P.M., N.C., "Obs:", tablatura com travessão (—).
- Restaurar backup mantém `k`, `cp`, `sm`, `bpm`.
- **Instalar no iPhone por versão do Safari** (`iosIn()`, `Version/NN` no UA; app instalado não tem → usa a mais nova): 27+ = ≡ ao lado do endereço → Compartilhar → Ver Mais (desenhos, ainda sem prints reais); 26 = ••• → Compartilhar (prints); antes = Compartilhar na barra. Os passos finais são os mesmos.
- **Tap tempo** (`.mtap`, `tapUI()`): botão grande com contorno logo abaixo do BPM ("Descobrir o BPM"); nunca inicia o som. Iniciar é o único botão vermelho, embaixo.
- **Feedback geral → Problema**: seletor de música (`#fbS`); escolhida uma, vai como `k:'cifra'` com o texto junto.
- (v79) **Músicas de riff** (`riffs()`, antes dos outros filtros): cabeçalhos aninhados ([Refrão] / [Riff 5] / [Parte 1 de 2]), cordas vazias da tablatura ("D| (2x)"), "H.A.", cabeçalho quebrado em 2 linhas. Quando quase nenhuma linha da letra tem acorde em cima (`rf`), os acordes escritos sobre a tablatura viram linhas de acorde na seção e se repetem onde a cifra chama "(Riff 5)". `#song.rf` = linhas mais juntas. O texto copiado do site tem U+200B no começo das linhas: regex de "Afinação/Capo/Tom" precisa aceitar.
- (v80) **Simplificada automática** (regra do dono, só pt; ele pediu o aviso depois de testar no iPhone): cifra de riffs recém-adicionada → salva e oferece a versão simplificada do site (`goSimple()`, uma vez por música, `s.sv`; `jb.simp` guarda a espera por 20 min). Na volta, se o texto copiado tiver acorde em cima da letra (`sheetFit().good`), troca a cifra sem perguntar; senão fica a de riffs. Endereço direto `<artista>/<música>/simplificada.html` (testado pelo dono: o site mostra a cifra normal quando não existe); "a"/"o" solto no meio sai do endereço (quase sempre é assim no site: hard-as-rock, eu-quero-ver-oco); nome com "e" no meio, "&", parênteses etc. vai pela busca (que raramente acha a simplificada), porque o endereço não dá para adivinhar. Vale também para tablatura sem nome de acorde (`bare`), que antes caía em "Não encontrei acordes". Nada abre sozinho: `simpleSheet()` diz "Essa música é quase só riff" e a pessoa escolhe "Abrir versão simplificada" ou "Abrir assim mesmo" (pedido do dono em dez/2026; a versão com barra de tempo foi descartada). Na volta: "Colar versão simplificada". PDF/foto não entram nesse fluxo.
- (v80) **Tablatura na tela**: em cifra quase só de tablatura sem nome de acorde (`sheetFit().bare`), a tablatura aparece (antes a tela ficava vazia). `tabBlocks()` troca cada bloco por um caractere de uso privado que atravessa os filtros; `tabFit()`/`tabCut()` cortam na largura da tela, de preferência numa barra de compasso, repetindo o nome das cordas. Nas outras cifras a tablatura continua escondida.
- (v81) **Sugestões ao digitar**: `#sq` (Nova música) e a busca da Biblioteca sugerem "música · artista" a partir de `songs.txt`, lista própria que vai junto com o app (funciona offline, nada do que se digita sai do aparelho). Catálogos externos foram descartados: Deezer (exige aprovação e proíbe receber qualquer valor), Apple (só para promover a loja), MusicBrainz (1 consulta por segundo), site de cifras (regra do projeto). Tocar numa sugestão já busca "Título · Artista". Para incluir música, basta editar `songs.txt` e subir o nome do cache. `kbFit()` mantém a folha acima do teclado (`visualViewport`).
- (v82) **× nas buscas** (`#q` e `#sq`, `.qx`, `qxSync()`): aparece com texto, limpa e mantém o teclado; o × nativo do `type=search` fica escondido.
- (v85) **Toda música abre parada** (regra do dono; substitui a da v82, que abria a próxima já rolando): "Próxima música", "Próxima ›" e ‹ abrem no topo e desligam a rolagem que estiver em andamento (`open()` chama `stop()`). Só o botão Rolar liga a rolagem. Nada avança de música sozinho.
- (v82) **Afinador refeito** (o dono achou o antigo "tudo errado"): `pitch()` = método de McLeod (NSDF por FFT, primeiro pico ≥ 0,9 do maior, interpolação) entre marcadores `pitch-core-start/end`, que `tests/tuner_bench.js` lê. Filtro 55–1500 Hz; leitura a cada 40 ms; aceita só com clareza ≥ 0,85 e acima do ruído medido; troca de corda só depois de 3 leituras; mediana de 5 + suavização; segura a última leitura 1,5 s depois que a corda some. Mostra a corda-alvo (letra grande), centésimos e Hz. Tocar numa corda fixa nela (e toca a nota); tocar de novo solta. Chip "Cromático" (nota mais perto, sem cordas). Se o microfone abre numa taxa diferente da do áudio (alguns iPhones), recria o áudio na taxa do microfone. Ainda precisa de teste com violão de verdade.

## v83 (pedidos do dono em vídeo, dez/2026)
- **Capa** (`#cover`, logo depois de `<body>`): símbolo, "Começar" e rodapé com três botões (Dúvidas / Feedback / Apoiar). Aparece a cada abertura do zero; `sessionStorage['jb.cov']` evita que volte num reload. Não aparece ao voltar da busca (`jb.pend`), em compartilhamento, `#add=` ou `?tour`. O que abriria sozinho no início (apresentação, guia de instalação, cifra copiada) espera em `onCov()`. Os três abrem uma folha por cima dela e, ao fechar, voltam para ela (`doubts()` = tutoriais); só Começar e "Adicionar uma música" saem da capa. Nos testes, `jb.cov` já vem marcado.
- **Fim da Biblioteca** limpo: sem dica de arrastar, sem backup, sem links (estão nos Ajustes e na capa).
- **Rolagem**: velocidade fixa por música (`s.sp`, padrão `SP0` = 5). `smOld()` converte o fator antigo (`s.sm`) na primeira vez que a música abre; `S.v83` marca a migração que apagou os `sp:2` que o app gravava sozinho. Backup novo leva `v:83`. O BPM escrito na cifra só serve ao metrônomo.
- **Metrônomo**: `MSND` = Clique, Madeira, Baqueta (sintetizados em `mHit()`), volume em `mOut()`; ficam em `S.mt.snd` e `S.mt.vol`. O botão "Descobrir o BPM" tem texto fixo; só o número de cima muda.
- **Toque**: `button:active` só com mouse. No toque, `.pressed` entra depois de ~90 ms parado e sai ao rolar. `.bar` e `.mtap` reagem na hora.
- **Afinador**: `track()` (dentro dos marcadores `pitch-core`) decide a corda. Fluxo do dono: afina uma corda e já toca a próxima com a anterior ainda soando; a troca tem que ser imediata. A v82 zerava o contador de troca a cada leitura e só trocava depois de 1,5 s de silêncio. Agora 4 leituras seguidas que concordam em 45 centésimos bastam (~0,15 s); fala e ruído não passam; harmônicos da corda atual são dobrados de volta, a menos que haja um ataque novo.
- **Barra de abas no iPhone instalado**: em página mais curta que a tela, ela subia a altura da barra de status; `html{min-height:calc(100% + env(safe-area-inset-top))}` (só iOS standalone). Conferir no aparelho.
- (v84) **Abrir do zero cai em "Todas"** (regra do dono), não no último setlist: quando a capa aparece, `S.vl='all'`. Recarregar ou voltar da busca com uma cifra mantém o setlist.
- **Ajustes ficam na música** (regra do dono): tom `tr`, velocidade `sp`, letra `fs`, acordes `hc`, BPM `bpm`, compasso `bt`. Música nunca ajustada segue `S.font` (último tamanho usado). Campo novo por música precisa entrar também em `imp()`.
- **Backup** (Ajustes): duas linhas, Salvar (`#bkDl`) e Restaurar (`#bkFile`), iguais às outras; sem JSON, contagem ou sanfona. O resultado sai em `toast()`: texto que aparece dentro da página empurra a tela (o dono viu "tremer"). No iPhone, Salvar abre a folha de compartilhar com o arquivo (`navigator.share`); nos outros, baixa. A música de exemplo não entra.
- **Visto ao vivo (25/12/2026)**: brasileiro com Android em inglês caiu no site em inglês, o buscador parou na lista e o toque abriu o app instalado daquele site, de onde não dá para copiar. Por isso `BRS` e `directUrl()`. Por que o buscador parou não foi descoberto. Se a pessoa tiver o app do site brasileiro, o endereço direto pode abrir nele (não testado).

## v86: cifras antigas sem nenhum acorde (dez/2026)
- Caso real (recado da caixa): arquivo de 1994, com cabeçalho de e-mail, recados do autor, letra e tablatura sem nome das cordas. **A letra inteira sumia**: `render()` tratava tudo antes do primeiro cabeçalho ("INTRO") como créditos. Agora, sem nenhum acorde na cifra, uma estrofe antes do primeiro cabeçalho é letra (também em letra pura salva com [Refrão] no meio).
- `plainSheet(x,título)` só roda quando não há linha de acorde (a linha "Tom:" não conta). Cifra com acordes não passa por ela. Ela: junta linhas quebradas pela tela do celular (linha original começa com U+200B, continuação não); tira cabeçalho de e-mail, comentário com `#` e o que vem antes do título em maiúsculas; cola as duas metades da tablatura (separadas por uma linha com um só espaço); tira recados em volta da tablatura, mas nunca uma estrofe (4+ linhas curtas).
- `#song.pl` (sem acorde sobre a letra) = linhas juntas e respiro entre as estrofes.
- Acordes citados no recado ("over Dm and C chords") aparecem no topo, em "Acordes". O app não inventa onde cada acorde entra.

## v87 (dez/2026, a partir do feedback de usuários; testado pelo dono no iPhone)
- **Primeira vez**: Começar abre sempre a Biblioteca (regra do dono: testou abrir direto na cifra de exemplo e não gostou). A cifra de exemplo (`exemplo`) está na lista e termina no botão "+ Adicionar uma música" (`#exAdd`). A apresentação não abre mais sozinha (fica em Dúvidas e Ajustes).
- **Instalar**: o guia não abre mais sozinho. Depois da primeira música salva, a Biblioteca mostra um convite (`nudge`, `w='inst'`), uma vez só (`jb.inst`), e nunca no app instalado. Dentro do Instagram e parecidos, o aviso "Abra no navegador" continua aparecendo logo no começo, porque ali as músicas se perderiam.
- **Apoio**: no Brasil (`BRS`) o Pix vem primeiro (botão de copiar, depois o QR) e o Ko-fi embaixo, botão laranja nos dois temas (pedido do dono; `.kofi.sec`). Fora do Brasil, só Ko-fi.
- **Várias músicas** (`FQ`, `jb.fila` = `{l:nomes, i:posição}`): botão no addSheet. A pessoa cola uma lista de nomes; cada um segue o caminho normal (buscar, copiar, voltar) e, ao salvar, aparece o próximo em vez de abrir a música. No fim, só "Lista completa!", sem o nome da última. Continua de onde parou. `fParse()` tira numeração, marcadores e repetidas; `fHave()` pula o que já está na biblioteca. `fOn()` só vale quando a busca atual (`lastQ`) é a da lista. A pergunta da versão simplificada só aparece ali quando a cifra é só tablatura (v88). O app não busca nada sozinho: quem abre o site e copia é a pessoa.
- **Nome sem perguntar**: na volta de uma busca (`BK`) da lista ou de uma sugestão ("Título · Artista"), a cifra copiada sem nome usa o nome buscado. Busca digitada livremente ainda pergunta.
- **Arquivos de texto** (`textSongs()`): .txt e ChordPro (.cho, .chopro, .chordpro, .crd, .pro) entram junto com PDF e foto, vários de uma vez; um arquivo pode ter várias músicas (`{new_song}`, outro `{title}`). `proSongs()` põe o acorde sobre a sílaba. Arquivo sem acordes é recusado. ChordPro colado também funciona. Falta conferir se o iPhone deixa escolher as extensões do ChordPro.

## v88 (dez/2026, vídeo do dono: "confuso, não sei onde clica para escrever; fontes, caixas e espaços sem padrão")
- **Padrão visual** (bloco `UI kit (v88)` no CSS, antes de `#vTune`): tamanhos de campos, botões e textos ficam só ali. Título 20, corpo/campo/botão 16, apoio 15, miúdo 14; campo e botão com 52 de altura, canto 14, intervalo 10. Botão vermelho = ação principal; `.big.sec` = outra opção; `.cancel` = sair, sempre por último. Explicação = `.sub`, centralizada logo abaixo do título. Caixinha de marcar = `.chk`. Tela nova usa essas classes, sem medidas próprias (`test_v88.py` confere).
- **Borda no tema escuro**: `--line` estava `#33282438` (quase transparente), por isso campos e botões sumiam. Agora `#3a2d29`. Campo de texto usa `--fl`, visível nos dois temas.
- **Cifra com problema?**: pergunta em cima da caixa, exemplo curto dentro. `kbFit()` agora vale para toda folha com campo de texto (antes só Nova música).
- **Editar**: nome e artista em linhas inteiras. A etiqueta "Tom: G" da lista é `.ky` (era `.mk`, mesmo nome da maquete dos tutoriais, e herdava sombra e altura dela).
- **Só tablatura** (recado do dono pela caixa): o botão "Com letra" (`#pLy`) fica no topo da música enquanto ela for só riff/tablatura (`rf`/`bare`, só pt) e abre a versão simplificada. Se a cifra copiada também não tiver letra com acordes, a antiga fica e o app avisa. `jb.simp[2]` = veio da lista de músicas, então volta para o próximo nome (`simpEnd()`).
- **Tablatura partida** com os nomes das cordas repetidos na segunda metade: `plainSheet()` cola as metades; metade vazia some. "x4" vira marca embaixo do bloco (`.tbx`).
- **Segundo vídeo do dono (v88)**: na busca de Nova música, com o teclado aberto, a caixa subia e sumia → no máximo 4 sugestões, `#srch` preso no topo, dica e "Fechar" escondidos enquanto há sugestões, e `kbFit()` limita a altura à parte visível mesmo quando o iPhone empurra a página.
- **Cifra cortada pela metade** (música com tablaturas longas entre as partes cantadas): `trimPage()` achava que era página inteira copiada. Agora tablatura, acorde, seção, "(2x)", "P.M." e "(Guitarra 1)" não contam como distância nem como lixo (`mus()`), nem as marcas de execução escritas em cima da tablatura (`TKM`: "T T T T", "H P", "~~~"), que também saem da tela; seção que só tinha tablatura some junto, e texto que começa em "Tom:" ou "[Seção]" nunca perde o começo.
- Cartão da música: canto 16, igual ao `.it` que o recorta (com 12 a linha sumia na quina); sem borda no tema escuro, como o dono prefere.
- **Abas acumuladas no Safari** (app instalado no iPhone): cada busca por `x-safari-https:` deixava uma aba. Ver v89.

## v89: busca numa janela por cima do app instalado no iPhone
- Só no app instalado no iPhone (`IAB`): endereço `https:` comum em janela nova (`leave()`), que o iOS abre por cima do app e some ao fechar. No Safari continua `x-safari-https:` (mesma aba); Android e computador não mudam.
- **O buscador só cai direto na música se não souber de onde a pessoa veio** (`rel=noreferrer` em `leave()`; conferido ao vivo em 28/12/2026 com e sem). Com a origem, para na lista: era o que o dono via, e provavelmente o caso do Android de 25/12. Nome da lista com endereço abre direto (basta o título, se só uma música tiver aquele nome); o resto e "Buscar de novo" vão pelo buscador, também na janela, e ele aceita erro de digitação.
- O ✕ da janela some ao rolar a página para baixo e volta ao subir (é do iOS). Por isso a dica do app instalado diz "feche no ✕".
- O iOS pode não avisar que a janela fechou: a folha "Colar cifra" é posta na tela 350 ms depois de sair, e `jb.pend` fica guardado até colar ou cancelar (o iOS pode reiniciar o app).
- **Testado pelo dono no iPhone com o app instalado (28/12/2026)**: as duas músicas da lista abriram na janela, "Colar cifra" funcionou na volta e nenhuma aba ficou no Safari. Os testes automáticos só simulam a janela: mudança aqui pede novo teste num iPhone. Se falhar, `IAB=false` volta ao comportamento da v88.

## v90: menos toques para adicionar uma música (em teste)
- O dono contou o caminho como nada fácil. Domínio público e cifras copiadas de sites: descartados.
- **Caixa da biblioteca = caminho curto** (`libGo()`): "Buscar ou adicionar música"; toque no nome (ou Buscar do teclado, se nada na biblioteca bate) vai direto para a cifra. Na primeira busca, a escolha do jeito aparece antes (abaixo). Ordenar virou um botão pequeno com ícone (`#sort`, ainda um select).
- Endereço direto na janela do iPhone leva `#:~:text=Tom%3A`: a página abre já na cifra, sem rolar, e o ✕ não some. **Falta o dono confirmar no iPhone.**
- Aviso com "Desfazer" sai da frente do menu ⋯ (`tPark()`) e volta quando o menu fecha (`closeSheet()`).
- **Como adicionar, regra do dono (v90)**: dois jeitos principais, com o mesmo peso e sem nome especial (nada de "2 toques"): **Copiar e colar** e, no iPhone, **Compartilhar → Jambook**. Foto, PDF, arquivos, escrever e listas são secundários: um botão só, "Foto, PDF e mais" (`#moreA`), que abre a tela deles.
  - Os dois são o mesmo caminho (buscar → cifra) e só mudam na volta. A escolha é feita uma vez, na primeira busca, logo antes de abrir o site (`howSheet()`, `jb.how` = `c`/`s`, lida por `HOW()`). Android e computador só têm copiar: quem ainda não tem música vê uma tela que mostra como, uma vez. `goSearch()` é o único portão: toda busca nova passa por ele.
  - **+ Nova: busca e dois botões iguais** (Colar cifra; Foto, PDF e mais). Sem frase, sem link sublinhado: o dono achou confuso ter opção escrita "de um jeito diferente". Outra ação nessas folhas = `.big.sec`, nunca link.
  - O que fazer no site é dito na escolha e na folha de colar (`quickPaste()`), que também tem a saída: "Não achei o Jambook" / "Mudar de jeito" → `howSheet()`.
  - Uma ajuda só, "Como adicionar cifras" (`addHelp()`: Copiar, Compartilhar, Foto ou PDF). Não criar outra entrada em Ajustes nem outro tutorial.
- **O app não tem como saber se o atalho está instalado: nunca supor.** `jb.at` (marca antiga) fez o dono pular a instalação e parar no site sem saída (vídeo de 29/12/2026). Só vale a escolha em `jb.how`, gravada em "Já liguei" ou quando uma cifra chega por `#add=`.
- No iPhone do dono (iOS 27) o atalho é o **último de uns dez itens** da lista do Compartilhar, abaixo de "Ver Mais". Arrastar até o fim funciona sem tocar em "Ver Mais": o texto é "role até o fim e toque em Jambook". São uns 4 gestos, não 2.
- **Preparar o Compartilhar** (`atSheet()`), uma tela por vez: 1 instalar, 2 ligar a chave nos Ajustes do iPhone, 3 pronto → abre a cifra que a pessoa buscava. `jb.ats` = [tela, hora, música]: se o iPhone fechar o app durante a tela 2, ele reabre nela (até 30 min).
- Sair do app com + Nova vazia não é busca (iPhone): antes, ao voltar, aparecia uma folha "Nova música" que ninguém pediu.
- O atalho lê a página e vai para `#add=…`; o iPhone fecha a janela e a música entra (a volta foi confirmada pelo dono em 29/12/2026; **o atalho inteiro ainda falta confirmar no iPhone**).
- Arquivos assinados em `api/*.shortcut`, feitos por `python3 tools/atalho.py [v90]` (detalhes em `docs/atalho-iphone.md`). Ficam em `/api/` porque o service worker não guarda nada dali; fora dali, abrir o arquivo no Safari ocuparia o lugar do index.html no cache.
- Ao publicar: apagar `api/Jambook-v90.shortcut` e `V90` (em `ATN`, o nome mostrado e o do arquivo). Depois, com o link do iCloud do atalho oficial (o dono manda), usar o link no lugar do arquivo.
- Recusados pelo dono: montar o atalho à mão, domínio público, app na App Store, música sem cifra dentro que só abre o site (commit 027739d, desfeito). Copiar ou puxar cifras de sites pelo servidor: nunca. Três outras IAs consultadas chegaram ao mesmo atalho.
- O branch `volta` é só de teste: não juntar no main.
