// Texturas procedurales: fachadas, suelos, señalización horizontal, hojas. Todo se genera al arrancar.
import * as THREE from 'three';
export const R = (s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; })(4242);
const r = (a, b) => a + R() * (b - a), pick = a => a[R() * a.length | 0];
export function lienzo(w, h = w) { const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d', { willReadFrequently: true }); return [c, g]; }
function ruido(g, w, h, amp, tam = 1) { // grano aditivo
  const d = g.getImageData(0, 0, w, h), a = d.data;
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = (y * w + x) * 4; const n = (R() - .5) * amp; a[i] += n; a[i + 1] += n; a[i + 2] += n; }
  g.putImageData(d, 0, 0);
}
function manchas(g, w, h, n, col, a, rmin, rmax) { for (let i = 0; i < n; i++) { const x = r(0, w), y = r(0, h), q = r(rmin, rmax); for (const ox of [-w, 0, w]) for (const oy of [-h, 0, h]) { if (x + ox < -q || x + ox > w + q || y + oy < -q || y + oy > h + q) continue; const gr = g.createRadialGradient(x + ox, y + oy, 0, x + ox, y + oy, q); gr.addColorStop(0, `rgba(${col},${a})`); gr.addColorStop(1, `rgba(${col},0)`); g.fillStyle = gr; g.fillRect(x + ox - q, y + oy - q, q * 2, q * 2); } } }

