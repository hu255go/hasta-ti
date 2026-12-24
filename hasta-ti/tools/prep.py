# Convierte OSM + Catastro + OSRM (datos en bruto en data/) en data/mundo.json, lo que carga el juego.
# Sistema local: metros, x=este, z=sur, origen 37.3826,-5.95.
import json, math, random, collections
import numpy as np
from shapely.geometry import LineString, Polygon, Point, MultiPolygon, box, MultiLineString
from shapely.ops import unary_union, nearest_points
from shapely.strtree import STRtree
from shapely import prepared
import mapbox_earcut as earcut
random.seed(7)
LA0, LO0 = 37.3826, -5.95
KX, KZ = 111320*math.cos(math.radians(LA0)), 110990
def ll(lat, lon): return ((lon-LO0)*KX, -(lat-LA0)*KZ)
osm = json.load(open('data/osm.json')); routes = json.load(open('data/routes.json')); cat = json.load(open('data/catastro.json'))
P, B, COL = cat['P'], cat['B'], cat['C']
T = 200  # sector
PORTAL = {'hugo': ll(37.367094, -5.98032), 'lola': ll(37.3982141, -5.9210317)}

# ---------- vías ----------
DRIVE = {'motorway','trunk','primary','secondary','tertiary','residential','unclassified','living_street','service','motorway_link','trunk_link','primary_link','secondary_link','tertiary_link'}
ways = []
for wid, t, nodes, p in osm['w']:
    pts = [(p[i]/10, p[i+1]/10) for i in range(0, len(p), 2)]
    ways.append(dict(id=wid, t=t, n=nodes, p=pts, hw=t.get('highway'), rail=t.get('railway')))
def lay(w):
    try: return int(w['t'].get('layer', 0))
    except: return 0
def tunnel(w): return w['t'].get('tunnel') == 'yes' or (lay(w) < 0)
drive = [w for w in ways if w['hw'] in DRIVE and not tunnel(w)]
rlines = [LineString(r['g']) for r in routes]
near_route = unary_union([l.buffer(110) for l in rlines])
corr = unary_union(rlines)

# edificios
parts = []
for pid, (f, v) in P.items():
    pts = [(a/10, b/10) for a, b in v]
    if len(pts) < 4: continue
    pg = Polygon(pts)
    if not pg.is_valid: pg = pg.buffer(0)
    if pg.is_empty: continue
    if isinstance(pg, MultiPolygon): pg = max(pg.geoms, key=lambda g: g.area)
    pg = pg.simplify(0.3)
    if pg.area < 5 or pg.is_empty or not isinstance(pg, Polygon): continue
    pg = Polygon(pg.exterior)
    parts.append(dict(id=pid, rc=pid.split('_')[0], f=f, g=pg))
btree = STRtree([b['g'] for b in parts])
print('partes de edificio', len(parts))
def bdist(pt):
    i = btree.nearest(pt); return parts[i]['g'].distance(pt)

# qué vías usa la ruta
wl = [LineString(w['p']) for w in drive]; wtree = STRtree(wl)
def way_at(p, d, name=None):
    best = None; pt = Point(p)
    for i in wtree.query(pt.buffer(4)):
        l = wl[i]; dd = l.distance(pt)
        if dd > 3: continue
        s = l.project(pt); a = l.interpolate(max(0, s-1)); b = l.interpolate(min(l.length, s+1))
        ux, uz = b.x-a.x, b.y-a.y; n = math.hypot(ux, uz) or 1
        c = (ux*d[0]+uz*d[1])/n
        one = drive[i]['t'].get('oneway') == 'yes' or drive[i]['t'].get('junction') in ('roundabout', 'circular')
        sc = dd + (1-(c if one else abs(c)))*4
        if best is None or sc < best[0]: best = (sc, i)
    return drive[best[1]] if best else None

DEFL = {'motorway':3,'trunk':3,'primary':2,'secondary':2,'tertiary':2,'residential':2,'unclassified':2,'living_street':1,'service':1}
def setw(w):
    t = w['t']; h = w['hw'].replace('_link', '')
    one = t.get('oneway') == 'yes' or t.get('junction') in ('roundabout', 'circular') or h == 'motorway'
    w['one'] = one
    try: n = int(t['lanes'])
    except: n = 1 if (one and h in ('residential','service','living_street')) or '_link' in w['hw'] else (DEFL.get(h, 2) if one or h != 'service' else 1)
    w['lanes'] = n
    lw = 3.3 if h in ('motorway','trunk') else 3.1
    base = max(n*lw + .5, 3.6)
    park = 0
    l = LineString(w['p'])
    if h in ('residential','tertiary','unclassified','living_street') and not t.get('junction') and l.length > 25:
        ds = [bdist(l.interpolate(k, normalized=True)) for k in (.2, .35, .5, .65, .8)]
        free = float(np.median(ds))*2 - 2.6
        room = free - base
        park = 2 if room > 4.4 else 1 if room > 2.2 else 0
        if free < base: base = max(3.4, free)
    w['drivew'] = base; w['park'] = park; w['w'] = base + park*2.15
for w in drive: setw(w)

used = {}
rinfo = []
for ri, r in enumerate(routes):
    g = rlines[ri]
    if ri >= 0:
        info = []
        s = 0; L = g.length
        while s <= L:
            p = g.interpolate(s); q = g.interpolate(min(L, s+1.5)); o = g.interpolate(max(0, s-1.5))
            d = (q.x-o.x, q.y-o.y); n = math.hypot(*d) or 1; d = (d[0]/n, d[1]/n)
            w = way_at((p.x, p.y), d)
            if w is not None: used[w['id']] = w
            info.append(w); s += 4
        rinfo.append(info)
