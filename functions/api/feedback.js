// Jambook feedback inbox. Needs a KV binding named FB.
// Optional: NTFY_TOPIC env var sends a push notification via ntfy.sh for each message.
const ADMIN_SHA = '7db790abc8984b75f8b57969dd6fd06db3e86e1761135f6e03973f86d9d88a1c';
const CORS = {'Access-Control-Allow-Origin':'*','Access-Control-Allow-Methods':'GET,POST,DELETE,OPTIONS','Access-Control-Allow-Headers':'Content-Type'};
const J = (o, st=200) => new Response(JSON.stringify(o), {status:st, headers:{'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store',...CORS}});
const cut = (v, n) => String(v ?? '').slice(0, n);
async function sha(t){const b=await crypto.subtle.digest('SHA-256',new TextEncoder().encode(t));return [...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join('')}
const admin = async req => { const k=new URL(req.url).searchParams.get('k')||''; return k && (await sha(k))===ADMIN_SHA };

export const onRequestOptions = () => new Response(null, {headers:CORS});

export async function onRequestPost({request, env}) {
  if (!env.FB) return J({ok:false, e:'no-store'}, 503);
  let b; try { b = await request.json() } catch { return J({ok:false}, 400) }
  const m = cut(b.m, 3000).trim(), song = b.song ? {t:cut(b.song.t,200), a:cut(b.song.a,200), x:cut(b.song.x,30000), nc:!!b.song.nc} : null;
  if (!m && !song) return J({ok:false, e:'empty'}, 400);
  const ip = request.headers.get('CF-Connecting-IP') || '';
  const ipk = 'rl:' + (await sha(ip)).slice(0,16);
  const n = +(await env.FB.get(ipk) || 0);
  if (n >= 10) return J({ok:false, e:'slow'}, 429);
  await env.FB.put(ipk, String(n+1), {expirationTtl:3600});
  const now = Date.now(), id = 'fb:' + String(9e15-now).padStart(16,'0') + Math.random().toString(36).slice(2,6);
  const rec = {id, at:new Date(now).toISOString(), k:cut(b.k,10), m, c:cut(b.c,200), song, v:cut(b.v,20), lang:cut(b.lang,5),
    ua:cut(request.headers.get('User-Agent'),300), cc:(request.cf&&request.cf.country)||''};
  await env.FB.put(id, JSON.stringify(rec));
  if (env.NTFY_TOPIC) {
    const ic = {ideia:'💡 Ideia', bug:'🐞 Problema', amor:'❤️ Elogio', cifra:'🎸 Cifra com problema'}[rec.k] || '💬 Mensagem';
    const msg = (m || '(sem texto)') + (song ? '\n\n🎵 ' + song.t + (song.a?' — '+song.a:'') : '') + (rec.c ? '\n📇 ' + rec.c : '') + '\n' + rec.cc + ' · ' + rec.lang;
    try { await fetch('https://ntfy.sh/', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({topic:env.NTFY_TOPIC, title:'Jambook · ' + ic, message:msg.slice(0,3500), click:'https://jambook.pages.dev/caixa'})}) } catch {}
  }
  return J({ok:true});
}

export async function onRequestGet({request, env}) {
  if (!(await admin(request))) return J({ok:false}, 403);
  if (!env.FB) return J({ok:false, e:'no-store'}, 503);
  const l = await env.FB.list({prefix:'fb:', limit:500});
  const items = (await Promise.all(l.keys.map(k => env.FB.get(k.name)))).filter(Boolean).map(x => JSON.parse(x));
  return J({ok:true, items});
}

export async function onRequestDelete({request, env}) {
  if (!(await admin(request))) return J({ok:false}, 403);
  const id = new URL(request.url).searchParams.get('id') || '';
  if (!id.startsWith('fb:')) return J({ok:false}, 400);
  await env.FB.delete(id);
  return J({ok:true});
}
