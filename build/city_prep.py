"""Build the whole-city map data: base.json (always loaded) + t/<ix>_<iz>.json tiles (loaded near the camera)."""
import json, glob, math, os, random, sys, collections
from shapely.geometry import LineString, Polygon, Point, box, MultiPolygon
from shapely.ops import linemerge, polygonize, unary_union
from shapely.strtree import STRtree
from shapely import affinity

SRC = sys.argv[1]; OUT = sys.argv[2]
os.makedirs(OUT + '/t', exist_ok=True)
LAT0, LON0 = 15.2275, 104.866
KX = math.cos(math.radians(LAT0)) * 111320; KY = 110574
S, N, W, E = 15.1175, 15.338, 104.7725, 104.9454
def P(lon, lat): return ((lon - LON0) * KX, -(lat - LAT0) * KY)
X0, Z1 = P(W, S); X1, Z0 = P(E, N)
CITY = box(X0, Z0, X1, Z1)
TS = 500

# ---------- read + dedupe ----------
els = {}
for f in sorted(glob.glob(SRC + '/p_*.json') + glob.glob(SRC + '/s_*.json') + glob.glob(SRC + '/x_*.json') + glob.glob(SRC + '/c_*.json')):
    try: d = json.load(open(f))
    except Exception as ex: print('BAD', f, ex); continue
    for e in d['elements']: els[(e['type'], e['id'])] = e
print('elements', len(els))

def geom_line(g): return LineString([P(p['lon'], p['lat']) for p in g])
def polys(g):
    if g is None or g.is_empty: return []
    if g.geom_type == 'Polygon': return [g]
    if hasattr(g, 'geoms'): return [p for x in g.geoms for p in polys(x)]
    return []
def lines(g):
    if g.is_empty: return []
    if g.geom_type == 'LineString': return [g]
    if hasattr(g, 'geoms'): return [l for x in g.geoms for l in lines(x)]
    return []
R1 = lambda v: round(v, 1)
def ring(p): return [[R1(x), R1(y)] for x, y in list(p.exterior.coords)[:-1]]
def holes(p): return [[[R1(x), R1(y)] for x, y in list(i.coords)[:-1]] for i in p.interiors]
def coords(l): return [[R1(x), R1(y)] for x, y in l.coords]

# ---------- classify ----------
RW = {'motorway': 22, 'trunk': 20, 'primary': 16, 'secondary': 14, 'tertiary': 11, 'motorway_link': 9, 'trunk_link': 10, 'primary_link': 10, 'secondary_link': 9, 'tertiary_link': 8,
      'unclassified': 8, 'residential': 7, 'living_street': 6, 'service': 4.5, 'pedestrian': 5, 'track': 3.5, 'footway': 2.5, 'path': 2.2, 'steps': 2.5, 'cycleway': 2.5, 'road': 7}
MAJOR = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'motorway_link', 'trunk_link', 'primary_link', 'secondary_link', 'tertiary_link'}
def layer_of(t):
    lu, le, am = t.get('landuse'), t.get('leisure'), t.get('amenity')
    if t.get('natural') == 'water' or t.get('waterway') in ('riverbank', 'dock') or lu in ('reservoir', 'basin', 'aquaculture'): return 'w'
    if lu == 'religious' or am in ('place_of_worship', 'monastery'): return 'tm'
    if le in ('park', 'garden', 'pitch', 'golf_course', 'recreation_ground', 'playground', 'stadium', 'sports_centre', 'track') or lu in ('grass', 'recreation_ground', 'village_green', 'cemetery'): return 'g'
    if lu in ('forest', 'orchard', 'plant_nursery') or le == 'nature_reserve': return 'wd'
    if lu in ('farmland', 'meadow', 'farmyard', 'greenhouse_horticulture', 'animal_keeping'): return 'fm'
    if am in ('school', 'university', 'college', 'kindergarten', 'hospital', 'clinic'): return 'sc'
    if lu in ('commercial', 'retail'): return 'cm'
    if lu in ('industrial', 'railway', 'military', 'construction', 'brownfield'): return 'in'
    if lu == 'residential': return 'rs'
    if t.get('aeroway') == 'aerodrome': return 'ar'
    return None

flat = collections.defaultdict(list)   # layer -> shapely polys
water = []; wlines = []; roads = []; rails = []; aero = []; bld = []; labels = []; cafes = []
named = collections.defaultdict(list)

def mp_rel(e):
    def mk(role):
        ls = [geom_line(m['geometry']) for m in e.get('members', []) if m.get('role') == role and len(m.get('geometry') or []) > 1]
        if not ls: return None
        return unary_union(list(polygonize(linemerge(ls))))
    o = mk('outer') or mk('')
    if o is None: return None
    i = mk('inner')
    return o.difference(i) if i is not None else o

