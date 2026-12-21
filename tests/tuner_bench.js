// Offline check of the tuner's pitch detector on synthetic plucked strings (no browser, no microphone).
// Run: node tests/tuner_bench.js   It reads pitch() and its helpers straight from index.html.
// Each case: a pluck with real-guitar traits (weak fundamental on the low strings, inharmonic overtones, an
// attack noise burst, decay over 4 s, room noise), at several loudness levels and detunings.
const fs = require('fs'), path = require('path');
const src = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
const a = src.indexOf('// ── pitch-core-start'), b = src.indexOf('// ── pitch-core-end');
if (a < 0 || b < 0) { console.log('pitch core markers not found'); process.exit(1) }
const pitch = new Function(src.slice(a, b) + '\nreturn pitch;')();
let seed = 7; const rnd = () => ((seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648);
const gauss = () => { let u = 0; for (let i = 0; i < 6; i++) u += rnd(); return (u - 3) * 0.7 };
function pluck(f, gain, sr, sec, noise, fund) {
  const n = Math.floor(sr * sec), x = new Float32Array(n), B = 0.00012;
  const H = [fund, 1, .8, .6, .45, .35, .25, .2, .15, .1, .08, .06];
  for (let k = 0; k < H.length; k++) {
    const fk = f * (k + 1) * Math.sqrt(1 + B * (k + 1) * (k + 1)); if (fk > sr / 2.2) break;
    const ph = rnd() * 6.28, dec = 0.9 + 0.35 * k;
    for (let i = 0; i < n; i++) { const t = i / sr; x[i] += H[k] * Math.exp(-dec * t) * Math.sin(2 * Math.PI * fk * t + ph) }
  }
  let m = 0; for (const v of x) m = Math.max(m, Math.abs(v));
  for (let i = 0; i < n; i++) { const t = i / sr; x[i] = x[i] / m * gain + (t < .025 ? gain * .6 * gauss() * (1 - t / .025) : 0) + noise * gauss() }
  return x;
}
const sr = 48000, W = 4096, strings = [[40, 'E2'], [45, 'A2'], [50, 'D3'], [55, 'G3'], [59, 'B3'], [64, 'E4'], [38, 'D2 drop'], [69, 'A4 uke']];
let tot = 0, det = 0, wrong = 0, errs = [];
for (const [m, nm] of strings) for (const gain of [0.4, 0.05, 0.008]) for (const off of [-30, 0, 17]) {
  const f = 440 * 2 ** ((m - 69) / 12) * 2 ** (off / 1200), fund = m < 47 ? 0.15 : m < 56 ? 0.45 : 0.9;
  const x = pluck(f, gain, sr, 3, 0.0006, fund);
  for (let s = Math.floor(0.06 * sr); s + W < x.length; s += Math.floor(0.05 * sr)) {
    const fr = x.subarray(s, s + W); let e = 0; for (const v of fr) e += v * v;
    if (Math.sqrt(e / W) < 0.0012) continue; // the string has died away: not counted
    tot++; const r = pitch(fr, sr); if (!r || !r.f) continue; det++;
    const c = 1200 * Math.log2(r.f / f); if (Math.abs(c) > 50) { wrong++; continue } errs.push(Math.abs(c));
  }
}
errs.sort((p, q) => p - q);
const res = { frames: tot, detected: +(det / tot * 100).toFixed(1), wrong_note: +(wrong / tot * 100).toFixed(2), cents_median: +errs[errs.length >> 1].toFixed(2), cents_p95: +errs[Math.floor(errs.length * .95)].toFixed(2) };
console.log(JSON.stringify(res));
if (process.argv[2] === '--check') process.exit(res.detected >= 90 && res.wrong_note <= 0.5 && res.cents_median <= 2 && res.cents_p95 <= 4 ? 0 : 1);
