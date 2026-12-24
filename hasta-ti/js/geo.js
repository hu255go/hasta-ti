// Utilidades de geometría con color por vértice (mobiliario, personajes, coches de tráfico)
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
const C = new THREE.Color();
export function pinta(g, col) { if (g.index) g = g.toNonIndexed(); const n = g.attributes.position.count, a = new Float32Array(n * 3); C.set(col); for (let i = 0; i < n; i++) { a[i * 3] = C.r; a[i * 3 + 1] = C.g; a[i * 3 + 2] = C.b; } g.setAttribute('color', new THREE.BufferAttribute(a, 3)); g.deleteAttribute('uv'); return g; }
export const mv = (g, x = 0, y = 0, z = 0, rx = 0, ry = 0, rz = 0) => { if (rx) g.rotateX(rx); if (rz) g.rotateZ(rz); if (ry) g.rotateY(ry); return g.translate(x, y, z); };
export const cajaG = (w, h, d, col, x, y, z, rx, ry, rz) => pinta(mv(new THREE.BoxGeometry(w, h, d), x, y, z, rx, ry, rz), col);
export const cil = (r0, r1, h, col, x, y, z, s = 8, rx, ry, rz) => pinta(mv(new THREE.CylinderGeometry(r0, r1, h, s), x, y, z, rx, ry, rz), col);
export const esf = (r, col, x, y, z, s = 10, sx = 1, sy = 1, sz = 1) => pinta(mv(new THREE.SphereGeometry(r, s, Math.max(6, s * .7 | 0)).scale(sx, sy, sz), x, y, z), col);
export const caps = (r, l, col, x, y, z, s = 8, rx, ry, rz) => pinta(mv(new THREE.CapsuleGeometry(r, l, 4, s), x, y, z, rx, ry, rz), col);
export const toro = (r, t, col, x, y, z, s = 16, rx, ry, rz, arc = 6.2832) => pinta(mv(new THREE.TorusGeometry(r, t, 8, s, arc), x, y, z, rx, ry, rz), col);
export const une = a => mergeGeometries(a.map(g => g.index ? g.toNonIndexed() : g), false);