for w in used.values(): w['route'] = True
print('vías de ruta', len(used), 'sin vía', [sum(1 for w in i if w is None) for i in rinfo])
# puentes de la ruta: ocultar lo que pasa por debajo
rb = unary_union([LineString(w['p']).buffer(16, cap_style=2) for w in used.values() if w['t'].get('bridge') == 'yes' and lay(w) > 0]) if any(w['t'].get('bridge') == 'yes' and lay(w) > 0 for w in used.values()) else Polygon()
# elevados que cruzan
elev = [w for w in ways if ((w['hw'] in DRIVE) or w['rail'] == 'rail' or w['hw'] in('footway','cycleway')) and w['t'].get('bridge') == 'yes' and lay(w) >= 1 and not w.get('route')]
yn = {}
import heapq
pos = {}
for w in ways:
    for i, n in enumerate(w['n']): pos[n] = w['p'][i]
H = []
for w in elev:
    lv = 6.2*max(1, min(2, lay(w))) * (1 if w['hw'] in DRIVE or w['rail'] else .95)
    w['lv'] = lv
    for n in w['n']: yn[n] = max(yn.get(n, 0), lv)
adj = collections.defaultdict(list)
rnodes = set(n for w in used.values() for n in w['n'])
for w in ways:
    if (w['hw'] in DRIVE or w['rail'] == 'rail' or w['hw'] in('footway','cycleway')) and not tunnel(w) and not w.get('route'):
        for a, b in zip(range(len(w['n'])-1), range(1, len(w['n']))):
            d = math.dist(w['p'][a], w['p'][b]); adj[w['n'][a]].append((w['n'][b], d)); adj[w['n'][b]].append((w['n'][a], d))
h = [(-y, n) for n, y in yn.items()]; heapq.heapify(h)
while h:
    y, n = heapq.heappop(h); y = -y
    if y < yn.get(n, 0)-1e-6: continue
    for m, d in adj[n]:
        ny = y - d*.055
        if ny > .25 and ny > yn.get(m, 0) and m not in rnodes: yn[m] = ny; heapq.heappush(h, (-ny, m))
decks = []; elevated = set()
for w in ways:
    if w.get('route') or tunnel(w): continue
    if not (w['hw'] in DRIVE or w['rail'] == 'rail' or w['hw'] in ('footway','cycleway')): continue
    ys = [yn.get(n, 0) for n in w['n']]
    if max(ys) < .6: continue
    l = LineString(w['p'])
    if corr.distance(l) > 105: continue
    if 'w' not in w: w['w'] = 3 if w['hw'] in('footway','cycleway') else 5
    elevated.add(w['id'])
    decks.append([1 if w['rail'] else 2 if w['hw'] in ('footway','cycleway') else 0, round(w['w']*10), [[round(p[0]*10), round(p[1]*10), round(y*10)] for p, y in zip(w['p'], ys)]])
print('elevados', len(decks))
DECKP = unary_union([LineString([(a[0]/10, a[1]/10), (b[0]/10, b[1]/10)]).buffer(d[1]/20+1.5) for d in decks for a, b in zip(d[2][:-1], d[2][1:]) if max(a[2], b[2]) > 20])
import pickle; pickle.dump(DECKP, open('/home/claude/ref/decks.pkl', 'wb'))

# ---------- superficies ----------
ground_drive = []
for w in drive:
    if w['id'] in elevated: continue
    l = LineString(w['p'])
    if not w.get('route') and not rb.is_empty and l.intersects(rb):
        l = l.difference(rb)
        if l.is_empty: continue
    if corr.distance(l) > 100: continue
    w['ground'] = True
    ground_drive.append((w, l))
A = unary_union([l.buffer(w['w']/2, quad_segs=5) for w, l in ground_drive])
A = A.buffer(1.15, quad_segs=4).buffer(-1.15, quad_segs=4)
A = A.buffer(-2.2, quad_segs=5).buffer(2.2, quad_segs=5).union(unary_union([l.buffer(w['drivew']/2-.2) for w, l in ground_drive if w.get('route')])) if False else A
EX = json.load(open('/home/claude/ref/extra.json'))
tranvia = [LineString([(l[4][i]/10, l[4][i+1]/10) for i in range(0, len(l[4]), 2)]) for l in EX['L'] if l[0] == 'rw=tram' and l[3] != 'yes']
cruces_ = unary_union([l.buffer(w['w']/2+.3) for w, l in ground_drive if not w.get('route') or True and w['t'].get('name', '') == ''])
TR = unary_union([t.buffer(1.75) for t in tranvia])
Bu = unary_union([b['g'] for b in parts])
rcorr = unary_union([LineString(w['p']).buffer(w['w']/2+.6) for w in used.values()])
CR_ = unary_union([l.buffer(w['w']/2) for w, l in ground_drive if any(l.crosses(t) for t in tranvia)]); TR2 = TR.difference(CR_.buffer(1.5))
from shapely.ops import substring
# setos estrechos de mediana leídos en la ortofoto (tramo de la ruta de Lola en metros y separación al eje)
SETOS = [substring(rlines[1], a, b).offset_curve(-o) for a, b, o in ((3795,3900,3.7),(3925,4040,3.8),(4132,4205,4),(4216,4295,3.9),(4300,4440,4),(4469,4486,3.8),(4515,4604,3.8),(4621,4725,4),(7150,7214,3.2),(7256,7380,3.2),(7434,7535,4.2),(7582,7598,4.5),(7626,7760,4.2))]
OBRA = substring(rlines[0], 6325, 6590).buffer(24)
A = unary_union([A.difference(Bu.buffer(.6)).difference(TR2), rcorr]).difference(unary_union([q.buffer(.7) for q in SETOS])).simplify(.12)
A = unary_union([Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area > 9]) for p in (A.geoms if hasattr(A, 'geoms') else [A])])
near = corr.buffer(125)
A = A.intersection(near)
def polys(g):
    if g.is_empty: return []
    if isinstance(g, Polygon): return [g]
    return [x for x in getattr(g, 'geoms', []) if isinstance(x, Polygon) and x.area > .3]
