// Perfiles gráficos. Se detecta el dispositivo y puede cambiarse en Ajustes.
export const tactil = matchMedia('(pointer:coarse)').matches || 'ontouchstart' in window && navigator.maxTouchPoints > 1;
const B = { aniso: 4, tex: 512, dist: 300, det: 110, sombraDet: false, maxProp: 420, hojas: .55, maxArb: 420, arb: 240, arbN: 42, aparc: 90, aparcMax: 95, traf: 15, trafR: 170, peat: 26, sombra: 1024, radioS: 60, nubes: 3, envPaso: .2, alto: false, faros: 1, sombraCoches: false, post: 0, px: 1.25, hz: 1 };
export const PERF = { bajo: { ...B, sombra: 0, dist: 230, traf: 9, peat: 14, px: 1, det: 80 }, medio: B,
  alto: { ...B, aniso: 8, tex: 1024, dist: 440, det: 190, sombraDet: true, maxProp: 800, hojas: 1, maxArb: 700, arb: 380, arbN: 72, aparc: 170, aparcMax: 260, traf: 30, trafR: 240, peat: 60, sombra: 2048, radioS: 85, nubes: 5, envPaso: .1, alto: true, faros: 2, sombraCoches: true, post: 1, px: 1.5 },
  ultra: { ...B, aniso: 16, tex: 1024, dist: 600, det: 280, sombraDet: true, maxProp: 1300, hojas: 1.3, maxArb: 1500, arb: 520, arbN: 170, aparc: 230, aparcMax: 380, traf: 38, trafR: 270, peat: 80, sombra: 4096, radioS: 110, nubes: 6, envPaso: .06, alto: true, faros: 2, sombraCoches: true, post: 2, px: 2 } };
export const lee = (k, d) => { try { return localStorage.getItem('hastati.' + k) ?? d; } catch { return d; } }, pon = (k, v) => { try { localStorage.setItem('hastati.' + k, v); } catch { } };
const qp = new URLSearchParams(location.search).get('q'); export const nivel = PERF[qp] ? qp : PERF[lee('cal')] ? lee('cal') : tactil ? 'medio' : 'alto';
