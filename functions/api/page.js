// Busca a página de uma cifra para o Jambook (o navegador não pode, por causa do CORS).
// Só GET, só http(s), só HTML, até 4 MB. Responde só ao próprio app.
const MAX = 4 * 1024 * 1024;
const UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.0 Mobile/15E148 Safari/604.1';

const err = (status, msg) => new Response(JSON.stringify({ error: msg }), {
  status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' }
});

function badHost(h) {
  h = h.toLowerCase();
  return h === 'localhost' || h.endsWith('.localhost') || h.endsWith('.local') || h.endsWith('.internal') ||
    /^[\d.]+$/.test(h) || h.includes(':') || !h.includes('.');
}

export async function onRequestGet({ request }) {
  if (request.headers.get('x-jambook') !== '1') return err(403, 'forbidden');
  const raw = new URL(request.url).searchParams.get('url') || '';
  let u;
  try { u = new URL(raw) } catch (e) { return err(400, 'bad-url') }
  if (!/^https?:$/.test(u.protocol) || badHost(u.hostname) || u.username || u.password) return err(400, 'bad-url');
  let r;
  try {
    r = await fetch(u.toString(), {
      redirect: 'follow',
      headers: { 'user-agent': UA, 'accept': 'text/html,application/xhtml+xml', 'accept-language': 'pt-BR,pt;q=0.9,en;q=0.8' },
      cf: { cacheTtl: 3600, cacheEverything: true }
    });
  } catch (e) { return err(502, 'fetch-failed') }
  if (!r.ok) { const t = (await r.text()).slice(0, 200).replace(/\s+/g, ' '); return err(502, 'status-' + r.status + ' server=' + (r.headers.get('server') || '') + ' cfray=' + (r.headers.get('cf-ray') ? 1 : 0) + ' ' + t) }
  const ct = r.headers.get('content-type') || '';
  if (!/html|xml|text\/plain/i.test(ct)) return err(415, 'not-html');
  const len = +r.headers.get('content-length') || 0;
  if (len > MAX) return err(413, 'too-big');
  const body = await r.text();
  if (body.length > MAX) return err(413, 'too-big');
  return new Response(body, {
    headers: {
      'content-type': 'text/plain; charset=utf-8',
      'x-final-url': r.url,
      'cache-control': 'private, max-age=600',
      'x-content-type-options': 'nosniff'
    }
  });
}