foot = unary_union([LineString(w['p']).buffer(1.6 if w['hw'] != 'pedestrian' else 3) for w in ways if w['hw'] in ('footway','pedestrian','path','cycleway','steps','living_street') and not tunnel(w) and w['id'] not in elevated])
AUTO = unary_union([LineString(w['p']).buffer(w['w']/2+9) for w in ways if (w['hw'] or '').split('_')[0] in ('trunk','motorway') and not tunnel(w)]).intersection(near).simplify(.5); AUTO8 = prepared.prep(AUTO.buffer(8)); AUTO12 = prepared.prep(AUTO.buffer(12))
S = unary_union([A.buffer(4.2, quad_segs=3).difference(AUTO), foot]).difference(A).difference(Bu).intersection(near)
green = []
for k, nm, p in osm['a']:
    pts = [(p[i]/10, p[i+1]/10) for i in range(0, len(p), 2)]
    if len(pts) < 4: continue
    g = Polygon(pts).buffer(0)
    if k in ('grass','park','garden','village_green','heath','greenfield','brownfield','recreation_ground','playground'): green.append(g)
G = unary_union(green) if green else Polygon()
isl = []
for a in polys(A):
    for r in a.interiors:
        q = Polygon(r)
        if q.area < 9000 and q.intersection(Bu).area < 5:
            isl.append(q.buffer(-.9 if q.area < 400 else -1.6))
ISL = unary_union(isl)
FT = foot.buffer(.2)
G = unary_union([G, TR.intersection(near).difference(cruces_)]) if False else G
G = unary_union([G.difference(A.buffer(1.7)), ISL.difference(A.buffer(.5))]).difference(FT).difference(Bu).intersection(near)
S = S.difference(G)
water = unary_union([Polygon([(p[i]/10, p[i+1]/10) for i in range(0, len(p), 2)]).buffer(0) for k, nm, p in osm['a'] if k in ('swimming_pool','water','fountain') and len(p) > 7])
import pickle; pickle.dump(dict(A=A,S=S,G=G,Bu=Bu,ways=[(w['id'],w['hw'],w['p'],w['w'],w['drivew'],w['lanes'],w['one'],w['park'],bool(w.get('route')),w['t']) for w,l in ground_drive],parts=[(b['id'],b['rc'],b['f'],b['g']) for b in parts]),open('/home/claude/ref/geo.pkl','wb'))
if __import__('os').environ.get('SOLO_GEO'): raise SystemExit
print('sup', round(A.area), round(S.area), round(G.area))
def tri(poly):
    v = []; rings = []
    for r in [poly.exterior, *poly.interiors]:
        c = list(r.coords)[:-1]; v += c; rings.append(len(v))
    if len(v) < 3: return [], []
    a = np.array(v, dtype=np.float64); i = earcut.triangulate_float64(a, np.array(rings, dtype=np.uint32))
    return [c for p in v for c in (round(p[0]*10), round(p[1]*10))], [int(x) for x in i]
tiles = {}
def tile(x, z): return tiles.setdefault((math.floor(x/T), math.floor(z/T)), dict(s=[[[], []], [[], []], [[], []], [[], []], [[], []]], k=[], b=[], m=[], i={}))
minx, minz, maxx, maxz = near.bounds
OTHER = near.difference(A).difference(S).difference(G)
for tx in range(math.floor(minx/T), math.floor(maxx/T)+1):
    for tz in range(math.floor(minz/T), math.floor(maxz/T)+1):
        bx = box(tx*T, tz*T, tx*T+T, tz*T+T)
        if not near.intersects(bx): continue
        t = tile(tx*T+1, tz*T+1)
        for li, lay_ in enumerate((A, S, G, OTHER, water)):
            for pg in polys(lay_.intersection(bx).simplify(.05)):
                v, ix = tri(pg); o = len(t['s'][li][0])//2
                t['s'][li][0] += v; t['s'][li][1] += [q+o for q in ix]
        kb = A.boundary.intersection(bx.buffer(-.001))
        for g in (kb.geoms if hasattr(kb, 'geoms') else [kb]):
            if g.geom_type == 'LineString' and g.length > .3:
                c = list(g.coords)
                # orientar: calzada a la izquierda
                m0 = g.interpolate(.5, normalized=True); m1 = g.interpolate(min(g.length, g.length/2+.05))
                dx, dz = m1.x-m0.x, m1.y-m0.y; n = math.hypot(dx, dz) or 1
                if not near.buffer(-1).contains(m0): continue
                if not A.contains(Point(m0.x+dz/n*.2, m0.y-dx/n*.2)): c.reverse()
                t['k'].append([q for p in c for q in (round(p[0]*20), round(p[1]*20))])
def put(kind, x, z, *a):
    t = tile(x, z); t['i'].setdefault(kind, []).append([round(x*10), round(z*10), *a])

# ---------- edificios ----------
yr_pal = {'plaster': ['#e9dfca','#efe8da','#e5d3b0','#dcc9a6','#f0e9e0','#d9c3a0','#e8d9b9'], 'brick': ['#a8573c','#9d4d36','#b3654a','#a9634a','#b87a58'], 'casa': ['#f4f1ea','#f3eee2','#efe6d0','#f5f3ef'], 'office': ['#8e989c','#a3a7a6','#b8b2a5'], 'ind': ['#c9c9c4','#b9bdbe','#d4cfc2']}
names = []
for n, k, lv, hgt, col, p in osm['b']:
    if not n: continue
    pts = [(p[i]/10, p[i+1]/10) for i in range(0, len(p), 2)]
    if len(pts) > 3: names.append((n, Polygon(pts).buffer(0)))