for (typ, _), e in els.items():
    t = e.get('tags', {})
    if typ == 'node':
        nm = t.get('name') or t.get('name:en')
        rk = {'city': 1, 'town': 1, 'suburb': 2, 'quarter': 2, 'village': 3}.get(t.get('place'))
        if nm and rk:
            x, z = P(e['lon'], e['lat'])
            if CITY.contains(Point(x, z)): labels.append(['pl', nm, [R1(x), R1(z)], rk])
            continue
        if nm and (t.get('amenity') == 'cafe' or t.get('shop') in ('coffee', 'bakery', 'tea', 'pastry')):
            cafes.append({'n': nm, 'en': t.get('name:en', ''), 'p': [R1(v) for v in P(e['lon'], e['lat'])], 'll': [round(e['lat'], 6), round(e['lon'], 6)], 'h': t.get('opening_hours', ''), 'k': t.get('amenity') or t.get('shop')})
        continue
    if typ == 'relation':
        L = layer_of(t)
        if L:
            g = mp_rel(e)
            if g is not None: flat[L].append(g.buffer(0).intersection(CITY))
        continue
    g = e.get('geometry') or []
    if len(g) < 2: continue
    pts = [P(p['lon'], p['lat']) for p in g]
    closed = len(pts) > 3 and pts[0] == pts[-1]
    if 'building' in t and closed:
        pg = Polygon(pts)
        if not pg.is_valid: pg = pg.buffer(0)
        if pg.is_empty or not pg.intersects(CITY) or pg.area < 6: continue
        lv, h = t.get('building:levels'), t.get('height')
        try: H = float(str(h).split()[0]) if h else float(lv) * 3.3 if lv else 0
        except: H = 0
        for q in polys(pg): bld.append((q.simplify(0.3), H, t.get('building')))
        continue
    hw = t.get('highway')
    if hw in RW and t.get('area') != 'yes':
        l = LineString(pts).intersection(CITY)
        for s in lines(l):
            roads.append((RW[hw], hw in MAJOR, s.simplify(0.6)))
            if t.get('name') and hw in ('trunk', 'primary', 'secondary', 'tertiary'): named[t['name']].append(s)
        continue
    if t.get('railway') in ('rail',) and t.get('service') not in ('yard', 'siding', 'spur'):
        for s in lines(LineString(pts).intersection(CITY)): rails.append(s.simplify(1))
        continue
    if t.get('aeroway') in ('runway', 'taxiway') and not closed:
        for s in lines(LineString(pts).intersection(CITY)): aero.append((45 if t['aeroway'] == 'runway' else 18, s))
        continue
    if t.get('waterway') in ('river', 'canal', 'stream', 'drain', 'ditch') and not closed:
        wd = {'river': 24, 'canal': 8, 'stream': 4, 'drain': 3, 'ditch': 2.5}[t['waterway']]
        for s in lines(LineString(pts).intersection(CITY)): wlines.append((wd, s.simplify(1)))
        continue
    L = layer_of(t)
    if L and closed:
        pg = Polygon(pts)
        if not pg.is_valid: pg = pg.buffer(0)
        flat[L].append(pg.intersection(CITY))
        nm = t.get('name')
        if nm and L in ('tm', 'g', 'sc') and pg.area > 1500:
            c = pg.representative_point(); labels.append([L, nm, [R1(c.x), R1(c.y)], round(pg.area)])

# ---------- water ----------
W_all = unary_union([p for g in flat.pop('w', []) for p in polys(g.buffer(0))] + [l.buffer(w / 2, cap_style=2) for w, l in wlines if w >= 20])
water_polys = [p.simplify(1.2) for p in polys(W_all) if p.area > 40]
wlines = [(w, l) for w, l in wlines if w < 20]
print('water', len(water_polys), 'wlines', len(wlines))

# ---------- urban score from minor road density (250 m cells) ----------
CS = 250; nx = int((X1 - X0) / CS) + 1; nz = int((Z1 - Z0) / CS) + 1
dens = [[0.0] * nx for _ in range(nz)]
for w, major, l in roads:
    if w < 4.5: continue
    n = max(1, int(l.length / 20))
    for k in range(n):
        p = l.interpolate((k + .5) / n, normalized=True)
        i, j = int((p.x - X0) / CS), int((p.y - Z0) / CS)
        if 0 <= i < nx and 0 <= j < nz: dens[j][i] += l.length / n
for b, H, _ in bld:
    c = b.centroid; i, j = int((c.x - X0) / CS), int((c.y - Z0) / CS)
    if 0 <= i < nx and 0 <= j < nz: dens[j][i] += 40
