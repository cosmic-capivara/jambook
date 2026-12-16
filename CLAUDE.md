# Jambook — project manual

Jambook is a free, ad-free chord-sheet organizer for guitar players: people save chord sheets from their favorite chord site, keep only lyrics + chords, and play them (auto-scroll, transpose, font size, setlists). Made by **Cosmic Capivara** (Rodrigo). The owner writes in Portuguese; the UI defaults to pt-BR and the first audience is Brazil.

- Live: https://jambook.pages.dev (Cloudflare Pages, auto-deploys every push to `main`)
- Repo: `cosmic-capivara/jambook`
- Instagram: @jambook.app (marketing is handled outside this repo)

## Files

| Path | What it is |
|---|---|
| `index.html` | The whole app: HTML, CSS and one block-scoped `<script>`. |
| `sw.js` | Service worker. Cache name `jambook-vNN` **must be bumped on every release**. Skips `/api/`. |
| `manifest.webmanifest` | PWA manifest, incl. `share_target` (GET: `st`, `sx`, `su`). |
| `_headers` | Cloudflare cache rules (no-cache for `/`, `index.html`, `sw.js`). |
| `img/t/*.webp` | Real iPhone screenshots for the walkthroughs (status bar cropped, personal info blurred). Referenced through `TIMG(n)`, which adds `?v=N`; bump it when an image changes. |
| `functions/api/feedback.js` | Cloudflare Pages Function for the in-app feedback channel. KV binding `FB`; env var `NTFY_TOPIC` sends a push via ntfy.sh. GET/DELETE need the admin key (only its SHA-256 is in the code). |
| `caixa.html` | Private inbox page for the feedback (key comes from the URL hash and stays in localStorage). |
| `docs/atalho-iphone.md` | Recipe for the iPhone "Copiar cifra" Apple Shortcut (share sheet). Its code block is the `EX` extractor wrapped as `(()=>{…completion(s)})();` (Shortcuts runs it at the page top level, where the site's globals live) (`test_direct.py` fails if it goes stale). `const SHORTCUT` holds the owner's iCloud link; the iPhone flow offers it first. |
| `atalho.html` | Helper page for the owner to build the Shortcut on the iPhone: "Copiar código" button (reads `EX` live from `index.html`) + 5 short steps. `noindex`, not linked from the app. |
| `tests/` | Playwright browser tests. See Testing. (`CHROME` may point at any Chromium binary.) |

## How `index.html` is organized

- **Block-scoped script** `{ … }`: `const`s are not on `window` (tests can't read them), but `function` declarations are.
- **The app defines `function open(s)`**, which shadows `window.open`. Open new tabs with a temporary `<a target=_blank>` click (see `goSearch` / `openUrl`), never `window.open`.
- **State** lives in `localStorage['cifras.v1']` (`S.songs`, `S.lists`, `S.vl`, …) via `save()`. Small flags use their own keys: `jb.onb` (tour seen), `jb.inst` (install guide seen), `jb.nfb` / `jb.nsup` (nudges), `jb.fbc` (feedback contact), `jb.pend` (pending add), `jb.clipno` (clipboard already offered), `jb.scI` / `jb.sc` (shortcut install tapped / a CNP copy worked).
- **i18n**: `T('pt string')` looks up `DICT[lang]`, falls back to English, then Portuguese. Every new UI string needs at least `en` and `es` entries (insert into the `"en": {` and `"es": {` objects). Static HTML text is translated by `i18nDom`.
- **Platform**: `IOS`, `AND`, `SAM` (Samsung Internet) and `STD` (installed app) drive which instructions appear. iPhone = the JAMBOOK bookmarklet; Android installed app (not Samsung) = "Selecionar tudo → Compartilhar → Jambook" (share target, no paste); Android browser and desktop = "Selecionar tudo → Copiar".
- **Adding a song** (the core flow):
  - `addSheet()`: step 1 search box → `goSearch()` → `SEARCH(q)`. pt: DuckDuckGo "\" lucky search on the chord site, so it lands on the song page. Samsung Internet: Google `btnI`. Other languages: the English chord site.
  - Step 2 is one sentence: hold the lyrics → "Copiar toda a cifra".
  - The add sheet also has "📋 Colar cifra copiada". Leaving the app with the add sheet (`#sq`) open counts as a pending add; other sheets (tutorials) never turn into the paste box on return.
  - `setPend()` stores the pending add in `localStorage['jb.pend']` (time + `lastQ`), so it survives iOS reloading the app while the user is in Safari. On return (or on load within 20 min), `onBack()` reads the clipboard if permission is granted; otherwise `quickPaste()`: Android/desktop with permission still undecided get a one-tap "Colar" button (after "Permitir" once, later imports are automatic); iPhone gets the paste box.
  - `offerClip()`: with permission granted, a new chord sheet in the clipboard is offered ("Você copiou uma cifra") when the app opens or comes back, even without a search. Shown once per clipboard content (`jb.clipno`).
  - `onReturn()`: back in the app (hidden ≥3 s) or on open, with no pending search: permission granted → `offerClip()`; otherwise on iPhone/Android a top pill "📋 Colar cifra copiada" (`clipPill()`, 20 s, ×). Tapping it calls `readText()` (iPhone shows its own "Colar" bubble) → `takeText`; refused → `quickPaste()`. This is the return path for the "Copiar cifra" shortcut.
  - `takeText` refuses pasted code (`javascript:`, `querySelector`, `=>{`, `completion(`) with a toast.
  - On iPhone, the search jumps to Safari (`x-safari-https:`) only from the installed app (`STD`); in Safari it opens a new tab.
  - Direct entry without paste: `rcvHash()` imports `#add=<encoded text>` on load and on `hashchange`. The JAMBOOK bookmarklet built in a browser tab (`JBU` = app URL, empty when `STD`) shows **Abrir no Jambook**, which navigates to `JBU#add=…`; built in the installed app it only copies (on iPhone the installed app's storage is separate from Safari, so a link would land in Safari's copy). The `jbUse()` walkthrough captions follow that mode.
  - A `storage` listener reloads `S` when another tab saves, so an old tab never overwrites a song added elsewhere.
  - iPhone with `SHORTCUT` set: `otherSheet()` (and the add sheet's "Instalar o atalho" link, `data-a=guide`) opens `scSheet()`, a checklist on one sheet: 1 "Instalar atalho" (`#scI`; ✓ once tapped, `jb.scI`; `x-safari-https:` from the installed app, new tab in Safari), 2 allow scripts in Ajustes, 3 Compartilhar → Copiar Cifra; plus paste, "Prefiro o botão JAMBOOK" (`jbFirst()`) and "Escrever à mão". Coming back to the app re-renders it (never replaced by the paste box). After the first `CNP|` paste (`jb.sc`) it shows only the one-line "how to use" + "Instalar o atalho" (`scfull`). Non-pt add sheet step 2 = Compartilhar → Copiar Cifra.
  - `otherSheet()` ("Prefiro buscar eu mesmo na internet"): Android/desktop = select all + paste. iPhone without `SHORTCUT` = two options, `jbFirst()` (create the JAMBOOK button: an animated walkthrough of real screenshots via `player()`, then the step-by-step `guide()`) and `jbUse()` (how to use it).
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
- **Player**:
  - The bottom bar fits itself to the screen (`--bs` scale var, ResizeObserver).
  - Auto-scroll, transpose (±½), A−/A+, chords on/off.
  - Inside a setlist there is a prev/next strip and a big "Próxima música" at the end.
- **Other sheets**:
  - `onboarding()`: the 4-card first-run tour; replay with Ajustes → "Ver apresentação" or `/?tour`.
  - `instSheet()`: install guide per platform; iPhone uses the screenshot `player()`.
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
- **Minimal text**: numbered steps, one short sentence each, no extra workflows. Hierarchy:
  1. Search → "Copiar toda a cifra" → back (primary).
  2. Android: select all → copy.
  3. iPhone: the "Copiar Cifra" shortcut (share sheet); the JAMBOOK button stays as a secondary option.
- Tutorials use **real iPhone screenshots**: crop the status bar, blur anything personal (contacts, other apps, browsing history), and blur the background when it distracts from the tap target. Red pulsing ring marks the tap.
- Never delete the user's saved songs. Pix uses only the random key (never a personal email).
- Releases should be tested on iPhone and Android before announcing.

## Testing

Run `tests/run_tests.sh` before every push. It serves the repo on :8765 and runs all tests. Needs `pip install playwright` and `python3 -m playwright install chromium`, or set `CHROME=/path/to/chrome`.

- `test_add.py`: add flows on iOS, Android, desktop, clipboard denied (CNP, copy-all format, paste box, delete/undo, guide).
- `test_new.py`: return-to-app import, page dumps, share target, iOS quick paste.
- `test_sl.py`: setlist reorder and navigation.
- `test_junk.py`: junk lines removed, lyrics kept.
- `test_crop.py`: page-dump crop (ads in the middle, lyric-only verses, long clean songs).
- `test_direct.py`: JAMBOOK button "Abrir no Jambook" on another origin, `#add=` (incl. same-tab hash change), Android share instructions per platform, shared page dump, tab sync, shortcut recipe in sync with `EX`.
- `test_flow.py`: pending add survives reload, Android one-tap paste, duplicates, partial/no-chord check, code paste refused, copied-chords offer, paste pill on return, iOS Safari vs installed app.

All song text in the tests is invented. Keep it that way: no real lyrics in this public repo.

Also run `node --check` on the extracted `<script>` after editing `index.html`. For UI changes, take Playwright screenshots at 320 px and 390 px wide (iPhone UA and Android UA) and look at them.

## Release checklist

1. `tests/run_tests.sh` passes.
2. Bump `jambook-vNN` in `sw.js` (and `TIMG`'s `?v=` if screenshots changed).
3. Commit and push to `main`. Cloudflare deploys in ~1 minute; users get it on the next app open.
4. If the release adds a Pages Function binding or env var, set it in the Cloudflare dashboard (Workers & Pages → jambook → Settings) and redeploy.