KN = {}
P_h, P_l = Point(PORTAL['hugo']), Point(PORTAL['lola'])
rcs = collections.defaultdict(list)
for b in parts: rcs[b['rc']].append(b)
def style(rc):
    y, use, dw = B.get(rc, [0, '', 0]); mf = max(b['f'] for b in rcs[rc]); area = sum(b['g'].area for b in rcs[rc])
    c = COL.get(rc) or 0; brick = None; med = None
    if c:
        if c[0] >= 14: brick = True; med = c[1:4]
        elif c[4] >= 22: brick = False; med = c[5:8]
        elif c[8] >= 25: brick = False; med = [236, 232, 224]
    if 'industrial' in use or ('retail' in use and mf <= 3) or (area > 1200 and mf <= 2 and 'residential' not in use): st = 'ind'
    elif ('office' in use or 'publicServices' in use or 'retail' in use) and mf >= 3: st = 'office'
    elif mf <= 2: st = 'casa'
    elif brick is True: st = 'brick' if y < 1992 else 'brickm'
    elif brick is False: st = 'plaster'
    else: st = 'plaster' if y < 1966 else 'brick' if y < 1990 else 'brickm'
    pal = yr_pal['brick' if 'brick' in st else st]
    h = pal[hash(rc) % len(pal)] if False else pal[sum(map(ord, rc)) % len(pal)]
    base = [int(h[i:i+2], 16) for i in (1, 3, 5)]
    if med and st not in ('ind',):
        # el color medido en la foto oficial manda, corregido de exposición
        k = max(base)/max(med); base = [min(248, .75*v*k + .25*q) for v, q in zip(med, base)]
    return st, '%02x%02x%02x' % tuple(int(v) for v in base)
ST = ['plaster','brick','brickm','office','ind','casa']
SP = {}
def special(b):
    cen = b['g'].centroid
    for n, g in names:
        if g.contains(cen): return n
    return ''
medido = 0; pasos = 0
styles = {rc: style(rc) for rc in rcs}
rc_h = '6298409TG3369N'; rc_l = '1532901TG4413S'
for rc in rcs:
    if COL.get(rc) and (COL[rc][0] >= 14 or COL[rc][4] >= 22 or COL[rc][8] >= 25): medido += 1
styles_over = {rc_l: ('brickm', 'b5754f')}
for b in rcs.get(rc_h, []) : styles_over[rc_h] = ('brick', '9c6252')
for rc in ('6298401TG3369N','6298402TG3369N','6298403TG3369N','6298404TG3369N'): styles_over[rc] = ('brick', '9c6252')
FX = json.load(open('/home/claude/ref/fachadas.json')); FOTO = {}
for k_, v_ in FX.items():
    if k_ not in rcs: continue
    if v_[0] == 'S': styles[k_] = (v_[1], v_[2])
    else: FOTO[k_] = v_[1:]
for k_ in ('6298401TG3369N','6298404TG3369N'): FOTO[k_] = FX['6298402TG3369N'][1:]
import cv2
for k_, v_ in FOTO.items():
    im_ = cv2.imread(f'data/f/{v_[0]}.webp').reshape(-1, 3).astype(float); L_ = im_.mean(1); q_ = np.median(im_[L_ > np.percentile(L_, 45)], 0)[::-1]
    styles[k_] = (styles[k_][0] if styles[k_][0] not in ('casa', 'ind') else 'plaster', '%02x%02x%02x' % tuple(int(v) for v in q_))
# edificios sin foto útil: heredan la fachada del bloque fotografiado más próximo y de altura parecida (aproximación declarada)
_cen = {k: unary_union([b['g'] for b in v]).centroid for k, v in rcs.items()}; _alt = {k: max(b['f'] for b in v) for k, v in rcs.items()}; _vis = {k for k, v in FX.items() if v[0] == 'S'} | set(FOTO); _her = 0
_fk = [k for k in FOTO if k in _cen and _alt[k] >= 4 and FOTO[k][2] >= 3 and FOTO[k][0] not in (6,11,14,15,21,22,28,32,41,52,60,65,66,71,78,104,106,119,124,49,44,79) and k != '1532901TG4413S']
for k in list(rcs):
    if k in _vis or styles[k][0] in ('ind',) or _alt[k] < 4: continue
    c_ = sorted((_cen[k].distance(_cen[f]) + 45*abs(_alt[k]-_alt[f]), f) for f in _fk)[:1]
    if c_ and c_[0][0] < 330: FOTO[k] = FOTO[c_[0][1]]; styles[k] = styles[c_[0][1]]; _her += 1
print('heredan fachada', _her)
print('con foto', len(FOTO), 'con color visto', sum(1 for v in FX.values() if v[0] == 'S'))
_lz = np.load('/home/claude/ref/lidar.npz')['e']
from shapely import contains_xy
def lidar_h(g):
    q = g.buffer(-1.3)
    if q.is_empty: return None
    a, b, c, d = q.bounds; xs = np.arange(a, c+.01, 1.3); zs = np.arange(b, d+.01, 1.3); X, Z = np.meshgrid(xs, zs); m = contains_xy(q, X, Z)
    if m.sum() < 5: return None
    u = (((X[m]/KX-5.95)+5.981655)/.0000305845410628).astype(int).clip(0, 2069); v = ((37.406927-(37.3826-Z[m]/KZ))/.0000237626373626).astype(int).clip(0, 1819)
    h = _lz[v, u]; h = h[h > 1]
    return float(np.median(h)) if len(h) > 4 else None
medidas = [0, 0]
def hgt(b):
    if 'H' in b: return b['H']
    b['H'] = hgt0(b); h = lidar_h(b['g'])
    if h is not None and h > 2.4 and (.5 < h/b['H'] < 2.2 or styles[b['rc']][0] == 'ind'): b['H'] = round(h+.25, 1); medidas[0] += 1
    medidas[1] += 1; return b['H']
def hgt0(b):
    st = styles[b['rc']][0]; f = b['f']
    return {'office': 3.5, 'ind': 4.3 if f > 1 else 6.2, 'casa': 3.2}.get(st, 3.0)*f + (.5 if st != 'ind' else 0)
def tira(r_, s_, l_):
    g_ = rlines[r_]; s_ = s_/8881.4*g_.length if r_ == 0 else s_; p_ = g_.interpolate(s_); q_ = g_.interpolate(s_+2); o_ = g_.interpolate(s_-2); dx, dz = q_.x-o_.x, q_.y-o_.y; n = math.hypot(dx, dz); return (p_.x-dz/n*l_, p_.y+dx/n*l_)