# smooth
sm = [[0.0] * nx for _ in range(nz)]
for j in range(nz):
    for i in range(nx):
        s = w = 0
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                jj, ii = j + dj, i + di
                if 0 <= jj < nz and 0 <= ii < nx:
                    k = 2 if di == dj == 0 else 1; s += dens[jj][ii] * k; w += k
        sm[j][i] = s / w
urb = [[round(min(1, max(0, (v - 450) / 1500)), 2) for v in row] for row in sm]
def urban_at(x, z):
    i, j = int((x - X0) / CS), int((z - Z0) / CS)
    return urb[j][i] if 0 <= i < nx and 0 <= j < nz else 0
print('urban cells', sum(1 for r in urb for v in r if v > .5), 'of', nx * nz)

# ---------- base layer ----------
base = {'bb': [R1(X0), R1(Z0), R1(X1), R1(Z1)], 'cs': CS, 'urb': urb, 'w': [], 'wl': [], 'r': [], 'rl': [], 'ae': [], 'f': {}, 'lab': [], 'tiles': {}}
for p in water_polys: base['w'].append([ring(p), holes(p)])
base['wl'] = [[w, coords(l)] for w, l in wlines if l.length > 30]
TOL = {'fm': 3, 'wd': 2, 'rs': 3, 'cm': 1.5, 'in': 2, 'sc': 1, 'g': .8, 'tm': .6, 'ar': 3}
for L, gs in flat.items():
    out = []
    for g in gs:
        for p in polys(g.buffer(0)):
            if p.area < (300 if L in ('fm', 'rs', 'wd', 'in') else 60): continue
            p = p.simplify(TOL.get(L, 1))
            for q in polys(p): out.append([ring(q), holes(q)])
    base['f'][L] = out
    print('flat', L, len(out))
base['r'] = [[w, coords(l)] for w, major, l in roads if major]
base['rl'] = [coords(l) for l in rails]
base['ae'] = [[w, coords(l)] for w, l in aero]
for n, ls in named.items():
    m = linemerge(ls); parts = sorted(lines(m), key=lambda l: -l.length)
    for l in parts[:3]:
        if l.length < 300: continue
        k = max(1, int(l.length / 1500))
        for s in range(k):
            c = l.interpolate((s + .5) / k, normalized=True); base['lab'].append(['r', n, [R1(c.x), R1(c.y)]])
base['lab'] += labels
base['cafes_osm'] = cafes

# ---------- tiles ----------
def tkey(x, z): return (int(math.floor(x / TS)), int(math.floor(z / TS)))
T = collections.defaultdict(lambda: {'b': [], 'r': [], 'f': [], 'tr': []})
for b, H, kind in bld:
    c = b.centroid; T[tkey(c.x, c.y)]['b'].append([ring(b), round(H, 1)])
for w, major, l in roads:
    if major: continue
    minx, miny, maxx, maxy = l.bounds
    for ix in range(int(math.floor(minx / TS)), int(math.floor(maxx / TS)) + 1):
        for iz in range(int(math.floor(miny / TS)), int(math.floor(maxy / TS)) + 1):
            for s in lines(l.intersection(box(ix * TS, iz * TS, (ix + 1) * TS, (iz + 1) * TS))):
                if s.length > .5: T[(ix, iz)]['r'].append([w, coords(s)])

# decoration: filler houses + trees, avoiding real things
random.seed(7)
blocked = [b.buffer(1.5) for b, _, _ in bld] + [p.buffer(4) for p in water_polys] + [l.buffer(w / 2 + 2) for w, l in wlines]
for L in ('g', 'tm', 'sc', 'cm', 'in', 'ar'):
    for g in flat.get(L, []):
        for p in polys(g.buffer(0)): blocked.append(p.buffer(1) if L in ('g', 'tm') else p.buffer(-8) if p.area > 4000 else p)
