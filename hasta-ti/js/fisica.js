// Ruta (coordenada curvilínea, corredor) y dinámica del vehículo.
export class Ruta {
  constructor(d, nombres) { // puntos cada 4 m: x,z,semiancho,carril,vel,nombre
    const n = d.p.length, P = this.P = d.p.map(q => ({ x: q[0] / 10, z: q[1] / 10, h: q[2] / 10, c: q[3] / 10, v: q[4], n: nombres[q[5]] }));
    for (let k = 0; k < 2; k++) { const Q = P.map(p => ({ ...p })); for (let i = 1; i < n - 1; i++) { P[i].x = (Q[i - 1].x + 2 * Q[i].x + Q[i + 1].x) / 4; P[i].z = (Q[i - 1].z + 2 * Q[i].z + Q[i + 1].z) / 4; } }
    for (let k = 0; k < 5; k++) { const Q = P.map(p => ({ ...p })); for (let i = 1; i < n - 1; i++) { P[i].h = Math.min(Q[i].h + .4, (Q[i - 1].h + Q[i].h + Q[i + 1].h) / 3); P[i].c = (Q[i - 1].c + Q[i].c + Q[i + 1].c) / 3; } }
    let s = 0; P.forEach((p, i) => { if (i) s += Math.hypot(p.x - P[i - 1].x, p.z - P[i - 1].z); p.s = s; }); this.L = s; const k = s / d.L; this.st = d.st.map(q => [q[0] * k, ...q.slice(1)]);
    for (let i = 0; i < n; i++) { const a = P[Math.max(0, i - 1)], b = P[Math.min(n - 1, i + 1)], l = Math.hypot(b.x - a.x, b.z - a.z) || 1; P[i].fx = (b.x - a.x) / l; P[i].fz = (b.z - a.z) / l; }
    // velocidad cómoda por curvatura (para la ruta de prueba y asistencia)
    for (let i = 0; i < n; i++) { const a = P[Math.max(0, i - 2)], b = P[Math.min(n - 1, i + 2)]; let da = Math.atan2(b.fx, b.fz) - Math.atan2(a.fx, a.fz); da = Math.atan2(Math.sin(da), Math.cos(da)); P[i].k = Math.abs(da) / Math.max(4, b.s - a.s); P[i].vc = Math.min(P[i].v / 3.6, Math.sqrt(3.4 / Math.max(.0005, P[i].k))); }
  }
  en(s) { const P = this.P; s = Math.max(0, Math.min(this.L - .01, s)); let i = Math.min(P.length - 2, s / this.L * (P.length - 1) | 0); while (i > 0 && P[i].s > s) i--; while (i < P.length - 2 && P[i + 1].s <= s) i++; const a = P[i], b = P[i + 1], t = (s - a.s) / (b.s - a.s || 1); const q = {}; for (const k of ['x', 'z', 'h', 'c', 'fx', 'fz', 'vc']) q[k] = a[k] + (b[k] - a[k]) * t; q.v = a.v; q.n = a.n; q.i = i; const l = Math.hypot(q.fx, q.fz) || 1; q.fx /= l; q.fz /= l; return q; }
  proy(x, z, s0, ven = 45) { const P = this.P; let m = 1e9, o = null; let i = Math.min(P.length - 2, Math.max(0, (s0 - ven) / this.L * (P.length - 1) | 0)); for (; i < P.length - 1 && P[i].s < s0 + ven; i++) { const a = P[i], b = P[i + 1], dx = b.x - a.x, dz = b.z - a.z, l2 = dx * dx + dz * dz || 1; let t = ((x - a.x) * dx + (z - a.z) * dz) / l2; t = t < 0 ? 0 : t > 1 ? 1 : t; const px = a.x + dx * t, pz = a.z + dz * t, d = Math.hypot(x - px, z - pz) + Math.abs(a.s - s0) * .002; if (d < m) { m = d; const l = Math.sqrt(l2); o = { s: a.s + l * t, d: ((x - px) * -dz + (z - pz) * dx) / l, h: a.h + (b.h - a.h) * t, fx: dx / l, fz: dz / l }; } } return o; }
}
export class Vehiculo {
  constructor() { this.x = this.z = 0; this.yaw = 0; this.v = 0; this.lat = 0; this.w = 0; this.dir = 0; this.gas = 0; this.fre = 0; this.marcha = 1; this.rpm = 900; this.cab = 0; this.vcab = 0; this.bal = 0; this.vbal = 0; this.alt = 0; this.valt = 0; this.ax = 0; this.ay = 0; this.giro = 0; this.derr = 0; this.susp = [0, 0, 0, 0]; this.dist = 0; this.tc = 0; this.golpe = 0; }
  paso(dt, c) { // c: gas, freno, dir(-1..1, + derecha), mano
    const m = 1380, Lf = 1.22, Lr = 1.3, Lw = Lf + Lr, Iz = 1850, g = 9.81, av = Math.abs(this.v);
    this.gas += (c.gas - this.gas) * Math.min(1, dt * (c.gas > this.gas ? 4.2 : 9)); this.fre += (c.freno - this.fre) * Math.min(1, dt * 9);
    const mx = .6 / (1 + Math.pow(av / 11.5, 1.55)) + .028, obj = c.dir * mx, vel = (Math.abs(c.dir) < .05 ? 2.9 : 2.0) / (1 + av * .035); this.dir += Math.max(-vel * dt, Math.min(vel * dt, obj - this.dir));
    const REL = [3.3, 2.05, 1.42, 1.08, .86, .7], cam = [0, 6.8, 11.6, 17.2, 23.6, 31]; if (this.v < -.2) this.marcha = -1; else { if (this.marcha < 1) this.marcha = 1; const sube = cam[this.marcha] * (.62 + .5 * this.gas); if (this.marcha < 6 && this.v > sube && this.tc <= 0) { this.marcha++; this.tc = .24; } else if (this.marcha > 1 && this.v < cam[this.marcha - 1] * (.42 + .3 * this.gas)) { this.marcha--; this.tc = .12; } } this.tc -= dt;
    const rel = this.marcha < 0 ? 3.4 : REL[this.marcha - 1]; const rO = Math.max(850 + this.gas * 900 * (av < 2 ? 1 : 0), av / .33 * rel * 3.7 * 9.55); this.rpm += (Math.min(7000, rO) - this.rpm) * Math.min(1, dt * 11);
    let F = 0; const pot = 128000 * (.55 + .45 * Math.min(1, this.rpm / 4800)); const mar = c.freno > 0 && c.gas < .05 && this.v < .6; // marcha atrás
    if (this.gas > .01) F += (this.v < -.5 ? 11500 : Math.min(6100, pot / Math.max(5, av))) * this.gas * (this.tc > .1 ? .25 : 1);
    if (mar) F -= this.v > -6.2 ? 3300 * this.fre : 0; else if (this.fre > .01) F -= Math.sign(this.v) * Math.min(av / dt * m * .9, 12800 * this.fre);
    F -= .44 * this.v * av + 13.5 * this.v * (this.gas < .05 ? 7 : 1) + Math.sign(this.v) * Math.min(av * 700, 190); if (c.mano) F -= Math.sign(this.v) * Math.min(av / dt * m * .5, 6200);
    // neumáticos: modelo bicicleta con saturación y transferencia de carga
    const tr = this.ax * .52 * m / Lw, Nf = m * g * Lr / Lw - tr, Nr = m * g * Lf / Lw + tr, mu = 1.02; const vs = Math.max(2.2, av), sg = this.v >= 0 ? 1 : -1; const af = Math.atan2(this.lat + this.w * Lf, vs) - this.dir * sg, ar = Math.atan2(this.lat - this.w * Lr, vs); const pac = (a, N, B) => -N * mu * Math.sin(1.45 * Math.atan(B * a)); const Fyf = pac(af, Nf, 9.5), Fyr = pac(ar, Nr, 10.5) * (c.mano ? .34 : 1); this.derr = Math.max(Math.abs(af), Math.abs(ar)) * Math.min(1, av / 6);
    const ay = (Fyf * Math.cos(this.dir) + Fyr) / m; const ax = F / m - Math.abs(Fyf * Math.sin(this.dir)) / m * sg;
    this.v += (ax + this.lat * this.w * .5) * dt; this.lat += (ay - this.v * this.w) * dt; this.w += (Lf * Fyf * Math.cos(this.dir) - Lr * Fyr) / Iz * dt;
    const kc = Math.max(0, 1 - av / 4.5); const wk = this.v * Math.tan(this.dir) / Lw; this.w += (wk - this.w) * Math.min(1, kc * dt * 18); this.lat += (wk * Lr - this.lat) * Math.min(1, kc * dt * 18); if (av < .05 && c.gas < .02 && !mar) { this.v = 0; this.w *= .5; this.lat = 0; }
    this.yaw -= this.w * dt; const sx = Math.sin(this.yaw), cz = Math.cos(this.yaw); const ox = this.x, oz = this.z; this.x += (sx * this.v - cz * this.lat) * dt; this.z += (cz * this.v + sx * this.lat) * dt; this.dist += Math.hypot(this.x - ox, this.z - oz); this.giro += this.v / .355 * dt;
    // carrocería sobre cuatro muelles
    this.ax += (ax - this.ax) * Math.min(1, dt * 9); this.ay += (ay - this.ay) * Math.min(1, dt * 9); const ba = av * dt; const ruido = (Math.sin(this.dist * 1.9) * .5 + Math.sin(this.dist * 5.3 + 1.7) * .3 + Math.sin(this.dist * .43) * .8) * Math.min(1, av / 9);
    this.vcab += (-this.cab * 92 - this.vcab * 11 - this.ax * .82) * dt; this.cab += this.vcab * dt; this.vbal += (-this.bal * 88 - this.vbal * 10 + this.ay * .92) * dt; this.bal += this.vbal * dt; this.valt += (-this.alt * 130 - this.valt * 12 + ruido * .85) * dt; this.alt += this.valt * dt; this.golpe *= 1 - Math.min(1, dt * 5);
    for (let i = 0; i < 4; i++) { const f = i < 2 ? 1 : -1, l = i % 2 ? -1 : 1; this.susp[i] = Math.sin(this.dist * (2.1 + i * .17) + i * 2.3) * .006 * Math.min(1, av / 8); } void ba;
  }
  corredor(R, s) { // límite invisible y suave; devuelve proyección y si empuja contra el borde
    const q = R.proy(this.x, this.z, s); if (!q) return null; const ang = Math.atan2(q.fx, q.fz); let e = Math.atan2(Math.sin(this.yaw - ang), Math.cos(this.yaw - ang)); const sem = .98 * Math.abs(Math.cos(e)) + 1.7 * Math.abs(Math.sin(e)) * .55, lim = Math.max(.35, q.h - sem + .3); q.e = e; q.fuera = false; const ex = Math.abs(q.d) - lim; if (ex > 0) {
      const sg = Math.sign(q.d), rx = -q.fz, rz = q.fx; this.x -= rx * sg * Math.min(ex, .22); this.z -= rz * sg * Math.min(ex, .22); const sx = Math.sin(this.yaw), cz = Math.cos(this.yaw); let vx = sx * this.v - cz * this.lat, vz = cz * this.v + sx * this.lat; const vn = (vx * rx + vz * rz) * sg; if (vn > 0) { vx -= rx * sg * vn * 1.12; vz -= rz * sg * vn * 1.12; const av = Math.abs(this.v); this.v = sx * vx + cz * vz; this.lat = -cz * vx + sx * vz; if (vn > 1.6) { this.golpe = Math.min(1, vn / 7); } const ali = Math.abs(e) < 1.75 ? e : 0; this.yaw -= ali * Math.min(.09, .012 + vn * .012); this.w *= .8; q.fuera = vn > .35 || ex > .5; void av; } } return q;
  }
}