fib = Polygon([tira(0, *q) for q in [(6846, -23), (6869, -12), (6880, -23), (6914, 8), (6914, 9), (6835, 9), (6842, -14)]]).buffer(0)
parts.append(dict(id='FIBES2_1', rc='FIBES2', f=5, g=fib, H=21.0, puente=1)); styles['FIBES2'] = ('office', 'd9dadb'); rcs['FIBES2'] = [parts[-1]]
btree = STRtree([b['g'] for b in parts])
edges_total = 0; shopedge = []
for bi, b in enumerate(parts):
    g = b['g']; cen = g.centroid
    d = corr.distance(g)
    if d > 88: continue
    st, col = styles[b['rc']]; hh = hgt(b); nm = special(b)
    base = 6.5 if b.get('puente') else 0
    if not base and g.buffer(-.4).intersects(rcorr): base = 5.2; hh = max(hh, 9.5); pasos += 1
    ext = list(g.exterior.coords)
    if not g.exterior.is_ccw: ext.reverse()
    fl = []
    for a, c in zip(ext[:-1], ext[1:]):
        L = math.dist(a, c)
        nx, nz = (c[1]-a[1])/(L or 1), -(c[0]-a[0])/(L or 1)
        nb = None
        for k in (.25, .5, .75):
            q = Point(a[0]+(c[0]-a[0])*k+nx*.45, a[1]+(c[1]-a[1])*k+nz*.45)
            hit = None
            for i in btree.query(q):
                if i != bi and parts[i]['g'].contains(q): hit = parts[i]; break
            if hit is None: nb = None; break
            if nb is None or hgt(hit) < hgt(nb): nb = hit
        if nb is None: fl.append(0)
        elif hgt(nb) >= hh-.3 and not base: fl.append(-1)
        else: fl.append(round(hgt(nb)*10)*(1 if nb['rc'] != b['rc'] else 1) + (100000 if nb['rc'] == b['rc'] else 0))
        if nb is None and L > 2.5 and d < 60: shopedge.append((LineString([a, c]), nx, nz, bi, st))
    t = tile(cen.x, cen.y)
    y, use, dw = B.get(b['rc'], [0, '', 0])
    t['b'].append([ST.index(st), col, round(hh*10), round(base*10), b['f'], [q for p in ext[:-1] for q in (round(p[0]*10), round(p[1]*10))], fl, nm, y, FOTO.get(b['rc'], 0) if st != 'ind' or b['rc'] in FOTO else 0])
    edges_total += len(fl)
print('aristas', edges_total, 'color medido', medido, 'de', len(rcs), 'pasajes', pasos)
print('usados', collections.Counter(v[0] for v in styles.values()))

# ---------- comercios y nombres ----------
etree = STRtree([e[0] for e in shopedge])
shops = []; taken = collections.defaultdict(list)
for k, n, x, z, _ in osm['p']:
    if not n or not (k.startswith('shop=') or k.startswith('am=') or k.startswith('of=') or k.startswith('to=')): continue
    kd = k.split('=')[1]
    if kd in ('bicycle_rental','bench','parking','parking_entrance','recycling','post_box','taxi','telephone','drinking_water','fountain','atm','bicycle_parking','marketplace','parking_space'): continue
    pt = Point(x/10, z/10); i = etree.nearest(pt); e = shopedge[i]
    if e[0].distance(pt) > 22 or corr.distance(pt) > 62: continue
    # preferir la arista que mira a la calle
    cand = [shopedge[j] for j in etree.query(pt.buffer(24)) if shopedge[j][0].length > 3.2 and shopedge[j][0].distance(pt) < 22]
    if not cand: continue
    e = min(cand, key=lambda e: e[0].distance(pt) + .45*corr.distance(e[0].centroid))
    s = max(1.8, min(e[0].length-1.8, e[0].project(pt)))
    for _t in range(12):
        if all(abs(s-o) > 5 for o in taken[id(e[0])]): break
        s = (s+2.5) % max(3.6, e[0].length-1.8)
    taken[id(e[0])].append(s)
    q = e[0].interpolate(s); w = min(5, e[0].length-.4)
    shops.append([n[:26], kd, round(q.x*10), round(q.y*10), round(math.atan2(e[1], e[2]), 3), round(w*10)])
print('comercios', len(shops))

# ---------- marcas viales ----------
cnt = collections.Counter()
for w, l in ground_drive:
    if w['hw'] == 'service': continue
    for i, n in enumerate(w['n']): cnt[n] += 1 if i in (0, len(w['n'])-1) else 2
junc = [Point(pos[n]) for n, c in cnt.items() if c > 2]
jz = unary_union([p.buffer(7.5) for p in junc]) if junc else Polygon()
REAL = json.load(open('/home/claude/ref/real.json')); _ta = STRtree([Point(a[0], a[1]).buffer(a[4]*.85) for a in REAL['a']])
def tapado(x, z): return len(_ta.query(Point(x, z), predicate='within')) > 0
cross = [(x/10, z/10, n, i) for k, n, x, z, i in osm['p'] if k == 'crossing']
sig = {i: (x/10, z/10) for k, n, x, z, i in osm['p'] if k in ('traffic_signals',)}
cz = unary_union([Point(c[0], c[1]).buffer(4.2) for c in cross])
stopz = jz.union(cz); SOLOZ = False
def mark(x, z, ang, L, W, typ=0):
    if not (tapado(x, z) or typ != 1 and OBRA.contains(Point(x, z))): return
    tile(x, z)['m'].append([round(x*20), round(z*20), round(ang*1000), round(L*20), round(W*100), typ])
def along(l, step, L, W, typ=0, avoid=stopz):
    pa = prepared.prep(avoid); s = step/2
    while s < l.length:
        p = l.interpolate(s)
        if corr.distance(p) < 75 and not pa.contains(p):
            a = l.interpolate(max(0, s-.4)); b = l.interpolate(min(l.length, s+.4))
            mark(p.x, p.y, math.atan2(b.x-a.x, b.y-a.y), L, W, typ)
        s += step
def off(l, d):
    try:
        o = l.offset_curve(d)
        if o.geom_type == 'MultiLineString': o = max(o.geoms, key=lambda g: g.length)
        return o if o.length > 3 else None
    except Exception: return None
