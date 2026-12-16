# Atalho "Copiar cifra" para iPhone

O atalho fica no menu **Compartilhar** do Safari. Na página da cifra: Compartilhar → **Copiar cifra**. Ele usa o mesmo extrator do botão JAMBOOK (só a cifra limpa, com título, artista, tom e capo), roda no próprio iPhone e não baixa nada de servidor nenhum.

Quando o atalho estiver pronto, publique o link do iCloud e coloque em `const SHORTCUT=''` no `index.html`. Com isso, o guia do iPhone passa a oferecer **Instalar atalho** no lugar dos 12 passos do botão JAMBOOK.

Jeito mais fácil: abra **/atalho.html** no iPhone. Lá tem um botão que copia o código e os 5 passos essenciais. A receita completa abaixo inclui os passos opcionais.

## Montar o atalho (uma vez, no seu iPhone)

1. **Ajustes → Apps → Atalhos → Avançado**: ligue **Permitir Executar Scripts**.
2. No app **Atalhos**, toque em **+**. Dê o nome **Copiar cifra** e escolha um ícone.
3. Toque no **ⓘ** (detalhes) e ligue **Mostrar na Planilha de Compartilhamento**. Em **Tipos**, deixe só **Páginas Web do Safari**.
4. Adicione a ação **Executar JavaScript em Página Web**. Toque em **Página Web** (aparece cinza) e escolha **Entrada do Atalho**. Apague o código de exemplo e cole o código abaixo.
5. Adicione **Se** → *Resultado do JavaScript* **não tem nenhum valor** → dentro: **Mostrar Alerta** "Nenhuma cifra encontrada nesta página." e **Parar Este Atalho**. Feche o Se.
6. Escolha uma das versões a seguir (a primeira serve pra maioria, que instala o app):
   - **App instalado na tela inicial:** **Copiar para Área de Transferência** (*Resultado do JavaScript*) → **Mostrar Notificação** "Copiada! Volte ao Jambook".
   - **Jambook usado pelo Safari, sem instalar:** **Codificar URL** (*Resultado do JavaScript*) → **Texto** `https://jambook.pages.dev/#add=` seguido de *Texto Codificado em URL* → **Abrir URLs**. A música abre direto no Jambook, sem colar.
7. Teste numa cifra: Compartilhar → Copiar cifra. Na primeira vez em cada site, o iPhone pergunta se o atalho pode acessar a página: toque em **Permitir**.
8. Para publicar: no app Atalhos, segure o atalho → **Compartilhar** → **Copiar Link do iCloud**. Me mande esse link.

> Por que duas versões? No iPhone, o app instalado na tela inicial guarda as músicas separado do Safari. Um link que abre o Jambook sempre cai no Safari, então quem instalou precisa da cópia.

## Código para colar no passo 4

Gerado do extrator `EX` do `index.html`. Se o `EX` mudar, gere de novo com:
`python3 -c "s=open('index.html').read();i=s.find('const EX=String.raw`')+20;print('(()=>{'+s[i:s.find('`;',i)]+'completion(s)})();')"`

```js
(()=>{let t='',a='',x='',k='',c='';const Q=s=>document.querySelector(s),tx=e=>((e&&(e.innerText||e.textContent))||'').trim();try{const d=JSON.parse(Q('.js-store').dataset.content).store.page.data;x=d.tab_view.wiki_tab.content;t=d.tab.song_name;a=d.tab.artist_name;const m=d.tab_view.meta||{};k=m.tonality||'';c=m.capo||''}catch(e){}if(!x){let bl=0;document.querySelectorAll('pre').forEach(p=>{const s=p.innerText||p.textContent||'';if(s.length>bl){bl=s.length;x=s}})}document.querySelectorAll('script[type="application/ld+json"]').forEach(s=>{try{[].concat(JSON.parse(s.textContent)).forEach(o=>{const y=[].concat(o['@type']||[]);if(!t&&y.includes('MusicComposition'))t=o.name||'';if(!a&&y.includes('MusicRecording')&&o.byArtist)a=o.byArtist.name||''})}catch(e){}});if(!t){const m=document.title.match(/^(.*?)\s+(chords|tabs?|ukulele|bass).*?by\s+(.*?)\s*@/i);if(m){t=m[1];a=a||m[3]}}if(!t){const q=document.title.split(/\s[-|–]\s/);t=q[0]||'';a=a||q[1]||''}if(!t)t=tx(Q('h1'));t=String(t).replace(/\s*\((cifra|tab|chords?|letra)[^)]*\)\s*$/i,'').trim();a=String(a).trim();if(a&&t.toLowerCase().startsWith(a.toLowerCase()+' - '))t=t.slice(a.length+3);if(!k){const e=Q('#cifra_tom a,#key');if(e)k=tx(e).replace(/^tom\s*:?\s*/i,'')}if(!/^[A-G][#b]?m?$/.test(k))k='';if(!c){const m=tx(Q('#cifra_capo,#capo')).match(/(\d+)/);if(m)c=m[1]}let hd='';if(x&&c&&!/capo/i.test(x.slice(0,300)))hd+='Capo: '+c+'\n';if(x&&k&&!/^\s*(tom|key)\s*:/im.test(x.slice(0,300)))hd+='Tom: '+k+'\n';if(hd)x=hd+'\n'+x.replace(/^\s*\n/,'');const s=x?'CNP|'+t+'|'+a+'\n'+x:'';completion(s)})();
```