blocked += [l.buffer(w / 2 + 2.5) for w, major, l in roads]
blocked += [l.buffer(12) for l in rails] + [l.buffer(w / 2 + 10) for w, l in aero]
blocked = [g for g in blocked if not g.is_empty]
tree = STRtree(blocked)
def hit(g): return any(blocked[j].intersects(g) for j in tree.query(g))
placed = collections.defaultdict(list)
nfill = 0
for w, major, l in roads:
    if w < 4.5: continue
    L = l.length; n = int(L / 13)
    for i in range(n):
        d0 = i * 13 + random.random() * 4
        a = l.interpolate(d0); b = l.interpolate(min(L, d0 + 1))
        u = urban_at(a.x, a.y)
        pr = .08 + .67 * u if w >= 7 else .03 + .5 * u
        ang = math.atan2(b.y - a.y, b.x - a.x)
        for side in (1, -1):
            if random.random() > pr: continue
            ww = 7 + random.random() * 7; dep = 9 + random.random() * 9; off = w / 2 + 4.5 + dep / 2
            cx = a.x - math.sin(ang) * off * side; cy = a.y + math.cos(ang) * off * side
            if not CITY.contains(Point(cx, cy)): continue
            c, s_ = math.cos(ang), math.sin(ang)
            pg = Polygon([(cx + c * dx - s_ * dy, cy + s_ * dx + c * dy) for dx, dy in ((-ww / 2, -dep / 2), (ww / 2, -dep / 2), (ww / 2, dep / 2), (-ww / 2, dep / 2))])
            k = tkey(cx, cy)
            if hit(pg) or any(q.intersects(pg) for q in placed[k][-80:]): continue
            placed[k].append(pg.buffer(1))
            hh = 4 + random.random() * 6 + (5 if random.random() < .12 * (1 + u) else 0) + (6 if random.random() < .05 * u else 0)
            T[k]['f'].append([R1(cx), R1(cy), R1(ww), R1(dep), R1(hh), round(ang, 3)]); nfill += 1
print('filler', nfill)
for k, v in placed.items():
    for g in v: blocked.append(g)
tree = STRtree(blocked)
def free(pt, r=3): return not hit(pt.buffer(r))
ntr = 0
def addtree(x, z):
    global ntr
    k = tkey(x, z)
    if len(T[k]['tr']) > 900: return
    T[k]['tr'].append([R1(x), R1(z), round(.7 + random.random() * .6, 2)]); ntr += 1
for L, dens_ in (('g', 220), ('tm', 220), ('wd', 120), ('sc', 900)):
    for g in flat.get(L, []):
        for p in polys(g.buffer(0)):
            n = min(400, int(p.area / dens_) + 1); minx, miny, maxx, maxy = p.bounds
            for _ in range(n * 2):
                pt = Point(random.uniform(minx, maxx), random.uniform(miny, maxy))
                if p.contains(pt) and free(pt, 3.5): addtree(pt.x, pt.y)
for w, major, l in roads:
    if w < 7: continue
    for k in range(int(l.length / 28)):
        a = l.interpolate(k * 28 + random.random() * 8); b = l.interpolate(min(l.length, k * 28 + 9))
        if random.random() > .25 + .35 * urban_at(a.x, a.y): continue
        ang = math.atan2(b.y - a.y, b.x - a.x); side = random.choice((1, -1)); off = w / 2 + 3.2
        pt = Point(a.x - math.sin(ang) * off * side, a.y + math.cos(ang) * off * side)
        if CITY.contains(pt) and free(pt, 2.5): addtree(pt.x, pt.y)
for p in water_polys:
    if p.area < 30000: continue
    r = p.exterior
    for k in range(int(r.length / 22)):
        q = r.interpolate(k * 22)
        for cand in (Point(q.x, q.y - 8), Point(q.x, q.y + 8), Point(q.x - 8, q.y), Point(q.x + 8, q.y)):
            if not p.contains(cand) and CITY.contains(cand) and free(cand, 3): addtree(cand.x, cand.y); break
# countryside: scattered clumps of trees between the fields
for j in range(nz):
    for i in range(nx):
        if urb[j][i] > .3: continue
        for _ in range(3):
            if random.random() < .5: continue
            cx, cz = X0 + (i + random.random()) * CS, Z0 + (j + random.random()) * CS
            for _ in range(random.randint(3, 9)):
                pt = Point(cx + random.gauss(0, 9), cz + random.gauss(0, 9))
                if CITY.contains(pt) and free(pt, 3): addtree(pt.x, pt.y)
print('trees', ntr)

tot = 0; PK = 4; packs = collections.defaultdict(dict)
import shutil; shutil.rmtree(OUT + '/t', ignore_errors=True); os.makedirs(OUT + '/p', exist_ok=True)
for (ix, iz), v in T.items():
    if not any(v.values()): continue
    packs[(ix // PK, iz // PK)][f'{ix}_{iz}'] = v
    base['tiles'][f'{ix}_{iz}'] = 1
for (I, J), v in packs.items():
    s = json.dumps(v, separators=(',', ':')); open(f'{OUT}/p/{I}_{J}.json', 'w').write(s); tot += len(s)
base['pk'] = PK
print('packs', len(packs), 'biggest', max(os.path.getsize(f) for f in glob.glob(OUT + '/p/*.json')))
base['ts'] = TS
s = json.dumps(base, ensure_ascii=False, separators=(',', ':'))
open(OUT + '/base.json', 'w').write(s)
print('base', len(s), 'tiles', len(base['tiles']), 'tile bytes', tot, 'buildings', len(bld), 'roads', len(roads))