for w, l in ground_drive:
    if w['hw'] in ('service','living_street') or l.geom_type != 'LineString' or l.length < 6: continue
    n = w['lanes']; lw = w['drivew']/n
    big = w['hw'].split('_')[0] in ('motorway','trunk','primary','secondary','tertiary')
    if not big and not w.get('route'): continue
    if w['one']:
        for k in range(1, n):
            o = off(l, -w['drivew']/2 + k*lw)
            if o is not None: along(o, 7.5 if w['hw'] != 'trunk' else 12, 3 if w['hw'] != 'trunk' else 5, .12)
    else:
        try: f = int(w['t'].get('lanes:forward', n//2))
        except: f = n//2
        for k in range(1, n):
            o = off(l, -w['drivew']/2 + k*lw)
            if o is None: continue
            if k == n-f and n >= 4:
                for dd in (-.12, .12):
                    q = off(o, dd)
                    if q is not None: along(q, 2, 2.04, .1)
            elif k == n-f: along(o, 7.5, 3, .11)
            else: along(o, 7.5, 3, .12)
    if w['hw'].split('_')[0] in ('trunk','motorway'):
        for dd in (-1, 1):
            q = off(l, dd*(w['drivew']/2-.1))
            if q is not None: along(q, 3, 3.05, .15, 0, Polygon())
    if w['t'].get('lanes:psv') and w['one']:
        q = off(l, (w['drivew']/2-lw)); q2 = off(l, (w['drivew']/2-lw/2))
        if q is not None: along(q, 2, 2.04, .22)
        if q2 is not None: along(q2, 48, 5, 2.0, 3)
sigphase = {}
nway = collections.defaultdict(list)
for w, l in ground_drive:
    for i, n in enumerate(w['n']): nway[n].append((w, i))
lights = []; crossings = []
def dirat(w, i):
    a = w['p'][max(0, i-1)]; b = w['p'][min(len(w['p'])-1, i+1)]; d = math.dist(a, b) or 1
    return (b[0]-a[0])/d, (b[1]-a[1])/d
for x, z, tp, nid in cross:
    ws = [q for q in nway.get(nid, []) if q[0]['hw'] != 'service']
    if not ws or corr.distance(Point(x, z)) > 72: continue
    w, i = ws[0]; ux, uz = dirat(w, i); W = w['w']-.5; n = int(W/.95)
    ang = math.atan2(ux, uz)
    SOLOZ = tapado(x, z)
    for k in range(n):
        o = -W/2 + (k+.5)*W/n
        mark(x-uz*o, z+ux*o, ang, 3.6, .48, 1)
    if corr.distance(Point(x, z)) < 14: crossings.append([round(x*10), round(z*10), round(ang*1000), round(W*10)])
for nid, (x, z) in sig.items():
    ws = [q for q in nway.get(nid, []) if q[0]['hw'] != 'service']
    if not ws or corr.distance(Point(x, z)) > 72: continue
    w, i = ws[0]; ux, uz = dirat(w, i)
    for s in ((1,) if w['one'] else (1, -1)):
        dx, dz = ux*s, uz*s; rx, rz = -dz, dx  # derecha del sentido
        o = w['w']/2+.75
        lights.append([nid, round((x+rx*o)*10), round((z+rz*o)*10), round(math.atan2(dx, dz)*1000), round(x*10), round(z*10), round(w['w']*10), 1 if w['lanes'] >= 3 else 0])
        half = w['drivew']/2
        c = 0 if w['one'] else half/2
        mark(x-dx*3.4+rx*c, z-dz*3.4+rz*c, math.atan2(dx, dz), .42, half*2 if w['one'] else half, 0)
        nl = w['lanes'] if w['one'] else max(1, w['lanes']//2); lw = (half*2 if w['one'] else half)/nl
        if w['lanes'] >= 2 and w['hw'].split('_')[0] in ('primary','secondary','tertiary'):
            for k in range(nl):
                oo = (-half if w['one'] else 0) + (k+.5)*lw; ax, az = x-dx*22+rx*oo, z-dz*22+rz*oo
                if A.contains(Point(ax, az)): mark(ax, az, math.atan2(dx, dz), 4.2, 1.5, 2)
print('semáforos', len(lights), 'pasos', len(crossings))

# ---------- mobiliario ----------
nogo = unary_union([Bu.buffer(1.0), A.buffer(.25)])
bup = prepared.prep(Bu.buffer(1.3)); Ap = prepared.prep(A.buffer(.35)); czp = prepared.prep(cz.buffer(1.5)); jzp = prepared.prep(jz)
ptree = STRtree([Point(l[1]/10, l[2]/10) for l in lights]) if lights else None
portalz = prepared.prep(unary_union([P_h.buffer(8), P_l.buffer(8)]))
def ok(p): return not bup.contains(p) and not Ap.contains(p) and not czp.contains(p)
def lines(g):
    if g.is_empty: return []
    if g.geom_type in ('LineString','LinearRing'): return [LineString(g.coords)]
    return [x for y in g.geoms for x in lines(y)] if hasattr(g, 'geoms') else []
rn = corr.buffer(62)
treesP = [(x/10, z/10, sp) for k, sp, x, z, _ in osm['p'] if k == 'tree']
placed = []
def sp_of(s, p):
    s = s.lower()
    if 'citrus' in s: return 0
    if 'phoenix' in s or 'washington' in s or 'palm' in s: return 1
    if 'jacaranda' in s: return 3
    return None
portalz2 = prepared.prep(unary_union([P_h.buffer(3), P_l.buffer(3)])); tubo = prepared.prep(rcorr.buffer(.2)); PALETA = []
# árboles oscuros que la foto aérea no separa de su sombra: máximos de altura de vegetación LiDAR junto a la ruta
import numpy as _np; from scipy.ndimage import maximum_filter as _mf
_v = _np.load('/home/claude/ref/lidar.npz')['v'].astype(float); _iy, _ix = _np.where((_v > 3.6) & (_v < 26) & (_mf(_v, 3) == _v)); _tt = STRtree([Point(a[0], a[1]) for a in REAL['a']]); _ex = 0
for _i, _j in zip(_iy, _ix):
    _x = ((-5.981655 + (_j+.5)*.0000305845410628) + 5.95)*KX; _z = (37.3826 - (37.406927 - (_i+.5)*.0000237626373626))*KZ; _p = Point(_x, _z)
    if corr.distance(_p) > 45 or Bu.distance(_p) < 1.2: continue
    if _tt.query(_p.buffer(4.2)).size and min(REAL['a'][k][0]*0+Point(REAL['a'][k][0], REAL['a'][k][1]).distance(_p) for k in _tt.query(_p.buffer(4.2))) < 4.2: continue
    _h = float(_v[_i, _j]); REAL['a'].append([round(_x, 1), round(_z, 1), 2, round(_h, 1), round(min(3.6, 1.2+_h*.24), 1), [70, 84, 52], 0]); _ex += 1
print('árboles añadidos por altura', _ex)
_pal = []
for x, z, sp, h, r_, c, cen in REAL['a']:
    if sp == 1:   # copas contiguas clasificadas como palmera sin estar en el censo: es arbolado de sombra
        if not cen and any(abs(a-x)+abs(b-z) < 7 for a, b in _pal): sp = 2
        else: _pal.append((x, z)); r_ = min(r_, 2.9)
    p = Point(x, z)
    if corr.distance(p) > 84 or portalz2.contains(p): continue
    if Ap.contains(p):   # tronco nunca en la calzada
        q = nearest_points(A.boundary, p)[0]; d = p.distance(q)
        if d > 3.4: 
            if d > r_+1.2 or r_ < 2: continue
        ux, uz = (q.x-x)/(d or 1), (q.y-z)/(d or 1); x, z = q.x+ux*.9, q.y+uz*.9; p = Point(x, z)
        if A.contains(p): continue
    if bup.contains(p) and Bu.contains(p): continue
    placed.append(p); put('t', x, z, sp, random.randrange(628), round(h*10), round(r_*10), '%02x%02x%02x' % tuple(c))
realt = len(placed)
rt = STRtree(placed) if placed else None
wtree2 = STRtree([l for w, l in ground_drive])
def nearway(p):
    i = wtree2.nearest(p); return ground_drive[i][0]
# farolas
lampn = 0
for ln in lines(A.buffer(.75, quad_segs=3).boundary.intersection(rn)):
    s = random.uniform(4, 12)
    while s < ln.length:
        p = ln.interpolate(s); w = nearway(p); h_ = w['hw'].split('_')[0]
        big = h_ in ('primary','secondary','trunk','motorway','tertiary')
        if ok(p) and w['hw'] != 'service' and not portalz.contains(p):
            a = ln.interpolate(max(0, s-.3)); b = ln.interpolate(s+.3); dx, dz = b.x-a.x, b.y-a.y; n = math.hypot(dx, dz) or 1
            nx, nz = dz/n, -dx/n
            if not A.contains(Point(p.x+nx*1.2, p.y+nz*1.2)): nx, nz = -nx, -nz
            md = big and any(A.contains(Point(p.x-nx*k_, p.y-nz*k_)) for k_ in (3, 5, 8, 11)) and not Bu.intersects(LineString([(p.x, p.y), (p.x-nx*11, p.y-nz*11)]))
            if md and random.random() < .5: s += 31; continue
            if not big and AUTO12.contains(p): s += 24; continue
            put('l', p.x, p.y, 2 if md else 0 if big else 1, round(math.atan2(nx, nz)*1000)); lampn += 1
        s += 31 if big else 24
est = 0
print('árboles OSM', realt, 'estimados', est, 'farolas', lampn)
# coches aparcados
pk = 0; _rz = [LineString([(p[0], p[1]) for p in r['g']]) for r in routes]
for x, z, an, c in REAL['c']:
    p = Point(x, z)
    if corr.distance(p) > 70 or Bu.contains(p) or p.distance(P_h) < 9 or p.distance(P_l) < 9: continue
    w = nearway(p); lat = LineString(w['p']).distance(p)
    if (w['hw'] or '').split('_')[0] in ('trunk', 'motorway'): continue   # en la autovía son coches circulando
    if w.get('route') and lat < w['drivew']/2+.55 and not (w['park'] and lat > w['drivew']/2-.9): continue
    L_ = (c[0]+c[1]+c[2])/3; k = 0 if L_ > 185 else 1 if L_ > 140 else 2 if L_ > 100 else 3
    if max(c)-min(c) > 42: k = 4 if c[0] > c[2] else 5
    put('c', x, z, round(an*1000), random.randrange(1000), k); pk += 1
# marquesinas, papeleras, bancos, contenedores, señales
def kerbside(x, z, extra):
    p = Point(x, z); q = nearest_points(A.boundary, p)[0]
    w = nearway(p); l = LineString(w['p']); c = l.interpolate(l.project(q)); dx, dz = c.x-q.x, c.y-q.y; n = math.hypot(dx, dz) or 1
    return q.x-dx/n*extra, q.y-dz/n*extra, math.atan2(dx/n, dz/n), w
for k, n, x, z, _ in osm['p']:
    if k == 'bus_stop' and corr.distance(Point(x/10, z/10)) < 40:
        a, b, an, w = kerbside(x/10, z/10, 2.0)
        if not bup.contains(Point(a, b)): put('b', a, b, round(an*1000), 0)
    if k in ('stop','give_way') :
        a, b, an, w = kerbside(x/10, z/10, .7);
        if corr.distance(Point(a, b)) < 60: put('s', a, b, round((an+math.pi/2)*1000), 0 if k == 'stop' else 1)
for ln in lines(A.buffer(1.0, quad_segs=2).boundary.intersection(corr.buffer(40))):
    s = random.uniform(10, 40)
    while s < ln.length:
        p = ln.interpolate(s)
        if ok(p) and not portalz.contains(p) and nearway(p)['hw'] not in ('trunk','service'):
            a = ln.interpolate(max(0, s-.3)); b = ln.interpolate(s+.3); an = math.atan2(b.x-a.x, b.y-a.y)+math.pi/2
            c = Point(p.x+math.sin(an)*1.5, p.y+math.cos(an)*1.5)
            if not A.contains(c): an += math.pi
            if AUTO8.contains(p): s += 40; continue
            r = random.random(); put('p' if r < .45 else 'n' if r < .75 else 'r', p.x, p.y, round(an*1000), random.randrange(4))
        s += random.uniform(38, 75)
# paseos de peatones
peds = []
for ln in lines(A.buffer(2.3, quad_segs=2).boundary.intersection(corr.buffer(38)).difference(Bu.buffer(.5)).difference(A.buffer(1))):
    if ln.length > 28:
        ln = ln.simplify(.25); peds.append([q for p in ln.coords for q in (round(p[0]*10), round(p[1]*10))])

vallas = []
for k, h_, p in osm['l']:
    if k in ('fence', 'wall', 'retaining_wall', 'guard_rail', 'jersey_barrier', 'hedge'): vallas.append([k, p])
torres = [[k, x, z] for k, n_, x, z in EX['P'] if k in ('pw=tower', 'pw=pole', 'mm=flagpole')]
lineas = [l[4] for l in EX['L'] if l[0] in ('pw=line', 'pw=minor_line')]
tram = [[c for i in range(len(t.coords)) for c in (round(t.coords[i][0]*10), round(t.coords[i][1]*10))] for t in tranvia if t.length > 30]
techos = [l[4] for l in EX['L'] if l[0] == 'roof']
# ---------- rutas ----------
outr = []
nmset = []
def ni(n):
    if n not in nmset: nmset.append(n)
    return nmset.index(n)
SPD = {'trunk': 80, 'primary': 50, 'secondary': 50, 'tertiary': 40, 'residential': 30, 'service': 20}
for ri, r in enumerate(routes):
    g = rlines[ri]; info = rinfo[ri]; pts = []; last = None
    s = 0
    for k, w in enumerate(info):
        if w is None: w = last or next(x for x in info if x)
        last = w
        p = g.interpolate(k*4)
        hwid = w['drivew']/2 - .35
        if ri == 1: hwid = min([hwid]+[o-.6 for a_, b_, o in ((3795,4040,3.7),(4132,4725,3.8),(7150,7380,3.2),(7434,7760,4.2)) if a_-8 < k*4 < b_+8])
        try: v = int(w['t'].get('maxspeed', SPD.get(w['hw'].split('_')[0], 50)))
        except: v = 50
        one = w['one']
        nl = w['lanes'] if one else max(1, w['lanes']//2)
        lane = (w['drivew']/2 - (w['drivew']/nl/2) - (w['drivew']/nl if w['t'].get('lanes:psv') and nl > 1 else 0)) if one else w['drivew']/2*(1-.5/nl)
        if one and nl == 1: lane = 0
        pts.append([round(p.x*10), round(p.y*10), round(hwid*10), round(lane*10), v, ni(w['t'].get('name', ''))])
    p = g.interpolate(g.length); pts.append([round(p.x*10), round(p.y*10), *pts[-1][2:]])
    # pasos GPS
    st = []; acc = 0
    for q in r['s']: st.append([round(acc), q[0], q[2], q[3], q[4], q[5]]); acc += q[1]
    k = g.length/acc
    for q in st: q[0] = round(q[0]*k)
    outr.append(dict(p=pts, st=st, L=round(g.length, 1)))
graph = []
nid = {}
for w, l in ground_drive:
    if w['hw'] == 'service' and not w.get('route'): continue
    ids = [nid.setdefault(n, len(nid)) for n in w['n']]
    try: v = int(w['t'].get('maxspeed', SPD.get(w['hw'].split('_')[0], 50)))
    except: v = 50
    if any(a in elevated for a in [w['id']]): continue
    graph.append([ids, [q for p in w['p'] for q in (round(p[0]*10), round(p[1]*10))], 1 if w['one'] else 0, w['lanes'], round(w['drivew']*10), v, ni(w['t'].get('name', '')), 1 if w.get('route') else 0, w['hw']])
for l in lights: l[0] = nid.get(l[0], -1)
rails = [[q for p in w['p'] for q in (round(p[0]*10), round(p[1]*10))] for w in ways if w['rail'] == 'rail' and not tunnel(w) and w['id'] not in elevated and corr.distance(LineString(w['p'])) < 80]
_vn = []; _Ag = A.buffer(.15); _rg = rcorr.buffer(.4)
for k_, p_ in vallas:
    l_ = LineString([(p_[i]/10, p_[i+1]/10) for i in range(0, len(p_), 2)]).difference(_rg if k_ in ('jersey_barrier', 'guard_rail') else _Ag)
    for q_ in getattr(l_, 'geoms', [l_]):
        if q_.geom_type == 'LineString' and q_.length > 1: _vn.append([k_, [v for c in q_.coords for v in (round(c[0]*10), round(c[1]*10))]])
vallas = _vn
vallas += [['seto', [q for p in l.coords for q in (round(p[0]*10), round(p[1]*10))]] for l in SETOS]
pickle.dump(OBRA, open('/home/claude/ref/obra.pkl', 'wb'))
out = dict(T=T, portal={k: [round(v[0]*10), round(v[1]*10)] for k, v in PORTAL.items()}, names=nmset, routes=outr, graph=graph, lights=lights, crossings=crossings, shops=shops, peds=peds, decks=decks, vallas=vallas, torres=torres, lineas=lineas, tram=tram, techos=techos, tiles=[[k[0], k[1], v['s'], v['k'], v['b'], v['m'], v['i']] for k, v in sorted(tiles.items())],
           credits='© OpenStreetMap contributors (ODbL) · Dirección General del Catastro · OSRM')
s = json.dumps(out, separators=(',', ':'), ensure_ascii=False)
open('data/mundo.json', 'w').write(s)
import gzip
print('MB', len(s)/1e6, 'gz', len(gzip.compress(s.encode()))/1e6, 'sectores', len(tiles), 'aparcados', pk, 'peds', len(peds))