// --------- capa de fachada: color, datos (R=tinte G=rugosidad B=ventana), altura ---------
function capa(S) { const [c, g] = lienzo(S), [d, e] = lienzo(S), [h, f] = lienzo(S); g.fillStyle = '#fff'; g.fillRect(0, 0, S, S); e.fillStyle = 'rgb(255,215,0)'; e.fillRect(0, 0, S, S); f.fillStyle = 'rgb(128,128,128)'; f.fillRect(0, 0, S, S); return { S, c, g, d, e, h, f }; }
const caja = (l, x, y, w, h, col, dat, alt) => { if (col) { l.g.fillStyle = col; l.g.fillRect(x, y, w, h); } if (dat) { l.e.fillStyle = dat; l.e.fillRect(x, y, w, h); } if (alt != null) { l.f.fillStyle = `rgb(${alt},${alt},${alt})`; l.f.fillRect(x, y, w, h); } };
function ladrillo(l) {
  const S = l.S, rows = 160, rh = S / rows, bw = S / 52;
  l.g.fillStyle = '#d9cfc6'; l.g.fillRect(0, 0, S, S); l.f.fillStyle = 'rgb(112,112,112)'; l.f.fillRect(0, 0, S, S);
  for (let i = 0; i < rows; i++) for (let j = -1; j < 53; j++) { const v = 205 + r(-28, 38); l.g.fillStyle = `rgb(${v | 0},${v - 6 | 0},${v - 10 | 0})`; const x = j * bw + (i % 2 ? bw / 2 : 0); l.g.fillRect(x, i * rh, bw - S / 900, rh - S / 700); l.f.fillStyle = 'rgb(132,132,132)'; l.f.fillRect(x, i * rh, bw - S / 900, rh - S / 700); }
}
function revoco(l) { ruido(l.g, l.S, l.S, 14); manchas(l.g, l.S, l.S, 60, '120,105,85', .07, l.S * .03, l.S * .18); manchas(l.g, l.S, l.S, 30, '255,255,250', .14, l.S * .04, l.S * .2); }
function vidrio(l, x, y, w, h) {
  const gr = l.g.createLinearGradient(x, y, x + w * .4, y + h); gr.addColorStop(0, '#59676f'); gr.addColorStop(.5, '#3c474e'); gr.addColorStop(1, '#2a3238'); l.g.fillStyle = gr; l.g.fillRect(x, y, w, h);
  if (R() < .6) { l.g.fillStyle = `rgba(230,225,212,${r(.25, .5)})`; const k = r(.2, .5) * w; l.g.fillRect(x, y, k * .8, h); if (R() < .6) l.g.fillRect(x + w - k * .6, y, k * .6, h); }
  l.e.fillStyle = `rgb(0,24,${r(150, 255) | 0})`; l.e.fillRect(x, y, w, h); l.f.fillStyle = 'rgb(70,70,70)'; l.f.fillRect(x, y, w, h);
}
function ventana(l, x, y, w, h, o = {}) {
  const u = l.S / 1024, fr = o.marco || '#e9e8e4', t = 5 * u;
  l.g.fillStyle = 'rgba(40,28,20,.35)'; l.g.fillRect(x - 3 * u, y - 3 * u, w + 6 * u, h + 8 * u);
  caja(l, x, y, w, h, fr, 'rgb(0,110,0)', 88);
  const n = o.hojas || 2, iw = (w - t * (n + 1)) / n; for (let i = 0; i < n; i++) vidrio(l, x + t + i * (iw + t), y + t, iw, h - 2 * t);
  const p = o.pers ?? pick([0, 0, .15, .3, .45, .65, 1]); // persiana
  if (p > 0) { const ph = (h - 2 * t) * p, pc = o.pcol || pick(['#e8e4d8', '#ddd6c4', '#cfc6b0', '#f0eee8']); caja(l, x + t, y + t, w - 2 * t, ph, pc, 'rgb(0,170,0)', 98); l.g.fillStyle = 'rgba(70,60,45,.33)'; for (let q = 0; q < ph; q += 6 * u) l.g.fillRect(x + t, y + t + q, w - 2 * t, 1.6 * u); }
  caja(l, x - 8 * u, y + h, w + 16 * u, 7 * u, o.alf || '#cfc8bb', 'rgb(0,190,0)', 185); l.g.fillStyle = 'rgba(30,20,12,.28)'; l.g.fillRect(x - 6 * u, y + h + 7 * u, w + 12 * u, 5 * u);
  const gr = l.g.createLinearGradient(0, y + h + 8 * u, 0, y + h + 60 * u); gr.addColorStop(0, 'rgba(90,75,60,.16)'); gr.addColorStop(1, 'rgba(90,75,60,0)'); l.g.fillStyle = gr; l.g.fillRect(x + w * .1, y + h + 8 * u, w * .8, 52 * u);
  if (o.reja) { l.g.strokeStyle = o.reja; l.g.lineWidth = 2.6 * u; l.g.beginPath(); for (let q = 0; q <= w; q += 13 * u) { l.g.moveTo(x + q, y); l.g.lineTo(x + q, y + h); } l.g.moveTo(x, y + h * .33); l.g.lineTo(x + w, y + h * .33); l.g.moveTo(x, y + h * .8); l.g.lineTo(x + w, y + h * .8); l.g.stroke(); }
}
function fachada(tipo, S) {
  const l = capa(S), c = S / 4, u = S / 1024;
  if (tipo === 'brick' || tipo === 'brickm') ladrillo(l); if (tipo !== 'office' && tipo !== 'ind') revoco(l);
  const marco = { plaster: '#e4e2dc', brick: '#b9b6ae', brickm: '#f3f3f1', casa: '#f1efe9' }[tipo];
  for (let f = 0; f < 4; f++) for (let b = 0; b < 4; b++) {
    const x = b * c, y = f * c;
    if (tipo === 'plaster') { if (b === 1) ventana(l, x + 68 * u, y + 48 * u, 122 * u, 186 * u, { marco }); else ventana(l, x + (b === 3 ? 82 : 70) * u, y + 66 * u, (b === 3 ? 92 : 118) * u, 112 * u, { marco }); if (f % 1 === 0) { caja(l, x, y + c - 7 * u, c, 6 * u, 'rgba(120,105,90,.22)', null, 150); } }
    if (tipo === 'brick') { if (b === 1) ventana(l, x + 60 * u, y + 46 * u, 136 * u, 188 * u, { marco, hojas: 2 }); else ventana(l, x + (b === 2 ? 88 : 64) * u, y + 62 * u, (b === 2 ? 80 : 128) * u, 108 * u, { marco, hojas: b === 2 ? 1 : 2 }); caja(l, x, y + c - 10 * u, c, 9 * u, 'rgba(225,215,200,.5)', null, 140); }
    if (tipo === 'brickm') { // paños blancos y persianas, como en Sevilla Este
      const w = (b % 2 ? 150 : 128) * u, xx = x + (c - w) / 2; if (b % 2 === 0) { caja(l, xx - 26 * u, y + 58 * u, w + 52 * u, 118 * u, '#efeeea', 'rgb(20,200,0)', 140); } if (b === 1) ventana(l, xx, y + 46 * u, w, 188 * u, { marco }); else ventana(l, xx, y + 62 * u, w, 110 * u, { marco }); }
    if (tipo === 'casa') { ventana(l, x + 78 * u, y + 62 * u, 100 * u, 140 * u, { marco: pick(['#f1efe9', '#5d4630', '#3f5a47']), reja: pick(['#23211f', '#2a2a28', '#f2f0ea']), pers: pick([0, .3, 1]) }); }
    if (tipo === 'office') { caja(l, x, y, c, c, '#d6d6d2', 'rgb(200,150,0)', 128); const n = 2, w = c / n; for (let i = 0; i < n; i++) { vidrio(l, x + i * w + 4 * u, y + 40 * u, w - 8 * u, 150 * u); } caja(l, x, y + 34 * u, c, 6 * u, '#b9bcbc', 'rgb(0,80,0)', 170); caja(l, x, y + 190 * u, c, 6 * u, '#b9bcbc', 'rgb(0,80,0)', 170); for (let i = 0; i < n; i++) caja(l, x + i * w - 3 * u, y, 6 * u, c, '#aeb2b3', 'rgb(0,80,0)', 180); if (R() < .3) caja(l, x + 6 * u, y + 40 * u, w - 12 * u, r(30, 120) * u, '#dcd8cc', 'rgb(0,170,0)', 90); }
    if (tipo === 'ind') { for (let i = 0; i < 32; i++) { const v = i % 2 ? 236 : 208; l.g.fillStyle = `rgb(${v},${v},${v})`; l.g.fillRect(x + i * c / 32, y, c / 32, c); const a = i % 2 ? 150 : 108; l.f.fillStyle = `rgb(${a},${a},${a})`; l.f.fillRect(x + i * c / 32, y, c / 32, c); } l.e.fillStyle = 'rgb(255,120,0)'; l.e.fillRect(x, y, c, c); if (f === 1) { caja(l, x, y + 70 * u, c, 86 * u, '#8a8f90', 'rgb(0,80,0)', 120); for (let i = 0; i < 3; i++) vidrio(l, x + 6 * u + i * c / 3, y + 76 * u, c / 3 - 10 * u, 74 * u); } }
  }
  if (tipo === 'ind' || tipo === 'office') { ruido(l.g, S, S, 8); manchas(l.g, S, S, 26, '110,100,85', .08, S * .04, S * .16); }
  // chorretones
  for (let i = 0; i < 46; i++) { const x = r(0, S), y = r(0, S), h = r(30, 150) * u, w = r(2, 9) * u; const gr = l.g.createLinearGradient(0, y, 0, y + h); gr.addColorStop(0, 'rgba(70,58,44,.17)'); gr.addColorStop(1, 'rgba(70,58,44,0)'); l.g.fillStyle = gr; l.g.fillRect(x, y, w, h); }
  return l;
}
// 16 módulos de planta baja (3,4 x 3,4 m)
function bajos(S) {
  const l = capa(S), c = S / 4, u = S / 1024; revoco(l);
  const zoc = (x, y, col) => caja(l, x, y + c - 62 * u, c, 62 * u, col, 'rgb(0,140,0)', 142);
  const tienda = (x, y, col, luz = 255) => { caja(l, x + 10 * u, y + 60 * u, c - 20 * u, c - 60 * u, '#3a3c3e', 'rgb(0,90,0)', 100); const gr = l.g.createLinearGradient(0, y + 66 * u, 0, y + c); gr.addColorStop(0, '#8f8878'); gr.addColorStop(.6, '#5d574c'); gr.addColorStop(1, '#3c3a36'); l.g.fillStyle = gr; for (const [a, w] of [[18, 128], [152, 86]]) { l.g.fillStyle = gr; l.g.fillRect(x + a * u, y + 68 * u, w * u, c - 76 * u); l.e.fillStyle = `rgb(0,20,${luz})`; l.e.fillRect(x + a * u, y + 68 * u, w * u, c - 76 * u); } for (let i = 0; i < 26; i++) { l.g.fillStyle = `hsla(${r(10, 60) + (R() < .25 ? 180 : 0)},${r(8, 34)}%,${r(28, 62)}%,.5)`; const w = r(8, 26) * u, h = r(10, 40) * u; l.g.fillRect(x + r(20, 215) * u, y + r(120, 212) * u, w, h); } l.g.fillStyle = '#50565a'; l.g.fillRect(x + 190 * u, y + 150 * u, 5 * u, 40 * u); caja(l, x + 4 * u, y + 14 * u, c - 8 * u, 46 * u, col, 'rgb(0,130,0)', 170); };
  const cierre = (x, y, col) => { caja(l, x + 12 * u, y + 34 * u, c - 24 * u, c - 34 * u, col, 'rgb(0,110,0)', 104); for (let q = 34; q < 256; q += 9) { l.g.fillStyle = 'rgba(25,25,25,.3)'; l.g.fillRect(x + 12 * u, y + q * u, c - 24 * u, 2 * u); l.f.fillStyle = 'rgb(122,122,122)'; l.f.fillRect(x + 12 * u, y + (q + 3) * u, c - 24 * u, 4 * u); } };
  const portal = (x, y, col) => { caja(l, x + 34 * u, y + 26 * u, c - 68 * u, c - 26 * u, '#c9c3b6', 'rgb(0,120,0)', 160); caja(l, x + 48 * u, y + 40 * u, c - 96 * u, c - 40 * u, col, 'rgb(0,70,0)', 92); for (let i = 0; i < 2; i++) { l.g.fillStyle = '#55503f'; l.g.fillRect(x + (56 + i * 76) * u, y + 52 * u, 68 * u, 186 * u); l.e.fillStyle = 'rgb(0,24,235)'; l.e.fillRect(x + (56 + i * 76) * u, y + 52 * u, 68 * u, 186 * u); l.g.strokeStyle = col; l.g.lineWidth = 3 * u; for (let q = 1; q < 5; q++) { l.g.beginPath(); l.g.moveTo(x + (56 + i * 76 + q * 13.6) * u, y + 52 * u); l.g.lineTo(x + (56 + i * 76 + q * 13.6) * u, y + 238 * u); l.g.stroke(); } } l.g.fillStyle = '#d8b25a'; l.g.fillRect(x + 122 * u, y + 140 * u, 4 * u, 24 * u); caja(l, x + 212 * u, y + 118 * u, 16 * u, 30 * u, '#8f9294', 'rgb(0,60,0)', 170); };
  const F = [
    (x, y) => { zoc(x, y, '#8d7f70'); portal(x, y, '#4b3526'); }, (x, y) => { zoc(x, y, '#a89f92'); portal(x, y, '#2f3b37'); }, (x, y) => { zoc(x, y, '#8d7f70'); ventana(l, x + 70 * u, y + 60 * u, 116 * u, 110 * u, { reja: '#2b2a28' }); }, (x, y) => { zoc(x, y, '#a89f92'); ventana(l, x + 78 * u, y + 60 * u, 100 * u, 106 * u, { reja: '#f0eee8' }); },
    (x, y) => tienda(x, y, '#3b5a6b'), (x, y) => tienda(x, y, '#7a2f2a'), (x, y) => tienda(x, y, '#e6e1d2'), (x, y) => tienda(x, y, '#3d5a3f', 220),
    (x, y) => { zoc(x, y, '#8d7f70'); cierre(x, y, '#9da1a2'); }, (x, y) => { zoc(x, y, '#a89f92'); cierre(x, y, '#7d8a7c'); }, (x, y) => { zoc(x, y, '#8d7f70'); cierre(x, y, '#c3c1b9'); l.g.save(); l.g.strokeStyle = 'rgba(50,70,140,.7)'; l.g.lineWidth = 5 * u; l.g.beginPath(); l.g.moveTo(x + 50 * u, y + 180 * u); l.g.bezierCurveTo(x + 90 * u, y + 90 * u, x + 120 * u, y + 230 * u, x + 200 * u, y + 130 * u); l.g.stroke(); l.g.restore(); }, (x, y) => { caja(l, x + 8 * u, y + 30 * u, c - 16 * u, c - 30 * u, '#6f7374', 'rgb(0,120,0)', 100); for (let q = 0; q < 8; q++) { l.g.fillStyle = 'rgba(20,20,20,.35)'; l.g.fillRect(x + (12 + q * 30) * u, y + 30 * u, 2 * u, c); } },
    (x, y) => zoc(x, y, '#8d7f70'), (x, y) => zoc(x, y, '#a89f92'), (x, y) => { zoc(x, y, '#4f6e93'); ventana(l, x + 76 * u, y + 66 * u, 100 * u, 120 * u, { reja: '#23211f' }); }, (x, y) => { zoc(x, y, '#c08a3e'); caja(l, x + 74 * u, y + 40 * u, 108 * u, c - 40 * u, '#5b3f29', 'rgb(0,130,0)', 96); l.g.strokeStyle = 'rgba(20,10,5,.5)'; l.g.lineWidth = 3 * u; for (const [a, b] of [[84, 54], [132, 54], [84, 150], [132, 150]]) l.g.strokeRect(x + a * u, y + b * u, 40 * u, 84 * u); }];
  F.forEach((f, i) => f((i % 4) * c, (i >> 2) * c)); return l;
}
function azotea(S) { const l = capa(S); l.g.fillStyle = '#b9aa98'; l.g.fillRect(0, 0, S, S); const n = 40, w = S / n; for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const v = r(-16, 16); l.g.fillStyle = `rgb(${186 + v | 0},${164 + v | 0},${146 + v | 0})`; l.g.fillRect(i * w, j * w, w - 1, w - 1); } manchas(l.g, S, S, 40, '60,55,50', .18, S * .03, S * .16); l.e.fillStyle = 'rgb(140,225,0)'; l.e.fillRect(0, 0, S, S); return l; }
// --------- suelos ---------
function asfalto(S) {
  const l = capa(S); l.g.fillStyle = '#83807b'; l.g.fillRect(0, 0, S, S); ruido(l.g, S, S, 52); manchas(l.g, S, S, 50, '40,38,36', .16, S * .04, S * .2); manchas(l.g, S, S, 30, '150,144,134', .12, S * .04, S * .2);
  const grieta = (g, col, lw, seed) => { g.strokeStyle = col; g.lineCap = 'round'; for (const k of seed) { let [x, y, a] = k; g.beginPath(); g.moveTo(x, y); for (let i = 0; i < 26; i++) { a += Math.sin(i * 12.9 + x) * .7; x += Math.cos(a) * S * .012; y += Math.sin(a) * S * .012; g.lineTo(x, y); } g.lineWidth = lw; g.stroke(); } };
  const sd = Array.from({ length: 11 }, () => [r(S * .1, S * .7), r(S * .1, S * .7), r(0, 6.28)]); grieta(l.g, 'rgba(38,36,34,.34)', S / 620, sd);
  for (let i = 0; i < 3; i++) { const x = r(0, S * .7), y = r(0, S * .7), w = r(.1, .26) * S, h = r(.06, .16) * S; l.g.fillStyle = 'rgba(48,47,46,.24)'; l.g.fillRect(x, y, w, h); l.g.strokeStyle = 'rgba(28,27,26,.34)'; l.g.lineWidth = S / 560; l.g.strokeRect(x, y, w, h); }
  l.f.fillStyle = 'rgb(128,128,128)'; l.f.fillRect(0, 0, S, S); ruido(l.f, S, S, 110); grieta(l.f, 'rgb(80,80,80)', S / 560, sd); l.e.fillStyle = 'rgb(0,196,0)'; l.e.fillRect(0, 0, S, S); manchas(l.e, S, S, 24, '0,140,0', .5, S * .03, S * .1);
  l.g.fillStyle = 'rgba(255,255,255,.0)'; return l;
}
function acera(S) { // baldosa sevillana de botones y cuadros
  const l = capa(S), n = 20, w = S / n; for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const v = r(-13, 13), warm = R() < .04 ? 14 : 0; l.g.fillStyle = `rgb(${172 + v + warm | 0},${164 + v | 0},${152 + v - warm | 0})`; l.g.fillRect(i * w, j * w, w, w); l.g.strokeStyle = 'rgba(70,62,54,.5)'; l.g.lineWidth = S / 700; l.g.strokeRect(i * w, j * w, w, w); l.g.beginPath(); l.g.strokeStyle = 'rgba(95,87,78,.35)'; for (let k = 1; k < 4; k++) { l.g.moveTo(i * w + k * w / 4, j * w); l.g.lineTo(i * w + k * w / 4, j * w + w); l.g.moveTo(i * w, j * w + k * w / 4); l.g.lineTo(i * w + w, j * w + k * w / 4); } l.g.stroke(); l.f.strokeStyle = 'rgb(70,70,70)'; l.f.lineWidth = S / 420; l.f.strokeRect(i * w, j * w, w, w); }
  ruido(l.g, S, S, 16); manchas(l.g, S, S, 46, '60,52,44', .15, S * .02, S * .12); for (let i = 0; i < 70; i++) { l.g.fillStyle = 'rgba(52,48,44,.35)'; l.g.beginPath(); l.g.arc(r(0, S), r(0, S), r(1, 3.4) * S / 1024, 0, 7); l.g.fill(); } l.e.fillStyle = 'rgb(0,205,0)'; l.e.fillRect(0, 0, S, S); return l;
}
function cesped(S) { const l = capa(S); l.g.fillStyle = '#5f6b35'; l.g.fillRect(0, 0, S, S); manchas(l.g, S, S, 60, '142,124,74', .3, S * .04, S * .17); manchas(l.g, S, S, 60, '58,82,32', .38, S * .03, S * .15); for (let i = 0; i < 26000 * S / 1024; i++) { const x = r(0, S), y = r(0, S), v = r(0, 1); l.g.strokeStyle = `rgba(${70 + v * 80 | 0},${84 + v * 62 | 0},${30 + v * 34 | 0},.55)`; l.g.lineWidth = S / 900; l.g.beginPath(); l.g.moveTo(x, y); l.g.lineTo(x + r(-3, 3), y - r(3, 9)); l.g.stroke(); } l.f.drawImage(l.c, 0, 0); l.e.fillStyle = 'rgb(0,235,0)'; l.e.fillRect(0, 0, S, S); return l; }
function albero(S) { const l = capa(S); l.g.fillStyle = '#aa9a80'; l.g.fillRect(0, 0, S, S); ruido(l.g, S, S, 40); manchas(l.g, S, S, 50, '196,160,98', .25, S * .05, S * .2); manchas(l.g, S, S, 40, '96,92,86', .26, S * .04, S * .2); l.e.fillStyle = 'rgb(0,232,0)'; l.e.fillRect(0, 0, S, S); ruido(l.f, S, S, 60); return l; }
function bordillo(S) { const l = capa(S); const n = 8, w = S / n; for (let i = 0; i < n; i++) { const v = r(-10, 10); l.g.fillStyle = `rgb(${176 + v | 0},${172 + v | 0},${163 + v | 0})`; l.g.fillRect(i * w, 0, w, S); l.g.fillStyle = 'rgba(50,46,42,.6)'; l.g.fillRect(i * w, 0, S / 340, S); } ruido(l.g, S, S, 30); manchas(l.g, S, S, 30, '50,46,42', .16, S * .03, S * .12); l.e.fillStyle = 'rgb(0,190,0)'; l.e.fillRect(0, 0, S, S); return l; }
function apilar(caps, S, aniso) {
  const n = caps.length, col = new Uint8Array(S * S * 4 * n), dat = new Uint8Array(S * S * 4 * n);
  caps.forEach((l, k) => {
    const o = k * S * S * 4, a = l.g.getImageData(0, 0, S, S).data, b = l.e.getImageData(0, 0, S, S).data, h = l.f.getImageData(0, 0, S, S).data;
    for (let y = 0; y < S; y++) { const Y = S - 1 - y; for (let x = 0; x < S; x++) { const i = (y * S + x) * 4, j = o + (Y * S + x) * 4; col[j] = a[i]; col[j + 1] = a[i + 1]; col[j + 2] = a[i + 2];
      const hx = h[(y * S + (x + 1) % S) * 4] - h[(y * S + (x + S - 1) % S) * 4], hy = h[(((y + 1) % S) * S + x) * 4] - h[(((y + S - 1) % S) * S + x) * 4];
      col[j + 3] = Math.max(0, Math.min(255, 128 - hx * .8)); dat[j] = b[i]; dat[j + 1] = b[i + 1]; dat[j + 2] = b[i + 2]; dat[j + 3] = Math.max(0, Math.min(255, 128 + hy * .8)); } }
    l.c.width = l.d.width = l.h.width = 1;
  });
  return [col, dat].map((d, qi) => { const t = new THREE.DataArrayTexture(d, S, S, n); t.format = THREE.RGBAFormat; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.generateMipmaps = true; t.anisotropy = aniso; if (qi === 0) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; t.onUpdate = () => { t.image.data = null; t.onUpdate = null; }; return t; });
}
export const texEdificios = (S, an) => apilar([...['plaster', 'brick', 'brickm', 'office', 'ind', 'casa'].map(t => fachada(t, S)), bajos(S), azotea(S)], S, an);
export const texSuelos = (S, an) => apilar([asfalto(S), acera(S), cesped(S), albero(S), bordillo(S)], S, an);
export function texDe(c, srgb = true, an = 4) { const t = new THREE.CanvasTexture(c); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = an; return t; }
export function texMarcas(S = 512) { // atlas 2x2: línea, cebra, flecha, BUS
  const [c, g] = lienzo(S), h = S / 2; g.fillStyle = '#eceae2'; g.fillRect(0, 0, h, h); g.fillRect(h, 0, h, h);
  g.save(); g.translate(h / 2, h + h / 2); g.beginPath(); g.moveTo(0, -h * .47); g.lineTo(h * .2, -h * .12); g.lineTo(h * .065, -h * .12); g.lineTo(h * .065, h * .47); g.lineTo(-h * .065, h * .47); g.lineTo(-h * .065, -h * .12); g.lineTo(-h * .2, -h * .12); g.fill(); g.restore();
  g.save(); g.translate(h * 1.5, h * 1.5); g.scale(1, 1.25); g.font = `900 ${h * .3}px Arial`; g.textAlign = 'center'; g.fillText('BUS', 0, -h * .06, h * .9); g.fillText('TAXI', 0, h * .27, h * .9); g.restore();
  g.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 1500; i++) { g.fillStyle = `rgba(0,0,0,${r(.15, .8)})`; g.beginPath(); g.arc(r(0, S), r(0, S), r(.4, 2.6), 0, 7); g.fill(); } g.globalCompositeOperation = 'source-over'; return texDe(c);
}
export function texHojas(tipo, S = 256) {
  const [c, g] = lienzo(S); const pal = { naranjo: ['#35502a', '#426032', '#50703a', '#2a4122', '#5f7f45'], platano: ['#4c6134', '#5a703b', '#6d7f45', '#3d502b', '#7d8a4c'], jacaranda: ['#4f6a35', '#5f7b3e', '#718b49', '#40572c', '#829a55'], pino: ['#3f5a30', '#4c6a38', '#5c7a42', '#33492a'], arbusto: ['#527434', '#64883c', '#7a9a48', '#42602c'] }[tipo];
  const n = tipo === 'pino' ? 700 : tipo === 'jacaranda' ? 900 : tipo === 'arbusto' ? 330 : 760, L = (tipo === 'pino' ? .034 : tipo === 'jacaranda' ? .026 : tipo === 'platano' ? .036 : tipo === 'naranjo' ? .044 : .05) * S;
  for (let i = 0; i < n; i++) { const a = r(0, 6.28), d = Math.pow(R(), .55) * S * .45, x = S / 2 + Math.cos(a) * d, y = S / 2 + Math.sin(a) * d; g.save(); g.translate(x, y); g.rotate(r(0, 6.28)); g.fillStyle = pick(pal); g.beginPath(); g.ellipse(0, 0, L, L * .42, 0, 0, 7); g.fill(); g.strokeStyle = 'rgba(200,215,150,.14)'; g.lineWidth = 1; g.beginPath(); g.moveTo(-L, 0); g.lineTo(L, 0); g.stroke(); g.restore(); }
  if (tipo === 'naranjo') for (let i = 0; i < 4; i++) { const x = S / 2 + r(-.3, .3) * S, y = S / 2 + r(-.3, .3) * S, q = S * .03, gr = g.createRadialGradient(x - q * .3, y - q * .3, 0, x, y, q); gr.addColorStop(0, '#ffc04a'); gr.addColorStop(1, '#d9680f'); g.fillStyle = gr; g.beginPath(); g.arc(x, y, q, 0, 7); g.fill(); }
  if (tipo === 'arbusto') for (let i = 0; i < 44; i++) { g.fillStyle = pick(['#d23c8a', '#e65aa2', '#b82c74']); g.beginPath(); g.arc(S / 2 + r(-.36, .36) * S, S / 2 + r(-.36, .36) * S, r(4, 10), 0, 7); g.fill(); }
  return texDe(c);
}
export function texPalma(S = 256) { const [c, g] = lienzo(S, S / 2); const h = S / 2; g.strokeStyle = '#7b8a45'; g.lineWidth = 5; g.beginPath(); g.moveTo(0, h / 2); g.lineTo(S, h / 2); g.stroke(); for (let i = 0; i < 90; i++) { const x = i / 90 * S * .97 + 4, L = h * .47 * Math.sin(Math.min(1, .25 + i / 60) * Math.PI / 2) * (1 - Math.pow(i / 92, 5)); for (const s of [-1, 1]) { g.strokeStyle = pick(['#4c6129', '#5d7533', '#6d853c', '#3d5122']); g.lineWidth = 2.6; g.beginPath(); g.moveTo(x, h / 2); g.lineTo(x + L * .55, h / 2 + s * L); g.stroke(); } } return texDe(c); }
export function texBrillo(S = 128) { const [c, g] = lienzo(S); const gr = g.createRadialGradient(S / 2, S / 2, 0, S / 2, S / 2, S / 2); gr.addColorStop(0, 'rgba(255,255,255,1)'); gr.addColorStop(.18, 'rgba(255,255,255,.42)'); gr.addColorStop(.5, 'rgba(255,255,255,.1)'); gr.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = gr; g.fillRect(0, 0, S, S); return texDe(c); }
