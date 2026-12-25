// Offline check of the tuner's string following (track() in index.html): someone tunes the six strings one after the
// other without damping them, so each new string starts while the previous one still rings. Also: talking must not move
// the display, and turning a peg must stay on the same string. Run: node tests/tuner_flow.js [--check]
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const { pitch, track, tkNew } = new Function(src.slice(src.indexOf('// ── pitch-core-start'), src.indexOf('// ── pitch-core-end')) + '\nreturn{pitch,track,tkNew};')();
const sr = 48000, W = 4096, STD = [40, 45, 50, 55, 59, 64], hz = m => 440 * 2 ** ((m - 69) / 12);
let seed = 11; const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648), noise = () => (rnd() + rnd() + rnd() - 1.5) * .8;
const H = m => [m < 47 ? .15 : m < 56 ? .45 : .9, 1, .8, .6, .45, .35, .25, .2];
// adds a pluck at time t0; bend(t) = semitones added over time (turning the peg)
function add(x, m, t0, g, bend, dec = .7) {
  const h = H(m), ph = h.map(() => rnd() * 6.28), s0 = Math.floor(t0 * sr);
  for (let i = s0; i < x.length; i++) { const t = (i - s0) / sr, f = hz(m + (bend ? bend(t) : 0)); let v = 0;
    for (let k = 0; k < h.length; k++) { ph[k] += 2 * Math.PI * f * (k + 1) * Math.sqrt(1 + .00012 * (k + 1) ** 2) / sr; v += h[k] * Math.exp(-(dec + .3 * k) * t) * Math.sin(ph[k]) }
    x[i] += g * .35 * v + (t < .02 ? g * .4 * noise() * (1 - t / .02) : 0) }
}
const room = sec => { const x = new Float32Array(Math.floor(sec * sr)); for (let i = 0; i < x.length; i++) x[i] = .0008 * noise(); return x };
function run(x, A = STD, lock = null, T = track, S = tkNew()) { const out = []; for (let e = W, n = 0; e < x.length; e += Math.floor(.04 * sr), n++) { const v = T(S, pitch(x.subarray(e - W, e), sr, 60, 1100), 1e6 + n * 40, A, lock); out.push([e / sr, v]) } return out }
// follow the display: undefined keeps what was there
const shown = o => { let c = null; return o.map(([t, v]) => [t, c = v === undefined ? c : v]) };
function flow(gap, gains, off, T, S) { const x = room(gap * 6 + 1), d = []; STD.forEach((m, i) => add(x, m + off[i] / 100, .3 + i * gap, gains[i]));
  const o = shown(run(x, STD, null, T, S && S())); let wrong = 0, late = 0, cents = [];
  STD.forEach((m, i) => { const t0 = .3 + i * gap, w = o.filter(([t]) => t >= t0 && t < t0 + gap), k = w.findIndex(([, v]) => v && !v.hold && v.si === i); d.push(k < 0 ? null : Math.round((w[k][0] - t0) * 1000));
    if (k >= 0) for (const [, v] of w.slice(k)) { late++; if (!v || v.si !== i) wrong++; else if (!v.hold) cents.push(Math.abs(v.c - off[i])) } });
  cents.sort((a, b) => a - b); return { delay_ms: d, wrong_after: late ? +(wrong / late * 100).toFixed(1) : 100, cents_p95: cents.length ? +cents[Math.floor(cents.length * .95)].toFixed(1) : null } }
module.exports = { flow, run, shown, room, add, pitch, STD, sr };
if (require.main === module) {
  let bad = 0; const ok = (n, v, x) => { console.log((v ? 'OK ' : 'FAIL ') + n, x === undefined ? '' : JSON.stringify(x)); if (!v) bad++ };
  const Z = [0, 0, 0, 0, 0, 0];
  for (const [n, gap, g, off] of [['in tune, 3 s apart', 3, [.5, .5, .5, .5, .5, .5], Z], ['quick, 1.5 s apart', 1.5, [.5, .5, .5, .5, .5, .5], Z],
    ['detuned', 2.5, [.5, .5, .5, .5, .5, .5], [-40, 35, -60, 25, -30, 45]], ['next one softer', 3, [.6, .4, .4, .3, .3, .3], Z], ['far from the phone', 3, [.03, .03, .03, .03, .03, .03], Z]]) {
    const r = flow(gap, g, off); ok('six strings, ' + n, r.delay_ms.every(d => d !== null && d <= 700) && r.wrong_after <= 3 && r.cents_p95 <= 8, r) }
  // peg: low E from 3 semitones flat up to pitch in 4 s, plucked every 2 s
  { const x = room(6.5), up = t0 => t => Math.min(0, -3 + (t + t0) * .75); for (const t0 of [0, 2, 4]) { const y = room(6.5); add(y, 40, .3 + t0, .5, up(t0)); const c = t0 < 4 ? Math.floor((.3 + t0 + 2) * sr) : y.length; for (let i = 0; i < c; i++) x[i] += y[i] }
    const o = shown(run(x)).filter(([t]) => t > .8), e = o.filter(([, v]) => v && v.si === 0).length / o.length, z = o[o.length - 1][1]; ok('turning the peg stays on E and lands in tune', e > .95 && Math.abs(z.c) <= 5, [+e.toFixed(2), Math.round(z.c)]) }
  // talking: voice-like tone, 95–150 Hz, always sliding, syllables with gaps
  { const x = room(8); let ph = 0; for (let i = 0; i < x.length; i++) { const t = i / sr, f = 118 + 22 * Math.sin(2 * Math.PI * .9 * t) + 9 * Math.sin(2 * Math.PI * 2.3 * t + 1), s = Math.max(0, Math.sin(2 * Math.PI * 1.9 * t)); ph += 2 * Math.PI * f / sr; let v = 0; for (let k = 1; k < 12; k++) v += Math.sin(ph * k) / k; x[i] += .12 * s * v }
    const o = run(x), n = o.filter(([, v]) => v && !v.hold).length / o.length; ok('talking barely moves it', n < .12, +n.toFixed(2)) }
  process.exit(bad && process.argv[2] === '--check' ? 1 : 0);
}
